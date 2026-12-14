# Free-threaded Python 3.14+

> Reference page for the `brunofaust-python-style` skill. The main SKILL.md keeps a condensed summary; this file holds the full depth.

Free-threading (PEP 703) lets threads in one interpreter run Python bytecode in
parallel instead of taking turns under the global interpreter lock (GIL). The
skill's baseline stays **Python 3.12+** (SKILL.md line 17) and the tooling pins
in [`pyproject-toml.md`](pyproject-toml.md) stay at 3.12. Free-threaded 3.14 is
an **opt-in per project**, for projects whose floor is already 3.14 — the same
condition [`async-patterns.md`](async-patterns.md) puts on
`InterpreterPoolExecutor`. It does not change the skill's defaults: custom
functions stay `async def`, entry points stay on `uvloop`, and blocking work
still goes through the owned `run_in_thread()` pool. Adopting free-threading
changes what happens inside that pool (pure-Python threads can now run in
parallel); it does not replace the async-first shape.

## When to use it

Consider free-threaded 3.14 when all of these hold:

- the project's minimum Python is already 3.14, so no 3.12/3.13 support path
  has to keep working;
- a measured workload is CPU-bound **pure-Python** code running on threads
  (parsing, validation, transforms dispatched through `run_in_thread()`), and
  profiling shows the GIL — not I/O or a C extension — is the bottleneck;
- every dependency in the runtime image passes the compatibility checklist
  below;
- the shared mutable state the threaded code touches has been through the
  thread-safety audit below.

Do not reach for it when any of these hold:

- the work is I/O-bound or already async — the event loop plus `uvloop` is the
  right tool, and threads buy nothing;
- the CPU-bound part is a C extension that already releases the GIL (Polars,
  DeltaTable) — `run_in_thread()` already gets parallelism there, and a
  free-threaded build adds risk without adding speed; see the
  `InterpreterPoolExecutor` table in [`async-patterns.md`](async-patterns.md);
- true parallelism is needed for code that cannot share state safely between
  threads — subinterpreters (`InterpreterPoolExecutor`, PEP 734) or processes
  isolate state by construction and are the better fit;
- the deployment runs on a managed runtime where the interpreter binary is not
  yours to choose (Lambda — see Implementation).

## Pros and cons

Pros:

- Pure-Python threads run truly in parallel on multiple cores, in one process,
  with shared memory — no pickling of arguments and results (the cost
  `InterpreterPoolExecutor` and `ProcessPoolExecutor` charge).
- One interpreter, one memory space: the existing `run_in_thread()` pool, its
  sizing from settings, and its leak tracking keep working unchanged.
- A free-threaded build can still run with the GIL enabled
  (`PYTHON_GIL=1`), so the same binary serves as a fallback while a dependency
  catches up — see Implementation.

Cons:

- Single-threaded code pays a cost on a free-threaded build (extra per-object
  locking); an async service that is mostly waiting on I/O can get slower, not
  faster.
- Thread safety stops being an accident of the GIL. Code that relied on the
  GIL to make a compound read-modify-write atomic, or on CPython internals
  being effectively atomic, can race: lost updates, torn reads, corrupted
  structures. The failure is intermittent and does not reproduce on demand.
- C extensions built without free-threading support silently re-enable the GIL
  for the whole process (with a warning), so one incompatible dependency turns
  the adoption into overhead with no parallelism.
- The ecosystem is still catching up: some packages publish no `cp314t`
  wheels, so installs fall back to source builds or fail outright.
- It is opt-in machinery to carry in every place the interpreter is chosen —
  local venv, CI, Docker, ECS task definition — and each of those is a pin
  that can drift.

## Implementation

Pick the interpreter explicitly; do not rely on whatever `python3.14` resolves
to on a given machine.

### uv and version pins

With uv, name the free-threaded build in the pin and in `requires-python`:

```bash
uv python pin 3.14t        # or: 3.14+freethreaded
uv sync
```

```text
# .python-version
3.14t
```

```toml
# pyproject.toml
[project]
requires-python = ">=3.14"
```

uv does not select a free-threaded interpreter by default — `3.14` resolves to
the GIL-enabled build — so speak the `t` (or `+freethreaded`) spelling
wherever the interpreter is requested, for example `UV_PYTHON=3.14t` in CI.
Keep the floor honest: a free-threaded pin only makes sense once
`requires-python` starts at 3.14; a project still supporting 3.12/3.13 stays
on the GIL-enabled builds and keeps the pins in
[`pyproject-toml.md`](pyproject-toml.md).

### The 3.14t binary versus PYTHON_GIL=0

The interpreter binary decides; the runtime switch only opts back in:

- **The binary** — a free-threaded build (`python3.14t`, uv's
  `3.14+freethreaded`) is compiled `--disable-gil` and runs with the GIL
  disabled by default. Choosing that binary is the adoption — the
  thread-safety audit and the compatibility checklist below apply as soon as
  it is installed, whether or not any env var is set. A regular `cp314` build
  cannot disable the GIL at all, and `PYTHON_GIL=0` on one is not a no-op: it
  aborts startup (`config_read_gil: Disabling the GIL is not supported`).
  Never set `PYTHON_GIL=0` in an environment whose interpreter is the regular
  build — that is a crash-looping deploy, not a setting.
- **The runtime switch** — `PYTHON_GIL=1` (or `-X gil=1`) re-enables the GIL
  on a free-threaded build; that is the fallback while a dependency catches
  up. `PYTHON_GIL=0` states the free-threaded intent explicitly (useful in CI
  so the GIL-off mode is on record), but it changes nothing on a `3.14t`
  binary beyond what the build already does. Either way, set it in the
  process environment before exec — container `ENV`, the ECS task definition,
  the CI job env. CPython reads `PYTHON_GIL` pre-init, before application
  code runs, so a value mediated through the project's `Settings` model (or
  assigned to `os.environ` at import) arrives too late and never takes effect;
  the startup check below is the safety net that notices.

Check which mode a process actually landed in — a build that can run without
the GIL is not a process running without it:

```python
import sys
import sysconfig

is_free_thread_capable = sysconfig.get_config_var("Py_GIL_DISABLED") == 1
gil_is_on = sys._is_gil_enabled()
```

`Py_GIL_DISABLED` is an int (`1`/`0`), so compare against `1`, not `"1"`.
`sys.version` on a free-threaded build also carries "free-threading build".
Log the outcome at startup alongside the pool size: if `gil_is_on` is true on
a free-threaded build, an incompatible C extension re-enabled the GIL at
import (see Compatibility) and the adoption is not in effect.

### Docker, CI, and ECS

Where the image is yours, the pin follows the same `t` spelling:

The official `python` image publishes free-threaded variants with the `t`
suffixed onto the version (`3.14t-slim`); verify the exact tag in the image
manifest (or with `docker manifest inspect`) before pinning it — a guessed
tag fails the build with "manifest unknown":

```dockerfile
# Dockerfile — free-threaded variant of the 3.14 image
FROM python:3.14t-slim
```

```bash
# CI — install and test under the same interpreter CI will ship, GIL off
UV_PYTHON=3.14t PYTHON_GIL=0 uv sync --locked
UV_PYTHON=3.14t PYTHON_GIL=0 uv run pytest
```

`PYTHON_GIL=0` in CI is explicitness, not the mechanism — a `3.14t`
interpreter runs GIL-off by default — but stating it keeps CI, the Docker
image, and the compatibility steps below in the same documented mode. On ECS
the container image is project-controlled, so shipping the `3.14t` image
works the same way; set `PYTHON_GIL` in the task definition only to opt back
into the GIL (`1`) during a fallback. Run the compatibility checklist against the exact image that
ships — a dependency that resolves fine on a laptop can still lack a
`cp314t` wheel for the image's platform.

### Lambda

Lambda managed runtimes (`python3.14`) are GIL-enabled builds chosen by AWS,
not by the project: there is no `3.14t` managed runtime to select, and
`PYTHON_GIL=0` on the managed interpreter aborts startup (see above). Do not
document or deploy a `PYTHON_GIL=0` recipe for Lambda. A
container-image Lambda function (`public.ecr.aws/lambda/python:3.14`-style
custom image) is project-controlled like ECS and could carry a free-threaded
build — treat that as an image decision with its own cold-start and size
costs, and hold it to the same checklist. The handler shape does not change:
the sync `lambda_handler` still delegates to `uvloop.run(main(event))`
(SKILL.md, "Lambda handlers").

## Checking dependency compatibility

A dependency is free-threading-compatible when it can be imported and run
with the GIL disabled — not merely when it installs on a 3.14. Work through
the runtime closure (direct and transitive) in this order:

1. **Wheel tag.** Look for a `cp314t` wheel. There is no PEP 703
   `gil_enabled` marker tooling to fall back on today — `packaging` has no
   `gil_enabled` key in its default environment and rejects the marker — so
   a universal wheel is not selected per-GIL-mode; the `cp314t` tag is the
   selection mechanism. No `cp314t` wheel means a source build at best, and
   a C extension built the old way re-enables the GIL at import — with a
   warning — even if it compiles. The free-threading project's wheel index
   and compatibility tracker list what is published today; treat them as a
   starting point, not a guarantee for your pinned versions.
2. **Import under the free-threaded interpreter with the GIL off.** Install
   into a `3.14t` venv with `PYTHON_GIL=0` and import every runtime
   dependency. A rebuilt-without-support extension announces itself by
   re-enabling the GIL, so assert the mode rather than eyeballing it:

   ```python
   import sys

   assert not sys._is_gil_enabled(), "a C extension re-enabled the GIL at import"
   ```

3. **Run the suite under 3.14t.** The full unit suite, then the integration
   tier, under `PYTHON_GIL=0` — the interpreter uv's pin selects. Race-prone
   code passes once and fails under load, so also run the threaded paths
   repeatedly (the thread-leak checks in the pre-commit checklist exist for
   this) before calling the adoption done.
4. **Watch startup in production shape.** Log `sys._is_gil_enabled()` next to
   the pool size in the shipped image (Docker/CI/ECS build). If it reports
   true there, the adoption silently lapsed — a dependency update can cause
   this without any code change.

Fallback when a dependency is incompatible, in order of preference:

- stay on the GIL-enabled 3.14 build (`PYTHON_GIL=1` on the same `3.14t`
  binary, or plain `3.14`) and keep the parallelism strategy at
  `run_in_thread()` for C-extension work, which already releases the GIL;
- move the CPU-bound pure-Python work to subinterpreters
  (`InterpreterPoolExecutor`) or processes — isolated state, no shared-memory
  races ([`async-patterns.md`](async-patterns.md));
- replace the dependency with one that ships `cp314t` wheels, when a
  maintained equivalent exists.

Forcing `PYTHON_GIL=0` past an extension that re-enables the GIL is not an
option to document: the interpreter re-enables it deliberately rather than
run unsupported C code unsafely.

## Thread-safety audit before adopting

Free-threading does not add rules of its own — it removes the GIL's accidental
protection from code that was written assuming it. This page is informational:
it adds no checker and no enforcement row, because every rule a rule would
state already maps to a shipped checker (SKILL.md, "Every rule maps to a
checker"; [`enforcement.md`](enforcement.md)). The audit is the adoption
checklist, run once per adoption:

- **Shared mutable state gets a lock, or a structure that is safe without
  one.** Compound operations (check-then-set, read-modify-write, two-field
  updates) that were atomic only because the GIL held the bytecode between
  them now interleave. Prefer immutable parameter/return types and
  per-invocation state (SKILL.md core principles) so most threaded code has
  nothing shared to race on; where state is shared, guard the compound step
  with a `threading.Lock`, not with hope.
- **Known internally-thread-safe components stay lock-free.** cachebox is
  internally thread-safe (Rust mutex), so it needs no external locks under
  free-threading either ([`caching.md`](caching.md)) — the audit question per
  component is "thread-safe by construction, or safe only under the GIL?",
  and the answer goes in the adoption notes.
- **Run the existing checkers that name the risky shapes.**
  `checkers/process_globals.py` flags module-level mutable state — the exact
  state an unbounded thread pool would race on — and
  `checkers/unlocked_singleton.py` flags the lazy-singleton pattern whose
  `if X is None` check was atomic only under the GIL. Both are wired through
  `claude-all --install-hooks`; a clean run is part of the adoption evidence,
  not a new gate ([`enforcement.md`](enforcement.md) rows for process globals
  and lazy singletons).
- **Validate at boundaries, construct per invocation.** Tenant-bound state
  built per run and parsed into Pydantic models at the boundary (SKILL.md,
  "Multi-tenant isolation") never enters shared memory, which keeps the
  threaded surface small enough to audit by hand.

If the audit finds shared mutable state that cannot be locked, made
immutable, or pushed per-invocation, the answer is the subinterpreter/process
fallback above — not a free-threaded build over unsound state.
