# Free-threading in Python 3.14

> Reference page for the `brunofaust-python-style` skill. The main SKILL.md keeps a condensed summary; this file holds the full depth.

Python 3.14 introduces an optional free-threaded build of CPython (PEP 703), where the global interpreter lock (GIL) is disabled, allowing threads to run in parallel on multiple CPU cores. This reference covers when to use it, its pros and cons, how to enable it, how to write compatible application code, and how to verify dependency compatibility.

The skill's recommended baseline remains Python 3.12. Free-threading is an **opt-in** topic for projects that already run a free-threaded build; it does not change the prek `language_version` pin, the ruff `target-version`, or the mypy `python_version`.

## When to use free-threading

Use free-threading when:

- The application is CPU-bound and spends significant time in pure-Python computation that can be parallelised across threads.
- The workload already uses threads for concurrency and would benefit from true parallelism instead of the GIL serialising CPU work.
- You are migrating from multiprocessing or `InterpreterPoolExecutor` to a shared-memory threading model and want lower overhead.
- The project runs on Python 3.14+ and can require the free-threaded interpreter (`python3.14t` or a `--disable-gil` build) as a deployment baseline.

Do **not** use free-threading when:

- The application is I/O-bound (async I/O already handles concurrency efficiently without free-threading).
- Dependencies rely on C extensions that assume the GIL for correctness (reference counting, global state, non-thread-safe C APIs).
- The project must run on Python 3.12 or 3.13, where free-threaded builds are not available.
- You need a drop-in replacement for the GIL without auditing thread safety — free-threading removes the lock but does not make code thread-safe by itself.

## Pros and cons

### Pros

- True parallelism for CPU-bound Python code using threads, without the overhead of separate processes.
- Shared memory between threads — no pickling or serialisation cost for shared objects, unlike `ProcessPoolExecutor` or `InterpreterPoolExecutor`.
- Simpler concurrency model than multiprocessing for workloads that already use threading.

### Cons

- Not available on Python 3.12 or 3.13; requires Python 3.14 free-threaded build.
- C extensions must be rebuilt for the free-threaded ABI (`cp314t` wheel tag); extensions built for the GIL-enabled interpreter may crash or corrupt data under free-threading.
- Existing code is not automatically thread-safe — removing the GIL exposes races that were previously masked by the lock.
- Debugging data races and thread-safety issues is harder than debugging single-threaded or async code.
- The free-threaded interpreter and its ecosystem are newer; some tools and libraries may have immature support.

## How to implement it

Implementing free-threading has two parts: enabling the free-threaded interpreter, and writing application code that is compatible with it.

### Enabling the free-threaded interpreter

Use one of these approaches:

**Option 1 — Python 3.14t (free-threaded build)**

Install the `python3.14t` interpreter (the free-threaded CPython build distributed by python.org or via `uv`/`pyenv`), then run your application with it:

```bash
python3.14t -m myapp
```

**Option 2 --disable-gil build**

Build CPython from source with `--disable-gil`:

```bash
./configure --disable-gil --prefix=/opt/python3.14t
make -j$(nproc)
make install
```

**Option 3 — PYTHON_GIL=0**

On a free-threaded build, the GIL can be disabled at runtime with the environment variable:

```bash
PYTHON_GIL=0 python3.14t -m myapp
```

Check whether the GIL is enabled at runtime:

```python
import sys

print(sys._is_gil_enabled())  # False on free-threaded build with GIL disabled
```

### Writing free-threaded compatible code

1. **Audit shared mutable state.** The GIL previously serialised access to Python objects. Without it, concurrent threads can observe partially updated data. Protect shared mutable state with `threading.Lock`, `threading.RLock`, or use immutable data structures.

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

2. **Prefer immutable types for shared data.** Use `Mapping`, `Sequence`, `frozenset`, tuples, and frozen Pydantic models for data read by multiple threads without mutation.

3. **Avoid module-level mutable globals.** Module-level mutable dicts and lists are shared across all threads and are a common source of races. Pass state explicitly or encapsulate it in a class with locks.

4. **Use thread-safe collections where appropriate.** `queue.Queue` is thread-safe; plain `list` and `dict` are not safe for concurrent mutation.

5. **Test under free-threading.** Run the test suite with `python3.14t` and `PYTHON_GIL=0` to surface races that do not appear under the GIL-enabled interpreter.

6. **Keep async for I/O.** Free-threading parallelises CPU work; async I/O remains the right tool for network and disk-bound operations. Do not replace `async def`/await with threads for I/O-bound work.

## How to check dependency compatibility

Use mechanical verification only. Do not maintain a per-dependency compatibility matrix — wheel availability changes frequently and this environment has no network to ground current upstream data.

### 1. Check for free-threaded wheel tags

Free-threaded CPython 3.14 wheels use the `cp314t` ABI tag (e.g. `mypackage-1.0.0-cp314t-cp314t-manylinux_2_17_x86_64.manylinux2014_x86_64.whl`). Check a package's files on PyPI for `cp314t` in the wheel filename.

### 2. Check the PyPI Free-threaded classifier

Projects that publish free-threaded wheels use the Trove classifier:

```
Programming Language :: Python :: 3.14
Programming Language :: Python :: 3.14 :: Free-threaded
```

Look for the `Free-threaded` sub-classifier on a project's PyPI page.

### 3. Verify at runtime with importlib.metadata / packaging

Inspect installed distributions to confirm they are free-threaded builds:

```python
import importlib.metadata

for dist in importlib.metadata.distributions():
    print(dist.metadata["Name"], dist.version)
```

Use the `packaging` library to parse wheel tags and confirm the ABI tag is `cp314t`:

```python
from packaging.tags import sys_tags

for tag in sys_tags():
    print(tag)
```

Look for `cp314t` in the ABI portion of the tags.

### 4. Run the test suite under python3.14t

The strongest verification is to run the project's full test suite with the free-threaded interpreter:

```bash
python3.14t -m pytest tests/
```

Run with `PYTHON_GIL=0` to force the GIL off even on a build that defaults to having it enabled:

```bash
PYTHON_GIL=0 python3.14t -m pytest tests/
```

If tests fail or hang under free-threading but pass under the GIL-enabled build, a dependency or the application code has a thread-safety issue that the GIL was masking.

## 3.12-baseline caveat

The skill's baseline remains **Python 3.12**. Free-threaded CPython is available only from Python 3.14, so:

- The prek `language_version` pin stays at 3.12.
- The ruff `target-version` stays at `py312`.
- The mypy `python_version` stays at `3.12`.
- `InterpreterPoolExecutor` (PEP 734) is **not available on the 3.12 baseline** — see [`async-patterns.md`](async-patterns.md) for the 3.12-compatible alternative (`ProcessPoolExecutor`).

This reference documents free-threading for projects that already run a free-threaded Python 3.14 build. It does not change the skill's recommended Python baseline, and nothing in this skill requires free-threading.

## See also

- [`async-patterns.md`](async-patterns.md) — `InterpreterPoolExecutor`, `run_in_thread`, and the GIL caveat for C extensions under free-threading.
- [`pyproject-toml.md`](pyproject-toml.md) — pyproject.toml bootstrap and ruff/mypy configuration (3.12 baseline targets unchanged).
