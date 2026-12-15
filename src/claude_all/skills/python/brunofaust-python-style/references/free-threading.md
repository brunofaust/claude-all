# Free-threaded Python 3.14 — when to use it, and how to adopt it safely

> Reference page for the `brunofaust-python-style` skill. The main SKILL.md keeps a
> condensed summary; this file holds the full depth.

Free-threading (PEP 703) is the CPython build where the GIL is removed, so ordinary
threads can run Python bytecode in parallel on several cores. It ships as a separate
interpreter build — the `cp314t` build, run as `python3.14t` — not as a switch on the
standard build.

This page is advisory. It does not raise the skill's Python 3.12+ baseline and it adds
no checker or enforcement rule. Adopt a free-threaded build only for a project whose
floor is already 3.14, after the thread-safety audit and the dependency check below
pass. If either fails, stay on the standard GIL build.

## When to use it

Use `python3.14t` when all of these hold:

- the project's floor is 3.14, so 3.14-only syntax and APIs are already available;
- profiling shows CPU-bound pure-Python work (or blocking work in threads) leaving
  cores idle under the GIL, and the workload can actually run on more than one core;
- the deployment gives the process more than one usable core (a multi-vCPU ECS task,
  a CI worker, a workstation) — a single-core or CPU-capped host gains nothing;
- every dependency passes the compatibility check below; and
- the thread-safety audit below passes.

Do not use it for async I/O-bound work. An event loop (`uvloop` in this skill's
stack) already saturates a core on network I/O, and threads do not speed that up.
Do not use it to fix a single-threaded hot spot: there, one core still does the work,
just a little more slowly (see below).

## Pros

- Ordinary `threading` threads, and this skill's owned `run_in_thread()` pool,
  run pure-Python code in parallel — no process pool, no pickling of arguments
  and results, no separate interpreters.
- Work that needs shared memory stays in one process, so shared state (behind
  explicit locks) and per-invocation scope objects remain reachable from every
  thread. See [`async-patterns.md`](async-patterns.md) for how this changes the
  `InterpreterPoolExecutor` choice.
- Blocking C extensions and blocking I/O keep their existing `run_in_thread()`
  shape; they simply stop serialising against Python code in other threads.

## Cons

- **Single-threaded code is usually slower.** The free-threaded build manages
  per-object and per-interpreter locks where the GIL build used one cheap lock,
  so a workload that never uses more than one thread runs a little slower than
  the same code on the standard build. Benchmark before and after; do not assume
  a win.
- **Races the GIL used to mask become real.** Compound updates (check-then-act,
  increment-a-counter, lazily-initialise-a-global, dict-update-in-place) that
  were safe only because the GIL switched threads between bytecodes now corrupt
  state or lose updates. The audit below is the gate, not a nicety.
- **The C-extension ecosystem is still catching up.** A dependency with no
  `cp314t` wheel either fails to install, builds from source, or runs with GIL
  assumptions its author never tested without the GIL.
- **Debugging gets harder.** A failure may need the right thread interleaving to
  reproduce, and a test that passes ten runs in a row is weak evidence.

## How to implement it

### The interpreter is the switch

Free-threading is a property of the `cp314t` build. `PYTHON_GIL=0` does not turn
a standard `python3.14` build into a free-threaded one — on a standard build it
is not a harmless no-op: the interpreter aborts at startup with `Fatal Python
error: config_read_gil: Disabling the GIL is not supported by this build`, so a
standard image carrying that variable crash-loops instead of running with the
GIL. Select the `t` build instead:

```bash
# local, via uv
uv python install 3.14t
uv venv --python 3.14t
uv sync --python 3.14t
```

Keep the standard build's job in CI alongside it (see below) so the project still
proves it works on the build most deployments run.

### Check at runtime, fall back silently

Code that behaves differently with parallel threads should ask, not assume.
`sys._is_gil_enabled()` was added in 3.13, so it is absent on this skill's 3.12+
baseline; ask through `getattr` so older builds fall back to the GIL answer
instead of raising `AttributeError`:

```python
import sys


def gil_enabled() -> bool:
    """True on a standard build, False on a free-threaded (cp314t) build."""
    is_gil_enabled = getattr(sys, "_is_gil_enabled", None)
    return True if is_gil_enabled is None else is_gil_enabled()
```

Gate any behaviour that relies on GIL-only assumptions behind this check, and
let the fallback be the standard-build behaviour. Never raise at import time
just because the GIL is enabled — the same code must run on the baseline, the
standard 3.14 build, and the `cp314t` build during the transition.

### Local and CI

- Pin the interpreter in the project (`uv python pin 3.14t` writes `.python-version`)
  so a fresh `uv sync` gets the same build everywhere.
- In CI, run the free-threaded build as an additional job, not a replacement:
  keep the standard-build job green, and add a `3.14t` job that runs lint, types,
  and the test suite. A failure there is the dependency/audit signal below, caught
  before deployment.
- Benchmark the change on the CI worker or a representative host: the same
  workload on both builds, one thread and several. Adopt only on a measured win.

### Docker and ECS

- Use a Docker base image built from the `t` interpreter (for example
  `python:3.14t-slim`) and install with `uv sync --python 3.14t` inside it, in a
  cache-mounted layer as usual. A standard `python:3.14` image plus
  `PYTHON_GIL=0` does not give you a free-threaded process — the interpreter
  aborts at startup instead (see *The interpreter is the switch* above).
- Give the ECS task more than one CPU unit; a task capped at a fraction of one
  core gets the single-thread slowdown with none of the parallelism.

### Lambda

A cp314t Lambda runtime may not exist for the target environment, and a Lambda is
CPU-capped per invocation, so do not prescribe a free-threaded runtime here.
Instead:

1. Ship the standard build, and gate any thread-parallel behaviour on the
   `gil_enabled()` helper above so the same artefact runs correctly either way.
2. If a suitable cp314t runtime (or a custom runtime from a `python:3.14t` image)
   becomes available, enable it behind that gate, re-run the dependency check
   under it, and compare cost per invocation — a slower single core can cost
   more than the parallelism saves.

## Checking dependency compatibility

Work through this method per dependency, transitive dependencies included. A
single incompatible C extension blocks adoption; the fallback is staying on the
standard build, not working around that library.

1. **List the full graph.** Start from the project's declared dependencies and
   expand to transitive ones (`uv pip list` in a synced environment, or the lock
   file). Pure-Python packages usually port for free; C/Rust/Cython extensions
   are the ones to verify.
2. **Check for a `cp314t` wheel.** Try to resolve under the free-threaded build
   in a scratch environment, outside the project, so the check neither touches
   the project's lockfile nor replaces its dev `.venv` (a failed sync must not
   leave that venv broken). Do not pass `--locked`: it asserts the existing
   lockfile unchanged, so a dependency locked at a version with no `cp314t`
   wheel reports blocked even when a newer allowed release ships one:

   ```bash
   SCRATCH=$(mktemp -d)
   printf '[project]\nname = "free-threading-check"\nversion = "0.0.0"\nrequires-python = ">=3.14"\ndependencies = ["<package>"]\n' > "$SCRATCH/pyproject.toml"
   uv sync --project "$SCRATCH" --python 3.14t
   ```

   Repeat per dependency (or list them all in the scratch project). Resolution
   selects a wheel tagged for the `t` build (for example `cp314t` in the wheel
   filename) and may move a dependency to a newer allowed release than the
   project currently locks — that release is then the version to adopt, so
   record it rather than treating the divergence as a failure. No compatible
   wheel means a source build — treat that as a finding, not a silent pass: a
   source build can compile yet still carry GIL assumptions (module-level
   static state, cached PyObject pointers, `PyGILState` usage) that break
   under parallel threads.
3. **Import-smoke-test under `python3.14t`.** Import every dependency, not just
   the ones on the hot path:

   ```bash
   python3.14t -c "import uvloop, orjson, polars, cachebox, structlog"
   ```

   Extend that import line to the project's full dependency graph. An import
   that succeeds is necessary, not sufficient — step 4 covers the rest.
4. **Check upstream's own free-threading stance.** Look for a `cp314t` wheel in
   the project's recent releases, a free-threading note in its changelog or
   docs, and any thread-safety warning. Prefer a release that ships `cp314t`
   wheels over one that only builds from source.
5. **Exercise it concurrently.** Run the project's test suite under `3.14t`, and
   re-run the concurrency-shaped tests (thread pools, caches, shared fixtures)
   several times. One green run is weak evidence for race-shaped failures.

Check this skill's preferred libraries explicitly — they are the ones this stack
installs by default:

| Library | Why it needs checking |
| --- | --- |
| `uvloop` | C extension; powers the event loop, so an incompatibility blocks the whole async path |
| `orjson` | C extension on the serialisation boundary |
| `polars` | Rust extension, large and partly self-threaded; confirm the `cp314t` wheel and its own thread settings |
| `cachebox` | Rust extension used as the process cache; its thread-safety claim in [`caching.md`](caching.md) was written for GIL-era threads, so re-verify it on `3.14t` rather than assuming the mutex story is unchanged |
| `structlog` | Mostly pure Python, but its context-local plumbing interacts with threaded code — smoke-test it and confirm log context does not leak between threads |

When a dependency has no free-threaded build: pin the project to the standard
build, record the blocking library, and re-check on its next release. Do not
vendor, fork, or patch the library to force it in, and do not enable
free-threading behind a partial graph.

## Thread-safety audit — a precondition for adoption

Removing the GIL turns every piece of shared mutable state into a concurrency
question. This skill already bans global mutable state and requires context
objects to be passed in (see the Quick rules in SKILL.md), which removes the
worst class; the audit covers what is left. Complete it before enabling `3.14t`
anywhere, and re-run it when shared state is added. The existing
`process_globals.py` and `unlocked_singleton.py` checkers (see
[`enforcement.md`](enforcement.md)) are the starting inventory for steps 1 and 3.

1. **Inventory shared mutable state.** List every module-level dict, list, set,
   counter, cache, and lazily-initialised global, plus every singleton and
   process-global cache. Tenant-bound state must not sit in a process global at
   all (see [`tenant-isolation.md`](tenant-isolation.md) and the per-run scope
   cache in [`caching.md`](caching.md)) — that rule is unchanged by this page.
2. **Find compound actions.** Look for check-then-act pairs, read-modify-write
   sequences, "initialise if absent" blocks, and multi-step updates to one
   structure. Each one needs either a lock covering the whole sequence or a
   redesign onto immutable values (`frozen=True` Pydantic models, tuples,
   rebuilt-and-swapped references) so no sequence exists to race.
3. **Lock what must stay shared.** Protect the remaining shared structures with
   `threading.Lock` / `threading.RLock` (held only around the compound action,
   never across an `await` or a blocking call), or confine the state to one
   owner thread / one `asyncio` task and pass messages. Prefer deleting the
   shared state over locking it.
4. **Re-check the sanctioned pieces.** Re-verify caches, singletons, and
   settings objects on `3.14t`: confirm each is either thread-safe on the
   free-threaded build (step 4 of the dependency check) or guarded per step 3.
5. **Prove it under parallelism.** Add a focused in-process threaded
   concurrent-access test for each structure step 3 locked — many threads in
   one process hammering the same counter, cache, or singleton — and run it
   repeatedly under `3.14t`. `pytest-xdist` does not prove this: it runs tests
   in separate worker processes, each with its own copy of module state, so a
   shared-state race between threads in one process stays invisible there and
   passes while still corrupting state when threads actually share it. The
   full suite under `pytest-xdist -n auto` stays a separate isolation check,
   not thread-safety proof. A race found here is fixed by removing or locking
   the state — never by re-enabling the GIL assumptions in test code.

## Relation to subinterpreters and thread pools

Free-threading changes the choice in [`async-patterns.md`](async-patterns.md),
it does not replace it:

- Prefer ordinary threads (`run_in_thread()`) on a `cp314t` build when the work
  is blocking I/O, a GIL-releasing C extension, or pure-Python work that needs
  to see shared state — threads now parallelise pure Python too.
- Prefer `InterpreterPoolExecutor` (subinterpreters) for isolated CPU-bound
  work that needs no shared mutable state, especially on a standard build where
  threads cannot parallelise pure Python, or where interpreter isolation is
  wanted as a safety boundary.
- Keep `ProcessPoolExecutor` as the fallback on the 3.12 baseline and wherever
  subinterpreter limits (picklable arguments, shareable types) get in the way.
