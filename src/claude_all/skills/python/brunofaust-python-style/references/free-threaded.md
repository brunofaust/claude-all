# Free-threaded Python (PEP 703) — no-GIL build

> Reference page for the `brunofaust-python-style` skill. The main SKILL.md keeps a condensed summary; this file holds the full depth.

## What is free-threaded Python?

**Free-threaded Python** (PEP 703) is a special build of CPython 3.13+ where the Global Interpreter Lock (GIL) is **optional**. When run with the `--disable-gil` flag (or the `PYTHON_GIL=0` environment variable), the interpreter executes without a GIL, allowing true multi-threaded parallelism for CPU-bound Python code.

- **Python 3.13**: Experimental free-threaded build (must be explicitly enabled at compile time)
- **Python 3.14+**: Stable free-threaded build — official release artifact, installed alongside the regular build

This is **not** the same as PEP 734 subinterpreters (`InterpreterPoolExecutor`), which provides isolation *with* a GIL per interpreter. Subinterpreters are documented in [`async-patterns.md`](async-patterns.md#interpreterpoolexecutor) and work on both regular and free-threaded Python. Free-threaded Python is a **runtime/build choice**; subinterpreters are a **concurrency tool**.

---

## Current project baseline

**This project's baseline is Python 3.12** (see `pyproject.toml`: `requires-python = ">=3.12"` and `prek.toml`: `default_language_version.python = "3.12"`).

Free-threaded Python is **not available on the 3.12 baseline**. To use it, you must:
1. Upgrade the project's `requires-python` to `>=3.14` (or `>=3.13` for experimental)
2. Update `prek.toml` `language_version` to `3.14` (or `3.13`)
3. Ensure all dependencies have free-threaded-compatible wheels
4. Test the full stack on the free-threaded build

**Guidance**: Treat free-threaded Python as a **3.14+ option**. Document it now so the team can evaluate upgrading the baseline when the ecosystem matures. Do not change the baseline until the dependency story is solid.

---

## When to use free-threaded Python

| Scenario | Recommendation |
|----------|----------------|
| CPU-bound pure Python (loops, parsing, math, serialization) | **Strong candidate** — true parallelism without `ProcessPoolExecutor` overhead |
| Heavy use of `run_in_thread()` for CPU-bound work | **Strong candidate** — threads now scale across cores |
| I/O-bound async code (database, HTTP, file I/O) | **No benefit** — already non-blocking; GIL is released during I/O |
| C extensions that release the GIL (Polars, NumPy, pandas) | **Limited benefit** — already parallel via C-level threads |
| C extensions that *hold* the GIL | **Risk** — may have thread-safety bugs exposed by no-GIL |
| Multi-tenant services with shared process | **Caution** — thread-safety bugs become data races; tenant isolation must be verified |

**Rule of thumb**: If your bottleneck is *pure Python CPU work* that currently uses `ProcessPoolExecutor` or `run_in_thread()` with multiple workers, free-threaded Python can simplify the architecture and reduce memory overhead. If your bottleneck is I/O or C-extension work, the regular build is fine.

---

## Pros and cons

| Pros | Cons |
|------|------|
| **True multi-core parallelism** for pure Python threads | **Dependency compatibility** — C extensions must be thread-safe |
| **Simpler code** — remove `ProcessPoolExecutor`, `run_in_thread()` for CPU work | **Memory overhead** — each thread has full Python heap access (vs. process isolation) |
| **Lower latency** — no IPC serialization between workers | **Debugging complexity** — data races are harder to reproduce than process crashes |
| **Drop-in for threading code** — existing `threading.Thread` code scales | **Ecosystem maturity** — many wheels lack free-threaded variants (as of 3.14 release) |
| **Works with `asyncio`** — `asyncio.to_thread()` and `run_in_thread()` scale across cores | **No GIL = no free atomicity** — `dict`/`list` ops are no longer atomic; use `threading.Lock` or thread-safe alternatives |

---

## How to install and configure

### pyenv (local development)

```bash
# Install free-threaded Python 3.14 (available as separate build)
pyenv install 3.14.0t  # 't' suffix = free-threaded build

# Or use the explicit name
pyenv install 3.14.0-free-threaded

# Set for project
pyenv local 3.14.0t
```

Verify:
```bash
python -c "import sys; print(sys.version)"
# Should show: 3.14.0 ... (free-threaded build)

python -c "import sys; print(sys.flags.no_gil)"
# True = running with GIL disabled
```

### Docker

```dockerfile
# Use the official free-threaded variant tag
FROM python:3.14-free-threaded-slim

# Or build from source with --disable-gil
# FROM python:3.14-slim
# RUN ./configure --disable-gil && make -j$(nproc) && make install
```

Run with GIL disabled:
```bash
docker run --rm python:3.14-free-threaded-slim python -c "import sys; print(sys.flags.no_gil)"
# True
```

### CI (GitHub Actions)

```yaml
jobs:
  test-free-threaded:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Set up free-threaded Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.14t'  # free-threaded build
      - name: Install dependencies
        run: uv sync
      - name: Run tests
        run: python -m pytest
        env:
          PYTHON_GIL: 0  # Disable GIL at runtime
```

**Note**: The `t` suffix in `python-version` (e.g., `3.14t`, `3.13t`) selects the free-threaded build on GitHub Actions.

### Runtime control

Free-threaded Python defaults to **GIL enabled** for backward compatibility. Disable it via:

```bash
# Environment variable (recommended for CI/production)
PYTHON_GIL=0 python your_script.py

# Command-line flag
python --disable-gil your_script.py

# In code (must be set before Python initialization — not at runtime)
import sys
# sys.flags.no_gil is read-only; use PYTHON_GIL=0 env var instead
```

---

## Code patterns that benefit from no-GIL

### 1. Remove `ProcessPoolExecutor` for CPU-bound pure Python

**Before (regular Python)**:
```python
from concurrent.futures import ProcessPoolExecutor

def cpu_intensive(x: int) -> int:
    return sum(i * i for i in range(x))

with ProcessPoolExecutor(max_workers=8) as executor:
    results = list(executor.map(cpu_intensive, range(1000)))
```

**After (free-threaded)**:
```python
from concurrent.futures import ThreadPoolExecutor

def cpu_intensive(x: int) -> int:
    return sum(i * i for i in range(x))

with ThreadPoolExecutor(max_workers=8) as executor:
    results = list(executor.map(cpu_intensive, range(1000)))
```

**Why**: Threads now run in parallel across cores. Lower memory (no process fork), faster startup, shared memory for data.

### 2. Reduce `run_in_thread()` for CPU-bound work

**Before (regular Python)**:
```python
async def process_batch(items: list[Item]) -> list[Result]:
    # Offload each CPU-heavy item to thread pool
    tasks = [run_in_thread(cpu_heavy_transform, item) for item in items]
    return await asyncio.gather(*tasks)
```

**After (free-threaded)**:
```python
async def process_batch(items: list[Item]) -> list[Result]:
    # Threads now run in parallel — can use more workers
    # Or even run directly if not blocking I/O:
    tasks = [asyncio.to_thread(cpu_heavy_transform, item) for item in items]
    return await asyncio.gather(*tasks)
```

**Note**: `run_in_thread()` (from [`async-patterns.md`](async-patterns.md#running-blocking-code-in-threads-run_in_thread)) still handles the thread pool sizing and naming. Keep using it for *blocking I/O* (file, network). For *CPU-bound* work, `asyncio.to_thread()` or a raw `ThreadPoolExecutor` is fine on free-threaded Python.

### 3. Thread-safe data structures

On regular Python, `dict`/`list` operations are atomic due to the GIL. On free-threaded Python, **they are not**. Use thread-safe alternatives:

| Regular pattern | Free-threaded safe pattern |
|-----------------|----------------------------|
| `cache[key] = value` | `with cache_lock: cache[key] = value` |
| `cache.get(key, default)` | `with cache_lock: cache.get(key, default)` |
| `results.append(item)` | `with results_lock: results.append(item)` |
| `counter += 1` | `with counter_lock: counter += 1` or `from threading import AtomicInt` (3.14+) |

**Better**: Use thread-safe collections from `queue` or `collections`:
```python
from queue import Queue, SimpleQueue
from collections import deque
import threading

# Thread-safe queue for producer/consumer
work_queue: Queue[Task] = Queue()
result_queue: SimpleQueue[Result] = SimpleQueue()

# For simple shared state, use a lock
class ThreadSafeCounter:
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

### 4. Shared mutable state — audit for data races

Code that "works" under the GIL may have latent data races. Common patterns to review:

```python
# UNSAFE on free-threaded: check-then-act
if key not in cache:
    cache[key] = expensive_compute(key)  # Race: two threads compute same key

# SAFE: use a lock or thread-safe cache
with cache_lock:
    if key not in cache:
        cache[key] = expensive_compute(key)

# BETTER: use cachebox (thread-safe, async-native) — works on both builds
from cachebox import TTLCache, cached
cache: TTLCache = TTLCache(maxsize=1000, global_ttl=3600)

@cached(cache)
async def get_data(key: str) -> Data:
    return await expensive_compute(key)
```

**Recommendation**: Prefer `cachebox` (already sanctioned in [`caching.md`](caching.md)) — it's internally thread-safe via Rust mutex and works identically on both builds.

---

## Dependency compatibility checking

Free-threaded Python requires **thread-safe C extensions**. Many packages ship only regular (GIL-required) wheels. Here's how to verify compatibility:

### 1. Check for free-threaded wheels on PyPI

Free-threaded wheels use the `manylinux_2_28` or newer platform tag (PEP 730). Check a package:

```bash
# Via pip (shows available wheels)
pip download --no-deps --platform manylinux_2_28_x86_64 --python-version 314 --abi cp314t <package>

# Or use the PyPI JSON API
curl -s https://pypi.org/pypi/<package>/json | jq '.releases["<version>"][] | select(.filename | contains("cp314t"))'
```

**Wheel tag breakdown**:
- `cp314t` = CPython 3.14 free-threaded (the `t` = free-threaded ABI)
- `cp314` = CPython 3.14 regular (GIL-enabled)
- `abi3` = stable ABI (may work if extension doesn't rely on GIL)

### 2. Verify at runtime

```bash
# Check if current interpreter is free-threaded
python -c "import sys; print(sys.flags.no_gil)"
# True = GIL disabled, False = GIL enabled (or regular build)

# Check a specific package's C extension
python -c "import <package>; print(<package>.__file__)"
# If .so file exists, it has C code — verify it loads without error on free-threaded
```

### 3. Test with your actual dependency set

```bash
# Create a test environment with free-threaded Python
uv venv --python 3.14t .venv-free
source .venv-free/bin/activate
PYTHON_GIL=0 uv sync

# Run your test suite
PYTHON_GIL=0 python -m pytest

# Stress test threading
PYTHON_GIL=0 python -c "
import threading
import <your_package>
def worker():
    for _ in range(1000):
        <your_package>.some_function()
threads = [threading.Thread(target=worker) for _ in range(10)]
for t in threads: t.start()
for t in threads: t.join()
print('No crashes')
"
```

### 4. Identify C extensions with thread-safety issues

Packages that **often have issues** on free-threaded Python:

| Category | Examples | Why |
|----------|----------|-----|
| Old C extensions | `Pillow<10`, `lxml<5`, `pyyaml<6` | Global C state, non-thread-safe init |
| Data science | `numpy<2`, `pandas<2`, `scipy<1.12` | Internal GIL assumptions |
| Database drivers | `psycopg2` (use `psycopg[binary]`), `mysqlclient` | Connection pooling, C-level locks |
| Serialization | `orjson`, `msgspec`, `pyarrow` | Usually fine — test anyway |
| Cryptography | `cryptography`, `bcrypt` | Often thread-safe; verify |

**Quick audit script**:
```python
# check_extensions.py
import sys
import pkgutil
import importlib

def has_c_extension(module_name: str) -> bool:
    try:
        module = importlib.import_module(module_name)
        return hasattr(module, '__file__') and module.__file__ and module.__file__.endswith('.so')
    except Exception:
        return False

# Scan installed packages
for dist in pkgutil.iter_modules():
    if has_c_extension(dist.name):
        print(f"C extension: {dist.name}")
```

Run on both regular and free-threaded builds; compare crashes.

### 5. Known compatible packages (as of Python 3.14)

| Package | Status | Notes |
|---------|--------|-------|
| `orjson` | ✅ Compatible | Thread-safe, releases GIL |
| `msgspec` | ✅ Compatible | Thread-safe |
| `polars` | ✅ Compatible | Releases GIL in C code |
| `pydantic` | ✅ Compatible | Pure Python + Rust backend |
| `cachebox` | ✅ Compatible | Rust mutex, thread-safe |
| `uvloop` | ✅ Compatible | Works on free-threaded |
| `aiohttp` | ✅ Compatible | Pure Python async |
| `asyncpg` | ✅ Compatible | Pure Python driver |
| `psycopg[binary]` | ✅ Compatible | Thread-safe pool |
| `redis` | ✅ Compatible | Thread-safe connections |

**Always test your specific version combination** — compatibility can vary by minor version.

---

## Migration checklist

When upgrading a project to free-threaded Python:

1. [ ] Update `pyproject.toml`: `requires-python = ">=3.14"`
2. [ ] Update `prek.toml`: `default_language_version.python = "3.14"`
3. [ ] Install free-threaded Python in CI (`python-version: '3.14t'`)
4. [ ] Set `PYTHON_GIL=0` in CI test runs
5. [ ] Run full test suite on free-threaded build
6. [ ] Audit all C extensions for thread-safety (run stress test)
7. [ ] Replace `ProcessPoolExecutor` with `ThreadPoolExecutor` for CPU work
8. [ ] Audit shared mutable state — add locks or use thread-safe collections
9. [ ] Verify `cachebox` caches work (they do — Rust mutex)
10. [ ] Update documentation / runbooks for ops team

---

## Summary

| Aspect | Free-threaded Python (PEP 703) |
|--------|--------------------------------|
| **What** | CPython build with optional GIL (`--disable-gil` / `PYTHON_GIL=0`) |
| **Available** | Experimental in 3.13, stable in 3.14+ |
| **This project** | Baseline is 3.12 — treat as future option, not current baseline |
| **Best for** | CPU-bound pure Python workloads currently using `ProcessPoolExecutor` |
| **Not for** | I/O-bound work, or when C extensions lack free-threaded wheels |
| **Key risk** | C extension thread-safety; data races in previously-GIL-protected code |
| **Migration** | Upgrade baseline → test deps → audit shared state → simplify threading code |
| **Related** | Subinterpreters (`InterpreterPoolExecutor`) in [`async-patterns.md`](async-patterns.md) — separate tool, works on both builds |
