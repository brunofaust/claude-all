# Free-threaded Python 3.14 (no-GIL)

> Reference page for the `brunofaust-python-style` skill. The main SKILL.md keeps a condensed summary; this file holds the full depth.

## What it is

Free-threaded Python (PEP 703) is a build of CPython 3.14+ without the Global Interpreter Lock (GIL). Threads run in parallel on multiple CPU cores instead of being serialised by the GIL.

- **Build flag:** `--disable-gil` at build time; the interpreter is launched with `python -X gil=0` at runtime.
- **Runtime check:** `sys._is_gil_enabled()` returns `False` when the GIL is disabled, `True` when it is present.
- **Scope:** Python 3.14 and later only. Not available on the 3.12 baseline this skill targets.
- **Opt-in:** It is an opt-in deployment consideration, not the baseline. Projects stay on the GIL-enabled 3.12+ build unless they explicitly opt in.

## When to use it

Use free-threaded Python only when all of the following hold:

- The target runtime is CPython 3.14+.
- The workload is **CPU-bound pure Python** (parsing, math, data transformation) that benefits from true multi-core parallelism.
- Dependencies are verified compatible (see *Dependency compatibility* below).
- The team accepts the maintenance burden of testing under both GIL-enabled and free-threaded builds.

Prefer the default GIL-enabled build for:
- I/O-bound async services (this skill's baseline — async-first with `run_in_thread()`).
- Workloads that depend on C extensions not yet released with free-threaded wheels.

## Pros and cons

| Pros | Cons |
| ---- | ---- |
| True multi-core parallelism for CPU-bound pure Python threads | Not available on Python 3.12 (this skill's baseline) |
| No GIL contention between threads | Some C extensions lack free-threaded wheels; may segfault or misbehave |
| Simpler threading model for CPU-bound parallelism than subprocesses | Requires testing and CI under both GIL-enabled and free-threaded builds |
| Lower overhead than `ProcessPoolExecutor` for shared-memory-friendly work | `sys._is_gil_enabled()` must be checked at runtime where behaviour differs |

## How to implement it

### Install a free-threaded Python with uv

uv discovers and installs free-threaded CPython variants. For Python 3.14, free-threaded interpreters require explicit selection:

```bash
# Install a free-threaded CPython 3.14 interpreter
uv python install 3.14t

# Use it in a project
uv python pin 3.14t
```

The `t` suffix selects the free-threaded variant. The GIL-enabled build remains the default for `uv python install 3.14`.

### Run with the GIL disabled

```bash
# Run a script with the GIL disabled
python -X gil=0 myscript.py

# Or set the environment variable
PYTHON_GIL=0 python myscript.py
```

### Verify the GIL state at runtime

```python
import sys

if not sys._is_gil_enabled():
    # Free-threaded build — threads run in parallel
    ...
else:
    # GIL-enabled build — threads are serialised
    ...
```

## Dependency compatibility

Check that every dependency ships a wheel compatible with the free-threaded interpreter before deploying.

### Wheel tags

Free-threaded CPython 3.14 wheels carry the `t` tag in their filename, e.g. `mypackage-1.0.0-cp314t-cp314t-manylinux_2_17_x86_64.manylinux2014_x86_64.whl`. Pure-Python wheels (`py3-none-any.whl`) and `abi3` wheels work on both GIL-enabled and free-threaded builds.

### Verify with uv

```bash
# Install a free-threaded interpreter and sync into it
uv python install 3.14t
uv venv --python 3.14t
uv sync
```

If a dependency has no free-threaded wheel and no source distribution, `uv sync` reports no matching wheel — that dependency is incompatible with the free-threaded build.

### Manual testing with a --disable-gil build

Build or obtain a CPython 3.14 interpreter compiled with `--disable-gil`, then:

```bash
python -X gil=0 -m pytest tests/
```

Run the full test suite under the free-threaded interpreter. Any failure that does not appear under the GIL-enabled build is a free-threading compatibility issue to fix before opting in.

## Interaction with this skill's async-first / threading rules

Free-threading does **not** change the skill's defaults:

- **Async-first remains the default.** Custom functions are `async def`; blocking/CPU-bound work goes through the owned `run_in_thread()` wrapper.
- **`run_in_thread()` stays the single thread-offload seam.** Raw `ThreadPoolExecutor` and `asyncio.to_thread()` remain banned by the `python-thread-subprocess-guard` hook, even under free-threaded Python.
- **Free-threading is opt-in.** It is a deployment consideration for CPU-bound pure Python, not a reason to de-async functions or switch to thread-based parallelism by default.

### What changes under free-threaded Python

| Concern | GIL-enabled (baseline) | Free-threaded (opt-in) |
| ------- | ---------------------- | ---------------------- |
| Thread parallelism | Serialised by the GIL | True multi-core parallelism |
| `run_in_thread()` for CPU-bound pure Python | Limited benefit (GIL serialises) | Worth reconsidering for CPU-bound pure Python |
| `run_in_thread()` for blocking I/O / C extensions | Still the correct tool | Still the correct tool (C extensions release the GIL) |
| `InterpreterPoolExecutor` (PEP 734, 3.14+) | Not on the 3.12 baseline | Available once the floor is 3.14; for CPU-bound pure Python without shared mutable state |

### Recommendation

Keep async-first as the default for all deployments. Reconsider thread-based parallelism for CPU-bound pure Python **only** after:

1. Confirming the target runtime is CPython 3.14+ free-threaded.
2. Verifying all dependencies are compatible (see *Dependency compatibility*).
3. Measuring that `run_in_thread()` on the free-threaded build outperforms the async-first alternative for the specific workload.

Raw `ThreadPoolExecutor` and `asyncio.to_thread()` remain banned in all cases; use `run_in_thread()` or `InterpreterPoolExecutor` where threads are appropriate.
