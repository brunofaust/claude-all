# Free-threaded Python 3.14 — full reference

> Reference page for the `brunofaust-python-style` skill. The main SKILL.md keeps a condensed summary; this file holds the full depth.

## Overview

**Free-threaded Python** (also called "no-GIL" Python) is the CPython build released with Python 3.14 (PEP 703) that runs without the Global Interpreter Lock, letting multiple threads execute Python bytecode in parallel within a single process.

**This is a 3.14-only feature.** The skill baseline is Python 3.12+ (ruff `target-version = "py312"`, mypy `python_version = 3.12`), so free-threading is **not available on the 3.12 baseline** and is **forward-looking** — adopt it only once the project's floor moves to 3.14. Until then, keep using `run_in_thread()` / `ThreadPoolExecutor` for offloading blocking work, as documented in `references/async-patterns.md`.

Free-threading is opt-in: you must install and run a **free-threaded build** of CPython 3.14 (the wheel is tagged `cp314t`, the free-threaded interpreter is usually available as `python3.14t`). Code written for the regular 3.14 interpreter runs unchanged on a free-threaded build, but the GIL removal only takes effect under that build.

## When to Use

Use free-threading when:

- The workload is **CPU-bound pure Python** that would benefit from true multi-core parallelism inside one process (parsing, math, data transformation, serialization).
- You want **thread-level parallelism without the memory and startup cost of separate processes** (`ProcessPoolExecutor` / `InterpreterPoolExecutor`).
- You are already on Python 3.14+ and can require the free-threaded build in development, CI, and production.
- Dependencies (especially C extensions) are verified compatible with the free-threaded build.

Do **not** use free-threading when:

- You are on the 3.12 baseline — free-threading is unavailable there.
- The workload is I/O-bound (network, disk, database) — async + `run_in_thread()` is already the right tool; free-threading adds complexity for no gain.
- You rely on C extensions that are not yet free-threaded-compatible (they may fall back to the GIL or crash).
- You need shared mutable state across threads without locking — free-threading removes the GIL but does **not** make data structures thread-safe; you still need locks/queues for shared mutable state.

## Pros and Cons

### Pros

| Advantage | Explanation |
|-----------|-------------|
| True multi-core parallelism in threads | Multiple Python threads run bytecode in parallel on different cores; no single GIL bottleneck. |
| Lower overhead than processes | No pickle serialization, no separate interpreter memory space, faster thread startup than `ProcessPoolExecutor`. |
| Simpler concurrency model than multiprocessing | Threads share memory naturally; no manager/queue plumbing for shared state. |
| Compatible with regular 3.14 code | Existing single-threaded and async code runs unchanged; free-threading is opt-in per interpreter build. |

### Cons / Risks

| Risk | Explanation |
|------|-------------|
| 3.14-only, not on the 3.12 baseline | Cannot adopt until the project floor moves to 3.14; requires a separate free-threaded interpreter build. |
| Dependency compatibility | C extensions must be rebuilt/released as free-threaded-compatible wheels (`cp314t` / `abi3t`); extensions using global state may misbehave. |
| Thread-safety is still your job | Removing the GIL does not make Python objects thread-safe; shared mutable state still needs locks, queues, or immutable data. |
| Debugging complexity | Race conditions that never surfaced under the GIL can appear; tools (sanitizers, thread-safety checkers) are less mature than for the GIL build. |
| Deployment surface | You must build/test/deploy the free-threaded interpreter (`python3.14t`) and pin it in CI and production, alongside the regular build. |

## How to Implement

### 1. Confirm you are on Python 3.14+

```python
import sys

if sys.version_info < (3, 14):
    raise RuntimeError("Free-threaded Python requires Python 3.14+")
```

### 2. Check whether the GIL is disabled

```python
import sys

# True when running under a free-threaded build (GIL disabled)
if not sys._is_gil_enabled():
    print("Running free-threaded (no GIL)")
else:
    print("Running with the GIL enabled")
```

`sys._is_gil_enabled()` is available on Python 3.14+ and returns `False` on a free-threaded build.

### 3. Use threads for CPU-bound work (replacing run_in_thread where appropriate)

On the free-threaded build, CPU-bound pure-Python work can run in parallel threads without the GIL serializing it:

```python
from concurrent.futures import ThreadPoolExecutor
from typing import Sequence


def process_chunk(chunk: list[float]) -> float:
    """CPU-bound pure-Python computation."""
    return sum(x * x for x in chunk)


def process_all(data: Sequence[Sequence[float]]) -> list[float]:
    with ThreadPoolExecutor() as executor:
        return list(executor.map(process_chunk, data))
```

**Prefer `run_in_thread()` (from `references/async-patterns.md`) for blocking I/O and C-extension work**, and use free-threaded `ThreadPoolExecutor` only for CPU-bound pure-Python work where true parallelism helps.

### 4. Keep shared mutable state thread-safe

Free-threading removes the GIL but does not make containers thread-safe:

```python
import threading
from collections.abc import Sequence


class Counter:
    def __init__(self) -> None:
        self._value = 0
        self._lock = threading.Lock()

    def increment(self, amount: int = 1) -> int:
        with self._lock:
            self._value += amount
            return self._value
```

Prefer immutable data (`frozen` Pydantic models, `types.MappingProxyType`, tuples) and message-passing over shared mutable state to avoid locks entirely.

### 5. Pin the free-threaded interpreter in tooling

In CI and production, use the free-threaded interpreter explicitly and pin it:

```toml
# pyproject.toml (example, illustrative only)
[tool.uv]
python = "3.14t"   # free-threaded build when available via uv
```

Install dependencies into the free-threaded environment and test under it before deploying.

## Checking Dependency Compatibility

Free-threading only works correctly if your dependencies (especially C extensions) are free-threaded-compatible. Check each dependency before adopting.

### 1. Check the wheel tag

Free-threaded-compatible wheels carry the `cp314t` tag (or the stable ABI `abi3t`):

```bash
# Inspect a built wheel's tag
python3.14t -m pip download <package> --no-deps --dest ./wheels
unzip -p ./wheels/<package>-*.whl <package>/dist-info/METADATA | head
```

Look for `cp314` / `cp314t` in the wheel filename, or `abi3t` for stable-ABI free-threaded wheels. A wheel tagged only `cp312`, `cp313`, or `abi3` (without `t`) is **not** free-threaded-compatible and will run under the GIL (or fail to import) on a free-threaded build.

### 2. Check at runtime whether the GIL is enabled

```python
import sys

print("GIL enabled:", sys._is_gil_enabled())
# False -> free-threaded build; dependencies must be free-threaded-compatible
```

### 3. Test imports of C extensions under the free-threaded build

Create a smoke test that imports every C extension you rely on and exercises it:

```python
import importlib

EXTENSIONS = ["orjson", "polars", "xxhash"]


def smoke_test_extensions() -> None:
    for name in EXTENSIONS:
        module = importlib.import_module(name)
        # Exercise a real call, not just an import
        ...
```

Run this under `python3.14t`. If an extension crashes, deadlocks, or silently serializes under the GIL, it is not yet safe for free-threading.

### 4. Check the project's dependency statements

Many libraries document free-threaded support in their README / release notes. Prefer libraries that explicitly state "free-threaded compatible" or ship `cp314t` wheels. When a dependency lacks support:

- Pin it to a version that works, or
- Keep it off the free-threaded path (run it under the regular GIL build), or
- Contribute upstream / find an alternative.

### 5. Run the full test suite under the free-threaded build

Before enabling free-threading in production, run your unit, integration, and e2e tests under `python3.14t` with concurrency (`pytest -n auto`) to surface race conditions that the GIL previously masked.

## Decision Summary

| Question | Answer |
|----------|--------|
| Is free-threading available on the 3.12 baseline? | **No** — Python 3.14 only; forward-looking, not yet adopted. |
| How do I detect a free-threaded build? | `sys._is_gil_enabled()` returns `False`. |
| What interpreter build do I need? | The free-threaded CPython 3.14 build (wheel tag `cp314t`, often `python3.14t`). |
| Do I rewrite my async code? | **No** — async stays the default; free-threading is opt-in and complements async for CPU-bound pure-Python work. |
| Are my dependencies safe? | Verify `cp314t`/`abi3t` wheels, test imports under `python3.14t`, and run the suite with concurrency. |

## Related

- [`references/async-patterns.md`](async-patterns.md) — `run_in_thread()`, `ThreadPoolExecutor`, `InterpreterPoolExecutor` (3.14-only), and when to use each.
- [`references/type-hints.md`](type-hints.md) — PEP 695 generics and the 3.12 vs 3.14 feature split.
