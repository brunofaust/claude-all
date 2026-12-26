# Free-threaded Python 3.14 (no-GIL mode)

> Reference page for the `brunofaust-python-style` skill. The main SKILL.md keeps a condensed summary; this file holds the full depth.

Python 3.14 ships an opt-in free-threaded build of CPython: the GIL can be disabled so threads run Python bytecode in parallel. It is a separate interpreter build, not a runtime switch on a regular build. The baseline of this skill stays Python 3.12+ (see SKILL.md), so free-threaded mode is a deployment choice you make only when the project's floor is 3.14 — the same framing used for PEP 734 in `references/async-patterns.md`.

## When to use free-threaded mode

Use free-threaded Python when:

- The workload is CPU-bound and parallelism across cores matters more than single-thread throughput, and you do not want to pay `ProcessPoolExecutor` startup and serialization costs.
- You already pay for threads (async I/O offloading, request handlers) and want those threads to run Python code in parallel instead of serializing on the GIL.
- You are replacing multiprocessing with threading to cut memory (one interpreter, shared address space) while keeping true parallelism.

Do not use it when:

- The project floor is below 3.14 (free-threaded wheels and the free-threaded interpreter require 3.14).
- You rely on C extensions that are not distributed as free-threaded builds (`cp314t` ABI / `t` platform tag) — they crash or fall back to the GIL.
- You depend on subtle GIL-guarded assumptions (e.g. `dict` mutation safety across threads without locks) — these break silently without the GIL.

| Situation                              | Free-threaded threads? |
| -------------------------------------- | ---------------------- |
| CPU-bound pure Python (parsing, math)  | Yes — true parallelism |
| Blocking I/O (file, network)           | No — threads already suffice; no benefit |
| C extension (Polars, NumPy, orjson)    | Only if a free-threaded wheel exists |
| Shared mutable state between threads   | Only with explicit locking |
| Async-heavy service (`asyncio`, uvloop)| No — the event loop is single-threaded already |

## Pros and cons

### Pros

- True thread-level parallelism for CPU-bound Python code without multiprocessing serialization overhead.
- One interpreter and one address space — lower memory than `multiprocessing`, simpler shared-object patterns (still guarded by locks).
- Same code runs under a GIL-enabled build and a free-threaded build; you opt in per deployment with `-X gil=0` or `PYTHON_GIL=0`.

### Cons

- Not every C extension ships a free-threaded wheel; incompatible extensions force a GIL-enabled build or a fallback.
- Lock-free GIL assumptions break: `dict`, `list`, `set` operations that were "safe" under the GIL now need explicit `threading.Lock` when shared across threads.
- Free-threaded interpreter builds are larger and less widely mirrored than regular builds; base images must carry the `cp314t` / free-threaded variant.
- Profiling and debugging tools may have less mature support for no-GIL builds.

## How to implement it

1. Install the free-threaded interpreter build (for example the `cp314t` free-threaded Python from your package manager or python.org), not just a regular 3.14.

2. Confirm the GIL is off at runtime:

   ```python
   import sys

   print(sys._is_gil_enabled())  # False on a free-threaded build with -X gil=0
   ```

3. Opt in to no-GIL mode per invocation:

   ```bash
   # Command-line flag
   python3.14 -X gil=0 -m myapp

   # Environment variable
   PYTHON_GIL=0 python3.14 -m myapp
   ```

   On a GIL-enabled build these flags are accepted but the GIL stays on; check `sys._is_gil_enabled()` to be sure.

4. Audit shared mutable state. Where threads share `dict`/`list`/`set` objects, add explicit locking:

   ```python
   from threading import Lock

   _cache_lock = Lock()
   _cache: dict[str, object] = {}

   def get_cached(key: str) -> object | None:
       with _cache_lock:
           return _cache.get(key)

   def set_cached(key: str, value: object) -> None:
       with _cache_lock:
           _cache[key] = value
   ```

5. Rebuild or reinstall C extensions against the free-threaded ABI. Wheels carry the `t` tag for free-threaded builds (e.g. `cp314t`); install only free-threaded wheels, or fall back to a GIL-enabled build for extensions that lack one.

6. Deploy behind a feature flag or per-image variant so the project can roll back to the GIL-enabled build if an extension is incompatible. Keep `requires-python = ">=3.12"` in `pyproject.toml` — free-threaded mode is a runtime/deployment choice, not a baseline change.

## How to check dependency compatibility

1. Check `sys._is_gil_enabled()` at startup and fail fast if the build is GIL-enabled:

   ```python
   import sys

   if sys._is_gil_enabled():
       raise RuntimeError("free-threaded mode requires a no-GIL build (python3.14 -X gil=0)")
   ```

2. For each dependency with C extensions, confirm it publishes a free-threaded wheel:

   ```bash
   # List the tags pip would accept for a free-threaded build
   python3.14 -X gil=0 -m pip debug --verbose | grep -i "cp314t\|abi3\|t-"
   ```

   Look for the `t` tag in wheel filenames (e.g. `package-1.0.0-cp314t-cp314t-manylinux_2_17_x86_64.manylinux2014_x86_64.whl`).

3. Install into an isolated free-threaded environment and import every C-extension dependency:

   ```bash
   python3.14 -X gil=0 -m venv .venv-freethreaded
   source .venv-freethreaded/bin/activate
   python3.14 -X gil=0 -m pip install -r requirements.txt
   python3.14 -X gil=0 -c "import myapp.extensions; print('ok')"
   ```

4. Run the project's test suite under `-X gil=0` to surface races that only appear without the GIL:

   ```bash
   PYTHON_GIL=0 python3.14 -m pytest -n auto
   ```

5. If a dependency lacks a free-threaded wheel, pin it to a GIL-enabled build or find a pure-Python replacement, and document the gap in the project's `prek.toml` / CI matrix so the free-threaded image is not built with an incompatible dependency.
