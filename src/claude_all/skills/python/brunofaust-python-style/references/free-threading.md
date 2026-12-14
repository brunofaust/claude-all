# Free-threaded Python 3.14 (no-GIL) — reference

> Reference page for the `brunofaust-python-style` skill. The main SKILL.md keeps a condensed summary; this file holds the full depth.

Python 3.14 introduces an optional free-threaded build (PEP 703) that removes the Global Interpreter Lock, letting Python threads run in true parallelism on multiple cores. It is **not** the default interpreter — you must explicitly install or build a `--disable-gil` Python 3.14.

This reference covers when to use it, pros and cons, how to use it, how to check dependency compatibility, and how it differs from the `InterpreterPoolExecutor`/subinterpreters feature covered in `references/async-patterns.md`.

## When to Use Free-Threaded Python

Use the free-threaded build when:

- **CPU-bound Python work** needs true multi-core parallelism and you want to avoid the process overhead and serialization cost of `ProcessPoolExecutor`.
- **I/O-bound work** already releases the GIL (most blocking I/O does), so the no-GIL build brings little benefit there — stick with `asyncio` + `run_in_thread` (see `references/async-patterns.md`).
- You want **shared mutable state between threads** without pickling or serialization (free-threading keeps a single address space; subinterpreters are isolated).
- Your dependencies **explicitly support free-threaded Python** (see "Dependency compatibility" below) — do not adopt it just because Python 3.14 exists.

## Pros and Cons

| Pros | Cons |
| ---- | ---- |
| True multi-core parallelism for Python threads (no GIL) | Requires a special `--disable-gil` build, not the default 3.14 interpreter |
| Shared memory, no pickling overhead between threads | Not all C extensions and packages are compatible yet |
| Single process, simpler deployment than `ProcessPoolExecutor` | Project baseline is Python 3.12; free-threaded 3.14 is unavailable until the floor moves |
| Drops in for `threading.Thread`, `ThreadPoolExecutor`, `concurrent.futures` | Some packages may silently misbehave or crash without a free-threaded build |
| Works with existing `asyncio` code alongside threads | `Py_GIL_DISABLED` runtime flag must be checked at runtime if behavior depends on it |

## How to Use It

### 1. Install a free-threaded Python 3.14

The default `python3.14` from python.org or most package managers still has the GIL. You need the free-threaded variant, typically labelled `3.14t` or built with `--disable-gil`:

```bash
# With python-build / pyenv, build from source with the free-threaded flag
python-build --disable-gil 3.14.0 ~/.pyenv/versions/3.14t

# Or use a distributor that ships a free-threaded build (check your package manager)
```

Verify at runtime:

```python
import sys
import sysconfig

print(sysconfig.get_config_var("Py_GIL_DISABLED"))  # 1 on a free-threaded build
```

### 2. Create a virtual environment with it

```bash
python3.14t -m venv .venv
source .venv/bin/activate
```

### 3. Use threads as normal

`threading`, `ThreadPoolExecutor`, and `concurrent.futures` now run in parallel without GIL contention:

```python
from concurrent.futures import ThreadPoolExecutor


def cpu_bound(x: int) -> int:
    return sum(i * i for i in range(x))


with ThreadPoolExecutor(max_workers=4) as executor:
    results = list(executor.map(cpu_bound, range(100)))
```

## Dependency Compatibility

Free-threaded Python changes the ABI for C extensions. A package built for the GIL build may crash or misbehave under `--disable-gil` unless it is also built for the free-threaded ABI.

### How to check

**Check the wheel tags.** Free-threaded CPython 3.14 wheels use the `cp314t` ABI tag (the `t` marks the free-threaded ABI):

```
package-1.0.0-cp314-cp314t-manylinux_2_17_x86_64.manylinux2014_x86_64.whl
```

The `cp314t` part means "CPython 3.14, free-threaded ABI". If a package only ships `cp314` (no `t`), it is built for the GIL build and may not be safe under `--disable-gil`.

**Check the package's documentation / PyPI page.** Projects that support free-threading usually state it explicitly and publish `cp314t` wheels.

**Test in a free-threaded venv.** Install your dependencies into a `3.14t` virtual environment and run your test suite and any stress/load tests. Crashes, segfaults, or hangs under load are the clearest signal of incompatibility.

**Check `sysconfig` at runtime** if your code needs to adapt:

```python
import sysconfig

if sysconfig.get_config_var("Py_GIL_DISABLED"):
    # Running on a free-threaded build — true thread parallelism available
    ...
else:
    # GIL build — threads are serialised by the GIL
    ...
```

### Rule

Do not adopt free-threaded Python until your direct dependencies (and their transitive C extensions) publish or build `cp314t` wheels. A single incompatible C extension can crash the whole process.

## The 3.12-Baseline Caveat

This project's baseline is **Python 3.12** (`requires-python = ">=3.12"` in `pyproject.toml`, `default_language_version.python = "3.12"` in `prek.toml`). Free-threaded Python 3.14 (`--disable-gil` build) is **not available on the 3.12 baseline** — it is a 3.14-only build option.

Adopt free-threading only once the project's Python floor moves to 3.14. Until then, write code that works correctly under both:

- Prefer `asyncio` for concurrency (the project is async-first).
- Keep thread-based code GIL-agnostic: do not rely on true parallelism from threads, and do not assume the GIL is absent.
- Guard any free-threaded-specific behaviour behind a `sysconfig.get_config_var("Py_GIL_DISABLED")` check.

## Free-Threading vs. Subinterpreters (`InterpreterPoolExecutor`)

These are **different** Python 3.14 features and are often confused:

| | Free-threading / no-GIL (PEP 703) | Subinterpreters / `InterpreterPoolExecutor` (PEP 734) |
|---|---|---|
| **What it does** | Removes the GIL so threads run in parallel | Runs code in isolated subinterpreters, each with its own GIL |
| **Build required** | `--disable-gil` Python 3.14 build | Standard Python 3.14 interpreter |
| **Memory / state** | Shared address space, shared objects | Isolated interpreters; data must be shared via pickling or shareable types |
| **Parallelism** | True multi-core for Python threads | True multi-core across interpreters |
| **Overhead** | Low (single process) | Higher (per-interpreter isolation) |
| **Best for** | CPU-bound Python work needing shared state | CPU-bound work that can be isolated, C extensions that release the GIL |

`InterpreterPoolExecutor` is covered in `references/async-patterns.md` ("InterpreterPoolExecutor" section) and carries the same 3.12-baseline caveat. Free-threading is a separate opt-in build — using one does not require the other.

## Related

- [`async-patterns.md`](async-patterns.md) — `InterpreterPoolExecutor`/subinterpreters (PEP 734), `run_in_thread`, `ThreadPoolExecutor` usage
