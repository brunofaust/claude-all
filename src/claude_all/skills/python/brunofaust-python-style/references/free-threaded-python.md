# Free-threaded Python 3.14 (no-GIL) — reference

> Reference page for the `brunofaust-python-style` skill. The main SKILL.md keeps a condensed summary; this file holds the full depth.

## What it is

Python 3.14 ships a **free-threaded build** (PEP 703) that makes the global interpreter lock (GIL) optional. With this build, multiple threads can run Python bytecode in parallel inside a single process, instead of taking turns under the GIL.

The standard ("threaded") build keeps the GIL. The free-threaded build is a separate interpreter artifact you install alongside or instead of it — it is **not** a flag you flip at runtime.

```text
python3.14t   # standard build with the GIL (default)
python3.14    # free-threaded build, no GIL
```

PEP 703 does not remove thread-safety responsibility from your code. Data races on shared mutable state are still possible; the GIL just happened to make many of them benign in the standard build.

## When to use

Use the free-threaded build only when:

- your workload is **CPU-bound** and genuinely benefits from multi-core parallelism inside one process, and
- you can run Python 3.14 as the project's interpreter floor, and
- every dependency you load has been checked for free-threaded compatibility.

Do not use it for:

- **I/O-bound** async code — the event loop already hands off blocking work; removing the GIL adds no throughput there.
- code that **shares mutable state** between threads without locks — the free-threaded build exposes races the standard build masked.
- projects whose floor is below 3.14 — the free-threaded interpreter is 3.14-only.

The `brunofaust-python-style` skill's baseline remains **Python 3.12** (see `prek.toml.example` and the root `pyproject.toml` `target-version = py312`). Free-threaded guidance here is opt-in, forward-looking advice: adopt it only when you deliberately raise the project floor to 3.14 and verify dependencies.

## Pros and cons

| Pros | Cons |
| --- | --- |
| True multi-core parallelism for CPU-bound Python code in one process | Not every C extension or pure-Python package is free-thread-safe yet |
| Lower overhead than `ProcessPoolExecutor` for fine-grained parallel work | Shared mutable state needs explicit locking; races the GIL hid now surface |
| Simpler than managing multiple processes / IPC for some workloads | Free-threaded interpreter is a separate install; tooling (linters, type checkers) must run against it |
| Works with the existing `threading` / `concurrent.futures` APIs | Debugging data races is harder than debugging single-threaded code |

## How to implement

1. **Install the free-threaded interpreter.** With `uv`, pin the free-threaded build in `pyproject.toml` or install it directly:

   ```bash
   uv python install 3.14.0 --thread
   ```

   Confirm which interpreter you're on:

   ```python
   import sys

   print(sys._is_gil_enabled())  # False on a free-threaded build
   ```

2. **Write thread-safe code.** Prefer immutable data and avoid shared mutable state. When threads share state, guard it with locks:

   ```python
   import threading
   from collections.abc import Mapping

   class Counter:
       def __init__(self) -> None:
           self._value = 0
           self._lock = threading.Lock()

       def increment(self) -> int:
           with self._lock:
               self._value += 1
               return self._value

       @property
       def value(self) -> int:
           with self._lock:
               return self._value
   ```

3. **Use the existing parallel primitives.** `ThreadPoolExecutor` now runs Python code in parallel on the free-threaded build. `InterpreterPoolExecutor` (PEP 734, 3.14) gives per-interpreter isolation, but it is not available on the 3.12 baseline.

   ```python
   from concurrent.futures import ThreadPoolExecutor

   def cpu_bound(n: int) -> int:
       return sum(i * i for i in range(n))

   with ThreadPoolExecutor() as pool:
       results = list(pool.map(cpu_bound, range(100)))
   ```

4. **Keep async for I/O.** Free-threading does not replace async for network/disk I/O — keep `async def` entry points and `uvloop.run()` for Lambda/entry points per the Lambda handlers section of SKILL.md.

## How to check dependency compatibility

Before switching to the free-threaded build, verify every dependency works without the GIL:

1. **Check the import metadata.** Packages that have been tested for free-threaded compatibility advertise it. Inspect the installed metadata:

   ```bash
   python3.14 -m importlib.metadata requires <package>
   ```

   Look for a `free-threaded` classifier or a documented compatibility statement from the maintainer.

2. **Check C extensions.** C extensions that touch Python objects from C without holding the GIL can crash the free-threaded interpreter. Rebuild extensions against the free-threaded headers and test them:

   ```bash
   python3.14 -m pip install --force-reinstall --no-binary :all: <package>
   ```

   then exercise the package under the free-threaded interpreter with your test suite (`pytest` under `-n auto` is the isolation check for this skill).

3. **Run your test suite under the free-threaded interpreter.** Concurrency is the isolation check — run with `pytest -n auto` so thread interactions actually happen:

   ```bash
   PYTHON=python3.14 uv run pytest -n auto
   ```

   Any failure, hang, or segfault under the free-threaded build means that dependency (or your own code) is not yet free-thread-safe.

4. **Pin versions once verified.** Record the exact dependency versions that pass under the free-threaded build, and re-check them on every upgrade.

## When the project stays on 3.12

The skill baseline is Python 3.12. On 3.12, keep using:

- `ThreadPoolExecutor` / `run_in_thread()` for blocking I/O (the GIL is released during I/O waits).
- `ProcessPoolExecutor` for CPU-bound parallel work (separate processes, separate GILs).

Adopt the free-threaded build only when you raise the floor to 3.14 and have confirmed dependency compatibility as above.
