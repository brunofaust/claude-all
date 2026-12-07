# Free-threading (no-GIL) Python — full reference

> Reference page for the `brunofaust-python-style` skill. The main SKILL.md keeps a condensed summary; this file holds the full depth.

## Overview

Free-threading is CPython without the Global Interpreter Lock, defined by [PEP 703](https://peps.python.org/pep-0703/). It lets threads run Python bytecode in parallel on multiple CPU cores instead of serializing them through the GIL.

- **Availability:** experimental free-threaded builds shipped with **Python 3.13**; the feature matures in **Python 3.14**.
- **Skill baseline:** this skill targets **Python 3.12+**. Python 3.12 does **not** have a free-threaded build at all, so free-threading only applies to projects already on 3.13 or 3.14.
- **Not the default:** the standard interpreter still has the GIL. Free-threading is an opt-in build (`--disable-gil`), not a flag you flip in an existing install.

## When to use

Use free-threading when your workload is CPU-bound and genuinely parallel across threads:

- **CPU-bound parallelism** in pure-Python code (image processing, numeric transforms, data parsing) where threads currently sit idle behind the GIL.
- **Many short-lived threads** that each hold the GIL briefly — removing lock contention can improve throughput.
- **Side-by-side coroutines and threads** where you want threads to make progress while the event loop runs, without `run_in_thread` serializing them through the GIL.

Do **not** use it when:

- Your work is I/O-bound (network, database, disk) — async + `run_in_thread` already releases the GIL during blocking calls, so free-threading adds little.
- You rely on C extensions that are not free-threaded compatible — they can crash or corrupt state without the GIL's protection.
- You need maximum portability today — the standard GIL build remains the safest default on 3.12 and on 3.13/3.14 until the ecosystem catches up.

## Pros and cons

| Pros | Cons |
| --- | --- |
| True multi-core parallelism for CPU-bound Python threads | C extensions must be rebuilt/tested for no-GIL; incompatible extensions can segfault or corrupt memory |
| Removes GIL contention in threaded pure-Python code | Free-threaded builds are not available for Python 3.12; 3.13/3.14 only |
| Threads can run in parallel with the asyncio event loop | Smaller ecosystem of free-threaded wheels; some popular packages still ship GIL-only builds |
| Simpler concurrency model than `multiprocessing` (shared memory, no pickling) | Debugging data races is harder; no GIL means fewer accidental serialization guarantees |
| No `run_in_thread` tax for CPU work that can stay in threads | `--disable-gil` interpreter is a separate build; you must manage two interpreter variants |

## How to implement

### 1. Use a free-threaded interpreter

Build CPython with the GIL disabled:

```bash
./configure --disable-gil --prefix=/opt/python/3.14-freethreaded
make -j$(nproc)
make install
```

Or install a pre-built free-threaded Python from your package manager / python-build plugin, then create a virtualenv with it:

```bash
python3.14 -m venv .venv --python /opt/python/3.14-freethreaded/bin/python3.14
source .venv/bin/activate
```

### 2. Run with the GIL disabled at runtime

A free-threaded build defaults to GIL-disabled. You can force the behaviour with the `PYTHON_GIL` environment variable:

```bash
# Explicitly disable the GIL (no-op on a --disable-gil build, required on a standard build that supports it)
PYTHON_GIL=0 python3.14 myapp.py

# Explicitly enable the GIL (useful to compare / fall back)
PYTHON_GIL=1 python3.14 myapp.py
```

### 3. Detect whether the GIL is enabled at runtime

```python
import sys

if not hasattr(sys, "_is_gil_enabled"):
    print("This interpreter does not support free-threading (Python < 3.13 standard build).")
elif not sys._is_gil_enabled():
    print("Running free-threaded (no GIL).")
else:
    print("Running with the GIL enabled.")
```

### 4. Write thread-safe code

Without the GIL, data structures are no longer implicitly serialized. Prefer immutable data and explicit synchronization:

```python
from threading import Lock
from collections.abc import Mapping, Sequence

class Counter:
    def __init__(self) -> None:
        self._value = 0
        self._lock = Lock()

    def increment(self, amount: int = 1) -> int:
        with self._lock:
            self._value += amount
            return self._value

    @property
    def value(self) -> int:
        with self._lock:
            return self._value
```

Prefer `queue.Queue` for producer/consumer handoffs and avoid shared mutable state where possible. Read-only `Mapping`/`Sequence` parameters (the skill's immutable-parameter-type rule) are safe to share across threads without locking.

## How to check dependency compatibility

### Check if the running interpreter is free-threaded

```python
import sysconfig
import sys

print("free-threaded build:", sysconfig.get_config_var("Py_GIL_DISABLED"))
print("GIL enabled at runtime:", sys._is_gil_enabled())
```

`Py_GIL_DISABLED` is truthy (`1`) when the interpreter was built with `--disable-gil`.

### Test dependencies under no-GIL

Create a dedicated no-GIL environment and run your test suite against it:

```bash
python3.14 -m venv .venv-no-gil --python /opt/python/3.14-freethreaded/bin/python3.14
source .venv-no-gil/bin/activate
pip install -r requirements.txt
pytest
```

If a dependency only publishes GIL-only wheels, `pip` will fall back to building from source — which may fail if the C extension assumes the GIL.

### Check for free-threaded wheels

On PyPI, free-threaded wheels carry the `abi3` / `cp314-free-threaded` tag (e.g. `package-1.0.0-cp314-cp314t-manylinux_2_17_x86_64.manylinux2014_x86_64.whl`). The `t` in `cp314t` marks the free-threaded ABI.

```bash
# List whether a package offers a free-threaded wheel
pip index versions package-name
# Then inspect the wheel filename for `cp314t`
```

### C extension modules

If you maintain or vendor C extensions, compile them against the free-threaded headers and test with `PYTHON_GIL=0`. Extensions that rely on the GIL for memory-safety invariants must add their own locking or release the GIL explicitly around blocking calls. A C extension built for the GIL interpreter **must not** be loaded into a free-threaded interpreter — CPython will refuse it at import time unless it is marked free-threaded compatible.

### Adoption guidance for this skill baseline

The skill targets Python 3.12+. Because free-threading requires 3.13+:

- On **3.12**: free-threading is unavailable; stay with async + `run_in_thread` for concurrency.
- On **3.13**: free-threaded builds exist but are experimental; prefer the standard GIL build unless you have a measured CPU-bound thread bottleneck and validated dependencies.
- On **3.14**: free-threading is more mature; adopt per-service after validating your dependency tree under a no-GIL build and running the full test suite with `PYTHON_GIL=0`.

Keep the standard GIL build as the default and roll out free-threading opt-in per service, gated on dependency compatibility and passing no-GIL tests.
