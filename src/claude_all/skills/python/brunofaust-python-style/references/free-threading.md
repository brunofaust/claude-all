# Free-threaded Python 3.14 (no-GIL)

> Reference page for the `brunofaust-python-style` skill. The main SKILL.md keeps a condensed summary; this file holds the full depth.

Python 3.14 introduces an experimental **free-threaded** build of CPython (PEP 703): the Global Interpreter Lock is disabled, so threads can run Python code in parallel on multiple cores without a `threading`-level lock serializing them.

This reference covers when to use it, the pros and cons, how to opt in, and how to verify your dependencies are compatible.

## When to Use

Use the free-threaded build only when all of these hold:

- Your project's Python floor is **3.14** (free-threading does not exist in 3.12 or 3.13). This skill's baseline is Python 3.12+, so a move to free-threaded 3.14 is a **baseline change**, not a drop-in toggle.
- You have **CPU-bound Python work** that today goes to `ProcessPoolExecutor` or `InterpreterPoolExecutor` (PEP 734, also 3.14-only) solely to escape the GIL. Free-threading lets plain `threading` / `concurrent.futures.ThreadPoolExecutor` run in parallel instead.
- Your I/O-bound async code offloads blocking calls through `run_in_thread()` (see `references/async-patterns.md`) and you want those threads to use multiple cores without subprocess overhead or pickling.
- You can afford to **validate every dependency** and accept that some C extensions may not yet ship free-threaded builds.

Do NOT switch to free-threaded Python just because it is "new". If your workload is I/O-bound and served well by asyncio + `run_in_thread`, the GIL is not your bottleneck and free-threading buys nothing while adding compatibility risk.

## Pros and Cons

| Pros | Cons |
| --- | --- |
| True multi-core parallelism for CPU-bound Python threads — no GIL serialization. | Experimental in 3.14; not all C extensions ship free-threaded wheels (GIL-built wheels import and run but serialize on the lock). |
| Thread-based concurrency (`ThreadPoolExecutor`, `threading`, `run_in_thread()`) can use multiple cores without `ProcessPoolExecutor` / `InterpreterPoolExecutor` overhead and pickling limits. | Lower per-thread performance than the GIL build — the no-GIL interpreter has more overhead per operation, so single-threaded code can run slower. |
| Simpler sharing of mutable state between threads than subinterpreters (no pickling, no isolated interpreter boundaries). | Subinterpreters and free-threaded builds are orthogonal; mixing them (e.g. `InterpreterPoolExecutor` on a free-threaded interpreter) is supported but adds complexity. |
| Async code stays the default entry point (`uvloop.run()`, `async def main()`); free-threading only changes how `run_in_thread` offloads scales. | Dependency compatibility must be audited per dependency — there is no automatic check, and a wheel holding GIL-dependent C state can crash or deadlock across threads. |

## How to Implement

### 1. Confirm the baseline is 3.14

Free-threaded CPython is a separate interpreter build shipped alongside the regular 3.14 build (the `3.14t` variant). You need Python 3.14t. Set the project floor to 3.14:

- `pyproject.toml`: `requires-python = ">=3.14"`
- `ruff`: `target-version = "py314"`
- `mypy`: `python_version = "3.14"`
- prek `language_version` pin on every AST-parsing hook (bandit, vulture, interrogate, local AST checkers) to `3.14`, because an older resolved interpreter skips modern-syntax files and still exits 0 ("the vacuous PASS" — see `references/enforcement.md`).

### 2. Install the free-threaded interpreter

With `uv`:

```bash
uv python install 3.14t
uv python pin 3.14t
```

The `t` suffix selects the free-threaded build. Verify:

```bash
python -c "import sys; print(sys._is_freethreaded())"
# True
```

### 3. Keep async as the entry point

This skill's conventions do not change: Lambda handlers and entry points stay `uvloop.run(main(event))` with all logic in `async def main()`. Free-threading affects only thread-offloaded blocking work (`run_in_thread()`), not the async event loop. Do not replace `asyncio`/`TaskGroup` with raw threads just because threads can now parallelize.

### 4. Use threads for CPU-bound offload only where it helps

Under free-threading, `run_in_thread()` (thread-pool offload for Polars/DeltaTable/file I/O) runs in parallel across cores. Keep using `run_in_thread()` — never raw `asyncio.to_thread()` (banned by the no-asyncio-to-thread prek guard) — and size the pool from settings. CPU-bound pure-Python parsing that previously needed `ProcessPoolExecutor` can now use `ThreadPoolExecutor` via `run_in_thread()`, avoiding pickling.

## How to Check Dependency Compatibility

Free-threaded 3.14 can import GIL-built wheels, but those wheels run with the GIL re-enabled for that extension, and any C extension holding global state may misbehave across threads. Audit every dependency:

### 1. Check for a free-threaded build

`pip`/`uv` tags free-threaded wheels `cp314t`. A dependency is free-threaded-compatible when it ships a `cp314t` wheel (or a pure-Python wheel, which works on any build).

```bash
uv pip list --format=columns
# inspect wheel build tags for cp314t, or:
uv tree  # inspect resolved distributions
```

There is no single command that guarantees compatibility. Confirm per package:

- Check the project's PyPI page / release notes for "free-threaded", "3.14t", or "no-GIL" support.
- Pure-Python packages are safe.
- C-extension packages need a `cp314t` wheel or a source build against the free-threaded interpreter.

### 2. Test under the free-threaded interpreter

Run the project's test suite against `3.14t`:

```bash
uv run --python 3.14t pytest
```

Watch for crashes (segfaults), deadlocks, or intermittent failures in C-extension-heavy code (Polars, DeltaTable, xxhash, orjson, aiobotocore/botocore, cryptography). These are the signs a dependency is not free-thread-safe.

### 3. Use `sys._is_freethreaded()` in code (defensive, sparingly)

```python
import sys

if sys._is_freethreaded():
    # Thread-based parallelism is available; tune pool sizes up.
    ...
else:
    # GIL build; keep single-threaded assumptions.
    ...
```

Do not gate business logic on this. It is only for tuning (e.g. thread-pool sizing), never for correctness.

### 4. Pin and lock

Record the interpreter in `uv.lock` and CI so the free-threaded build is reproducible. Do not mix a free-threaded interpreter with a lockfile resolved for the GIL build — re-resolve with `3.14t` active.

## Related

- [`references/async-patterns.md`](async-patterns.md) — `run_in_thread()`, `InterpreterPoolExecutor` (PEP 734, 3.14-only subinterpreters), semaphore + TaskGroup.
- [`references/enforcement.md`](enforcement.md) — prek hook wiring, the vacuous PASS, and `language_version` pins.
