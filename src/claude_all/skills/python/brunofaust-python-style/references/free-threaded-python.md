# Free-threaded Python 3.14 (no-GIL)

> Reference page for the `brunofaust-python-style` skill. The main SKILL.md keeps
> a condensed summary; this file holds the full depth.

Python 3.14 ships a **free-threaded CPython build** (PEP 703) — the interpreter runs
without the Global Interpreter Lock, so multiple OS threads can execute Python bytecode
in parallel. It is installed as a separate interpreter (e.g. `python3.14t`) alongside the
regular GIL build (`python3.14`), not a replacement for it. The project's baseline stays
on Python 3.12 with the GIL; this reference describes how to adopt free-threading
optionally, not how to switch the baseline.

## When to use free-threading

| Situation | Free-threaded build |
| --------- | ------------------- |
| CPU-bound pure Python doing parallel computation across cores | Good fit — threads can run in parallel without the GIL |
| Asyncio-based services (this stack's default) | No benefit — asyncio is single-threaded concurrency |
| Blocking I/O already offloaded with `run_in_thread()` | Marginal — threads already run, just serially under the GIL |
| CPU-bound C extensions (Polars, DeltaTable) that release the GIL | Already parallel under the GIL; free-threading adds little |
| Code relying on GIL-implied atomicity (e.g. `dict`/`list` mutations as locks) | **Do not use** — thread-safety must be explicit |

Prefer `run_in_thread()` (owned thread pool) for blocking I/O and `asyncio` for concurrent
I/O on the 3.12+ baseline. Reach for the free-threaded build only when you have measured
a CPU-bound pure-Python bottleneck that the GIL serializes and you cannot move it to a
process pool.

## Pros and cons

| Pros | Cons |
| ---- | ---- |
| True multi-core parallelism for pure-Python CPU work | Not every package ships free-threaded wheels (`cp314-cp314t`) |
| Threads share memory — simpler than `ProcessPoolExecutor` for some patterns | C extensions must be audited for thread-safety; GIL-implied atomicity is gone |
| Lower overhead than processes for fine-grained parallel work | Two interpreters to build, test, and deploy (GIL + free-threaded) |
| `sys._is_gil_enabled()` lets code detect the build at runtime | Debugging race conditions is harder than with the GIL |

## How to implement it

Install the free-threaded interpreter alongside the regular one, then target it explicitly
for the workloads that benefit:

```bash
# Example: install free-threaded CPython 3.14 (name varies by installer)
# uv python install 3.14t --preview   # conceptual; exact flag depends on the toolchain
```

In code, detect the build at runtime rather than assuming it:

```python
import sys


def is_free_threaded() -> bool:
    """Return True when running on the free-threaded (no-GIL) CPython build."""
    return not sys._is_gil_enabled()
```

`sys._is_gil_enabled()` returns `False` on the free-threaded build and `True` on the
regular GIL build (PEP 703). Gate free-threaded-only code paths on it so the same source
runs on both interpreters.

## Dependency compatibility

A dependency is compatible with the free-threaded build only if it ships a
**free-threaded wheel** (`cp314-cp314t` tag for CPython 3.14 free-threaded) or a
universal wheel (`py3-none-any` / `abi3`) that is thread-safe. A regular wheel
(`cp314-cp314`) imports on the free-threaded interpreter but is *not guaranteed* to be
thread-safe — its C extensions may assume the GIL.

Check compatibility reproducibly:

1. **Inspect wheel tags** of each dependency's published wheels. Look for
   `cp314-cp314t` (free-threaded compatible) vs `cp314-cp314` (GIL build only) vs
   `py3-none-any` / `abi3` (compatible with both, provided the code itself is
   thread-safe). Do not assume a package is compatible because it imports.

2. **Verify at runtime on the free-threaded interpreter.** Import each dependency under
   `python3.14t` and call `sys._is_gil_enabled()` — it must return `False`. Exercise the
   code paths you use under concurrent threads to surface race conditions that the GIL
   previously masked.

   ```python
   import sys

   print(sys._is_gil_enabled())  # False on the free-threaded build, True otherwise
   ```

   Note: this check itself **requires a free-threaded interpreter** (`python3.14t`);
   running it under the regular GIL build always prints `True` and tells you nothing
   about free-threaded compatibility.

There is no official `pip --free-threaded` flag; rely on wheel-tag inspection plus
runtime validation under the free-threaded interpreter. Wheel availability varies by
package — describe the method rather than assuming universal support.
