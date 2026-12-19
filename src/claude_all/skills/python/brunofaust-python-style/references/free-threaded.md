# Free-threaded Python 3.14 (PEP 703) — full reference

> Reference page for the `brunofaust-python-style` skill. The main SKILL.md keeps a condensed summary; this file holds the full depth.

## What PEP 703 free-threaded means

Python 3.14 offers a **free-threaded build** (also called the "nogil" build) where the Global Interpreter Lock is optional. When running under this build, `sys._is_gil_enabled()` returns `False` and threads can execute Python bytecode in parallel on multiple CPU cores. The standard 3.14 build still has the GIL enabled by default (`sys._is_gil_enabled()` returns `True`).

Free-threading is **not** the same as subinterpreters (`InterpreterPoolExecutor`, PEP 734, covered in `references/async-patterns.md`). Free-threading keeps a single interpreter with no GIL; subinterpreters each have their own GIL and isolated state.

## When to use free-threaded Python

**Use it when:**

- Your workload is CPU-bound pure Python and you want true multithreaded parallelism without the process overhead of `multiprocessing` or `InterpreterPoolExecutor`.
- You already use `threading` heavily and the GIL is a measured bottleneck.
- You run a free-threaded Python 3.14 build (`python3.14t`) and your dependencies are confirmed compatible.

**Do not use it when:**

- Your project's baseline is Python 3.12+ (the skill's core principle #1). The GIL stays on by default; free-threading is opt-in, not the baseline.
- You need shared mutable state across threads without locking — no GIL means race conditions appear that the GIL previously masked.
- Your dependencies are not confirmed compatible with a free-threaded build.

## Pros and cons

| Pros | Cons |
|------|------|
| True CPU parallelism with threads (no GIL) | Not every C extension or pure-Python package is safe under no-GIL |
| Lower overhead than `multiprocessing`/`InterpreterPoolExecutor` | Race conditions the GIL previously hid become real bugs |
| Same interpreter, same object model — no pickling or interpreter isolation | `sys._is_gil_enabled()` is a private API (leading underscore) |
| Works with existing `threading` code, no rewrite to `multiprocessing` | Requires a separate `python3.14t` install alongside the standard build |
| C extensions that already release the GIL benefit automatically | Debugging race conditions is harder than GIL-protected code |

## How to implement it

### Install the free-threaded build

Use a free-threaded Python 3.14 interpreter, typically `python3.14t` (the exact name depends on your installer — `pyenv`, `conda`, `uv`, or a python.org installer all name it differently).

```bash
# Example with uv (name varies by toolchain)
uv python install 3.14t
uv run --python 3.14t myapp/main.py
```

### Detect free-threading at runtime

Check whether the GIL is disabled with `sys._is_gil_enabled()`:

```python
import sys


def gil_disabled() -> bool:
    """Return True when running under a free-threaded (no-GIL) build."""
    return not sys._is_gil_enabled()
```

This is a private API; it exists on CPython 3.13+ free-threaded builds and 3.14 builds. Do not rely on it in library code that must support standard builds.

### Opt into free-threading per-interpreter

The free-threaded build runs with the GIL disabled by default. To force the GIL on:

- set `PYTHON_GIL=1`, or
- pass `-X gil=1`.

```bash
PYTHON_GIL=1 python3.14t myapp/main.py
python3.14t -X gil=1 myapp/main.py
```

To explicitly keep the GIL off (the default on a free-threaded build), use `PYTHON_GIL=0` or `-X gil=0`.

### Write thread-safe code

Without the GIL, assume no implicit serialization:

- Protect shared mutable state with `threading.Lock` / `threading.RLock`.
- Prefer immutable data and message passing over shared mutable state.
- Audit every `threading` usage for race conditions the GIL used to hide.
- Test under the free-threaded build with concurrency stress.

## How to check if dependencies are compatible

### 1. Runtime GIL check

Under a free-threaded build, verify the GIL is actually disabled:

```python
import sys

print(sys._is_gil_enabled())  # False on free-threaded build, True otherwise
```

### 2. Import each dependency under the free-threaded build

Install your dependencies into the free-threaded environment and import them:

```bash
uv run --python 3.14t pip install -r requirements.txt
uv run --python 3.14t python -c "import mydependency; print(mydependency.__version__)"
```

If an import crashes (segfault, `SystemError`, or `RuntimeError` about GIL), that dependency is not compatible with the free-threaded build.

### 3. Run your test suite under python3.14t

Run the full test suite under the free-threaded interpreter:

```bash
uv run --python 3.14t -m pytest
```

Run with concurrency (`pytest -n auto` / `pytest-xdist`) to surface race conditions the GIL previously masked.

### 4. Check the upstream compatibility status

- Python's wiki tracks free-threaded compatibility for major packages.
- Many C extensions ship free-threaded wheels (`manylinux` tags with `cp314t`).
- Prefer pure-Python packages or packages that publish free-threaded wheels; avoid C extensions that assume the GIL.

## Free-threaded vs subinterpreters

| | Free-threaded (PEP 703) | Subinterpreters (PEP 734) |
|---|---|---|
| GIL | Optional, off in free-threaded build | On, one per interpreter |
| State sharing | Shared memory, threads race | Isolated per interpreter |
| Data exchange | Direct object sharing | Pickling / shareable types only |
| Overhead | Low (threads in one process) | Higher than threads, lower than processes |
| Covered in | This file | `references/async-patterns.md` |

## When this skill touches it

The skill's baseline stays Python 3.12+ (core principle #1). Free-threaded Python 3.14 is additive documentation only — do not change the prek `language_version` pin or any version-gated guidance based on this reference. Use this file when you decide to evaluate a free-threaded build for a specific CPU-bound workload.
