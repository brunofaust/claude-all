# Free-threading in Python 3.14 (PEP 703 / no-GIL)

> Reference page for the `brunofaust-python-style` skill. The main SKILL.md keeps a condensed summary; this file holds the full depth.

Python 3.14 offers a free-threaded build of CPython (PEP 703) that runs without the Global Interpreter Lock, so multiple threads can execute Python bytecode in parallel. This reference covers when to use it, the trade-offs, how to enable it, and how to check whether dependencies are compatible with a free-threaded build.

This is an **opt-in** topic. The skill's baseline stays Python 3.12 (the `py312` target in `references/pyproject-toml.md` and the prek `language_version` pin are unchanged). Use this file only for projects that already run a free-threaded build.

## When to use free-threading

Free-threading is worth considering when:

- **CPU-bound Python work** dominates and you currently reach for `multiprocessing` or `InterpreterPoolExecutor` to escape the GIL. Threads share memory and avoid pickling overhead, which can simplify state sharing.
- **You run many I/O-bound threads** that spend most of their time waiting, and you want the simplicity of threads without GIL contention serializing the wake-up paths.
- **You need true parallelism within a single process** and cannot afford the memory cost or startup time of multiple processes.

Do **not** reach for free-threading just because it exists. Asyncio (`async def`, `TaskGroup`, semaphores) remains the default concurrency model for I/O in this skill → [`async-patterns.md`](async-patterns.md). Free-threading is a replacement for process-based parallelism, not for asyncio.

## Pros and cons

**Pros**

- True parallel execution of Python bytecode across threads in one process.
- Threads share memory natively — no pickling of arguments or results (unlike `ProcessPoolExecutor`/`InterpreterPoolExecutor`).
- Lower memory footprint and faster startup than multiple processes.
- Simpler code for shared-state scenarios (a shared in-memory cache, a connection pool) than message-passing between processes.

**Cons**

- **Not every C extension is safe.** Extensions that assume the GIL protects internal mutable state can corrupt data or segfault when run free-threaded.
- You must audit your own code for thread safety: shared mutable state, non-atomic reads-modifies-writes, and GIL-relied-on idioms become data races.
- Debugging races and deadlocks is harder than debugging single-threaded or async code.
- A free-threaded interpreter needs a free-threaded build of every C extension it loads; a wheel built for the GIL build (`cp314`) will not load on a free-threaded interpreter (`cp314t`).

## How to implement it

Three distinct layers. Decide which layer you are changing before acting.

### 1. Run under a free-threaded interpreter

Use a free-threaded CPython 3.14 build. How you get it depends on how you install Python:

- **Build CPython from source** with `./configure --disable-gil --prefix ...` then `make` and `make install`. The resulting interpreter is free-threaded by default.
- **Install a prebuilt free-threaded Python** (for example via `python-build-standalone` or your package manager's `python3.14t` variant) if available for your platform.

Once you have the interpreter, free-threading is on by default. You can force a single run back onto the GIL with:

```bash
PYTHON_GIL=1 python3.14t myapp/main.py
python3.14t -X gil=1 myapp/main.py
```

### 2. Write thread-safe application code

Free-threading does not make your code thread-safe by default. Review shared state:

- Protect read-modify-write sequences on shared objects with `threading.Lock` / `threading.RLock`.
- Prefer immutable data and thread-safe collections (`queue.Queue`) over ad-hoc shared mutable dicts/lists.
- Do not assume the GIL makes a compound operation atomic — it no longer does.
- Audit `global` and module-level mutable state, caches, and singletons for cross-thread access.

This skill already keeps async I/O as the default and threads only for offloading blocking work (`run_in_thread`) → [`async-patterns.md`](async-patterns.md). Under free-threading, thread-offload still works, but the threads it uses now run in parallel instead of being serialized by the GIL.

### 3. Rebuild or reinstall extensions for the free-threaded ABI

Any C extension your application imports must be built for the free-threaded ABI (`cp314t`, the `t` tag signals "free-threaded"). A `cp314` wheel built for the GIL build will not import under a free-threaded interpreter.

## How to check if dependencies are compatible

Use these mechanical checks — no per-dependency compatibility matrix, since wheel availability changes over time.

### Install-time: free-threaded wheel tags and the PyPI classifier

- **Wheel ABI tag:** free-threaded CPython 3.14 wheels carry the `cp314t` tag (e.g. `package-1.0.0-cp314t-cp314t-manylinux_2_17_x86_64.manylinux2014_x86_64.whl`). The `t` distinguishes them from the GIL-build `cp314` wheels.
- **PyPI `Free-threaded` classifier:** on a project's PyPI page, look for the `Programming Language :: Python :: 3.14 :: Free-threaded` classifier (or the "Free-threaded" badge) as a signal the project publishes free-threaded wheels.
- With `uv`, target the free-threaded interpreter explicitly so `uv` only selects `cp314t` wheels:

```bash
uv pip compile --python 3.14t
uv pip install --python 3.14t
```

If a dependency has no `cp314t` wheel, `uv` will report it cannot resolve the package for that interpreter — that dependency is not yet free-thread-compatible in prebuilt form.

### Runtime: confirm the interpreter is free-threaded

Check at runtime whether the running CPython is free-threaded:

```python
import sys

print(sys._is_freethreaded)  # True on a free-threaded build, False on the GIL build
```

`sys._is_freethreaded` is the canonical runtime signal. Gate any free-threading-specific behaviour on it rather than on the Python version alone.

### Code-level: verify your own code under free-threading

- Run your test suite under the free-threaded interpreter (`python3.14t -m pytest`) before shipping free-threaded builds.
- Run with repeated iterations and under concurrency to surface races that the GIL previously masked.
- Add `threading`-aware tests for shared state (locks, queues, caches) and run them under both the GIL and free-threaded builds.

## Decision summary

| Question | Guidance |
| --- | --- |
| Baseline unchanged? | Yes — Python 3.12 stays the floor; free-threading is opt-in. |
| Replace asyncio with threads? | No — asyncio remains the default for I/O. |
| Check dependencies how? | Mechanical checks only: `cp314t` wheel tags, PyPI Free-threaded classifier, `sys._is_freethreaded`, test suite under `python3.14t`. |
| Per-dependency matrix? | No — wheel availability changes too quickly to pin here. |
