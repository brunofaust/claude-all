# Free-threaded Python (no-GIL) — full reference

> Reference page for the `brunofaust-python-style` skill. The main SKILL.md keeps a condensed summary; this file holds the full depth. Free-threaded CPython is a **Python 3.14-only build mode** (PEP 703) — it is **not available on the 3.12 baseline**. Adopt it only once the project's floor is 3.14, and treat it as opt-in / advanced, the same way InterpreterPoolExecutor (PEP 734) is gated in `references/async-patterns.md`.

## Free-threaded Python

CPython has historically carried a Global Interpreter Lock (GIL) that lets only one thread execute Python bytecode at a time. The free-threaded build (sometimes called "no-GIL") removes that lock so multiple threads can run Python code in parallel on multiple cores.

```python
import sys

# True on a regular (GIL-enabled) interpreter, False on a free-threaded build.
print(sys._is_gil_enabled())
```

### When to Use

| Situation | Use free-threaded? |
|-----------|-------------------|
| CPU-bound pure-Python work spread across threads | **Yes** — threads can run in parallel on multiple cores |
| I/O-bound async code (aiohttp, aiobotocore, uvloop) | **No** — async already concurrency-scales without threads |
| Multi-threaded code that today hits the GIL ceiling | **Yes**, if dependencies are free-threaded compatible |
| Projects still on Python 3.12 or earlier | **No** — free-threaded CPython is a 3.14-only build mode |
| Code that relies on GIL-implied atomicity (e.g. `list.append` races) | **No** — removing the GIL exposes latent thread-safety bugs |

### Core Concepts

**Free-threaded build vs free-threaded interpreter.** A free-threaded CPython is built with the GIL disabled at compile time (`--disable-gil`). At runtime you can still run it with the GIL off via `PYTHON_GIL=0` / `-X gil=0`, or force it on via `PYTHON_GIL=1` / `-X gil=1`. `sys._is_gil_enabled()` reports the effective state.

**It does not make single-threaded code faster.** The benefit is only realised when multiple threads run Python bytecode concurrently. Async-first code (this skill's default) rarely needs threads at all.

**Thread-safety becomes real.** Code that accidentally relied on the GIL to make operations atomic (dict mutations, counter increments, list appends) can now race. Audit shared mutable state before enabling.

**The GIL can be toggled per-process.** `PYTHON_GIL=0` and `PYTHON_GIL=1` let you compare behaviour and fall back if a dependency misbehaves under the free-threaded build.

### How to Implement

#### 1. Use a free-threaded Python 3.14 build

Install the free-threaded interpreter (the `cp314t` / free-threaded variant). With `uv`:

```bash
uv python install 3.14t
uv run --python 3.14t ...
```

Or build CPython from source with `./configure --disable-gil` then `make` / `make install`.

#### 2. Detect whether the GIL is enabled

```python
import sys


def ensure_gil_disabled() -> None:
    """Fail fast if running on a GIL-enabled interpreter."""
    if sys._is_gil_enabled():
        raise RuntimeError(
            "This module requires a free-threaded (no-GIL) interpreter. "
            "Run with Python 3.14t (--disable-gil build) or set PYTHON_GIL=0 / -X gil=0."
        )
```

#### 3. Toggle the GIL at runtime

```bash
# Force the GIL off (requires a free-threaded build)
PYTHON_GIL=0 python3.14t my_module.py
python3.14t -X gil=0 my_module.py

# Force the GIL on (fallback for incompatible dependencies)
PYTHON_GIL=1 python3.14t my_module.py
python3.14t -X gil=1 my_module.py
```

#### 4. Use InterpreterPoolExecutor for CPU-bound parallelism

`concurrent.futures.InterpreterPoolExecutor` (PEP 734, Python 3.14+) runs each task in its own subinterpreter with its own GIL, giving true parallelism for CPU-bound work without the thread-safety hazards of shared memory:

```python
from concurrent.futures import InterpreterPoolExecutor


def compute_square(x: int) -> int:
    """CPU-bound computation — safe to run in parallel subinterpreters."""
    return x * x


with InterpreterPoolExecutor() as executor:
    results = list(executor.map(compute_square, range(100)))
```

**When to use InterpreterPoolExecutor vs. threads:**

| Situation | Use |
|-----------|-----|
| CPU-bound pure Python (parsing, math) | `InterpreterPoolExecutor` — true parallelism |
| CPU-bound C extension (Polars, DeltaTable) | Threads — C extensions already release the GIL |
| Blocking I/O (file, network) | Threads — simpler, lower overhead |
| Needs shared mutable state | Threads — interpreters are isolated |

**Limitations:** Only picklable arguments/results. Shareable types without pickling are limited to `str | bytes | int | float | bool | None | tuple | memoryview`. C extensions that use global state may not work correctly across interpreters.

#### 5. Make your own code free-threaded safe

- Avoid relying on GIL-implied atomicity. Protect shared mutable state with `threading.Lock` (or use immutable data).
- Prefer `collections.abc` immutable parameter types (`Mapping`, `Sequence`) — already the skill baseline — so shared state is read-only by default.
- Pass data between threads by value (copy) rather than by shared mutable reference.

### Pros and Cons

| Pros | Cons |
|------|------|
| True multi-core parallelism for CPU-bound Python threads | 3.14-only — not available on the 3.12 baseline |
| No `asyncio` needed for thread-based parallelism | Latent thread-safety bugs surface (GIL no longer paper over races) |
| `InterpreterPoolExecutor` gives isolated subinterpreters | Not all dependencies ship free-threaded-compatible wheels |
| `PYTHON_GIL` / `-X gil` lets you toggle per-process | Single-threaded performance is unchanged |
| Lower overhead than `ProcessPoolExecutor` for interpreter isolation | Debugging race conditions is harder than async reasoning |

### Checking Dependency Compatibility

Before enabling free-threaded mode in a project, verify each dependency works under the free-threaded interpreter.

#### 1. Look for free-threaded wheels (`cp314t`)

On PyPI, free-threaded builds distribute `cp314t` wheels (the `t` suffix marks the free-threaded ABI). Check a package's files:

```bash
# Example: does package X ship a cp314t wheel?
pip index versions <package>  # then inspect the wheel tags on PyPI
```

If a dependency only has `cp313`/`cp314` (non-`t`) wheels, it may still import under the free-threaded interpreter — but C extensions that depend on GIL semantics can crash or corrupt data.

#### 2. Test imports under the free-threaded interpreter

```bash
# With the free-threaded interpreter active:
PYTHON_GIL=0 python3.14t -c "import my_dep; print(my_dep.__version__)"
```

Run your test suite under the free-threaded interpreter:

```bash
uv run --python 3.14t -m pytest
```

If imports segfault, deadlock, or produce wrong results, fall back to `PYTHON_GIL=1` for that dependency (or pin a compatible version) until an upstream free-threaded wheel exists.

#### 3. Compatibility checklist

| Check | Command |
|-------|---------|
| Interpreter is free-threaded | `python3.14t -c "import sys; print(sys._is_gil_enabled())"` → `False` |
| GIL toggle works | `PYTHON_GIL=1 python3.14t -c "import sys; print(sys._is_gil_enabled())"` → `True` |
| Each dependency imports | `PYTHON_GIL=0 python3.14t -c "import dep"` for every top-level import |
| Test suite passes | `uv run --python 3.14t -m pytest` |
| C extensions load | Import and exercise each C-extension-backed dep under `PYTHON_GIL=0` |

### The Review Question

Before enabling free-threaded mode, ask:

> Does every dependency that touches shared mutable state import cleanly under `PYTHON_GIL=0 python3.14t`, and does the full test suite pass under the free-threaded interpreter?

If the answer is no for any dependency, keep that dependency on `PYTHON_GIL=1` (GIL on) or defer free-threaded adoption until it ships a compatible wheel.
