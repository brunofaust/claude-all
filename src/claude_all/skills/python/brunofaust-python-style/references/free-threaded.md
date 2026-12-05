# Free-threaded Python 3.14 (no-GIL)

> Reference page for the `brunofaust-python-style` skill. The main SKILL.md keeps a condensed summary; this file holds the full depth.

Python 3.14 introduces an optional free-threaded build (a.k.a. "no-GIL", PEP 703) that removes the Global Interpreter Lock, letting multiple Python threads run in parallel on multiple CPU cores within a single process. It is an opt-in feature: the baseline for this skill remains Python 3.12+, and free-threaded 3.14 is documented here as an optional opt-in, not as a baseline change.

## What free-threaded Python is

The standard CPython build has a Global Interpreter Lock (GIL) that allows only one thread to execute Python bytecode at a time. The free-threaded build is compiled with `--disable-gil` and removes that lock, so threads can run Python code in parallel on multiple cores.

- **PEP 703** — Making CPython's GIL optional (accepted, shipping in Python 3.14).
- Build flag: `--disable-gil` when compiling CPython from source.
- Free-threaded wheels use the `cp314t` ABI tag (`t` for "free-threaded").
- Runtime check: `sys._is_gil_enabled()` returns `False` on a free-threaded build, `True` on a standard build (3.12, 3.13, or standard 3.14).
- Build-time macro: `Py_GIL_DISABLED` is defined on free-threaded builds.

Free-threaded Python runs in the same interpreter process and shares memory between threads; it is not the same as `concurrent.futures.InterpreterPoolExecutor` (subinterpreters, PEP 734), which gives each interpreter its own GIL and isolated state.

## When to use free-threaded Python

Use it when you have CPU-bound work that is currently serialized by the GIL and you want true parallelism without the overhead of separate processes:

- CPU-bound pure-Python computation (parsing, math, data transformation) spread across many threads.
- Replacing `multiprocessing`/`ProcessPoolExecutor` where shared memory and lower startup overhead matter.
- Workloads that already use threads heavily but are GIL-bound (e.g. many threads doing small CPU tasks).

Do **not** use it just because you can. The default 3.14 build still has the GIL and works fine for async-first, I/O-bound code — this skill's baseline remains 3.12+ with async as the concurrency model.

## Pros and cons

### Pros

- **True parallelism** for CPU-bound threads inside one process — no GIL serialization.
- **Lower overhead than processes**: threads share memory, no pickling of arguments/results needed (unlike `ProcessPoolExecutor`), faster startup than spawning interpreter processes.
- **Simpler shared-state patterns** than multiprocessing: threads share the same address space, so no manager/proxy objects are needed for shared data (though you still need your own locking for mutable shared state).

### Cons

- **Not all C extensions are safe yet.** Extensions that rely on the GIL for internal synchronization, use global state, or assume single-threaded access to C-level data may misbehave, crash, or corrupt data. Only extensions updated for free-threaded CPython are safe.
- **Picklable args only** if you combine free-threading with `InterpreterPoolExecutor` / subinterpreters — plain threads share memory so pickling isn't required there, but subinterpreter communication is.
- **You still need your own thread-safety.** Removing the GIL does not make your code thread-safe: mutable shared state still needs locks, queues, or other synchronization. The GIL was never a substitute for correct concurrency design.
- **Debugging is harder:** race conditions and memory-corruption bugs from unsafe C extensions are non-deterministic and hard to reproduce.
- **Dependency compatibility:** not every package on PyPI ships free-threaded wheels yet; you may need to build from source or wait for `cp314t` wheels.

### Comparison with alternatives

| Approach | True parallelism | Shared memory | Pickling needed | Best for |
|----------|-----------------|---------------|-----------------|----------|
| `threading` (standard build) | No (GIL) | Yes | No | I/O-bound, awaiting |
| `threading` (free-threaded 3.14) | Yes | Yes | No | CPU-bound threads in one process |
| `multiprocessing` / `ProcessPoolExecutor` | Yes | No | Yes | CPU-bound, process isolation |
| `InterpreterPoolExecutor` (3.14+) | Yes | No (isolated) | Yes (subinterpreter comms) | CPU-bound, lighter than processes |
| `run_in_thread` / `asyncio.to_thread` | No (GIL on standard build) | Yes | No | Offloading blocking I/O from async |

## How to implement it

### 1. Use a free-threaded Python 3.14 interpreter

Install or build a free-threaded CPython 3.14:

- **From source:** `./configure --disable-gil && make && make install`
- **Python builds:** `python-build` / `pyenv` with the free-threaded variant (e.g. `3.14.0t` on some distributors)
- **Docker:** official `python:3.14-t` free-threaded image variants where available

Verify at runtime:

```python
import sys

if sys._is_gil_enabled():
    print("Standard build — GIL is enabled")
else:
    print("Free-threaded build — GIL is disabled")
```

Compile-time check (C extensions):

```c
#ifdef Py_GIL_DISABLED
/* free-threaded build */
#else
/* standard build with GIL */
#endif
```

### 2. Install free-threaded dependencies

Free-threaded wheels carry the `cp314t` ABI tag. Install them with pip:

```bash
# Only free-threaded wheels (errors if no cp314t wheel available — no source fallback)
pip install --only-binary :all: --python-version 3.14 --abi cp314t <package>

# Or restrict to the free-threaded platform/abi explicitly
pip install --platform manylinux_2_17_x86_64 --abi cp314t --only-binary :all: <package>
```

If a package has no `cp314t` wheel, pip will try to build from source — that requires a free-threaded Python and a working compiler toolchain.

### 3. Choose your concurrency primitive

On free-threaded 3.14, plain `threading` gives true parallelism for CPU-bound work. For async code, keep using `run_in_thread()` (the skill's single owner of the thread-offload seam) for blocking calls; do not switch to raw `asyncio.to_thread`.

```python
# CPU-bound parallelism on free-threaded 3.14 — threads run in parallel
import threading

def compute(item):
    return expensive_cpu_work(item)

threads = [threading.Thread(target=compute, args=(item,)) for item in items]
for t in threads:
    t.start()
for t in threads:
    t.join()
```

`InterpreterPoolExecutor` (PEP 734, Python 3.14) is an alternative for subinterpreter-based parallelism but is **not** on the 3.12 baseline and requires picklable arguments; prefer `run_in_thread` for the skill's async patterns and reserve `InterpreterPoolExecutor` for cases where interpreter isolation is wanted.

```python
from concurrent.futures import InterpreterPoolExecutor

with InterpreterPoolExecutor() as executor:
    results = list(executor.map(compute, items))
```

## How to check dependency compatibility

### 1. Runtime check — is this interpreter free-threaded?

```python
import sys

gil_enabled = sys._is_gil_enabled()
print(f"GIL enabled: {gil_enabled}")  # False on free-threaded, True otherwise
```

### 2. Check for free-threaded wheels (`cp314t` ABI tag)

Inspect a wheel's filename — free-threaded wheels are tagged `cp314t`:

```
package_name-1.0.0-cp314t-cp314t-manylinux_2_17_x86_64.manylinux2014_x86_64.whl
```

Query PyPI or a local wheelhouse for `cp314t` tags before adopting free-threaded 3.14 in production.

### 3. pip filtering for free-threaded-only installs

To fail fast instead of silently building from source (or installing an incompatible wheel):

```bash
# Require free-threaded wheels only; error if none exist
pip install --only-binary :all: --python-version 3.14 --abi cp314t <package>
```

Combine with `--platform` and `--abi` to target the exact free-threaded ABI:

```bash
pip install --platform manylinux_2_17_x86_64 --abi cp314t --only-binary :all: <package>
```

### 4. C extension caution

Before enabling free-threaded Python in production, audit any C extensions your dependencies use:

- Extensions updated for PEP 703 declare free-threaded compatibility.
- Extensions using global mutable state, or that assume the GIL serializes access to C data, may corrupt state or crash.
- Test thoroughly under concurrency (`pytest -n auto`, thread-stress tests) before enabling free-threaded builds in production.

## Decision for this skill

Keep **Python 3.12+ as the baseline** (unchanged in `prek.toml`, `pyproject.toml`, and SKILL.md core principles). Document free-threaded Python 3.14 here as an **optional opt-in** for teams that need CPU-bound thread parallelism and have verified their dependencies ship `cp314t` wheels. Do not change the hook.py reminder — this reference file is the only addition.
