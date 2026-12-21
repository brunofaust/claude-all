# Free-threading (no-GIL) — full reference

> Reference page for the `brunofaust-python-style` skill. The main SKILL.md keeps a condensed summary; this file holds the full depth.

Python free-threaded builds (no-GIL builds) were introduced in Python 3.13 via [PEP 703](https://peps.python.org/pep-0703/) and continue in Python 3.14. They make the Global Interpreter Lock optional so multiple threads can run Python bytecode in parallel within one process. The skill baseline stays Python 3.12+ (see `SKILL.md` core principle #1); this reference is additive documentation only and does not change the baseline.

## When to use free-threading

Free-threading is worth considering when:

- The workload is **CPU-bound** pure Python (parsing, math, data transformation) and you want true multi-thread parallelism without starting separate processes.
- You already run **many threads** (web server workers, async applications with thread pools) and contention on the GIL shows up in profiling.
- You want to avoid the memory and startup overhead of `multiprocessing` / `ProcessPoolExecutor` while keeping shared memory between workers.

Do **not** switch to free-threading just to speed up I/O-bound async code. Async I/O already releases the GIL while waiting, and `asyncio` plus `run_in_thread()` (see `references/async-patterns.md`) handles blocking calls without needing a no-GIL build.

Free-threading is **distinct** from PEP 734 subinterpreters (`InterpreterPoolExecutor`, covered in `references/async-patterns.md`). Subinterpreters give each interpreter its own GIL and isolated state; free-threading removes the GIL from a single interpreter so threads share memory and run in parallel. They solve different problems and can be combined.

## Pros and cons

### Pros

- True parallel execution of Python bytecode across threads in one process.
- Lower memory and startup cost than `multiprocessing` for worker pools.
- Shared memory between threads — no pickling or serialization needed to pass data.
- C extensions that already release the GIL (NumPy, Polars, etc.) keep working and benefit directly.

### Cons

- Not all third-party extensions are free-threaded compatible yet; C extensions that assume the GIL protects their internal state can crash or corrupt data.
- Some pure-Python code that relies on GIL-induced atomicity (e.g. `dict`/`list` mutations assumed atomic) needs explicit locks under free-threading.
- Debugging race conditions is harder than under the GIL, where many races never surface.
- You must build/install Python with `--disable-gil` (or use a `python3.13t` / `python3.14t` build) and run with the GIL disabled at runtime to get the benefit; by default free-threaded builds still run with the GIL on.

## How to implement free-threading

### 1. Use a free-threaded Python build

Install a free-threaded interpreter. On CPython these are the `t` builds:

- `python3.13t` / `python3.14t` (free-threaded, GIL optional)
- Build from source with `./configure --disable-gil` and `make`

A free-threaded build still runs **with the GIL enabled by default** unless you opt out at runtime.

### 2. Disable the GIL at runtime

Choose one:

- Environment variable: `PYTHON_GIL=0`
- Command-line flag: `python -X gil=0`

Verify the GIL is off at runtime:

```python
import sys


def gil_status() -> bool:
    """Return True when the GIL is enabled, False when free-threaded."""
    return sys._is_gil_enabled()


if __name__ == "__main__":
    print(f"GIL enabled: {gil_status()}")
```

`sys._is_gil_enabled()` is available in Python 3.13+ (and in 3.12t free-threaded builds). On the standard 3.12 baseline it does not exist; guard its use with a version check:

```python
import sys


def is_free_threaded() -> bool:
    if not hasattr(sys, "_is_gil_enabled"):
        return False  # standard build: GIL always on
    return not sys._is_gil_enabled()
```

### 3. Write thread-safe code

Without the GIL, data races that never appeared can surface. Prefer:

- Immutable data and `Mapping`/`Sequence` parameter types (already the skill convention — see `SKILL.md` core principle #3).
- `threading.Lock` around shared mutable state instead of relying on GIL atomicity.
- Avoiding shared mutable state where possible; pass data between threads rather than mutating a shared object.

```python
import threading
from collections.abc import Mapping


class Counter:
    """Thread-safe counter under free-threading."""

    def __init__(self) -> None:
        self._value = 0
        self._lock = threading.Lock()

    def increment(self, amount: int = 1) -> int:
        with self._lock:
            self._value += amount
            return self._value

    def value(self) -> int:
        with self._lock:
            return self._value


# Usage — threads share the same Counter instance safely
counter = Counter()


def worker(n: int) -> None:
    for _ in range(n):
        counter.increment()


from threading import Thread

threads = [Thread(target=worker, args=(1000,)) for _ in range(10)]
for t in threads:
    t.start()
for t in threads:
    t.join()

assert counter.value() == 10_000
```

### 4. Keep async as the default for I/O

Free-threading does not replace asyncio. Keep async for network/disk I/O and use threads only for CPU-bound pure-Python work that benefits from parallelism (see `references/async-patterns.md` for `run_in_thread()`).

## How to check if dependencies are compatible

Not every package works under a free-threaded build. C extensions that assume the GIL protects internal state are the main risk; pure-Python packages almost always work.

### Check wheel tags

Free-threaded CPython builds use the `t` ABI tag in wheel filenames:

- `cp313t` — Python 3.13 free-threaded
- `cp314t` — Python 3.14 free-threaded
- `abi3` — stable ABI, compatible across free-threaded and standard builds of the same major.minor family where supported

A package shipping `cp313t` / `cp314t` wheels has built free-threaded wheels. A package shipping only `abi3` or `cp313` / `cp314` (no `t`) wheels may still work under a free-threaded interpreter if the extension does not rely on GIL-protected state, but it has not been built/tested for it.

Inspect a wheel's filename or PyPI metadata (the `python_requires` and `requires-python` fields, plus the distribution's tagged wheels) before adopting it on a free-threaded build.

### Runtime GIL check

After installing under a free-threaded interpreter, confirm the running build has the GIL disabled:

```python
import sys


def check_gil_disabled() -> None:
    if not hasattr(sys, "_is_gil_enabled"):
        print("sys._is_gil_enabled() unavailable: not Python 3.13+ or a free-threaded 3.12t build")
        return
    if sys._is_gil_enabled():
        print("Running a free-threaded build WITH the GIL on — pass PYTHON_GIL=0 or -X gil=0 to disable")
    else:
        print("Running free-threaded (GIL disabled)")
```

### Isolated install + import test

The most reliable check is to install and import the dependency in an isolated free-threaded environment, then exercise its main entry points under multiple threads:

```bash
# Create an isolated venv under the free-threaded interpreter
python3.14t -m venv .venv-ft
source .venv-ft/bin/activate

# Install the dependency (and your app) into the free-threaded venv
uv pip install mypackage

# Verify the GIL is disabled at runtime
python -X gil=0 -c "import sys; print('GIL enabled:', sys._is_gil_enabled())"

# Import the package and smoke-test its public API
python -X gil=0 -c "import mypackage; print(mypackage.__version__)"
```

Then run your test suite under `python3.14t -X gil=0` with thread concurrency (e.g. `pytest -n auto`) to surface data races that only appear without the GIL.

### Decision guidance

| Signal | Meaning |
|--------|---------|
| Wheel tagged `cp313t` / `cp314t` | Built for free-threaded builds — good sign |
| Wheel tagged `abi3` | Stable ABI — usually compatible, but not guaranteed free-threaded safe |
| Wheel tagged only `cp313` / `cp314` (no `t`) | Standard build only; test under free-threaded before trusting |
| `sys._is_gil_enabled()` returns `False` | You are running free-threaded |
| Import succeeds but multi-threaded tests fail | Pure-Python race or C extension relying on GIL — fix locks or avoid under free-threading |

If a dependency is not free-threaded compatible, keep it on the standard (GIL-on) build, isolate it in a separate process, or wait for an upstream free-threaded wheel. Do not mix free-threaded and standard interpreters in the same process.

## Related guidance

- `references/async-patterns.md` — asyncio, `run_in_thread()`, and PEP 734 `InterpreterPoolExecutor` subinterpreters (a different mechanism from free-threading; each subinterpreter has its own GIL).
- `SKILL.md` core principle #1 — Python 3.12+ baseline; free-threading is additive and does not change the baseline.
