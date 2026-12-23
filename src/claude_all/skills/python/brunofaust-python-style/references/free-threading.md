# Free-threaded Python 3.14 (PEP 703) — full reference

> Reference page for the `brunofaust-python-style` skill. The main SKILL.md keeps a condensed summary; this file holds the full depth.

## Free-threaded Python (PEP 703)

Python 3.14 introduces an optional free-threaded build (PEP 703) where the Global Interpreter Lock (GIL) can be disabled. This is an **experimental, opt-in feature** — not the default. The standard Python 3.14 build still has the GIL.

**This is distinct from PEP 734 (subinterpreters / InterpreterPoolExecutor)** covered in [`async-patterns.md`](async-patterns.md). PEP 734 gives each subinterpreter its own GIL; PEP 703 removes the GIL entirely in a single interpreter.

---

### When to Use

| Situation | Recommendation |
|-----------|----------------|
| CPU-bound pure Python workloads (parsing, math, data transformation) | **Strong benefit** — true parallelism across threads |
| I/O-bound workloads (network, disk, database) | **No benefit** — already releases GIL during I/O wait |
| C extensions that release the GIL (NumPy, Polars, lxml) | **No benefit** — already parallel via GIL release |
| C extensions that assume GIL (many legacy extensions) | **Risk** — may crash or corrupt data |
| Existing thread-safe code using `threading.Lock` | **Works** — locks still function, but contention patterns change |
| New code designed for free-threading | **Good fit** — use `threading` primitives without GIL concerns |

---

### Pros and Cons

| Pros | Cons |
|------|------|
| True parallel CPU execution in pure Python | **Experimental** — not production-default, may have bugs |
| No GIL contention for CPU-bound threads | **C extension compatibility** — many wheels lack free-threaded builds |
| Simpler mental model (no GIL to reason about) | **Single-threaded overhead** — ~5-15% slower with GIL enabled |
| Scales to many cores for CPU-bound work | **Thread safety burden** — all shared state needs explicit locking |
| Works with existing `threading` / `concurrent.futures` APIs | **Debugging harder** — race conditions more likely, non-deterministic |
| `InterpreterPoolExecutor` alternative for isolation needs | **Not default** — requires opt-in, not portable across Python builds |

---

### Runtime Opt-In

Free-threaded mode must be explicitly enabled. There are three equivalent ways:

```bash
# 1. Environment variable (recommended for deployment)
PYTHON_GIL=0 python3.14 your_script.py

# 2. Command-line flag
python3.14 -X gil=0 your_script.py

# 3. Programmatic check (read-only)
import sys
if not sys._is_gil_enabled():
    print("Running in free-threaded mode")
```

**Notes:**
- `PYTHON_GIL=0` and `-X gil=0` are equivalent; both disable the GIL at startup.
- `sys._is_gil_enabled()` (added in 3.13, stable in 3.14) returns `False` when GIL is disabled. It is a **read-only** runtime check — you cannot enable/disable the GIL after startup.
- The standard `python3.14` binary may or may not be a free-threaded build. Check with `python3.14 -c "import sysconfig; print(sysconfig.get_config_var('Py_GIL_DISABLED'))"` — output `1` means the build supports free-threading.

---

### Code Patterns That Benefit vs. Don't

#### Patterns That Benefit (CPU-bound pure Python)

```python
# Parallel data processing with ThreadPoolExecutor
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from threading import Lock

def process_chunk(data: Sequence[int]) -> int:
    """Pure Python CPU work — scales with free-threading."""
    return sum(x * x for x in data)


def parallel_sum(data: Sequence[int], workers: int = 8) -> int:
    chunk_size = len(data) // workers
    chunks = [data[i:i + chunk_size] for i in range(0, len(data), chunk_size)]

    with ThreadPoolExecutor(max_workers=workers) as executor:
        return sum(executor.map(process_chunk, chunks))
```

```python
# Parallel regex / parsing / text processing
import re
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor

PATTERN = re.compile(r"complex_pattern")

def extract_matches(text: str) -> list[str]:
    return PATTERN.findall(text)


def parallel_extract(texts: Sequence[str]) -> list[str]:
    with ThreadPoolExecutor() as executor:
        results = executor.map(extract_matches, texts)
    return [match for sublist in results for match in sublist]
```

```python
# Fine-grained locking for shared mutable state
from threading import Lock
from collections.abc import MutableMapping

class ThreadSafeCache[K, V](MutableMapping[K, V]):
    """Cache with fine-grained locking — benefits from free-threading."""

    def __init__(self) -> None:
        self._data: dict[K, V] = {}
        self._locks: dict[K, Lock] = {}
        self._global_lock = Lock()

    def _get_lock(self, key: K) -> Lock:
        with self._global_lock:
            if key not in self._locks:
                self._locks[key] = Lock()
            return self._locks[key]

    def __getitem__(self, key: K) -> V:
        with self._get_lock(key):
            return self._data[key]

    def __setitem__(self, key: K, value: V) -> None:
        with self._get_lock(key):
            self._data[key] = value

    def __delitem__(self, key: K) -> None:
        with self._get_lock(key):
            del self._data[key]

    def __iter__(self):
        with self._global_lock:
            return iter(self._data)

    def __len__(self) -> int:
        with self._global_lock:
            return len(self._data)
```

#### Patterns That Don't Benefit

```python
# I/O-bound: already releases GIL during wait
import asyncio
import aiohttp

async def fetch_many(urls: list[str]) -> list[str]:
    async with aiohttp.ClientSession() as session:
        tasks = [session.get(url) for url in urls]
        responses = await asyncio.gather(*tasks)
        return [await r.text() for r in responses]
# Free-threading adds nothing here — async I/O already concurrent
```

```python
# C extensions that release GIL: NumPy, Polars, lxml, Pillow, etc.
import polars as pl

df = pl.read_parquet("large_file.parquet")
result = df.filter(pl.col("value") > 100).group_by("category").agg(pl.col("value").mean())
# Polars releases GIL during computation — free-threading adds no parallelism
```

```python
# Single-threaded or low-contention code: overhead not worth it
from collections.abc import Mapping

def simple_transform(item: Mapping[str, Any]) -> dict[str, Any]:
    return {"id": item["id"], "upper": item["name"].upper()}

items: list[dict[str, Any]] = [{"id": 1, "name": "a"}, {"id": 2, "name": "b"}]
# For small workloads, thread pool overhead > parallelism gain
results = [simple_transform(x) for x in items]  # Just run sequentially
```

---

### Dependency Compatibility Checklist

Before adopting free-threaded Python, verify every dependency:

| Step | Action | Tool / Method |
|------|--------|---------------|
| **1. Identify C extensions** | List all packages with compiled components | `pip list --format=freeze \| grep -E "(cpython|abi3)"` or inspect `site-packages` for `.so`/`.pyd` files |
| **2. Check PyPI for free-threaded wheels** | Look for `cp314t` (free-threaded) or `abi3` tags on PyPI | Visit `https://pypi.org/project/<package>/#files` — filter by `cp314t` |
| **3. Test under free-threaded build** | Run full test suite with `PYTHON_GIL=0` | `PYTHON_GIL=0 python -m pytest` — watch for crashes, deadlocks, data corruption |
| **4. Runtime detection** | Guard code that behaves differently | `import sysconfig; sysconfig.get_config_var('Py_GIL_DISABLED')` returns `'1'` if build supports it |
| **5. Check upstream issues** | Search GitHub issues for "free-threaded", "nogil", "PEP 703" | Many projects track compatibility in issues/labels |
| **6. Pin known-bad versions** | Add constraints for packages with known issues | `package!=1.2.3` in requirements until fixed |

#### Quick Compatibility Check Script

```python
#!/usr/bin/env python3.14
"""Check installed packages for free-threaded wheel availability."""

import subprocess
import sys
import sysconfig
from importlib.metadata import distributions


def main() -> int:
    if sysconfig.get_config_var("Py_GIL_DISABLED") != "1":
        print("Current build does not support free-threading (Py_GIL_DISABLED != 1)")
        return 1

    print(f"Python: {sys.version}")
    print(f"Free-threaded build: YES")
    print()

    has_c_extensions = False
    for dist in distributions():
        # Heuristic: check for .so/.pyd files in package
        for f in dist.files or []:
            if f.suffix in (".so", ".pyd", ".dylib"):
                has_c_extensions = True
                print(f"  C extension: {dist.metadata['Name']} ({f})")

    if not has_c_extensions:
        print("No C extensions detected in installed packages.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

#### Known Problematic Categories

| Category | Examples | Notes |
|----------|----------|-------|
| Legacy C extensions | `pyyaml` (old), `python-ldap`, `psycopg2` (use `psycopg` instead) | May segfault or corrupt data |
| Global state in C | `numpy` (mostly OK), `pandas` (use Polars), `lxml` (mostly OK) | Test thoroughly |
| Thread-local C state | Some crypto, compression libs | May leak across threads |

> **Rule**: If a dependency has no free-threaded wheel on PyPI and you cannot verify it works, **do not enable free-threading in production**. Stay on the GIL-enabled build until the ecosystem catches up.

---

### Cross-Reference: InterpreterPoolExecutor (PEP 734)

For **isolation** rather than raw parallelism, consider `InterpreterPoolExecutor` (covered in [`async-patterns.md`](async-patterns.md#interpreterpoolexecutor)):

| Need | Use |
|------|-----|
| True CPU parallelism, shared memory OK | **Free-threaded** (this file) — `ThreadPoolExecutor` with `PYTHON_GIL=0` |
| Isolation, separate GIL per worker, picklable data only | **InterpreterPoolExecutor** (PEP 734) — subinterpreters |
| Blocking I/O / C extensions that release GIL | **run_in_thread** — standard thread pool (works on 3.12+) |

Free-threaded Python and subinterpreters can be combined (run free-threaded interpreters in a pool), but that's advanced usage — start with one or the other.

---

### Migration Strategy

1. **Stay on 3.12+ baseline** — this skill's floor remains Python 3.12. Free-threading is **additive documentation only**.
2. **Test in CI** — add a `free-threaded` test job with `PYTHON_GIL=0` on Python 3.14.
3. **Audit dependencies** — run the checklist above for your `requirements.txt` / `pyproject.toml`.
4. **Enable incrementally** — start with CPU-bound internal tools, not user-facing services.
5. **Monitor** — track crash rates, latency, and CPU utilization after rollout.

---

### Summary

| Question | Answer |
|----------|--------|
| Is it the default in 3.14? | **No** — opt-in only |
| Does it replace async? | **No** — async I/O still preferred for I/O-bound work |
| Does it replace multiprocessing? | **For pure Python CPU work, yes** — lower overhead, shared memory |
| Are all packages compatible? | **No** — many C extensions lack free-threaded wheels |
| Should I use it in production? | **Only after full test suite passes under `PYTHON_GIL=0`** and dependencies are verified |

**Bottom line**: Free-threaded Python is a powerful tool for CPU-bound pure Python workloads, but it shifts the burden of thread safety entirely onto your code and dependencies. Adopt deliberately, not by default.
