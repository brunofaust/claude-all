# Free-threaded Python 3.14 (no-GIL) — full reference

> Reference page for the `brunofaust-python-style` skill. The main SKILL.md keeps a condensed summary; this file holds the full depth.

Python 3.14 ships an optional **free-threaded** build that disables the Global Interpreter Lock (GIL), letting multiple Python threads run Python bytecode in parallel. This reference covers when to use it, its pros and cons, how to implement code for it, and how to check dependency compatibility.

## When to Use

**Use free-threaded Python when:**

- Your workload is CPU-bound and threads are blocked on computation, not I/O.
- You want true parallelism across multiple cores without `multiprocessing` overhead (no pickle serialization, shared memory).
- You already structure work as threads rather than processes.
- You control the dependency stack and can verify every wheel is free-threaded compatible.

**Do not use free-threaded Python when:**

- Your workload is I/O-bound — asyncio already handles that, and threads add complexity without benefit.
- You rely on C extensions that are not free-threaded compatible.
- You need maximum portability across Python versions and distributions that may not ship a free-threaded build.
- Your team cannot audit and pin dependency wheels for free-threaded compatibility.

## Pros and Cons

### Pros

- **True multi-core parallelism** for CPU-bound work inside a single process.
- **No serialization cost** — threads share memory directly, unlike `multiprocessing` which pickles data between processes.
- **Simpler concurrency model** than managing process pools and IPC.
- **Asyncio interoperability** — free-threaded builds still run asyncio normally; threads complement rather than replace the event loop.

### Cons

- **Not all dependencies support it** — C extensions must be rebuilt for the free-threaded ABI (`cp314t`), and pure-Python wheels may still have thread-safety bugs.
- **Reference counting becomes atomic** — every object's refcount updates are atomic operations, adding per-object overhead that can slow single-threaded code.
- **Thread-safety bugs surface** — code that accidentally relied on the GIL for atomicity may break silently or crash.
- **Smaller ecosystem** — fewer prebuilt free-threaded wheels are available than for the standard GIL build.
- **Debugging is harder** — race conditions and crashes are non-deterministic.

## How to Implement

### 1. Use a free-threaded interpreter

Install the free-threaded build of Python 3.14. With `uv`:

```bash
uv python install 3.14t --preview
uv run --python 3.14t myapp/main.py
```

The `t` suffix (`3.14t`) selects the free-threaded build.

### 2. Write thread-safe Python code

- Avoid shared mutable state between threads; prefer message passing or immutable data.
- Use `threading.Lock` or other primitives when sharing mutable state.
- Do not rely on the GIL to make operations atomic (e.g., `dict` updates, list appends).
- Prefer `queue.Queue` for producer/consumer patterns between threads.
- Keep asyncio on the main event loop; offload blocking work with `run_in_thread()` (one owned thread pool) rather than ad-hoc `asyncio.to_thread()`.

### 3. Compile C extensions for free-threaded ABI

C extensions must be rebuilt against the free-threaded Python ABI. A free-threaded wheel carries the `cp314t` tag; a standard wheel carries `cp314` or `abi3`.

```bash
# Build a free-threaded wheel locally
uv build --python 3.14t
```

## How to Check Dependency Compatibility

### 1. Check if the running interpreter is free-threaded

```python
import sys

if sys._is_gil_enabled():
    print("Running with the GIL enabled")
else:
    print("Running free-threaded (no GIL)")
```

`sys._is_gil_enabled()` returns `True` on a standard GIL build and `False` on a free-threaded build. It is available on Python 3.13+ free-threaded builds and all 3.14 builds.

### 2. Inspect wheel tags

Wheel tags are encoded in the wheel filename itself:

```
mypackage-1.0.0-cp314t-abi3-linux_x86_64.whl   # free-threaded compatible (cp314t)
mypackage-1.0.0-cp314-abi3-linux_x86_64.whl    # GIL build only (cp314)
mypackage-1.0.0-py3-none-any.whl               # pure Python (usually safe, not guaranteed thread-safe)
```

`cp314t` in the filename means the wheel is built for the free-threaded ABI. `cp314` or `abi3` means the standard GIL build. `py3-none-any` is pure Python.

Inspect a downloaded wheel's WHEEL metadata for its tags:

```bash
unzip -p mypackage-1.0.0-cp314t-abi3-linux_x86_64.whl *.dist-info/WHEEL | grep '^Tag:'
```

### 3. Run dependency compatibility checks

```bash
# With uv (preferred)
uv pip check

# With pip
pip check
```

These verify installed package metadata consistency but do not guarantee free-threaded compatibility — combine them with wheel-tag inspection and runtime testing.

### 4. Run a free-threaded smoke test

Exercise the application under the free-threaded interpreter with concurrent load:

```bash
uv run --python 3.14t -m pytest tests/ -n auto
```

Run with multiple threads/workers to surface race conditions that the GIL previously masked. Pay attention to:

- Shared caches and global mutable state.
- Lazy initialization that is not thread-safe.
- C extensions that crash under concurrent access.

### 5. Pin free-threaded-compatible versions

In `pyproject.toml`, prefer wheels tagged for free-threaded builds when available:

```toml
[tool.uv]
# Prefer free-threaded compatible wheels when installing for 3.14t
python-prefer-binary = "only"
```

Then freeze the resolved set so CI installs the same free-threaded-compatible wheels:

```bash
uv pip compile --python 3.14t pyproject.toml -o requirements.lock
uv pip sync --python 3.14t requirements.lock
```

## Decision Summary

| Situation | Recommendation |
|-----------|----------------|
| CPU-bound work, controlled deps, team can audit wheels | Adopt free-threaded 3.14 |
| I/O-bound async code | Stay on GIL build; asyncio is sufficient |
| Uncontrolled / third-party C extensions | Stay on GIL build until vendors ship free-threaded wheels |
| Maximum portability | Stay on GIL build |
| Already using multiprocessing for CPU parallelism | Evaluate free-threaded threads as a lighter alternative |

Keep the project on the 3.12+ baseline in `prek.toml`, `pyproject.toml`, and SKILL.md core principles. Free-threaded Python 3.14 is an opt-in runtime choice, not a baseline change.
