# Free-threaded Python 3.14 (PEP 703 / nogil)

> Reference page for the `brunofaust-python-style` skill. The main SKILL.md keeps a condensed summary; this file holds the full depth.

Python 3.14 can be built with the global interpreter lock (GIL) disabled, known as a free-threaded or `nogil` build (PEP 703). Threads then run Python code in parallel on multiple cores instead of taking turns under the GIL. This page covers when to use it, the trade-offs, how to implement it, and how to check that dependencies are compatible.

## When to use free-threaded Python

Use a free-threaded build when:

- The workload is CPU-bound and genuinely parallel across multiple cores.
- The code already uses threads, or moving blocking work from async into threads would simplify it.
- You want true parallelism without the memory and startup cost of separate processes.
- You can test under `PYTHON_GIL=0` and confirm no data races appear.

Do not switch to free-threaded Python just because 3.14 is available. Async I/O with `async def` and `await` remains the right default for network and disk work; threads are for CPU-bound computation, not for I/O.

## Detection

Check at runtime whether the running interpreter has the GIL disabled:

```python
import sys


def gil_disabled() -> bool:
    """Return True when this interpreter runs free-threaded (no GIL)."""
    return not sys._is_gil_enabled()
```

`sys._is_gil_enabled()` is available on Python 3.13+ and returns `False` when the GIL is disabled.

Control the build at interpreter startup with the `PYTHON_GIL` environment variable:

- `PYTHON_GIL=0` — run free-threaded (GIL disabled).
- `PYTHON_GIL=1` — run with the GIL enabled.

On a free-threaded build, `PYTHON_GIL=0` is the default; setting `PYTHON_GIL=1` re-enables the GIL so you can compare behaviour side by side.

## Pros and cons

| Pros | Cons |
| --- | --- |
| True multi-core parallelism for CPU-bound Python code | Not all C extensions are safe without the GIL |
| Threads can share memory and objects directly (no pickling) | Data races become possible on shared mutable state |
| Lower overhead than separate processes for fine-grained parallelism | Third-party dependencies may segfault or deadlock |
| Simpler than multiprocessing when state must be shared | Behaviour differs between `PYTHON_GIL=0` and `PYTHON_GIL=1` |
| Async I/O keeps working unchanged | The GIL-free build is opt-in; many wheels still target GIL builds |

## Implementation

### 1. Create a free-threaded virtual environment

Install a free-threaded Python 3.14 interpreter, then create a venv from it:

```bash
python3.14t -m venv .venv
source .venv/bin/activate
python -c "import sys; print(sys._is_gil_enabled())"  # False on a free-threaded build
```

The `t` suffix on the interpreter name is the free-threaded build marker.

### 2. Use threads for CPU-bound work

Offload CPU-bound computation to threads so it runs in parallel:

```python
from concurrent.futures import ThreadPoolExecutor
from typing import Callable, Iterable, TypeVar

T = TypeVar("T")


def parallel_map(func: Callable[[int], T], items: Iterable[int], workers: int = 4) -> list[T]:
    """Run func over items in parallel threads (free-threaded build only)."""
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(func, items))
```

Keep async for I/O — do not replace `await client.get(...)` with a thread; threads are for CPU-bound work, async is for I/O.

### 3. Protect shared state with locks

Without the GIL, concurrent threads can corrupt shared mutable objects. Guard shared state with a lock:

```python
import threading

_counter = 0
_counter_lock = threading.Lock()


def increment() -> None:
    global _counter
    with _counter_lock:
        _counter += 1
```

Prefer immutable objects and local state where possible so locks are unnecessary.

### 4. Keep async for I/O

Free-threading does not change the async story. Network requests, file I/O, and database calls stay `async def` with `await`. Use threads only to step out of the event loop for CPU-bound blocking work.

## Dependency compatibility checks

### Free-threaded venv

Install dependencies into a venv created with the free-threaded interpreter so you test against the same build you will ship:

```bash
python3.14t -m venv .venv
source .venv/bin/activate
uv sync --frozen   # or pip install -r requirements.txt
```

### pip check

Run `pip check` to confirm dependency requirements are satisfied:

```bash
pip check
```

### Import each dependency

Import every top-level dependency in the free-threaded venv and exercise its main entry points. A C extension that is not free-thread-safe may import fine but crash or corrupt state under concurrent use.

### Test suite under PYTHON_GIL=0

Run the test suite with the GIL disabled to surface data races that only appear under concurrency:

```bash
PYTHON_GIL=0 pytest -n auto
```

Compare against `PYTHON_GIL=1`. Tests should pass under both; any failure that appears only under `PYTHON_GIL=0` points to a threading bug or an incompatible dependency.

### Wheel tags

Free-threaded wheels carry the `cp314t` tag and the `abi3t` ABI. Pure-Python wheels tagged `py3-none-any` work on every build. When inspecting built wheels:

- `mypackage-1.0.0-cp314t-abi3t-linux_x86_64.whl` — free-threaded only.
- `mypackage-1.0.0-py3-none-any.whl` — works on GIL and free-threaded builds.

Prefer pure-Python wheels where available; otherwise confirm the dependency ships a `cp314t` wheel or builds cleanly from source against the free-threaded interpreter.

## Free-threading vs subinterpreters

Free-threading (PEP 703) removes the GIL so threads run in parallel within one interpreter. Subinterpreters (PEP 734, `InterpreterPoolExecutor`) give each interpreter its own GIL and are better for CPU-bound work that must not share mutable state. They are different mechanisms for parallelism; choose free-threading when threads need to share objects, and subinterpreters when isolation matters more. → [`async-patterns.md`](async-patterns.md)
