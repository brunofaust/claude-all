# Free-threaded Python 3.14 — conditional opt-in

> Reference page for the `brunofaust-python-style` skill. The main SKILL.md keeps a condensed summary; this file holds the full depth.

Free-threaded CPython (PEP 703) runs Python threads genuinely in parallel by
disabling the GIL. That removes the interpreter lock that has made pure-Python
threads useless for CPU work — and removes the accidental thread safety that
lock gave code nobody audited for races. This page is guidance for projects
already able to run Python 3.14. It is an opt-in, not a new baseline.

## Scope

- The skill baseline stays Python 3.12+: `requires-python = ">=3.12"`, the
  `pyproject-toml.md` pins, and the `prek.toml.example` interpreter pin do not
  change because this file exists. A project adopts this page only when its
  own floor is 3.14.
- A free-threaded build is a different interpreter build, not a flag on a
  regular build: `python3.14t` (uv: `3.14t`), with wheel tag `cp314t` and
  `sysconfig.get_config_var("Py_GIL_DISABLED") == 1`.
- Runtimes that do not offer a 3.14t build are out of scope. In practice that
  excludes managed runtimes such as AWS Lambda today: if the deployed runtime
  cannot run a 3.14t interpreter, the project stays on the GIL build and
  `InterpreterPoolExecutor` in [`async-patterns.md`](async-patterns.md) is the
  parallelism story there. Local development and ECS/container deployments
  that build their own interpreter image are the realistic candidates.
- uv on 3.14+ may accept a free-threaded interpreter found on `PATH` without
  an explicit request, while still preferring the GIL build on install. That
  makes an explicit pin (below) part of the adoption, not a nicety: without
  it, two machines can silently run different builds.

## When to use it

Opt in only after profiling shows all of these:

1. The bottleneck is CPU-bound **pure-Python** work (parsing, shaping,
   scoring, validation loops) that already runs, or naturally splits, across
   threads — measured with a profiler (CPU time in Python frames, not wall
   time spent waiting on I/O, a database, or a C extension).
2. The work shares state or is awkward to pickle, so
   `InterpreterPoolExecutor`'s isolation or `ProcessPoolExecutor`'s process
   boundary costs more than it saves.
3. The thread-safety audit below passes and the dependency check below is
   green on a locked resolution.

Do not adopt it for I/O-bound async work (the event loop already overlaps
that), for C-extension CPU work that releases the GIL (Polars, orjson and
similar already parallelise under the GIL build — see the `run_in_thread`
table in [`async-patterns.md`](async-patterns.md)), or because 3.14 happens
to be the installed version. If profiling is not available, the answer is to
add profiling, not free-threading.

## Pros and cons

Pros:

- True thread parallelism for pure-Python CPU work, with shared memory, no
  pickling of arguments/results, and no extra processes.
- Threads stay cheaper than processes and keep the object graph visible to
  debuggers, profilers, and coverage tools.

Cons:

- Single-threaded code runs slower without the GIL (the interpreter pays for
  finer-grained locking and reference-count safety); a workload that turns
  out to be mostly serial can regress.
- Every C extension must be built for `cp314t` or declare GIL-free support;
  an extension that is not free-thread-safe can corrupt state or crash, and
  some extensions silently re-enable the GIL for the whole process.
- Code that relied on the GIL for atomicity — compound check-then-act
  sequences, lazy initialisation, unsynchronised mutation of shared
  dicts/lists — now races for real. The GIL made many of those races
  unreachable in practice; without it they are merely unlikely until they
  are not.
- Tooling lag: coverage cores, profilers, and some debuggers behave
  differently on 3.14t (for example `COVERAGE_CORE=ctrace` on 3.14, noted in
  [`testing.md`](testing.md)).

## Implementation

Pin the free-threaded interpreter explicitly, then assert the running
interpreter really has the GIL off. `PYTHON_GIL=0` on a regular build is a
fatal startup error (`config_read_gil: Disabling the GIL is not supported by
this build`), so the env var alone is not the mechanism — the build is.

```bash
uv python install 3.14t
uv python pin 3.14t          # writes .python-version; outranks requires-python
uv sync --locked
```

uv request precedence is `--python`/`UV_PYTHON` over `.python-version` over
`requires-python`, so the `.python-version` pin is what stops a stray
`python3.14` on `PATH` from being picked on 3.14+, and the `t` suffix is what
stops `3.14` from resolving to the GIL build. Keep `requires-python` stating
the project's real floor (for example `>=3.14` on a project that has adopted
this page); the pin selects the variant.

Verify at startup, in the entry point or a smoke test, rather than assuming
the build:

```python
import sys
import sysconfig

assert sysconfig.get_config_var("Py_GIL_DISABLED") == 1, "not a free-threaded build"
# sys._is_gil_enabled() exists only on 3.13+; guard it so a 3.12 interpreter
# fails on the assert above with a clear message instead of AttributeError.
if hasattr(sys, "_is_gil_enabled"):
    assert not sys._is_gil_enabled(), "GIL still enabled in this process"
```

`sys._is_gil_enabled()` reports the running process, so a 3.14t build started
with the GIL re-enabled (or a regular 3.14 build) fails the check loudly
instead of delivering regular-build semantics under a free-threading label.
Container images follow the same rule: install `python3.14t`, pin it in the
image, and run the same assertion in the image's smoke test.

## Dependency compatibility check

Do not trust a prose list — including the table below — as proof. Run the
mechanical check on the project's own locked resolution:

```bash
uv python pin 3.14t
uv lock                       # resolve fresh against cp314t
uv sync --locked              # every package installs from a cp314t (or abi3/pure) wheel
uv pip check                  # resolved set is consistent
uv run python -c "import sys, sysconfig; assert sysconfig.get_config_var('Py_GIL_DISABLED') == 1, 'not a free-threaded build'; assert not sys._is_gil_enabled(), 'GIL still enabled'"
```

The last line runs through `uv run` so it asserts against the locked
environment's interpreter (the pinned `3.14t`), not whatever `python` happens
to be first on `PATH` in that shell.

What to look for:

- Native extensions need a `cp314t` wheel (or an `abi3` wheel built for
  free-threading). A missing wheel falls back to a source build, which needs
  a toolchain and often fails — treat a source build in the resolution as a
  red verdict, not a detail.
- Pure-Python packages install unchanged; that says nothing about whether
  their thread-shared state is safe (see the audit). An `abi3` wheel is not
  in that safe bucket: it installs against any interpreter, but unless it
  was built for free-threading it may not support running without the GIL,
  and the interpreter keeps the GIL enabled for the whole process when such
  an extension is imported.
- The bare-interpreter check above therefore proves only the build. To catch
  an extension that re-enables the GIL, import the project's real entry
  point (which pulls in its extensions) and assert again **after** those
  imports:

```bash
uv run python -c "import myapp.entrypoint, sys; assert not sys._is_gil_enabled(), 'an imported extension re-enabled the GIL'"
```

If that assertion fails, bisect the imports to find the extension that
re-enabled the GIL and treat its presence as a red verdict until a
free-threaded build of it exists.
- Re-run the check on every dependency upgrade; a `cp314t` wheel present
  today says nothing about next quarter's release.

Starting-point verdicts for the skill's preferred libraries, dated
2026-12-15. These were not re-verified against a live index when this file
was written (`unverified` below): treat them as the list to check first, and
replace a row's status with the date and command output from your own locked
`uv sync --locked` run.

| Library    | Kind                            | Starting point (2026-12-15) | How to confirm                                                                 |
| ---------- | ------------------------------- | --------------------------- | ---------------------------------------------------------------------------- |
| Polars     | Rust native (PyO3)              | `unverified` — needs a `cp314t` wheel; work already releases the GIL, so free-threading buys little | locked `uv sync --locked` on 3.14t; if it source-builds, verdict is red |
| orjson     | Rust native                     | `unverified` — needs a `cp314t` wheel | locked sync on 3.14t; a missing wheel is a red verdict |
| uvloop     | C native, single-threaded loop  | `unverified` — needs a `cp314t` wheel; the loop itself stays single-threaded | locked sync on 3.14t |
| xxhash     | C native                        | `unverified` — needs a `cp314t` wheel | locked sync on 3.14t |
| Pydantic   | Rust core (`pydantic-core`)     | `unverified` — the core needs a `cp314t` wheel; the Python layer is pure | locked sync on 3.14t, then import-and-validate smoke test |
| aiobotocore | mostly pure Python over botocore | `unverified` — expected to install as pure Python; thread-shared clients are the audit's problem, not the wheel's | locked sync on 3.14t |
| PyJWT[crypto] | pure Python + `cryptography` (Rust/OpenSSL native) | `unverified` — PyJWT itself is pure; `cryptography` needs a `cp314t` wheel | locked sync on 3.14t including the `[crypto]` extra |

## Thread-safety audit (gate, not advice)

Enabling free-threading converts latent races into live ones, so the audit is
a precondition for adoption, sequenced before the pin lands:

1. **Check-then-act sequences.** Any `if key not in cache: cache[key] = ...`,
   `if self._x is None: self._x = build()`, or read-modify-write on shared
   state needs a lock spanning the whole sequence, or a data structure whose
   operations are atomic enough for the use. A single dict operation being
   safe does not make the compound sequence safe.
2. **Lazy singletons.** Reuse the existing gate: `unlocked_singleton` flags a
   `global X; if X is None: X = ...` outside a lock-named `with`, and
   `process_globals` flags the module-global state itself
   (see [`enforcement.md`](enforcement.md)). Under free-threading the fix is
   the same but load-bearing: build inside the lock and re-check under it.
   Prefer injecting the collaborator at construction so the lazy path does
   not exist.
3. **Unsynchronised mutation of module-level, dict, or list state.** Shared
   mutable state reachable from more than one thread needs an owner and a
   lock, or confinement to one thread. Module-level caches and registries
   are the usual hiding place; the `process_globals` checker is the
   mechanical sweep for them.
4. **Stress tests.** Add a race test that hammers the shared path from many
   threads through the public caller (the skill's test-through-callers rule),
   run it repeatedly on the 3.14t build, and include it in CI on that build.
   A test that passes once proves nothing about a race; run it in a loop and
   keep the loop count in the test.

A project that cannot finish this audit stays on the GIL build. "Probably no
shared state" is not an audit result.

## Coexistence with the owned thread wrappers

Free-threading changes what threads can do; it does not loosen who owns them:

- Threads still run only through the owned wrapper (`run_in_thread()`), the
  single pool owner described in [`async-patterns.md`](async-patterns.md).
  Raw `asyncio.to_thread` and raw `ThreadPoolExecutor` stay banned outside
  that owner (ruff `TID251`, and the `python-thread-subprocess-guard` hook
  with its owner-module `# guard:allow` escape) — see the rows in
  [`enforcement.md`](enforcement.md). A free-threaded project changes the
  pool's interpreter build, not its ownership seam.
- `InterpreterPoolExecutor` remains the choice for isolated, picklable
  CPU-bound work on a 3.14 floor: true parallelism without shared state, and
  the fallback that also works where a project cannot adopt free-threading.
  Free-threaded threads sit alongside it for shared-state pure-Python work;
  they do not replace it.
- C-extension and blocking-I/O offload still goes through `run_in_thread()`
  exactly as the table in [`async-patterns.md`](async-patterns.md) prescribes;
  the GIL never serialised that work in the first place.

## Decision record

Adopting this page means recording, in the project's own docs: the profiling
evidence, the locked-resolution output for the dependency check (with the
`cp314t` wheel verdicts and their date), and the audit outcome. When any of
the three stops holding — a dependency drops its `cp314t` wheel, a race
appears — the project drops back to the GIL build by changing one pin; the
code paths through `run_in_thread()` are identical either way.
