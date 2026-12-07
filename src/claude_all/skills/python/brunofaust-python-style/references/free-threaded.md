# Free-threaded CPython (PEP 703, Python 3.14)

> Reference page for the `brunofaust-python-style` skill. The main SKILL.md keeps a condensed summary; this file holds the full depth.

## Overview

Free-threaded CPython is a build of CPython with the Global Interpreter Lock (GIL) removed, introduced as opt-in experimental support in Python 3.13 and more mature in Python 3.14. It is a separate interpreter build, conventionally named `python3.14t`, with the `cp314t` ABI tag. On this build the GIL is off by default, so multiple threads can execute Python bytecode in parallel within a single process.

This is a different feature from PEP 734 subinterpreters (`InterpreterPoolExecutor`, documented in `references/async-patterns.md`), where each interpreter keeps its own GIL. Free-threaded CPython removes the GIL entirely within one interpreter.

## When to use

- **CPU-bound pure Python work** that benefits from true multi-thread parallelism inside one process (parsing, math, data transformation).
- **I/O-bound work** where many threads already release the GIL while waiting (network, disk) — free-threading removes the remaining serialization but is not the primary win here.
- **Short-lived processes** where spawning separate processes (the `ProcessPoolExecutor` default) has high startup and memory cost.
- **Workloads that already avoid shared mutable state** and can run thread-safe code without locking.

Do not adopt it merely because it is newer. The skill baseline remains Python 3.12+ (see `SKILL.md`), and free-threading is opt-in, not the default.

## Pros and cons

| Pros | Cons |
| --- | --- |
| True multi-thread parallelism for CPU-bound Python in one process | Not all third-party packages ship free-threaded wheels |
| Lower memory and startup cost than multiple processes | C extensions must be built with the GIL disabled to be safe |
| No `multiprocessing` pickling overhead for shared data | Subtle data races can appear in code that previously relied on the GIL |
| Simpler concurrency model than `InterpreterPoolExecutor` isolation | Debugging race conditions is harder than single-GIL code |
| `sys._is_gil_enabled()` lets you detect the build at runtime | Only mature on Python 3.14; 3.13 was experimental |

## How to implement it

### Install a free-threaded interpreter

Use a free-threaded CPython 3.14 build, typically `python3.14t`, rather than the regular `python3.14`. On many installers this is a separate variant (for example a `cp314t-cp314t` wheel or a `--disable-gil` build from source). Confirm the interpreter is free-threaded at runtime:

```python
import sys

print(sys._is_gil_enabled())  # False on a free-threaded build
```

### Run with the GIL off

On a free-threaded build the GIL is off by default. You can force it off explicitly when starting the interpreter:

```bash
PYTHON_GIL=0 python3.14t -m myapp
```

Set `PYTHON_GIL=1` to re-enable the GIL on a free-threaded build for comparison or debugging.

### Write free-thread-safe code

Audit shared mutable state and protect it with locks or use immutable data structures. Prefer passing context objects rather than module-level globals. Existing thread-safety guidance in this skill still applies: avoid global mutable state, prefer dependency injection, and keep tests green under concurrency (`pytest-xdist` is the isolation check in `references/testing.md`).

## How to check dependency compatibility

### Check the ABI tag

Free-threaded CPython 3.14 uses the `cp314t` ABI tag. A package that ships a free-threaded wheel will have `cp314t` in its wheel filename (for example `somepackage-1.0.0-cp314t-cp314t-manylinux_2_17_x86_64.manylinux2014_x86_64.whl`). Check PyPI or the package's release artifacts for a `cp314t` wheel before adopting free-threading.

### Import-test under the free-threaded interpreter

Install the dependency into the free-threaded environment and import it:

```bash
python3.14t -m pip install mypackage
python3.14t -c "import mypackage; print(mypackage.__version__)"
```

If the package ships only regular `cp314` wheels, it may still import under `python3.14t`, but any C extensions were built with the GIL enabled and are not guaranteed thread-safe. Prefer packages with explicit `cp314t` wheels or pure-Python packages.

### Detect at runtime in code

Guard free-threaded behaviour with `sys._is_gil_enabled()`:

```python
import sys


def run_parallel(work: list) -> list:
    if not sys._is_gil_enabled():
        # Free-threaded build: threads can run Python in parallel.
        ...
    else:
        # GIL enabled: threads serialize on Python bytecode.
        ...
```

## Relationship to subinterpreters

Free-threaded CPython (PEP 703) removes the GIL within a single interpreter. PEP 734 subinterpreters (`InterpreterPoolExecutor`) give each interpreter its own GIL and run code in isolation. See `references/async-patterns.md` for subinterpreters; do not mix the two concepts. Free-threading suits shared-state, single-process parallelism; subinterpreters suit isolated, picklable workloads.
