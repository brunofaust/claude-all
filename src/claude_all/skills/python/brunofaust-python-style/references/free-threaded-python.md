# Free-threaded Python 3.14 (no-GIL) — full reference

> Reference page for the `brunofaust-python-style` skill. The main SKILL.md keeps a condensed summary; this file holds the full depth.

## Free-Threaded CPython (no-GIL)

Free-threaded CPython — CPython built with `--disable-gil` — removes the Global Interpreter Lock so threads can run Python code in true parallel. It exists **only in Python 3.14+**. The skill baseline is **Python 3.12+**, so free-threaded CPython is an **optional, 3.14-specific** concern, not a baseline change: `requires-python = ">=3.12"` and `ruff target-version = "py312"` both stay.

A project running on the 3.12/3.13 baseline uses the regular (GIL) build. A project that opts into 3.14 free-threaded CPython uses a separate free-threaded build/interpreter alongside it.

---

## When to Use

**Consider free-threaded CPython when:**

- The workload is CPU-bound Python code that currently serialises behind the GIL, and true thread-level parallelism would measurably help.
- You already run many threads (e.g. request-handling threads, background workers) and lock contention or thread-offload overhead is visible in profiling.
- You can control the full deployment stack (build the interpreter, pin the free-threaded wheels) — free-threaded CPython is not a drop-in `pip install` into an existing GIL build.

**Do NOT use it when:**

- The workload is I/O-bound (async I/O already releases the GIL while waiting; threads add complexity without gain).
- You depend on C extensions that are not yet free-threaded-compatible (see *Dependency compatibility* below).
- The project must stay on the 3.12+ skill baseline without a separate 3.14 toolchain.

| Situation | Free-threaded CPython? |
| --- | --- |
| CPU-bound pure-Python number crunching | Yes — true parallelism across threads |
| I/O-bound async services (aiohttp, aiobotocore) | No — async already releases the GIL |
| Mixed I/O + CPU work, CPU part dominates | Yes, if the CPU part is thread-safe |
| Depends on a GIL-only C extension with no free-threaded wheel | No — not compatible yet |
| Must keep single interpreter for dev + prod (3.12 baseline) | No — keep the GIL build |

---

## Pros and Cons

| Pros | Cons |
| --- | --- |
| True multi-core parallelism in Python threads (no GIL serialisation) | Only available in Python 3.14+; not on the 3.12/3.13 baseline |
| Can drop `run_in_thread()` / `ProcessPoolExecutor` for CPU-bound work in some cases | Free-threaded and GIL wheels are separate ABI artifacts; mixed installs fail |
| Simpler concurrency model than processes for shared in-memory state | C extensions must be free-threaded-compatible; many still are not |
| Lower memory overhead than multiple interpreter processes | Subtle data races become possible in application code (the GIL used to mask them) |
| No pickle serialisation cost for shared state (unlike processes) | Debugging race conditions is harder than reasoning about GIL-serialised code |

---

## How to Implement

Free-threaded CPython spans three concerns: (1) obtaining a free-threaded interpreter, (2) installing free-threaded wheels with pip/uv, and (3) writing thread-safe application code. All three are covered below.

### 1. Building / installing free-threaded CPython

Free-threaded CPython is a separate build of the interpreter made with the `--disable-gil` configure flag. It is **not** a runtime flag you pass to a regular 3.14 interpreter.

#### From source

```bash
# Build free-threaded CPython 3.14
./configure --disable-gil --enable-optimizations
make -j$(nproc)
make install
```

The resulting `python3.14` binary is free-threaded. Verify with:

```bash
python3.14 -c "import sys; print(sys._is_gil_enabled())"
# False on a free-threaded build, True on a regular build
```

#### With python-build / uv

If you manage interpreters with `python-build` or `uv python install`, request the free-threaded variant explicitly. Free-threaded CPython builds are published under a distinct build id (e.g. `cpython-3.14.0-free-threaded`); the exact id depends on the distributor, so check the installer's available versions rather than pinning one here.

```bash
# Example shape only — the free-threaded build id varies by distributor
uv python install 3.14 --preview  # or the distributor's free-threaded build id
```

### 2. Configuring pip / uv to select free-threaded builds

A free-threaded interpreter expects **free-threaded wheels** (ABI tag `cp314t`, e.g. `package-1.0.0-cp314-cp314t-manylinux_2_17_x86_64.manylinux2014_x86_64.whl`). Regular GIL wheels (ABI tag `cp314`, no `t`) will **not** install into a free-threaded interpreter, and vice versa.

With `uv` (the skill's dependency tool), use the free-threaded interpreter as the project's Python and let uv resolve free-threaded wheels:

```toml
[project]
requires-python = ">=3.14"
# uv picks free-threaded wheels (cp314t ABI) when the active interpreter is free-threaded
dependencies = [
    "orjson",
    "polars",
]
```

```bash
# Pin the project to the free-threaded interpreter
uv python pin 3.14.0  # must resolve to the free-threaded build
uv sync --locked
```

Do **not** mix a free-threaded interpreter with a lockfile resolved against a GIL interpreter — the ABI tags differ and `uv sync` will fail or install incompatible wheels. Regenerate the lockfile with the free-threaded interpreter active.

With `pip`, the same ABI rule applies: `pip` selects `cp314t` wheels automatically when running under a free-threaded interpreter; do not force `--only-binary` or platform overrides that would pull GIL wheels.

### 3. Writing thread-safe application code without the GIL

The GIL used to make many Python operations accidentally atomic. Without it, unsynchronised shared mutable state is a data race. Assume **no implicit atomicity**:

- Prefer immutable data and per-thread state over shared mutable state.
- Protect shared mutable state with explicit locks (`threading.Lock`, `threading.RLock`) or use `queue.Queue` for producer/consumer handoff.
- Do not rely on `dict`/`list` operations being atomic — they are not under no-GIL.

```python
"""
thread_safe_cache.py — A small lock-guarded cache, safe on both GIL and
free-threaded builds. Works on Python 3.12+ (no 3.14-only syntax).
"""

import threading
from collections.abc import Mapping
from typing import Any, Final


class thread_safe_cache:
    """A tiny cache guarded by a lock — safe under the GIL and without it."""

    def __init__(self) -> None:
        self._lock: Final[threading.Lock] = threading.Lock()
        self._data: dict[str, Any] = {}

    def get(self, key: str) -> Any | None:
        with self._lock:
            return self._data.get(key)

    def set(self, key: str, value: Any) -> None:
        with self._lock:
            self._data[key] = value

    def snapshot(self) -> Mapping[str, Any]:
        """Return a copy so callers can't mutate internal state."""
        with self._lock:
            return dict(self._data)
```

**The async thread pool (`run_in_thread`) still has a place.** Even on free-threaded CPython, offload blocking C-extension calls (Polars, DeltaTable) through the single owned thread pool so the async event loop is never blocked; free-threaded removes the GIL, it does not make blocking I/O non-blocking. → [`async-patterns.md`](async-patterns.md#running-blocking-code-in-threads-run_in_thread)

**3.14-only syntax is not used in examples.** Any example that assumes free-threaded CPython (e.g. removing locks because "the GIL is gone") must be marked 3.14-only and must not be copied into a 3.12 project. PEP 758 paren-less `except` and PEP 649 lazy annotations are 3.14-only and remain marked as such throughout the skill — see `SKILL.md` "Modern Python idioms (3.12+)".

---

## How to Check Dependency Compatibility

Free-threaded CPython needs free-threaded builds of every C extension. Check compatibility before adopting.

### py-free-threaded

`py-free-threaded` is a third-party compatibility checker (not stdlib, not pinned here — describe the approach, not a specific version). It scans a project's dependencies and reports which packages have free-threaded wheels available and which do not.

```bash
# Example usage shape; the exact flags vary by py-free-threaded version
py-free-threaded check myapp/
py-free-threaded report --requirements requirements.txt
```

Treat any dependency without a free-threaded wheel as a blocker: either wait for the upstream free-threaded build, find an alternative, or keep that component on the GIL interpreter.

### Wheel ABI tags: cp314t vs abi3 / cp314

Inspect the wheel filename's ABI tag:

- `cp314t` — free-threaded CPython 3.14 build (no-GIL). This is what a free-threaded interpreter needs.
- `cp314` — regular GIL CPython 3.14 build. Will **not** import under a free-threaded interpreter.
- `abi3` — stable ABI; usually safe across CPython 3.x releases, but a `cp314t`-tagged wheel is preferred for free-threaded builds when available.

```bash
# List the wheels uv would install and check their ABI tags
uv pip list --format freeze
# Look for cp314t (free-threaded) vs cp314 (GIL) in wheel filenames
```

A package distributed only as a `cp314` wheel (or a pure-Python wheel with no ABI tag) is fine under a free-threaded interpreter **only if** it contains no C extension that relies on the GIL. Pure-Python wheels are generally safe.

### Inspecting for GIL-dependent C extensions

For packages with C extensions, inspect the source/build configuration for GIL assumptions:

- Does the extension acquire the GIL around C data-structure access? Free-threaded builds require explicit locking (`PyGILState_Ensure` is replaced by fine-grained locks).
- Does it use `PyEval_SaveThread` / `PyEval_RestoreThread` patterns that assume the GIL serialises access?
- Is it built with the free-threaded ABI (`cp314t`)? A GIL-built extension loaded into a free-threaded interpreter typically fails at import with an ABI mismatch.

```bash
# Check a wheel's tags without installing it
python3.14 -m zipfile -l package-1.0.0-cp314-cp314t-manylinux_2_17_x86_64.manylinux2014_x86_64.whl
# Confirm the .so / .pyd inside is the cp314t (free-threaded) build
```

When in doubt, keep the dependency on the GIL interpreter and gate free-threaded adoption behind a compatibility check in CI.

---

## Decision Summary

| Question | Answer |
| --- | --- |
| Skill baseline | Stays at **Python 3.12+**; free-threaded content is optional 3.14-specific guidance |
| Free-threaded CPython availability | Python **3.14+ only**, built with `--disable-gil` |
| Can examples use 3.14-only syntax as required code? | **No** — all examples stay 3.12-compatible; 3.14-only items are marked |
| Dependency tool | `uv` (skill's preferred); resolves free-threaded `cp314t` wheels automatically under a free-threaded interpreter |
| Compatibility checks | `py-free-threaded`, wheel ABI tags (`cp314t`/`cp314`/`abi3`), C-extension GIL inspection |

---

**Related:** [`async-patterns.md`](async-patterns.md) for the thread pool and `run_in_thread()` pattern that remains relevant on free-threaded builds.
