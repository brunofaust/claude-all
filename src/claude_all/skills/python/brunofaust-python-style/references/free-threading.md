# Free-threading / no-GIL (PEP 703)

> Reference page for the `brunofaust-python-style` skill. The main SKILL.md keeps a condensed summary; this file holds the full depth.
>
> **Free-threading is not available on the 3.12 baseline** — treat it as an optional interpreter-level concern on top of Python 3.12+, and adopt it only once the project's floor is 3.14 (see the version-gated note below). This mirrors the pattern used for `InterpreterPoolExecutor` (PEP 734) in `references/async-patterns.md`.

Free-threading (no-GIL, PEP 703) lets Python run without the Global Interpreter Lock, so multiple threads can execute Python bytecode in parallel on multiple CPU cores. CPython 3.13 ships an experimental free-threaded build; 3.14 makes free-threading a supported, standard option.

This is **distinct from subinterpreters** (PEP 734, `InterpreterPoolExecutor`, covered in `references/async-patterns.md`). Subinterpreters give each interpreter its own GIL; free-threading removes the GIL entirely from a single interpreter. The two models solve different problems and can be combined.

---

## What free-threading is

The GIL is a process-wide lock that lets only one thread execute Python code at a time. Free-threading removes that lock so threads run Python code concurrently. Multi-threaded CPU-bound Python (parsing, math, data transformation) can then use multiple cores without `multiprocessing`.

Subinterpreters (PEP 734) keep per-interpreter GILs and isolate state; free-threading keeps one interpreter with no GIL and shared memory. Free-threading suits shared mutable state; subinterpreters suit isolation.

| | Free-threading (PEP 703) | Subinterpreters (PEP 734) |
|---|---|---|
| GIL | Removed entirely | One per interpreter |
| Memory | Shared between threads | Isolated per interpreter |
| Sharing | Direct object sharing | Pickle/shareable types only |
| C extensions | Must be free-threaded aware | Per-interpreter isolation |

---

## When to use free-threading

**Use it when:**

- CPU-bound Python work runs in many threads and you want multi-core parallelism without `multiprocessing` overhead.
- Threads share mutable in-memory state (caches, connection pools, in-process queues) — no pickle/copy tax.
- You already have thread-safe code and want it to actually run in parallel on multiple cores.

**Do not use it when:**

- Your workload is I/O-bound (async I/O, network, disk) — `asyncio` already handles concurrency without threads.
- You need strong isolation between tenants/workloads — subinterpreters or processes are the better fit.
- You depend on C extensions that assume the GIL or use global interpreter state — they may break or serialize anyway.
- You need to support the 3.12 baseline or older interpreters.

| Situation | Better choice |
|---|---|
| CPU-bound pure Python, shared state, threads | Free-threading |
| CPU-bound pure Python, isolated state per task | Subinterpreters (`InterpreterPoolExecutor`) |
| Blocking I/O in async code | `run_in_thread()` / `asyncio.to_thread()` |
| Multi-tenant isolation, separate GILs | Subinterpreters or processes |
| I/O-bound concurrency | `asyncio` alone |

---

## Pros and cons

### Pros

- True multi-core parallelism for multi-threaded Python code.
- No `multiprocessing` serialization / pickle overhead for shared in-memory state.
- Simpler concurrency model than processes: threads share memory and file descriptors naturally.
- Async code is unaffected — `asyncio` keeps working the same way.

### Cons

- Requires Python 3.13t (experimental) or 3.14+ free-threaded interpreter; not available on the 3.12 baseline.
- Existing C extensions built for the GIL may crash, deadlock, or silently serialize unless rebuilt for free-threading.
- Thread-safe Python code is harder to write correctly without the GIL protecting shared data.
- Reference counting races become real bugs; you must audit shared mutable state.
- Debugging data races is harder than debugging single-threaded code.

---

## Version-gated note

Free-threading requires a free-threaded Python 3.13t (experimental) or 3.14+ interpreter. It is **not available on the 3.12 baseline** — `ruff target-version = "py312"`, `mypy python_version = "3.12"`, and the prek `default_language_version.python = "3.12"` all stay unchanged. Adopt free-threading only once the project's Python floor is 3.14, and treat it as an optional interpreter-level concern on top of the 3.12 baseline until then.

---

## How to implement it

### 1. Install / build a free-threaded Python

Use a free-threaded interpreter build:

- **Python 3.14+**: `python3.14t` (the free-threaded build, where `t` marks no-GIL).
- **Build from source**: `./configure --enable-shared --disable-gil` then `make` and `make install`.
- Check the build: `python3.14t -c "import sys; print(sys._is_gil_enabled())"` should print `False`.

The `t`-suffixed interpreter installs alongside the regular one and uses the same standard library.

```bash
# Example: install a free-threaded 3.14 build via a python-version manager
# (replace with your manager's command; python3.14t is the free-threaded build)
python3.14t -m venv .venv --without-pip
# or build from CPython source with --disable-gil
```

### 2. Create a free-threaded virtual environment

```bash
python3.14t -m venv .venv
source .venv/bin/activate
python -c "import sys; print(sys._is_gil_enabled())"  # False
```

With `uv`:

```bash
uv python install 3.14t
uv venv --python 3.14t
uv run python -c "import sys; print(sys._is_gil_enabled())"
```

### 3. Write thread-safe code without the GIL

Without the GIL, data races on shared mutable state are real. Audit every shared object:

- Prefer immutable objects and thread-safe collections (`queue.Queue`, `collections.deque` for single-producer/single-consumer).
- Protect shared mutable state with locks (`threading.Lock`, `threading.RLock`) — but keep lock scope small to preserve parallelism.
- Avoid sharing mutable state between threads where possible; give each thread its own instance.
- Use `atomic` operations where available, or restructure so each piece of mutable data has one owning thread.

Example — unsafe shared counter without the GIL:

```python
# UNSAFE under free-threading: a data race on `counter`
class Counter:
    def __init__(self) -> None:
        self.counter = 0

    def increment(self) -> None:
        self.counter += 1  # read-modify-write is not atomic
```

Example — safe version with a lock:

```python
import threading


class Counter:
    def __init__(self) -> None:
        self._counter = 0
        self._lock = threading.Lock()

    def increment(self) -> None:
        with self._lock:
            self._counter += 1

    @property
    def value(self) -> int:
        with self._lock:
            return self._counter
```

Prefer per-thread state when you can:

```python
# Each thread owns its own buffer — no sharing, no lock needed
thread_local = threading.local()

def get_buffer() -> list:
    if not hasattr(thread_local, "buffer"):
        thread_local.buffer = []
    return thread_local.buffer
```

### 4. Migrate existing code

1. Confirm the interpreter is free-threaded (`sys._is_gil_enabled()` is `False`).
2. Run the test suite under the free-threaded interpreter; data races often surface as intermittent failures.
3. Add locks around shared mutable state, one piece of state at a time.
4. Rebuild any C extensions your project depends on against the free-threaded interpreter.
5. Profile before and after — free-threading adds lock contention overhead, so single-threaded performance can drop slightly.

---

## How to check dependency compatibility

Free-threading only helps if your dependencies (especially C extensions) are compatible. Check each one:

### 1. Check wheel ABI tags

Free-threaded wheels carry ABI tags `cp313t`, `cp314t`, or `abi3t` (the `t` suffix = free-threaded). A regular wheel (`cp313`, `cp314`, `abi3`) is built for the GIL and may not be safe to use without the GIL.

```bash
# List installed packages and their wheel tags
python3.14t -m pip list --format=json | python3.14t -c "
import json, sys
for pkg in json.load(sys.stdin):
    print(pkg['name'], pkg['version'])
"
```

Look for `cp314t` / `abi3t` wheels on PyPI for each dependency. If a package only ships `cp314` (no `t`), it is built for the GIL interpreter.

### 2. Resolve with uv against the free-threaded interpreter

`uv` resolves wheels for the target interpreter's ABI, including the `t` tag:

```bash
uv python install 3.14t
uv venv --python 3.14t
uv pip install -r requirements.txt
uv pip list
```

If `uv` cannot find a free-threaded wheel for a package, it falls back to building from source (which requires a free-threaded CPython and a compiler) — or fails. Treat an unresolved package as incompatible until it has a `cp314t`/`abi3t` wheel or builds cleanly from source.

### 3. Inspect C extensions for GIL dependence

For packages with C extensions, check whether the extension was built for free-threading:

```python
import importlib
import sys

for name in ["orjson", "polars", "xxhash"]:
    try:
        mod = importlib.import_module(name)
        # Extension modules built for free-threading carry the `t` ABI tag
        print(name, getattr(mod, "__file__", "builtin"))
    except ImportError:
        print(name, "not installed")
```

Inspect the extension's build tags (the `.so`/`.pyd` filename or `sysconfig` data) for the `t` suffix. Extensions that call the C-API assuming the GIL (e.g., PyUnicode/ PyLong access without locks) are not free-thread safe unless explicitly audited.

### 4. Check the GIL at runtime

```python
import sys

print(sys._is_gil_enabled())  # False on a free-threaded build, True otherwise
```

Use this in CI / startup checks to refuse running under a GIL interpreter when your code requires free-threading, or to gate free-threading-specific behavior.

### 5. Practical compatibility checklist

For each dependency:

1. Does it ship a `cp313t`/`cp314t`/`abi3t` wheel, or build cleanly from source under `--disable-gil`?
2. Does its C extension use the GIL-dependent C-API, or is it free-threaded aware?
3. Do your tests pass (and stay deterministic) under `python3.14t`?
4. Is `sys._is_gil_enabled()` `False` in the target environment?

If any answer is no, pin the package to the GIL interpreter or wait for a free-threaded release before enabling free-threading for `myapp`.

---

## Related references

- `references/async-patterns.md` — `InterpreterPoolExecutor` (PEP 734 subinterpreters) and the version-gated baseline note.
- `references/pyproject-toml.md` — ruff `target-version = "py312"` and mypy `python_version = "3.12"` baseline configuration.
