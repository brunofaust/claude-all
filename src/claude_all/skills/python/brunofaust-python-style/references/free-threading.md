# Free-threaded Python 3.14 — evaluate and adopt

> Reference page for the `brunofaust-python-style` skill. The main SKILL.md keeps a condensed summary; this file holds the full depth.

## Scope

The skill baseline stays **Python 3.12+**. Free-threaded 3.14 (`3.14t`, the
CPython build with the GIL disabled) is a conditional opt-in for one
self-managed deploy unit, not the default interpreter and not a baseline
raise. A project adopts it only when all of these hold:

- the workload is CPU-bound pure-Python (or Python code calling into
  extensions) that is already parallelised over threads, or would be
  threaded through the owned `run_in_thread()` pool (see
  [async-patterns.md](async-patterns.md));
- a measurement on the standard build shows thread contention on the GIL
  is the bottleneck, and the same measurement improves on `3.14t`;
- every dependency resolves and passes tests under `3.14t` (checklist below).

If any condition fails, stay on the standard build. The ruff
`target-version`, the prek `language_version` pins, and `requires-python`
floors in existing projects stay as they are unless the project separately
decides to raise its floor to 3.14.

## When to use it / when not to

| Situation | Free-threaded 3.14t |
| --- | --- |
| Measured CPU-bound work running in threads, GIL-bound at several threads | Candidate — the one case worth evaluating |
| I/O-bound async code (the default shape in this skill) | No — async already waits without holding the GIL; nothing to gain |
| CPU-bound pure Python that shares no mutable state | Prefer `InterpreterPoolExecutor` (see below) — isolation beats a shared heap |
| Single-threaded or short-lived work (< 1 ms paths, request handlers) | No — the build pays a small single-thread cost and gains nothing |
| Code or dependencies that rely on GIL atomicity of shared mutable state | No, until that state is behind explicit locks (see below) |
| A managed runtime that does not offer a free-threaded build (see Lambda note) | No — do not assume one exists |

## Pros and cons

Pros:

- Threads run Python bytecode in parallel across cores in one process, so
  threaded CPU-bound work scales without multiprocessing pickling or
  subinterpreter isolation boundaries.
- Objects stay shareable: threads in one interpreter can pass live objects
  directly, with no pickle round-trip.

Cons:

- Single-threaded performance is slightly worse than the standard build,
  so a workload that does not actually parallelise pays for capacity it
  never uses.
- The GIL no longer makes compound operations on shared mutable state
  atomic. Code that was safe only by accident becomes racy.
- C extensions need free-threaded wheels (`cp314t` / `abi3t` tags) built
  for this ABI; a dependency without one falls back to a source build or
  fails to resolve, and importing an extension that has not opted in to
  running without the GIL can re-enable the GIL at runtime — silently
  removing the benefit. Verify at runtime, not from the lockfile alone.
- Free-threaded builds and their wheel ecosystem are younger than the
  standard build, so availability changes between releases. Treat any
  compatibility claim as something to re-check, not a fact to copy.

## Relationship to existing concurrency guidance

This page complements [async-patterns.md](async-patterns.md); it does not
replace any rule there.

- **Subinterpreters stay preferred for CPU-bound pure Python.**
  `InterpreterPoolExecutor` (PEP 734, needs a 3.14 floor) gives true
  parallelism with per-interpreter GILs and isolation, on the standard
  build. Reach for free-threaded threads when the work needs a shared
  heap or the subinterpreter constraints (picklable arguments, shareable
  types only) do not fit.
- **Threaded work still goes through the owned pool.** Blocking and
  CPU-bound calls offloaded from async code run via `run_in_thread()`,
  the single owner of the thread-offload seam — never ad-hoc
  `asyncio.to_thread()`. Free-threading changes what threads inside that
  pool can do in parallel; it does not change who owns the pool, its
  sizing, or its naming.
- **The ban on global mutable state stays in force.** On the standard
  build the GIL hides some races; without it, shared mutable state needs
  explicit synchronisation (`threading.Lock` around compound
  read-modify-write, `queue.Queue` for handoffs) or, better, no shared
  mutable state at all — pass context objects and immutable (frozen
  Pydantic) values between threads.

## Implementation (self-managed environments)

This section covers environments where the project picks its own
interpreter: local `uv` environments and container images. Pin the
interpreter, re-resolve, then verify the GIL is actually off.

```bash
# Pin the free-threaded interpreter for this project
uv python pin 3.14t

# Re-resolve against the 3.14t ABI and install it
uv lock
uv sync

# Verify the running interpreter really has the GIL disabled
uv run python -c "import sys; print(sys._is_gil_enabled())"  # expect False
```

```toml
# pyproject.toml — a project that only runs on the free-threaded build
# states its floor explicitly; mixed fleets keep the wider floor and pin
# per deploy unit instead.
requires-python = ">=3.14"
```

Container (`Dockerfile`):

```dockerfile
FROM python:3.14t-slim
# ... build with uv as usual; do not copy in a venv built with another interpreter
```

Confirm the `3.14t` base-image tag exists in the registry in use before
depending on it, and never reuse a virtualenv created by a non-`t`
interpreter — the ABI differs, so create the environment fresh under
`3.14t` and re-resolve.

A startup assertion makes a wrong-interpreter deploy fail loudly instead
of silently running serialised:

```python
import sys

if sys._is_gil_enabled():
    raise RuntimeError("expected the free-threaded build; GIL is enabled")
```

### Lambda note

Lambda's managed runtimes choose the interpreter for you. Check whether
the managed `python3.14` runtime is a free-threaded build before assuming
anything — a standard `python3.14` runtime has the GIL enabled. If the
managed runtime offers no free-threaded variant, the only path is a
container image carrying its own `3.14t` interpreter, which is a
separate decision (image size, cold start, unpack cost) and out of scope
for the import-handler pattern in the main skill. Do not design a Lambda
handler around free-threading until availability is verified in the
target environment.

## Dependency-compatibility checklist

Run this per deploy unit, under the `3.14t` interpreter itself. This is a
general procedure, not a per-library verdict — wheel availability moves,
so no library is declared compatible or incompatible here.

1. **Re-resolve from scratch.** With the `3.14t` pin in place, run
   `uv lock` and `uv sync`. A clean resolve that falls back to building
   from sdist is a signal to inspect, not a pass.
2. **Check the wheel tags on compiled wheels.** A wheel that carries
   compiled code must be built for the free-threaded ABI: `cp314t`
   (free-threaded CPython 3.14) or `abi3t` (stable ABI, free-threaded).
   A `cp314` compiled wheel is the wrong ABI for this interpreter.
   Pure-Python wheels (`py3-none-any`) carry no compiled code and need
   no `t` tag — they are the common case, not a failure.
3. **Verify the GIL stays off after imports.** Import the full
   dependency set, then check `sys._is_gil_enabled()` again — importing
   a C extension that has not opted in to free-threading can re-enable
   the GIL for the whole process.
4. **Run the test suite under `3.14t`.** `uv run pytest` on the pinned
   interpreter, including the concurrency tests, run repeatedly and
   under `pytest-xdist` — races that the GIL used to hide show up as
   intermittent failures, so one green run is not evidence.
5. **Measure before and after.** Benchmark the CPU-bound threaded path
   on the standard build and on `3.14t` with the same thread counts. Ship
   only if the gain survives at the production thread count; otherwise
   revert the pin — the code changes needed for this adoption are meant
   to be none, so reverting is just the pin and the lockfile.
6. **Re-check on every upgrade.** A dependency or interpreter bump can
   lose the `t` wheels or re-enable the GIL. Re-run steps 1-4 whenever
   the lockfile or the interpreter pin moves.
