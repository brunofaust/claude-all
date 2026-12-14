# Free-threading — Python 3.14 free-threaded CPython (PEP 703)

> Reference page for the `brunofaust-python-style` skill. The main SKILL.md keeps a condensed summary; this file holds the full depth.
>
> Note: the skill baseline stays **Python 3.12**. Free-threaded Python 3.14 is an optional target to evaluate, not a baseline change. SKILL.md core principle #1 ("Python 3.12+") is unchanged.

## What free-threading is

Standard CPython holds a global interpreter lock (GIL) that lets only one thread execute Python code at a time. PEP 703 adds an experimental free-threaded CPython build, started with `--disable-gil`, that removes the GIL so multiple threads can run Python code in parallel on multiple cores.

The free-threaded interpreter is a separate interpreter build. It runs Python 3.14 code, but threads no longer take turns behind a single lock. Thread-safe code that worked under the GIL because the GIL serialized access can now run with real parallelism — and code that relied on the GIL for accidental atomicity can break.

## When to use free-threading

Consider free-threading when:

- The workload is CPU-bound and parallelizable across cores (data processing, image transforms, numeric computation, parsing large files).
- The code is already thread-safe, or can be made thread-safe with locks and immutable data.
- You are running on Python 3.14 with a free-threaded interpreter and the installed dependencies ship free-threaded wheels.
- You want to drop a process pool in favour of threads for shared-memory, low-overhead parallel work.

Do not use free-threading when:

- The workload is I/O-bound and already served well by asyncio (the async baseline handles concurrency without threads).
- Dependencies include C extensions that depend on GIL semantics and have no free-threaded wheels.
- The code uses module-level mutable globals, shared mutable state without locks, or relies on GIL-guaranteed atomicity.

Free-threading is orthogonal to the skill's async-first baseline: asyncio handles I/O concurrency; free-threading handles CPU parallelism with threads.

## Pros and cons

Pros:

- True multi-core parallelism in Python threads without subprocess overhead or pickling.
- Shared memory between threads — no inter-process communication or serialisation cost.
- Simpler model than multiprocessing for shared state, when the state is properly locked.
- Can replace `asyncio.to_thread()` thread-pool offloading for CPU-bound work in some cases.

Cons:

- Not all dependencies support it yet. C extensions must be rebuilt for the free-threaded ABI.
- Existing code that relied on the GIL for accidental thread safety can corrupt data or crash.
- Lock contention can make free-threaded code slower than single-threaded code for fine-grained shared state.
- Debugging data races is harder than debugging single-threaded code.
- The skill baseline remains Python 3.12, so free-threading is an opt-in evaluation, not a default.

## How to implement free-threading

1. Install a free-threaded CPython 3.14 build (built with `--disable-gil`), for example from python.org or a toolchain that ships `cp314t` interpreters.
2. Create a virtual environment with that interpreter and install dependencies that provide free-threaded wheels (tag `cp314t`).
3. Audit shared mutable state: add `threading.Lock` around shared structures, prefer immutable data, and avoid module-level mutable globals.
4. Replace process-pool CPU offloading with threads where shared memory helps and locking is cheap.
5. Run the test suite under the free-threaded interpreter before enabling it in production.

Example placeholder for a thread-safe cache under free-threading:

```python
import threading
from collections.abc import Mapping


class ThreadSafeCache:
    def __init__(self) -> None:
        self._data: dict[str, object] = {}
        self._lock = threading.Lock()

    def get(self, key: str) -> object | None:
        with self._lock:
            return self._data.get(key)

    def set(self, key: str, value: object) -> None:
        with self._lock:
            self._data[key] = value

    def snapshot(self) -> Mapping[str, object]:
        with self._lock:
            return dict(self._data)
```

Keep shared state minimal and lock granularity coarse enough to be correct, fine enough to keep parallelism useful.

## How to check if dependencies are compatible

### Check whether the interpreter is free-threaded

```python
import sys

print(sys._is_gil_enabled())
```

- `True`: the GIL is enabled (standard build).
- `False`: the GIL is disabled (free-threaded build).

Alternatively set the `PYTHON_GIL` environment variable:

```bash
PYTHON_GIL=0 python -m myapp
PYTHON_GIL=1 python -m myapp
```

`PYTHON_GIL=0` requests a free-threaded build; `PYTHON_GIL=1` requests the GIL. The interpreter honours the request when it supports both modes. On a standard GIL-only build, `PYTHON_GIL=0` fatally crashes the interpreter ("Disabling the GIL is not supported by this build"), so only use it with a confirmed free-threaded interpreter.

### Check wheel tags for free-threaded builds

Free-threaded wheels carry the `cp314t` tag (the `t` marks free-threaded). Inspect a wheel filename:

```
my_package-1.0.0-cp314t-cp314t-manylinux_2_17_x86_64.manylinux2014_x86_64.whl
```

If a dependency only has `cp314` wheels (no `t`), it is built for the GIL-enabled interpreter and may not import or may behave unexpectedly under the free-threaded interpreter. Prefer dependencies that publish `cp314t` wheels, or build from source against the free-threaded interpreter.

### Check C extensions for GIL dependence

C extensions compiled for the GIL-enabled interpreter use the GIL to protect internal state. Under free-threading they must declare PEP 703 compatibility and handle their own locking. Check each dependency:

- Does it publish `cp314t` wheels? If yes, it was built and tested for free-threading.
- Does it use the Python C API in ways that assume the GIL (e.g., PyGILState_STATE without releasing)? If it has no free-threaded wheel, treat it as incompatible until confirmed otherwise.
- Does it hold the GIL across long operations? That serialises work and removes the benefit of free-threading.

Pure-Python dependencies are usually compatible, but review them for accidental reliance on GIL-guaranteed atomicity (e.g., `dict` or `list` mutations assumed atomic without locks).

### Run tests under the free-threaded interpreter

Create a dedicated test environment with the free-threaded interpreter:

```bash
python3.14t -m venv .venv-freethreaded
source .venv-freethreaded/bin/activate
uv sync --frozen
python3.14t -m pytest -q
```

Run the full suite (unit + integration) under the free-threaded interpreter and compare results against the GIL-enabled run. Look for:

- Data corruption in shared structures (dicts, lists, caches).
- Hangs or deadlocks from incorrect locking.
- Crashes in C extensions.
- Slower runtimes from lock contention.

Enable free-threading in a project only after the test suite passes consistently under the free-threaded interpreter and the key dependencies ship `cp314t` wheels.

## Related

- [`async-patterns.md`](async-patterns.md) — async-first baseline and thread-offload through `run_in_thread()`; free-threading is orthogonal to it.
- [`type-hints.md`](type-hints.md) — PEP 695 generics and type aliases on the 3.12 baseline.
