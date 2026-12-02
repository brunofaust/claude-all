# Free-threading — Python 3.14 free-threaded build

> Reference page for the `brunofaust-python-style` skill. The main SKILL.md keeps a condensed summary; this file holds the full depth.

## What free-threading is

Python 3.14 ships an experimental free-threaded build (`--disable-gil`) in which the global interpreter lock (GIL) can be disabled, letting multiple Python threads run Python code in parallel within one process. It is a separate build/interpreter flag, not a language change, and your code does not need to be rewritten to run under it — but you should only turn it on when you understand the trade-offs.

This skill's baseline stays on Python 3.12+ (see SKILL.md core principles). Free-threading is a **complement** to the skill's async-first, no-blocking-calls rules, not a replacement: keep async `async def` for I/O-bound work and use free-threading only for genuine CPU-bound parallelism that async cannot exploit.

## When to use free-threading

Use it when a workload is genuinely **CPU-bound and parallelisable** — for example:

- Parallel data transformation, normalization, or aggregation across independent chunks (e.g. a batch of `myapp` records being enriched).
- CPU-heavy image, audio, or document processing where each item is independent.
- Offloading a bounded set of CPU-bound tasks to a thread pool alongside async I/O so neither starves the other.

Do **not** use it for:

- I/O-bound work (HTTP calls, DB queries, S3 reads/writes) — the skill's async patterns + `run_in_thread()` already handle this; free-threading adds complexity for no gain there.
- Workloads that share mutable state — free-threading removes the GIL's incidental protection, so shared mutable state becomes a real race-condition hazard.
- Code that already runs well under the async event loop — prefer the async-first baseline unless profiling shows a CPU bottleneck.

## Pros and cons

| Pros | Cons |
| --- | --- |
| True parallelism for CPU-bound Python code — multiple threads execute Python bytecode simultaneously. | The free-threaded build is experimental in 3.14; behaviour and tooling support are still maturing. |
| Can use a thread pool for CPU-bound work instead of serializing it behind the event loop. | Removes the GIL's incidental protection of shared mutable state — race conditions become possible. |
| Lets async I/O and CPU-bound offload run side by side without one blocking the other. | Not all C extensions / dependencies are free-threaded compatible; some may crash or deadlock. |
| No code rewrite required to run — existing single-threaded code still works under the free-threaded interpreter. | Debugging is harder (data races, non-determinism); you need thread-sanitizer-style tooling and careful review. |

Position it as **CPU-bound offload alongside async I/O**: async for network/disk, free-threaded threads for pure computation, joined at clean boundaries.

## How to implement it

### 1. Use the free-threaded interpreter

Install Python 3.14 built with `--disable-gil` (the free-threaded build). Verify at runtime:

```python
import sys


def is_free_threaded() -> bool:
    """Return True when running under a free-threaded (GIL-disabled) interpreter."""
    return hasattr(sys, "_is_gil_enabled") and not sys._is_gil_enabled()


if is_free_threaded():
    # Safe to parallelise CPU-bound work across threads here.
    ...
else:
    # Fall back to async or a single-threaded path.
    ...
```

### 2. Keep async for I/O, threads for CPU-bound work

Keep every custom function `async def` (skill baseline). Use free-threaded threads only for the CPU-bound portion, then `await` the result back into the async flow:

```python
from collections.abc import Sequence
import asyncio

from myapp.core.thread_pool import run_in_thread


async def process_batch(items: Sequence[dict[str, object]]) -> Sequence[dict[str, object]]:
    """Process a batch: async I/O around, CPU-bound transform in threads."""
    # Async I/O: fetch, validate, persist.
    validated = await validate_items(items)

    # CPU-bound: parallel transform across free threads (only under free-threading).
    # Offload each transform through run_in_thread() — the skill's single seam
    # for blocking/CPU-bound work — then gather the results.
    if is_free_threaded():
        results = await asyncio.gather(*(run_in_thread(transform_item, i) for i in validated))
    else:
        results = [transform_item(i) for i in validated]

    return results


def transform_item(item: dict[str, object]) -> dict[str, object]:
    """Pure CPU-bound transform — no I/O, no shared mutable state."""
    ...
```

### 3. Avoid shared mutable state

Free-threading removes the GIL's incidental protection of shared mutable state. Prefer:

- Pure functions that take input and return output with no shared state.
- Immutable data passed between threads.
- Thread-safe primitives (`queue.Queue`, `threading.Lock`) only when sharing is unavoidable, and document why.

Never rely on the GIL to make a mutation "atomic enough" — that assumption is gone under free-threading.

## How to check dependency compatibility

Before enabling free-threading, verify every dependency you import works under the free-threaded build:

1. **Check the interpreter flag.** Confirm `sys._is_gil_enabled()` is `False` in your target environment before assuming free-threading is active.
2. **Audit C extensions.** Any dependency with C extensions (native modules) must be built and tested against the free-threaded interpreter. A wheel built for the GIL build may crash or deadlock under `--disable-gil`.
3. **Test under the free-threaded build.** Run your full test suite (unit + integration) under the free-threaded interpreter with `pytest-xdist` concurrency to surface data races that the GIL previously masked.
4. **Check each dependency's stated support.** Look for explicit free-threaded / `--disable-gil` support in the dependency's docs or release notes; absence of a statement means assume incompatible until proven otherwise.
5. **Pin to versions with known support.** Only upgrade to dependency versions you have verified under free-threading; treat an unverified upgrade as a blocking change.

Do not name specific packages in this guidance — check each dependency your project imports individually against its own documentation.

## Relationship to this skill's rules

Free-threading complements — never replaces — the skill's core rules:

- **Async first.** Custom functions remain `async def`; I/O-bound work stays async.
- **No blocking calls in async.** Keep using `run_in_thread()` (owned thread pool) for blocking calls; free-threading is an additional option for CPU-bound work, not a reason to call sync code inline in `async def`.
- **No shared mutable state.** Becomes *more* important under free-threading, not less.

If profiling does not show a CPU-bound bottleneck, stay on the 3.12+ async baseline.
