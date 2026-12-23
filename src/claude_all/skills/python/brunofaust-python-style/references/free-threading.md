# Free-threaded Python (PEP 703) — GIL removal and thread safety

> Reference page for the `brunofaust-python-style` skill. The main SKILL.md keeps a condensed summary; this file holds the full depth.

## What is Free-threaded Python?

**PEP 703** (Making the GIL optional) introduces a free-threaded build of CPython where the Global Interpreter Lock (GIL) can be disabled, allowing true multi-threaded parallelism for CPU-bound Python code.

- **Python 3.13**: Experimental free-threaded build available via `--disable-gil` at compile time or the `python3.13t` binary (where `t` = thread). Not recommended for production.
- **Python 3.14**: Free-threading becomes a stable, supported feature. The GIL is disabled by default in the free-threaded build; you can opt back in with `-X gil=1` or `PYTHON_GIL=1` at runtime.

This is **distinct from PEP 734** (subinterpreters / `InterpreterPoolExecutor`), which gives each interpreter its own GIL. Free-threading removes the GIL entirely within a single interpreter.

## When to Use

| Use Case | Recommendation |
| --- | --- |
| CPU-bound pure Python (math, parsing, serialization) | **Yes** — true parallelism across threads |
| CPU-bound C extensions that already release the GIL (NumPy, Polars, PyTorch) | **No benefit** — they already run in parallel; free-threading adds overhead |
| Blocking I/O (file, network, database) | **No** — use `run_in_thread` / `asyncio.to_thread` (lower overhead) |
| Highly concurrent async I/O workloads | **Maybe** — removes GIL contention but async is already efficient |
| Code with C extensions that use global state / not thread-safe | **No** — risk of crashes and data corruption |
| Projects requiring maximum compatibility | **Stay on GIL build** — free-threading is opt-in |

**Rule of thumb**: If your CPU-bound work is in C extensions that already release the GIL, free-threading won't help. If you have CPU-bound *pure Python* loops that you can't easily move to a C extension or `InterpreterPoolExecutor`, free-threading can give near-linear speedup on multi-core machines.

## Pros and Cons

### Pros

- **True multi-threaded parallelism** for pure Python code — no GIL contention
- **Lower overhead than multiprocessing** — shared memory, no pickling, faster startup
- **Simpler than subinterpreters** — single interpreter, standard `threading` module works
- **Gradual adoption** — can enable/disable at runtime with `-X gil=1` / `PYTHON_GIL=1`
- **Better for latency-sensitive workloads** — no process spawn latency, shared caches

### Cons

- **C extension compatibility** — extensions must be compiled for free-threading (ABI tag `t`), and many aren't yet
- **Thread-safety bugs** — code that relied on GIL for atomicity (dict/list operations, lazy init) may race
- **Performance regression for single-threaded code** — ~10-15% slower due to atomic refcounting and locking
- **Debugging complexity** — race conditions are non-deterministic and hard to reproduce
- **Ecosystem maturity** — as of 3.14, many popular packages lack free-threaded wheels

## How to Implement

### 1. Install the Free-threaded Build

```bash
# Python 3.13 (experimental)
uv python install 3.13t  # or compile with --disable-gil

# Python 3.14 (stable)
uv python install 3.14t  # free-threaded build
# or
uv python install 3.14   # regular build; free-threading available via -X gil=0
```

### 2. Run with Free-threading Enabled

```bash
# Explicit free-threaded binary (3.13t, 3.14t)
python3.14t myapp.py

# Or runtime flag on a build that supports both (3.14+)
python3.14 -X gil=0 myapp.py
PYTHON_GIL=0 python3.14 myapp.py
```

### 3. Verify Free-threading is Active

```python
import sys

# Check if running in free-threaded mode
print(sys._is_gil_enabled())  # False = GIL disabled (free-threading active)
print(sys.version)  # Should show "free-threaded" or "t" in build info
```

### 4. Thread-Safe Code Patterns

**Problem**: Code that was "accidentally thread-safe" due to GIL may now race.

```python
# UNSAFE in free-threading: lazy initialization race
_cache = {}
def get_config(key: str) -> Config:
    if key not in _cache:          # Race: two threads pass this check
        _cache[key] = load_config(key)  # Both load, one overwrites
    return _cache[key]

# SAFE: use threading.Lock or functools.lru_cache (thread-safe in 3.14+)
import threading
_cache_lock = threading.Lock()
_cache = {}

def get_config(key: str) -> Config:
    with _cache_lock:
        if key not in _cache:
            _cache[key] = load_config(key)
        return _cache[key]

# BETTER: use functools.lru_cache (C-implemented, atomic in 3.14+)
from functools import lru_cache

@lru_cache(maxsize=128)
def get_config(key: str) -> Config:
    return load_config(key)
```

**Atomic operations that are NO LONGER atomic without GIL**:

| Operation | GIL Build | Free-threaded |
| --- | --- | --- |
| `dict[key] = value` | Atomic | **Not atomic** (use `threading.Lock` or `dict.setdefault`) |
| `list.append(x)` | Atomic | **Not atomic** |
| `x += 1` on `int` | Atomic (single bytecode) | **Not atomic** (use `threading.Lock` or `atomic` from `threading`) |
| `queue.Queue` | Thread-safe | Still thread-safe (uses locks internally) |
| `functools.lru_cache` | Thread-safe | Thread-safe (C-implemented) |

### 5. Using Thread Pools in Free-threaded Mode

The existing `run_in_thread` pattern still works and is recommended for blocking I/O:

```python
# This continues to work — uses ThreadPoolExecutor
await run_in_thread(blocking_io_func, arg)
```

For CPU-bound pure Python, you can now use `ThreadPoolExecutor` directly (it will actually run in parallel):

```python
from concurrent.futures import ThreadPoolExecutor

# In free-threaded mode, this gives TRUE parallelism for pure Python
with ThreadPoolExecutor(max_workers=8) as executor:
    results = list(executor.map(cpu_bound_pure_python_func, items))
```

Compare with `InterpreterPoolExecutor` (PEP 734, 3.14+):

| | `ThreadPoolExecutor` (free-threaded) | `InterpreterPoolExecutor` |
| --- | --- | --- |
| Parallelism | True (no GIL) | True (per-interpreter GIL) |
| Shared state | Easy (shared memory) | Hard (pickle-only, limited types) |
| C extensions | Must be thread-safe | Must be subinterpreter-safe |
| Overhead | Low (threads) | Higher (subinterpreter startup) |
| Use case | Pure Python CPU work, shared state | Isolated workloads, mixed code |

### 6. Migration Checklist for Existing Code

```markdown
# Free-threading Migration Checklist

## 1. Audit for GIL-dependent patterns
- [ ] Lazy initialization without locks (`if key not in cache: cache[key] = ...`)
- [ ] `+=` / `-=` on shared integers
- [ ] `dict` / `list` mutations from multiple threads without locks
- [ ] Module-level mutable state modified after import
- [ ] `itertools.count()` or similar shared iterators

## 2. Replace with thread-safe alternatives
- [ ] Use `functools.lru_cache` / `cache` for memoization
- [ ] Use `threading.Lock` / `RLock` for critical sections
- [ ] Use `queue.Queue` / `asyncio.Queue` for producer-consumer
- [ ] Use `collections.defaultdict` with locks or `threading.local` for thread-local data
- [ ] Use `concurrent.futures.ThreadPoolExecutor` for CPU work (now parallel)

## 3. Test for race conditions
- [ ] Run test suite with `-X gil=0` (or free-threaded binary)
- [ ] Run under `pytest-xdist -n auto` to increase contention
- [ ] Add stress tests: run concurrent operations in loops (1000+ iterations)
- [ ] Use `threading.settrace` or `sys.monitoring` to detect races (experimental)

## 4. Verify dependencies
- [ ] Run dependency compatibility check (see next section)
- [ ] Rebuild any local C extensions with free-threaded Python
- [ ] Pin known-bad packages to GIL-compatible versions
```

## Dependency Compatibility Checking

Free-threading requires **C extensions to be compiled for the free-threaded ABI** (tag `cpython-314t` / `abi3t`). Many packages don't yet provide free-threaded wheels.

### 1. Quick Check: Does a Package Have Free-threaded Wheels?

```bash
# Check available wheels for a package on PyPI
uv pip index versions numpy --format=json | jq '.files[] | select(.filename | contains("t"))'
# Or use pip directly
pip download --no-deps numpy --platform manylinux_2_28_x86_64 --python-version 314 --abi cp314t -d /tmp && ls /tmp
```

### 2. Community Compatibility List

The **`py-freethreading-compat`** community-maintained list tracks package compatibility:

- Repository: https://github.com/coleifer/py-freethreading-compat (or search "py-freethreading-compat" on GitHub)
- Includes: known working, known broken, workarounds, and status of PRs to add support

### 3. Automated Checks

```bash
# Check for packages that might have C extensions (heuristic)
pip list --format=freeze | while read pkg; do
    pip show -f "$pkg" | grep -q '\.so$' && echo "$pkg has C extensions"
done

# Use pip-audit to check for known vulnerabilities (includes some compatibility info)
pip-audit --desc

# pip check verifies installed package compatibility
pip check
```

### 4. Known Problematic Categories (as of 3.14)

| Category | Examples | Status |
| --- | --- | --- |
| Data science (mostly OK) | NumPy, pandas, Polars, PyArrow | Free-threaded wheels available |
| ML frameworks | PyTorch, TensorFlow, JAX | In progress / nightly only |
| Async libraries | uvloop, aiohttp, aiobotocore | Mostly compatible (pure Python or thread-safe C) |
| Database drivers | psycopg2, asyncpg, pymongo | Varies — check each |
| Cryptography | cryptography, PyOpenSSL | Compatible (OpenSSL handles threading) |
| Image processing | Pillow, opencv-python | Check individually |

### 5. Practical Workflow

```bash
# 1. Create a test environment with free-threaded Python
uv venv --python 3.14t .venv-ft
source .venv-ft/bin/activate

# 2. Install your dependencies
uv pip install -r requirements.txt

# 3. Run pip check — fails if there are conflicts
pip check

# 4. Run your test suite
pytest -x -q

# 5. If it passes, you're likely compatible
# If it fails, check py-freethreading-compat for workarounds
```

### 6. If a Dependency Isn't Compatible

- **Option A**: Pin to a version that works, file an issue/PR upstream
- **Option B**: Isolate the incompatible code in a subprocess (multiprocessing)
- **Option C**: Use `InterpreterPoolExecutor` for that specific workload
- **Option D**: Stay on the GIL-enabled build for now (`-X gil=1` or regular binary)

## Testing Strategy

### 1. Dual CI Pipeline

Run tests in both modes:

```yaml
# .github/workflows/test.yml
strategy:
  matrix:
    python: ["3.14", "3.14t"]  # or "3.14" with PYTHON_GIL=0/1
```

### 2. Free-threaded Specific Tests

```python
# tests/test_free_threading.py
import sys
import pytest

# Only run these in free-threaded mode
pytestmark = pytest.mark.skipif(
    sys._is_gil_enabled(),
    reason="Free-threading specific tests"
)

def test_lazy_init_thread_safe():
    """Verify lazy initialization doesn't race."""
    from myapp.config import get_config
    import threading

    results = []
    def worker():
        results.append(get_config("test"))

    threads = [threading.Thread(target=worker) for _ in range(100)]
    for t in threads: t.start()
    for t in threads: t.join()

    # All should return the same instance
    assert len(set(id(r) for r in results)) == 1

def test_counter_thread_safe():
    """Verify shared counter uses proper synchronization."""
    from myapp.metrics import increment_counter
    import threading

    for _ in range(1000):
        increment_counter()

    threads = [threading.Thread(target=lambda: [increment_counter() for _ in range(100)]) for _ in range(10)]
    for t in threads: t.start()
    for t in threads: t.join()

    # Should be exactly 1000 + 10*100 = 2000
    from myapp.metrics import get_counter
    assert get_counter() == 2000
```

### 3. Stress Testing

```python
# Run with: pytest tests/test_stress.py -x -q --tb=short
import threading
import time
from concurrent.futures import ThreadPoolExecutor

def test_concurrent_dict_access():
    """Stress test dict access patterns."""
    data = {}
    errors = []

    def writer(i):
        try:
            for j in range(1000):
                data[f"key-{i}-{j}"] = f"value-{i}-{j}"
        except Exception as e:
            errors.append(e)

    def reader():
        try:
            for _ in range(10000):
                _ = list(data.keys())
        except Exception as e:
            errors.append(e)

    with ThreadPoolExecutor(max_workers=16) as executor:
        futures = [executor.submit(writer, i) for i in range(8)]
        futures += [executor.submit(reader) for _ in range(8)]
        for f in futures:
            f.result()

    assert not errors, f"Race conditions detected: {errors}"
```

## Decision Flowchart

```
START: Do you have CPU-bound pure Python code?
│
├─ NO → Stay on GIL build. Free-threading adds overhead for no benefit.
│
└─ YES → Are your C extensions (NumPy, Polars, etc.) free-threaded compatible?
    │
    ├─ NO → Can you isolate the incompatible parts in subprocesses?
    │       ├─ YES → Use multiprocessing / InterpreterPoolExecutor for those parts
    │       └─ NO  → Stay on GIL build, revisit when deps catch up
    │
    └─ YES → Can you fix GIL-dependent patterns in your code?
            │
            ├─ NO → Stay on GIL build (or use -X gil=1 on free-threaded binary)
            │
            └─ YES → Enable free-threading!
                     │
                     ├─ Run dual CI (GIL + free-threaded)
                     ├─ Add free-threaded stress tests
                     ├─ Monitor for regressions
                     └─ Enjoy true multi-threaded parallelism
```

## Summary

| Aspect | Recommendation |
| --- | --- |
| **Baseline** | Keep project at Python 3.12+ (GIL build). Free-threading is opt-in per project. |
| **Python 3.13** | Experimental only — use for testing, not production. |
| **Python 3.14** | Stable — enable with `-X gil=0` or `python3.14t`. |
| **Dependencies** | Check `py-freethreading-compat`, run `pip check`, test in CI. |
| **Code changes** | Audit for GIL-dependent patterns; use `lru_cache`, `Lock`, `Queue`. |
| **Testing** | Dual CI (GIL + free-threaded), stress tests, race detection. |
| **Fallback** | `-X gil=1` or regular binary if issues arise. |

---

**See also**: [`async-patterns.md`](async-patterns.md) for `InterpreterPoolExecutor` (PEP 734 subinterpreters), `run_in_thread` patterns, and structured concurrency — these work alongside free-threading and may be preferable for certain workloads.
