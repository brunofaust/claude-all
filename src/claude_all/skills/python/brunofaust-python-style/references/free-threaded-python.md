# Free-Threaded Python 3.14 (PEP 779) — when, how, and how to check dependencies

**Status: opt-in.** The skill's baseline stays Python 3.12+ (SKILL.md core principle 1). This
reference describes the free-threaded build (`python3.14t`) for projects that have already
raised their floor to 3.14 and have decided to run it. It does not make free-threading the
default, and it does not change the `run_in_thread()` rule for the 3.12 baseline.

## What it is

Python 3.13 introduced an experimental build without the global interpreter lock (GIL).
Python 3.14 makes the free-threaded build supported (PEP 779), still as an opt-in build
distinct from the default GIL build. In a free-threaded build, threads can run Python
bytecode in parallel on multiple cores within one process.

Background and sources to verify against (status can change, so re-check before relying
on them):

- PEP 703 — making the GIL optional in CPython (the design and rollout plan).
- PEP 779 — criteria for supporting the free-threaded build in Python 3.14.
- The Python "free-threaded" documentation in the CPython "What's New" for 3.13 and 3.14.
- The upstream free-threading compatibility tracker for third-party packages (linked from
  the Python free-threading documentation; confirm its current URL before use). Use it to
  check a specific package instead of trusting any list written here.

## When to use it

Use the free-threaded build when all of these hold:

- The project floor is already 3.14 (see `async-patterns.md`, `InterpreterPoolExecutor`).
- The workload is CPU-bound pure-Python work that a process pool or subinterpreter pool
  would otherwise serialise or copy, and it can share in-process state safely.
- Every runtime dependency on the hot path has a verified free-threaded wheel or is
  pure Python with no GIL-reliant behaviour (see the dependency check below).

Do **not** switch to the free-threaded build just to speed up I/O-bound async code. The
event loop and `run_in_thread()` already cover blocking I/O on the GIL build; the GIL is
released during I/O either way.

Default guidance for this skill, unchanged:

| Situation                                              | Use                                                     |
| ------------------------------------------------------ | ------------------------------------------------------- |
| 3.12 baseline project (any workload)                   | `run_in_thread()` on the owned thread pool              |
| 3.14 project, blocking I/O                             | `run_in_thread()` — same as the GIL build               |
| 3.14 project, CPU-bound C extension (Polars, DeltaTable) | `run_in_thread()` — extensions already release the GIL |
| 3.14 project, CPU-bound pure Python, isolated data      | `InterpreterPoolExecutor` (see `async-patterns.md`)     |
| 3.14t project, CPU-bound pure Python, shared state      | Free-threaded threads, only after the checks below pass |

On the free-threaded build, `run_in_thread()` on a `ThreadPoolExecutor` remains the
preferred path for blocking calls. It does not become a reason to start raw
`threading.Thread` workers. The raw-thread guard (`hooks/python-thread-subprocess-guard.py`)
still applies to the code that creates threads.

## Pros and cons

Pros:

- True parallelism for CPU-bound Python threads, with shared memory and no pickling.
- Lower overhead than `ProcessPoolExecutor` for shared-state workloads.
- Keeps one process, so the owned thread pool and the single-interpreter model stay simple.

Cons:

- Some C extensions and pure-Python packages are not yet verified for the free-threaded
  build; a missing wheel can mean a source build or a failed install.
- Single-thread performance can be slightly lower than the GIL build, and the cost depends
  on the workload. Measure before adopting.
- Code that relied on the GIL for atomicity (`dict`/`list` operations assumed atomic,
  unlocked lazy singletons, check-then-act on shared state) becomes a real race. This is
  the same class of bug the lazy-singleton rule enforced by `checkers/unlocked_singleton.py`
  (see [`enforcement.md`](enforcement.md)) already targets; free-threading makes it matter more.
- Tooling and debuggers are still catching up; test runs need explicit thread-safety tests.

## How to implement it

1. Install a free-threaded interpreter with uv, for example `uv python install 3.14t`, and
   pin it in the project with `requires-python = ">=3.14"` and the `.python-version` file
   (see `pyproject-toml.md` for the pinning pattern). Keep the default build as the
   baseline for CI jobs that do not run free-threaded tests.
2. Start the process with the free-threaded interpreter, and check at runtime that the GIL
   is really off:

   ```python
   import sys

   def is_free_threaded() -> bool:
       """True when running on the free-threaded build with the GIL disabled."""
       return hasattr(sys, "_is_gil_enabled") and not sys._is_gil_enabled()
   ```

   `sys._is_gil_enabled()` is available from Python 3.13. The `hasattr` guard covers
   interpreters older than 3.13. Do not treat the underscore name as a public API. Read it
   only at the process boundary (startup, a health log line), never in business logic.
   Setting `PYTHON_GIL=0` in the environment asks for the GIL-free mode; the runtime check
   above is the source of truth, because the interpreter can re-enable the GIL when an
   incompatible extension is imported.
3. Configure the owned thread pool from `Settings` (no hardcoded worker count, see
   `config.md`) and submit CPU-bound pure-Python work through `run_in_thread()`.
4. Remove any reliance on the GIL: guard shared mutable state with a lock, use
   `cachebox` / thread-safe containers as in `caching.md`, and build lazy singletons under a
   lock with double-checked initialisation.
5. Add tests that exercise the shared state from many threads at once (for example
   `ThreadPoolExecutor` with `max_workers` greater than 1 and a barrier), and run the suite
   on both the GIL and free-threaded builds in CI when the project targets both.

Example for a generic worker in a 3.14t-only module (`myapp` is a placeholder name):

```python
import asyncio
from collections.abc import Sequence

from pydantic import BaseModel

from myapp.concurrency import run_in_thread


class Job(BaseModel):
    """One CPU-bound unit of work."""

    model_config = {"extra": "forbid", "frozen": True}

    payload: str


def score(job: Job) -> int:
    """Pure-Python computation — no shared mutable state."""
    return sum(ord(ch) for ch in job.payload)


async def score_all(jobs: Sequence[Job]) -> list[int]:
    """Fan pure-Python work out over the owned thread pool; results keep input order."""
    async with asyncio.TaskGroup() as tg:
        tasks = [tg.create_task(run_in_thread(score, job)) for job in jobs]
    return [task.result() for task in tasks]
```

`score_all` does not create its own pool: `run_in_thread()` submits each call to the
owned pool, whose size comes from `Settings`. Only the pure function `score` runs in the
threads; the frozen model is safe to share.

## How to check dependency compatibility

Dependencies are the usual blocker. Check each runtime dependency before adopting 3.14t,
and record the result in the project (not in this skill).

Manual checks:

1. **Upstream tracker.** Look the package up in the upstream free-threading compatibility
   tracker (see Sources above). A package listed as supporting free-threading
   has been verified by its maintainers; anything else must be treated as unverified.
2. **Wheel tags.** On the package index, a free-threaded wheel carries the `cp314t` ABI tag
   (for example `cp314-cp314t-manylinux_2_17_x86_64.whl`). A package with only `cp314`
   wheels and an sdist will build from source on 3.14t or fail; check it in CI.
3. **Pure-Python packages.** A pure-Python wheel (`py3-none-any`) has no ABI tag and runs on
   3.14t; still check the tracker for hidden GIL assumptions in the code.
4. **Import check.** On a 3.14t interpreter, install the locked dependencies and run
   `python3.14t -c "import sys; print(sys._is_gil_enabled())"` after importing each
   dependency. `False` means the GIL stayed off; `True` means something re-enabled it and the
   dependency must be reviewed.
5. **Run the suite on 3.14t.** A green run on the GIL build proves nothing about free-threaded
   behaviour. Run the same tests on the free-threaded interpreter and keep the thread-safety
   tests from step 5 above.

Do not record any package as "free-threaded safe" in project docs without a tracker link and
a passing run on 3.14t. This reference deliberately names no packages as safe; verify each
one.

## Enforcement

No checker in this skill flags free-threading hazards. The rules above are guidance and
manual checks; they are not listed in `enforcement.md`. If a hazard should be blocked
automatically (for example undeclared GIL-reliant code), that needs its own checker, hook
entry and tests as a separate change.

## See also

- [`../SKILL.md`](../SKILL.md) — core principles and the 3.12 baseline.
- [`async-patterns.md`](async-patterns.md) — `InterpreterPoolExecutor`, `run_in_thread()`.
- [`caching.md`](caching.md) — lazy singletons and thread-safe caches.
- [`config.md`](config.md) — worker counts from `Settings`.
- [`pyproject-toml.md`](pyproject-toml.md) — interpreter pinning.
- [`enforcement.md`](enforcement.md) — what is and is not enforced.
- [`../../../generic/prek/SKILL.md`](../../../generic/prek/SKILL.md) — `language_version` pins for hooks.
