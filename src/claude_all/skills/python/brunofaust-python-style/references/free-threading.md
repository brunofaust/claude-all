# Free-threading in Python 3.13+ (PEP 703)

> Reference page for the `brunofaust-python-style` skill. The main SKILL.md keeps a condensed summary; this file holds the full depth.

Python 3.13+ offers an optional **free-threaded build** (PEP 703) that lets you run CPython without the Global Interpreter Lock (GIL). Threads can then run Python code in true parallel on multiple cores instead of being serialised by the GIL.

This is a **3.13+ opt-in** on top of this skill's **Python 3.12+** baseline. The baseline stays 3.12 — free-threading is not required, and code written for the baseline continues to work unchanged on a free-threaded interpreter. Enable it only when you have a measured, thread-bound CPU bottleneck.

## When to Use

Use free-threading when:

- **CPU-bound Python work blocks on the GIL today** and you have profiled it (e.g. `py-spy`, `cProfile`, `timeit`) to confirm the GIL is the limiter, not I/O, locks, or memory bandwidth.
- **You run many short-lived worker threads** doing pure-Python computation that currently serialize through the GIL (parsing, math, data transformation, JSON serialisation).
- **You keep an async-first codebase** and want thread-level parallelism for CPU-bound pieces without switching to processes (lower memory overhead than `multiprocessing`, shared memory space).

Do **not** use free-threading when:

- Your workload is I/O-bound (network, disk, database) — async + `run_in_thread()` already handles that without the GIL being a factor.
- You need true parallelism for C extensions that hold the GIL internally or rely on GIL-protected global state — freeing the GIL can expose latent races in those extensions.
- You haven't measured that the GIL is the bottleneck — adding `--disable-gil` without a measured win adds complexity for no gain.

## Pros and Cons

| Pros | Cons |
|------|------|
| True multi-core parallelism for Python threads | Requires a Python 3.13+ free-threaded build (not the default interpreter) |
| Lower memory overhead than `multiprocessing` / `InterpreterPoolExecutor` | Not all third-party packages ship free-threaded wheels yet |
| Shared memory space — no pickling of arguments/results | Can surface latent thread-safety bugs in your code and in C extensions |
| Async code keeps working unchanged | Slightly higher per-thread overhead on some workloads |
| Gradual opt-in — baseline 3.12 code runs unmodified | Tooling (linters, type checkers) must be run against the free-threaded interpreter |

## How to Implement It

### 1. Use a free-threaded Python 3.13+ interpreter

CPython 3.13+ ships both a GIL-enabled build and a free-threaded build. The free-threaded build is usually named `python3.13t` and is activated at runtime with `--disable-gil` or the `PYTHON_GIL=0` environment variable.

```bash
# Check whether the interpreter supports free-threading
python3.13t -X gil=0 -c "import sys; print(sys._is_gil_enabled())"
# False on a free-threaded build with the GIL disabled

# Run an app with the GIL disabled
PYTHON_GIL=0 python3.13t -m myapp

# Equivalent via a command-line flag
python3.13t -X gil=0 -m myapp
```

Verify at runtime inside Python (works on both GIL and free-threaded builds):

```python
import sys

gil_enabled = sys._is_gil_enabled()
print(f"GIL enabled: {gil_enabled}")
```

On a standard 3.13+ build this prints `True`; on `python3.13t -X gil=0` it prints `False`.

### 2. Make your code thread-safe

Freeing the GIL means multiple threads can execute Python bytecode simultaneously. Any shared mutable state that was "accidentally safe" under the GIL can now race.

Prefer these patterns:

- **Immutable data** — pass frozen Pydantic models or `types.MappingProxyType` views between threads; avoid mutating shared objects.
- **Thread-safe collections** — `queue.Queue` for producer/consumer work; `collections.deque` is thread-safe for appends/pops at opposite ends but not for compound operations.
- **Explicit locks** — guard shared mutable state with `threading.Lock` / `threading.RLock`, taken in a consistent global order to avoid deadlocks (see Lock ordering in `references/async-patterns.md`).
- **Avoid module-level mutable globals** — pass context objects explicitly, as the skill already requires.

Example of a thread-safe shared counter:

```python
import threading
from typing import Final


class ThreadSafeCounter:
    """A counter safe to increment from multiple threads (free-threaded or not)."""

    def __init__(self) -> None:
        self._value: int = 0
        self._lock: Final[threading.Lock] = threading.Lock()

    def increment(self, amount: int = 1) -> int:
        with self._lock:
            self._value += amount
            return self._value

    @property
    def value(self) -> int:
        with self._lock:
            return self._value
```

### 3. Project configuration notes

Free-threading is a runtime interpreter choice, not a source change, but pin your tooling to the 3.13+ free-threaded interpreter so lint/types/tests run against the same build you deploy:

- **pyproject.toml** — keep `target-version = "py312"` and `python_version = "3.12"` on the 3.12 baseline; add a separate CI/test job (or tox session) that installs and runs against `python3.13t -X gil=0`. Do not raise the project floor to 3.13 just to use free-threading in one service.
- **mypy** — `python_version = "3.12"` stays; run a second mypy pass against the free-threaded 3.13+ interpreter if you use 3.14-only typing features (PEP 649 lazy annotations, PEP 758 parenthesised exceptions).
- **prek** — `default_language_version.python = "3.12"` and hook `language_version = "python3.12"` stay; add a free-threaded test stage pointing at `python3.13t` if you opt a service into `--disable-gil`.

## How to Check Dependency Compatibility

Not every package on PyPI ships a free-threaded wheel, and some C extensions assume the GIL. Before enabling `--disable-gil` on a service, verify its dependencies:

### 1. Check for free-threaded builds on PyPI

For each direct dependency, check whether PyPI offers a free-threaded wheel (`abi3` / `cp314t` tags, or a `manylinux` wheel labelled `free-threaded`):

```bash
# Example: inspect a wheel's tags without installing
python3.13t -m pip download --no-deps --only-binary=:all: <package>
python3.13t -m pip list --format=json  # then check wheel filenames for 't' / 'free-threaded'
```

Packages that ship free-threaded wheels are safe to use; packages with only CPython GIL wheels may still work (the free-threaded interpreter can load GIL-built wheels), but they are not guaranteed thread-safe.

### 2. Test with the GIL disabled

Install your project into a free-threaded 3.13+ venv and run the test suite with the GIL off:

```bash
python3.13t -m venv .venv-gil0
source .venv-gil0/bin/activate
PYTHON_GIL=0 python3.13t -m pip install -e ".[dev]"
PYTHON_GIL=0 python3.13t -m pytest -n auto
```

Run under concurrency (`pytest-xdist`, `-n auto`) to exercise thread interleaving. Any test that passes on the GIL build but flakes or fails under `-X gil=0` points at a latent thread-safety issue in your code or a dependency.

### 3. Run `pip check`

After installing with the GIL disabled, run:

```bash
PYTHON_GIL=0 python3.13t -m pip check
```

`pip check` verifies installed dependency consistency; combined with the free-threaded interpreter it catches mismatched or missing free-threaded builds early.

### 4. Audit C extensions

C extensions that use Python's C API global state may not be safe under `--disable-gil`. Check each extension's documentation for "free-threaded" or "no-GIL" support. When in doubt, keep that dependency on the GIL-enabled build and isolate its use behind a single-threaded execution path.

### Decision flow

```text
Is the workload CPU-bound and GIL-limited (measured)?
├─ No → stay on the default GIL build (3.12 baseline)
└─ Yes → do all direct deps ship free-threaded wheels (or work under -X gil=0)?
    ├─ No → pin those deps to the GIL build, or find alternatives
    └─ Yes → enable PYTHON_GIL=0 / python3.13t -X gil=0, run tests under -n auto,
             and add a free-threaded CI job
```

Keep free-threading an explicit, documented opt-in per service — never flip the whole repo at once.
