# Free-threaded Python 3.14 (PEP 703 / no-GIL)

> Reference page for the `brunofaust-python-style` skill. The main `SKILL.md` keeps a condensed summary; this file holds the full depth.

Python 3.14 can be built **free-threaded** (no global interpreter lock, per [PEP 703](https://peps.python.org/pep-0703/)). Multiple threads can then run Python code in parallel at the same time. This is a runtime build choice, not a language feature — the same `python3.14` interpreter on your system may or may not be free-threaded depending on how it was compiled.

## What free-threaded means

The standard CPython build has a GIL: only one thread executes Python bytecode at once. Threads still run concurrently for I/O (the GIL is released during blocking calls), but CPU-bound Python work never truly parallelizes across threads. A free-threaded build removes the GIL, so Python threads run CPU-bound work in parallel without the serial bottleneck.

Free-threading is distinct from subinterpreters (`InterpreterPoolExecutor`, PEP 734, already covered in [`async-patterns.md`](async-patterns.md)). Subinterpreters give each interpreter its own GIL; free-threading removes the GIL entirely from a single interpreter. They solve different problems and can be used independently.

## When to use

- **CPU-bound, thread-parallel work** where you previously reached for `multiprocessing` or `ProcessPoolExecutor` only to escape the GIL.
- **Many short-lived threads** doing mixed I/O and CPU work — free-threading avoids process startup and IPC overhead.
- **Async code that offloads blocking CPU work** through `run_in_thread()` — with a free-threaded build, those offloaded threads can run in parallel instead of serializing on the GIL.

Do **not** use it for:

- Work already async-first (the event loop handles concurrency without threads).
- Code that depends on C extensions not yet built for free-threaded Python — they may fail to import or run single-threaded.

## Pros and cons

| Pros | Cons |
| --- | --- |
| True parallelism for CPU-bound Python threads | C extensions need free-threaded builds; GIL-only wheels may fail to import |
| No process startup / IPC overhead vs `multiprocessing` | Not all libraries are compatible yet |
| Shared memory between threads (no serialization) | Subtle data races become possible where the GIL previously masked them |
| Simpler threading model than `multiprocessing` | Only available on Python 3.14+ free-threaded builds |

## How to implement

Install a free-threaded build of Python 3.14 alongside your regular interpreter (how you do this depends on your Python manager — uv, pyenv, and python.org all offer free-threaded 3.14 builds), then point your project at it.

```bash
# Example: verify the build is free-threaded
python3.14 -c "import sys; print(sys._is_freethreaded())"
# True  <- free-threaded build
# False <- standard GIL build
```

Configure your toolchain to use the free-threaded interpreter. For prek, pin the interpreter version in `prek.toml`:

```toml
default_language_version.python = "3.14"
```

For Ruff and mypy in `pyproject.toml`, target the 3.14 interpreter:

```toml
[tool.ruff]
target-version = "py314"

[tool.mypy]
python_version = "3.14"
```

Write **thread-safe** code: free-threading does not make your code automatically safe. Shared mutable state needs explicit synchronization (`threading.Lock`, `threading.RLock`) or prefer immutable data and pass data between threads instead of sharing it.

```python
import threading
from collections.abc import Mapping


class Counter:
    """Thread-safe counter safe to use on a free-threaded build."""

    def __init__(self) -> None:
        self._value = 0
        self._lock = threading.Lock()

    def increment(self, amount: int = 1) -> int:
        with self._lock:
            self._value += amount
            return self._value

    @property
    def value(self) -> int:
        with self._lock:
            return self._value
```

Guard entry points that require a free-threaded build:

```python
import sys

if not sys._is_freethreaded():
    raise RuntimeError("myapp requires a free-threaded Python 3.14 build")
```

## Checking dependency compatibility

Free-threaded Python 3.14 wheels carry the `cp314t` ABI tag (the `t` marks the free-threaded build). A package is compatible only if:

1. It ships a `cp314t` wheel **or** a pure-Python (`py3.py3-none-any`) wheel, **and**
2. Any C extensions it bundles are built for the free-threaded ABI.

### Primary check — wheel ABI tag

Inspect the wheel filename or the installed package:

```bash
# Download wheels without installing, then inspect their tags
pip download mypackage --no-deps --dest tmp/wheels
ls tmp/wheels
# mypackage-1.0.0-cp314t-cp314t-macosx_10_9_x86_64.whl  <- free-threaded compatible
# mypackage-1.0.0-py3-none-any.whl                       <- pure-Python, compatible
# mypackage-1.0.0-cp314-cp314-macosx_10_9_x86_64.whl     <- NOT free-threaded (GIL build)
```

A runtime check for the interpreter:

```python
import sys

print(sys._is_freethreaded())   # True only on a free-threaded build
```

### Secondary checks

- `pip check` — confirms installed distributions resolve consistently. It does **not** prove free-threaded compatibility, but catches missing or broken installs.
- `uv lock` / `uv pip compile` — resolves the dependency graph; uv prefers `cp314t` wheels when running on a free-threaded interpreter, surfacing incompatible packages as resolution failures.

### C extensions

Pure-Python packages are compatible out of the box. Packages with C extensions (numpy, pandas, polars, or any Cython/Rust/FFI module) need a free-threaded build; a GIL-only `cp314` wheel will not load on a `cp314t` interpreter and will raise an import error. Verify each C-extension dependency individually before adopting the free-threaded build.

## Baseline note

This skill's baseline remains Python 3.12 (see `prek.toml.example` and `references/pyproject-toml.md`). Free-threaded 3.14 is documented here as an option for projects that adopt it; it is **not** a baseline change. When a project's floor moves to 3.14, revisit this file and the 3.12 pins together.
