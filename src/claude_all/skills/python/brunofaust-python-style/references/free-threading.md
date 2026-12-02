# Free-threading (no-GIL) — Python 3.14 reference

> Reference page for the `brunofaust-python-style` skill. The main SKILL.md keeps a condensed summary; this file holds the full depth.

## Free-threading (PEP 703)

Python 3.14 introduces a free-threaded build of CPython (PEP 703) that removes the Global Interpreter Lock, letting multiple threads run Python bytecode in parallel within a single interpreter. This is a **Python 3.14-only** feature — it is **not available on the 3.12 baseline**. Use `ThreadPoolExecutor` / `run_in_thread()` on the 3.12 baseline, and adopt free-threading only once the project's floor is 3.14.

Free-threading is distinct from subinterpreters (PEP 734, `InterpreterPoolExecutor`, also 3.14). Free-threading removes the GIL *within* one interpreter so threads share memory and run in parallel; subinterpreters give each interpreter its own GIL and are isolated. See [`references/async-patterns.md`](async-patterns.md#interpreterpoolexecutor) for subinterpreters.

### When to Use

Use free-threading when:

- **CPU-bound pure Python work** runs across many threads and currently serializes on the GIL (e.g., data parsing, math, text processing in threads).
- **Many concurrent threads** spend most of their time in Python code, not waiting on I/O.
- You want thread-based parallelism without the process overhead and pickling cost of `ProcessPoolExecutor` / `InterpreterPoolExecutor`.

Do **not** use free-threading when:

- Work is **I/O-bound** (network, disk, database) — threads already release the GIL while waiting; free-threading adds no benefit and adds thread-safety risk.
- You rely on **C extensions** that assume the GIL or use global interpreter state — they may crash or corrupt data without the GIL.
- You need **shared mutable state** across threads without locks — free-threading makes data races possible; you must add locking or use immutable data.

### Pros and Cons

| Pros | Cons |
| ---- | ---- |
| True multi-core parallelism for CPU-bound Python in threads | Data races and thread-safety bugs become possible; existing code may not be thread-safe |
| No pickling or process overhead (unlike `ProcessPoolExecutor`) | Not all C extensions are free-thread compatible; some may segfault |
| Shared memory between threads — no serialization cost | Harder to reason about and debug than single-threaded / GIL code |
| Lower memory footprint than multiple processes | Only available on Python 3.14+ free-threaded builds; not on the 3.12 baseline |

### How to Implement

#### 1. Install a free-threaded Python

With **uv** (the skill's dependency tool):

```bash
uv python install 3.14t
```

The `t` suffix requests the free-threaded (no-GIL) build. Pin the project to it:

```bash
uv python pin 3.14t
# or run a one-off command with it
uv run --python 3.14t myapp
```

Alternatively, download a free-threaded installer from python.org, or use a Docker image such as `python:3.14-t` / `python:3.14-free-threaded`.

#### 2. Run with the GIL disabled

A free-threaded build runs with the GIL disabled by default. To be explicit, or to run a regular (GIL-enabled) 3.14 interpreter without the GIL:

```bash
PYTHON_GIL=0 python myapp.py
PYTHON_GIL=0 uv run myapp
```

`PYTHON_GIL=0` disables the GIL; `PYTHON_GIL=1` forces it on. The variable is read at interpreter startup.

#### 3. Write thread-safe code

Without the GIL, assume **no implicit serialization**. Prefer immutable data and explicit locks where threads share mutable state:

```python
import threading


class Counter:
    def __init__(self) -> None:
        self._value = 0
        self._lock = threading.Lock()

    def increment(self) -> None:
        with self._lock:
            self._value += 1
```

Where possible, avoid shared mutable state entirely — give each thread its own data and combine results afterward.

### How to Check Dependency Compatibility

#### Check whether you're on a free-threaded build

```bash
python -c "import sys; print(sys._is_gil_enabled())"
```

Prints `False` on a free-threaded build (GIL disabled), `True` on a regular build. On 3.12 and earlier this attribute does not exist.

#### Check that imports work under free-threading

Run your import graph under the free-threaded interpreter and exercise the code paths:

```bash
PYTHON_GIL=0 uv run python -c "import myapp; myapp.smoke_test()"
```

Watch for crashes, segfaults, or hangs that only appear without the GIL — these point to C extensions or code that assume GIL-protected access.

#### Verify dependency resolution

With uv:

```bash
uv pip compile --dry-run
```

Confirms your dependency set resolves cleanly. Paired with testing imports under the free-threaded interpreter, this is the practical compatibility check. There is no single automated scanner for free-threading compatibility — the reliable signal is running your real code under `PYTHON_GIL=0` and observing behavior.

C extensions that use the GIL or global interpreter state are the main risk. Prefer pure-Python dependencies, or dependencies that ship free-thread-compatible wheels. When in doubt, pin to versions tested on 3.14t.
