# Free-threaded Python — full reference

> Reference page for the `brunofaust-python-style` skill. The main SKILL.md keeps a condensed summary; this file holds the full depth.

## Free-threaded Python (PEP 703)

Python 3.14 offers a **free-threaded build** (PEP 703), built with `--disable-gil`, that removes the Global Interpreter Lock so multiple threads can execute Python bytecode in parallel on multiple CPU cores. It is **not** the default CPython build — it is a separate interpreter build you opt into.

This reference covers when to use it, pros and cons, how to obtain and run the free-threaded interpreter, how to detect at runtime whether the GIL is disabled, and how to check whether your dependencies are compatible.

## When to Use

Use the free-threaded build only when all of the following hold:

- Your workload is genuinely **CPU-bound Python** (parsing, math, data transformation in pure Python) that benefits from true multi-core parallelism, not merely I/O-bound concurrency (async already handles that).
- You can run on **Python 3.13 or later** (free-threaded builds exist from 3.13; this skill documents the 3.14 build).
- You control the deployment environment and can install a separate interpreter build alongside the default one.
- You are willing to validate **every dependency** under `PYTHON_GIL=0` before shipping.

Do **not** use it just because it exists. On the 3.12 baseline this skill pins, the free-threaded build is unavailable and the GIL is always present. Prefer `run_in_thread()` (see `references/async-patterns.md`) for offloading blocking C-extension work, which already releases the GIL.

## Pros and Cons

### Pros

- **True multi-core parallelism** for CPU-bound pure-Python work — multiple threads run bytecode simultaneously without the GIL serializing them.
- **No `asyncio`/`ThreadPoolExecutor` tax** for CPU-bound tasks that would otherwise need process pools or thread offload.
- Simpler concurrency model for some workloads (threads instead of async/await) when the work is CPU-heavy.

### Cons

- **Experimental** — free-threading is a separate, opt-in build; not all distros package it, and tooling support is still maturing.
- **Single-threaded performance can regress** — the free-threaded build has per-object reference-counting overhead that can make single-threaded code slower than the default GIL build.
- **Dependency risk** — C extensions and Cython modules may rely on GIL behaviour (implicit locking, global state, refcount assumptions) and can deadlock or corrupt data without the GIL.
- **Operational complexity** — you must install, test, and deploy a second interpreter build and ensure `PYTHON_GIL=0` is honoured in CI and production.
- **Not a drop-in replacement** — code that assumes thread-safety is unnecessary because of the GIL (module-level caches, shared mutable state) will break under free-threading.

## How to Implement — Free-threaded Interpreter Setup

### Obtaining the interpreter

The free-threaded build is **not** the default `python3.14`. You must install or build the `--disable-gil` variant explicitly.

Using `uv` (the dependency tool this skill prefers — see `references/pyproject-toml.md`):

```bash
# List available Python builds
uv python list

# Install the free-threaded 3.14 build (name varies by provider; check `uv python list`)
uv python install 3.14-free-threaded

# Pin the project to it
uv python pin 3.14-free-threaded
```

If `uv` does not offer a free-threaded build for your platform, build CPython from source:

```bash
# Requires a C compiler and the usual CPython build dependencies
./configure --disable-gil --prefix=/opt/python/3.14-free-threaded
make -j$(nproc)
make install
```

Then activate it in your project:

```bash
uv python pin /opt/python/3.14-free-threaded/bin/python3.14
# or
export PATH=/opt/python/3.14-free-threaded/bin:$PATH
```

### Running code under it

With the free-threaded interpreter on `PATH`, the GIL is disabled by default for that interpreter:

```bash
python3.14 -m myapp
```

You can force the GIL on or off at runtime regardless of build via the `PYTHON_GIL` environment variable (3.13+):

```bash
# Force GIL disabled (no-op if the build already has no GIL)
PYTHON_GIL=0 python3.14 -m myapp

# Force GIL enabled (useful to compare behaviour on a free-threaded build)
PYTHON_GIL=1 python3.14 -m myapp
```

## Runtime GIL Detection

Detect at runtime whether the GIL is disabled so code and tests can branch on interpreter capabilities.

`sys._is_gil_enabled()` is available since Python 3.13 and returns `True` when the GIL is enabled, `False` when disabled:

```python
import sys


def gil_disabled() -> bool:
    """Return True if the running interpreter has no GIL (free-threaded build)."""
    if hasattr(sys, "_is_gil_enabled"):
        return not sys._is_gil_enabled()
    # On 3.12 and earlier there is no free-threaded build; the GIL is always on.
    return False
```

Use it to guard free-threaded-only optimisations:

```python
import sys


if hasattr(sys, "_is_gil_enabled") and not sys._is_gil_enabled():
    # True parallelism is available — use threads for CPU-bound pure-Python work.
    ...
else:
    # GIL present — fall back to async / process pools for CPU-bound work.
    ...
```

Do not rely on `sys._is_gil_enabled()` existing on older interpreters — always `hasattr`-guard it, since this skill's baseline is Python 3.12 where the attribute does not exist.

## Dependency Compatibility

Free-threading changes the contract C extensions rely on. Treat compatibility as a **testing outcome, not a guarantee** — a package that works today may deadlock or corrupt state under the free-threaded build.

### 1. Run your test suite under `PYTHON_GIL=0`

With the free-threaded interpreter installed, run the full suite (unit, integration, LocalStack) with the GIL disabled:

```bash
uv run --python 3.14-free-threaded PYTHON_GIL=0 pytest
```

Compare results against the default GIL-enabled build. Look for:
- Hangs / deadlocks (tests that pass with the GIL but hang without it).
- Non-deterministic failures (race conditions exposed by true parallelism).
- Data corruption or assertion errors that only appear without the GIL.

### 2. Audit C extensions for GIL reliance

Inspect each dependency for native code that assumes the GIL:
- C extensions using static/global mutable state without their own locks.
- Cython modules that release/reacquire the GIL in ways that assume single-threaded bytecode execution.
- `ctypes`/`cffi` calls into libraries that are not thread-safe.

Check the upstream project's documentation and issue tracker for "free-threaded" / "no-GIL" / "PEP 703" support status. Packages marked compatible with free-threaded CPython have been tested under `PYTHON_GIL=0`; packages without such marking should be treated as unverified.

For your own C extensions (if any), audit for:
- Global variables mutated without a lock.
- Reference-count manipulation that assumes the GIL serialises access.
- Calls into non-thread-safe C libraries.

### 3. Runtime deadlock / concurrency testing

Run concurrency-heavy paths repeatedly under the free-threaded build to surface races:
- Parallel batch operations (TaskGroup + semaphore patterns from `references/async-patterns.md`).
- Shared caches and module-level state.
- Singleton / warm-start instances (tenant-isolation caches — see `references/tenant-isolation.md`).

Use stress parameters (higher concurrency, more iterations) and run multiple times — free-threaded races are timing-dependent and may not appear on the first run.

### 4. Decision matrix

| Result under `PYTHON_GIL=0` | Action |
|-----------------------------|--------|
| All tests pass, deterministic, no hangs | Dependency is compatible — proceed with free-threaded deployment. |
| Hangs or intermittent failures | Dependency is incompatible — pin it to the GIL build or fix/isolate the offending code before using free-threading. |
| Unknown / untested dependency | Do not ship free-threaded in production until you test it; prefer the default GIL build. |

### Record the outcome

Document per-dependency compatibility in your project's `pyproject.toml`-adjacent notes or a `DEPENDENCIES.md` so the decision is visible and re-checkable when dependencies upgrade:

```markdown
| Dependency | Free-threaded compatible | Verified with | Notes |
|------------|--------------------------|---------------|-------|
| polars     | Yes                      | PYTHON_GIL=0 pytest | C extension releases the GIL |
| orjson     | Yes                      | PYTHON_GIL=0 pytest | |
| mycompany/internal-pkg | No | PYTHON_GIL=0 pytest | Global cache — pinned to GIL build |
```

## Relation to this Skill's Baseline

This skill pins **Python 3.12** as its baseline (see `prek.toml.example`, `pyproject-toml.md`, `SKILL.md` core principles, and `hook.py`). Python 3.12 has no free-threaded build, so the default interpreter always has the GIL enabled. Free-threaded Python 3.14 is an **opt-in, separate deployment** — do not change the project baseline to 3.14 solely to use it. Adopt free-threading per-project, per-workload, only after the dependency compatibility steps above pass.

## When in Doubt

- Start with `run_in_thread()` (see `references/async-patterns.md`) — it offloads blocking C-extension work to threads that already release the GIL, on the standard 3.12 baseline.
- Reach for the free-threaded 3.14 build only when you have measured that pure-Python CPU-bound parallelism is the bottleneck and you have validated all dependencies under `PYTHON_GIL=0`.
