# Free-threaded Python 3.14 (PEP 703) — full reference

> Reference page for the `brunofaust-python-style` skill. The main SKILL.md keeps a condensed summary; this file holds the full depth.

## What is free-threaded Python 3.14?

**PEP 703** introduces a free-threaded build of CPython 3.14 where the Global Interpreter Lock (GIL) is optional. When running in free-threaded mode, multiple threads can execute Python bytecode simultaneously — true parallelism within a single process.

This is **not** PEP 734 (subinterpreters via `InterpreterPoolExecutor`), which is already covered in [`async-patterns.md`](async-patterns.md#interpreterpoolexecutor). PEP 734 gives each subinterpreter its own GIL; PEP 703 removes the GIL entirely (when enabled).

### How to run free-threaded Python

```bash
# Dedicated free-threaded binary (recommended)
python3.14t -c "import sys; print(sys.flags.freethreaded)"  # True

# Or via flag on regular python3.14
python3.14 -X freethreaded -c "import sys; print(sys.flags.freethreaded)"  # True

# Check if free-threading is active at runtime
python3.14t -c "import sysconfig; print(sysconfig.get_config_var('Py_GIL_DISABLED'))"  # 1 = disabled
```

**With uv** (recommended for project management):

```bash
# Install free-threaded Python
uv python install 3.14t

# Run with free-threading
uv run --python 3.14t python -c "import sys; print(sys.flags.freethreaded)"
# or
uv run python3.14t your_script.py
```

### Detecting free-threading at runtime

```python
import sys

def is_freethreaded() -> bool:
    """Return True if running in free-threaded mode (GIL disabled)."""
    return sys.flags.freethreaded

# Alternative: check sysconfig (available even without -X freethreaded)
import sysconfig
def is_freethreaded_build() -> bool:
    """Return True if the build supports free-threading (may not be enabled)."""
    return sysconfig.get_config_var("Py_GIL_DISABLED") == 1

# GIL state at runtime (3.13+)
import _thread
def is_gil_enabled() -> bool:
    """Return True if GIL is currently enabled (may be disabled at runtime in 3.13+)."""
    return _thread._is_gil_enabled()
```

---

## When to use free-threaded Python

| Use case | Recommendation |
|----------|----------------|
| **CPU-bound pure Python** (parsing, math, data transformation) | ✅ **Strongly recommended** — true parallelism without multiprocessing overhead |
| **CPU-bound C extensions that release the GIL** (Polars, NumPy, DeltaTable) | ⚠️ **Limited benefit** — these already release the GIL; `run_in_thread` is simpler |
| **Blocking I/O** (file, network) | ❌ **Not needed** — async I/O or `run_in_thread` is simpler |
| **Shared mutable state across threads** | ⚠️ **Requires care** — thread-safety patterns needed (see [Code patterns](#code-patterns-for-free-threading)) |
| **Dependencies with C extensions using global state** | ❌ **May break** — test thoroughly (see [Dependency compatibility](#checking-dependency-compatibility)) |

### When NOT to use

- **Default choice for new projects** — the 3.12 baseline remains the skill default; free-threading is opt-in for projects that need CPU-bound parallelism
- **Projects with heavy C-extension dependencies** — compatibility risk (see below)
- **When `ProcessPoolExecutor` already works** — subprocess isolation is often simpler and safer

---

## Pros and Cons

### Pros

| Benefit | Detail |
|---------|--------|
| **True parallelism** | Multiple threads execute Python bytecode simultaneously — no GIL contention |
| **Lower overhead than multiprocessing** | No pickling, no inter-process communication, shared memory by default |
| **Simpler than `InterpreterPoolExecutor`** | No pickling restrictions; works with any Python object |
| **Native threading model** | Uses `threading.Thread`, `concurrent.futures.ThreadPoolExecutor` — familiar APIs |
| **Better memory efficiency** | Single process, shared memory vs. multiple processes |

### Cons

| Drawback | Detail |
|----------|--------|
| **Experimental in 3.14** | PEP 703 is "provisional" — APIs and behavior may change; not recommended for critical production without testing |
| **C extension compatibility** | Extensions using global state, static variables, or GIL-dependent APIs may crash or corrupt data |
| **Thread-safety burden** | Code that was "thread-safe because of the GIL" (e.g., `list.append`, `dict` ops) now needs explicit locking |
| **No performance gain for I/O-bound work** | Async I/O remains the best model for network/disk I/O |
| **Debugging complexity** | Race conditions, deadlocks, and Heisenbugs are harder to reproduce |

---

## Project configuration

### `pyproject.toml`

```toml
[project]
requires-python = ">=3.12"  # Baseline stays 3.12+; free-threading is opt-in
classifiers = [
    "Programming Language :: Python :: 3.12",
    "Programming Language :: Python :: 3.13",
    "Programming Language :: Python :: 3.14",
    # Optional: mark free-threaded support explicitly
    "Programming Language :: Python :: Implementation :: CPython :: Free-threaded",
]

[tool.uv]
# Pin free-threaded Python for the project (optional)
# python-version = "3.14t"
```

**Do not change the baseline** — the skill remains at Python 3.12+. Free-threading is an opt-in feature for projects that evaluate and adopt it.

### CI matrix

Test both regular and free-threaded builds:

```yaml
# .github/workflows/ci.yml
jobs:
  test:
    strategy:
      matrix:
        python-version: ["3.12", "3.13", "3.14", "3.14t"]
        os: [ubuntu-latest]
    steps:
      - uses: actions/setup-python@v5
        with:
          python-version: ${{ matrix.python-version }}
      - name: Install uv
        uses: astral-sh/setup-uv@v4
      - name: Run tests
        run: uv run pytest
```

**Key point**: `3.14t` in the matrix tests the free-threaded build. This catches thread-safety bugs that only appear without the GIL.

### `prek.toml`

No changes needed to the skill's `prek.toml`. If a project adopts free-threading, they can add a separate hook configuration in their own `prek.toml`:

```toml
# In the adopting project's prek.toml (not this skill's)
[[repos]]
repo = "local"

[[repos.hooks]]
id = "freethread-smoke"
name = "🔍 Free-thread smoke test"
entry = "python3.14t -c \"import sys; assert sys.flags.freethreaded\""
language = "system"
types_or = ["python"]
stages = ["pre-commit"]
```

---

## Code patterns for free-threading

### The fundamental change: no more implicit thread-safety

**Before (GIL-enabled)**: Many operations were "atomic enough" because the GIL serialized bytecode.
```python
# This was "safe" with GIL — but NOT in free-threaded mode
shared_list = []
shared_dict = {}
counter = 0

def worker():
    shared_list.append(1)        # Race condition without GIL
    shared_dict["key"] = "value" # Race condition
    global counter
    counter += 1                 # Race condition (read-modify-write)
```

**After (free-threaded)**: You **must** use explicit synchronization.

### Pattern 1: `threading.Lock` for shared mutable state

```python
import threading
from collections.abc import Mapping, Sequence
from typing import Any


class ThreadSafeCache:
    """Cache with explicit locking for free-threaded compatibility."""

    def __init__(self) -> None:
        self._data: dict[str, Any] = {}
        self._lock = threading.RLock()  # RLock allows reentrant access

    def get(self, key: str) -> Any | None:
        with self._lock:
            return self._data.get(key)

    def set(self, key: str, value: Any) -> None:
        with self._lock:
            self._data[key] = value

    def update(self, mapping: Mapping[str, Any]) -> None:
        with self._lock:
            self._data.update(mapping)

    def snapshot(self) -> Mapping[str, Any]:
        """Return a thread-safe copy."""
        with self._lock:
            return dict(self._data)
```

### Pattern 2: `threading.Lock` for counters and accumulators

```python
import threading
from dataclasses import dataclass, field


@dataclass
class ThreadSafeCounter:
    """Counter that works correctly without the GIL."""

    _value: int = 0
    _lock: threading.Lock = field(default_factory=threading.Lock, init=False)

    def increment(self, n: int = 1) -> int:
        with self._lock:
            self._value += n
            return self._value

    def get(self) -> int:
        with self._lock:
            return self._value
```

### Pattern 3: `queue.Queue` for thread-safe communication

```python
import queue
import threading
from collections.abc import Callable


def producer(q: queue.Queue[int], count: int) -> None:
    for i in range(count):
        q.put(i)
    q.put(None)  # Sentinel


def consumer(q: queue.Queue[int], results: list[int], lock: threading.Lock) -> None:
    while True:
        item = q.get()
        if item is None:
            q.put(None)  # Pass sentinel to next consumer
            break
        with lock:
            results.append(item * 2)


# Usage
q: queue.Queue[int] = queue.Queue()
results: list[int] = []
lock = threading.Lock()

threads = [
    threading.Thread(target=producer, args=(q, 100)),
    threading.Thread(target=consumer, args=(q, results, lock)),
    threading.Thread(target=consumer, args=(q, results, lock)),
]
for t in threads:
    t.start()
for t in threads:
    t.join()
```

### Pattern 4: `concurrent.futures.ThreadPoolExecutor` with shared state

```python
from concurrent.futures import ThreadPoolExecutor
from threading import Lock
from collections.abc import Sequence
import time


def process_item(item: int, shared: dict[str, int], lock: Lock) -> int:
    """Process an item, updating shared state safely."""
    result = item * item  # CPU-bound work
    with lock:
        shared["processed"] = shared.get("processed", 0) + 1
    return result


def process_batch(items: Sequence[int]) -> list[int]:
    """Process items in parallel with thread-safe shared state."""
    shared_state: dict[str, int] = {}
    lock = Lock()

    with ThreadPoolExecutor(max_workers=4) as executor:
        futures = [
            executor.submit(process_item, item, shared_state, lock)
            for item in items
        ]
        return [f.result() for f in futures]
```

### Pattern 5: Avoid GIL-dependent patterns

| GIL-dependent pattern (unsafe without GIL) | Free-threaded safe alternative |
|-------------------------------------------|--------------------------------|
| `list.append()` / `list.extend()` | `queue.Queue` or `threading.Lock` |
| `dict[key] = value` | `threading.Lock` or `threading.RLock` |
| `counter += 1` | `threading.Lock` or `atomic` operations |
| `set.add()` / `set.remove()` | `threading.Lock` |
| `collections.defaultdict` mutation | Wrap with `threading.Lock` |
| `itertools.cycle` / shared iterators | Don't share iterators across threads |

### Pattern 6: Thread-local storage (when you need per-thread state)

```python
import threading
from typing import Any


thread_local = threading.local()


def get_thread_connection() -> Any:
    """Each thread gets its own connection."""
    if not hasattr(thread_local, "connection"):
        thread_local.connection = create_connection()
    return thread_local.connection
```

### Pattern 7: `asyncio.to_thread` / `run_in_thread` still work

The skill's [`run_in_thread`](async-patterns.md#running-blocking-code-in-threads-run_in_thread) utility works unchanged — it offloads to a thread pool. In free-threaded mode, those threads can now run Python bytecode in parallel.

```python
# This works the same, but the worker threads now have true parallelism
# Import run_in_thread from your project's thread module (see async-patterns.md)
# from myapp.thread import run_in_thread

async def process_in_parallel(items: Sequence[Item]) -> list[Result]:
    # Each call runs in a thread pool; threads now run Python in parallel
    tasks = [run_in_thread(cpu_bound_work, item) for item in items]
    return await asyncio.gather(*tasks)
```

---

## Checking dependency compatibility

Free-threaded Python requires that **all C extensions** are compatible. Many popular packages already ship "nogil" wheels (e.g., NumPy, Polars), but some do not.

### Manual checking methods

#### 1. Check PyPI for nogil wheels

```bash
# Check if a package has a free-threaded (nogil) wheel
uv pip index versions numpy  # Look for cp314t or abi3t in wheel tags

# Or check on PyPI web: https://pypi.org/project/numpy/#files
# Look for wheels tagged like: numpy-2.0.0-cp314t-cp314t-manylinux_2_17_x86_64.manylinux2014_x86_64.whl
```

#### 2. Test import in free-threaded mode

```bash
# Quick smoke test
python3.14t -c "import numpy; print('numpy OK')"
python3.14t -c "import polars; print('polars OK')"
python3.14t -c "import your_dep; print('your_dep OK')"
```

#### 3. Run your test suite in free-threaded mode

```bash
# In CI matrix (see above) — this is the ultimate test
uv run --python 3.14t pytest
```

### Compatibility checker script

Save as `scripts/check_freethread_compat.py` in your project:

```python
#!/usr/bin/env python3
"""
Free-threaded dependency compatibility checker.

Run with: python3.14t scripts/check_freethread_compat.py
Or: uv run --python 3.14t python scripts/check_freethread_compat.py
"""

import importlib
import subprocess
import sys
import sysconfig
from collections.abc import Sequence


# Packages known to have free-threaded wheels (update as needed)
# Used to skip redundant import checks for known-good packages
KNOWN_COMPATIBLE = {
    "numpy",
    "polars",
    "pandas",
    "pyarrow",
    "orjson",
    "uvloop",
    "xxhash",
    "pydantic",
    "pydantic_core",
    "aiobotocore",
    "botocore",
    "httpx",
    "asyncpg",
    "redis",
    "structlog",
    "cachebox",
}

# Packages known to have issues (update as needed)
KNOWN_INCOMPATIBLE: set[str] = {
    # Add packages that fail here
}


def get_installed_packages() -> list[str]:
    """Get list of installed packages from uv/venv."""
    try:
        result = subprocess.run(
            [sys.executable, "-m", "pip", "list", "--format=freeze"],
            capture_output=True,
            text=True,
            check=True,
        )
        return [line.split("==")[0].lower() for line in result.stdout.strip().splitlines()]
    except subprocess.CalledProcessError:
        return []


def check_package(package: str) -> tuple[bool, str]:
    """Try importing a package in free-threaded mode."""
    try:
        importlib.import_module(package)
        return True, "OK"
    except Exception as e:
        return False, f"Import failed: {type(e).__name__}: {e}"


def main() -> int:
    if not sys.flags.freethreaded:
        print("⚠️  Not running in free-threaded mode!", file=sys.stderr)
        print("Run with: python3.14t scripts/check_freethread_compat.py", file=sys.stderr)
        return 1

    print(f"Python: {sys.version}")
    print(f"GIL disabled: {sysconfig.get_config_var('Py_GIL_DISABLED') == 1}")
    print()

    packages = get_installed_packages()
    print(f"Checking {len(packages)} installed packages...\n")

    results: list[tuple[str, bool, str]] = []
    for pkg in sorted(packages):
        if pkg in KNOWN_INCOMPATIBLE:
            results.append((pkg, False, "Known incompatible"))
            continue
        if pkg in KNOWN_COMPATIBLE:
            results.append((pkg, True, "Known compatible"))
            continue

        ok, msg = check_package(pkg)
        results.append((pkg, ok, msg))

    # Summary
    failed = [(pkg, msg) for pkg, ok, msg in results if not ok]
    passed = len(results) - len(failed)
    known_compatible = sum(1 for _, ok, msg in results if ok and msg == "Known compatible")

    print(f"\n=== Results: {passed} passed ({known_compatible} known compatible), {len(failed)} failed ===\n")

    if failed:
        print("FAILED packages:")
        for pkg, msg in failed:
            status = "KNOWN INCOMPATIBLE" if pkg in KNOWN_INCOMPATIBLE else "IMPORT ERROR"
            print(f"  ❌ {pkg}: {msg} ({status})")
        print("\nAdd known incompatible packages to KNOWN_INCOMPATIBLE set.")
        return 1
    else:
        print("✅ All packages import successfully in free-threaded mode!")
        return 0


if __name__ == "__main__":
    sys.exit(main())
```

### Running the checker

```bash
# Install free-threaded Python if not present
uv python install 3.14t

# Run checker
uv run --python 3.14t python scripts/check_freethread_compat.py

# Or with python3.14t directly
python3.14t scripts/check_freethread_compat.py
```

### Interpreting results

| Result | Action |
|--------|--------|
| ✅ All pass | Dependencies are compatible; proceed with free-threaded testing |
| ❌ Import errors | Check if newer versions exist with nogil wheels; pin older versions; report to upstream |
| ⚠️ Known incompatible | Either wait for upstream fix, find alternative, or don't use free-threading |

### Key packages status (as of Python 3.14)

| Package | Free-threaded support | Notes |
|---------|----------------------|-------|
| NumPy | ✅ Yes | Since 2.0 |
| Polars | ✅ Yes | Since 1.0 |
| pandas | ✅ Yes | Since 2.2 |
| PyArrow | ✅ Yes | Since 16.0 |
| orjson | ✅ Yes | Since 3.10 |
| uvloop | ✅ Yes | Since 0.21 |
| pydantic-core | ✅ Yes | Since 2.20 |
| cryptography | ⚠️ Partial | Some algorithms need OpenSSL 3.0+ |
| lxml | ❌ No | Known issues with global state |
| Pillow | ⚠️ Partial | Some codecs not thread-safe |

**Always test your specific dependency set** — this table is a snapshot and may be outdated.

---

## Migration checklist

If your project decides to adopt free-threaded Python:

- [ ] Add `3.14t` to CI matrix
- [ ] Run test suite on `3.14t` (expect failures initially)
- [ ] Run `scripts/check_freethread_compat.py` on `3.14t`
- [ ] Fix thread-safety issues in your code (see [Code patterns](#code-patterns-for-free-threading))
- [ ] Update incompatible dependencies or find alternatives
- [ ] Add free-threaded smoke test to CI
- [ ] Document the decision in your project's README/ARCHITECTURE.md
- [ ] Monitor for regressions — free-threaded is experimental in 3.14

---

## Summary: free-threading vs. other parallelism options

| Approach | Parallelism | Overhead | Compatibility | Use case |
|----------|-------------|----------|---------------|----------|
| **Free-threaded (PEP 703)** | Threads (true) | Low | C extensions may break | CPU-bound pure Python, shared state |
| **InterpreterPoolExecutor (PEP 734)** | Subinterpreters | Medium | Pickling required | CPU-bound, isolation needed |
| **ProcessPoolExecutor** | Processes | High | Universal | CPU-bound, maximum isolation |
| **ThreadPoolExecutor (GIL)** | Threads (serialized) | Low | Universal | Blocking I/O, C extensions releasing GIL |
| **async I/O + `run_in_thread`** | Single thread + pool | Low | Universal | Mixed I/O + blocking work |

**Default for this skill**: Python 3.12+ with `run_in_thread` for blocking work, async I/O for network/disk. Free-threaded is an **opt-in evaluation** for projects with CPU-bound pure Python workloads.
