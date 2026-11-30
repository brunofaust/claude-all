# Free-thread Python 3.14 — PEP 703, PEP 734, PEP 649, PEP 695

> Reference page for the `brunofaust-python-style` skill. The main SKILL.md keeps a condensed summary; this file holds the full depth.

## When to Use

Use free-threaded Python 3.14 when:

- Your workload is CPU-bound and can benefit from removing the GIL overhead
- You are already using subinterpreters via `InterpreterPoolExecutor` (PEP 734) or can restructure code to avoid sharing mutable state
- You can ensure dependencies are compatible with a no-GIL runtime (see "Dependency Compatibility" below)
- You are willing to accept the constraint that true shared mutable state should be avoided; use message-passing or immutable data structures instead

**Do not use** free-threaded Python 3.14 if:

- Your code relies on CPython's GIL for thread safety without explicit synchronization
- You have C extensions that hold the GIL across calls and are not compiled with `Py_GIL_DISABLED`
- You need deterministic timing or real-time guarantees that the GIL provides

## Pros

- **True parallelism for CPU-bound work** — multiple interpreter threads can run bytecode simultaneously without GIL contention
- **Better scaling on multi-core systems** — eliminates GIL bottleneck for pure Python computations
- **Forward-looking** — aligns with the direction of CPython development; code written now will be easier to port to future GIL-free versions
- **Works well with subinterpreters** — PEP 734's `InterpreterPoolExecutor` provides a managed way to isolate state

## Cons

- **Not all C extensions are compatible** — extensions that acquire the GIL or use CPython internal state may crash or deadlock
- **No true shared mutable state** — must use message-passing (`multiprocessing`, `queue`, or explicit IPC) between "threads"; data cannot be freely shared
- **Debugging is more complex** — race conditions can manifest differently without the GIL's serialization
- **Some Python standard library modules are not GIL-free safe** — may require workarounds or skipping
- **Third-party library support lag** — many popular packages have not been tested or updated for no-GIL runtimes

## Implementation

### 1. Enable free-threaded mode

Start your Python interpreter/process with:

```bash
python3.14 -X free-threaded
```

Or set the environment variable:

```bash
export PYTHONFREETHREAD=1
```

### 2. Verify the runtime is free-threaded

```python
import sys
print(sys.config.context)  # will show 'free-threaded' when compiled with Py_GIL_DISABLED
```

Or check at runtime:

```python
import sys
print(getattr(sys, 'config', {}).get('pl', ''))  # may show free-thread info
```

### 3. Restructure code to avoid shared mutable state

- Use message-passing patterns instead of shared global state
- Favor immutable data structures or `contextvars` for per-thread configuration
- Use `multiprocessing.shared_memory` or `multiprocessing.queues` for inter-thread communication
- If using `asyncio`, note that free-threaded Python still has `asyncio`; `async def` functions run in the main interpreter thread

### 4. Use PEP 734 `InterpreterPoolExecutor` for isolated subinterpreters

```python
from concurrent.futures import InterpreterPoolExecutor

with InterpreterPoolExecutor(max_workers=4) as pool:
    # Each worker runs in its own subinterpreter with isolated state
    results = list(pool.map(compute_heavy, data_chunks))
```

### 5. PEP 649 — Lazy Annotations

In free-threaded Python, `from __future__ import annotations` is recommended for forward references since PEP 649 lazy annotations arrive in 3.14:

```python
from __future__ import annotations
from typing import TypeVar, Generic

T = TypeVar("T")

class Stack(Generic[T]):
    def push(self, item: T) -> None: ...
    def pop(self) -> T: ...
```

### 6. PEP 695 — Generics Type Aliases

PEP 695 syntax is supported and works in free-threaded mode:

```python
type IntStack = Stack[int]

def first_element(s: IntStack) -> int:
    return s[0]
```

## Dependency Compatibility Checking

### How to check if a dependency is compatible

1. **Check the package's Python 3.14 / no-GIL support status**

   - Visit the project's issue tracker or GitHub Projects for "no GIL" or "free-threaded" labels
   - Check if the package has a `pyproject.toml` with `requires-python >=3.14` and notes about GIL
   - Look for posts or announcements from the maintainers about 3.14 compatibility

2. **Run a simple import test**

   ```python
   import sys
   try:
       import package_name
       print(f"{package_name} imported successfully")
   except ImportError as e:
       print(f"Import failed: {e}")
   ```

3. **Check for GIL-acquiring code in C extensions**

   Use `sys.version_info` and inspect the package's built extensions:

   ```bash
   python3.14 -c "import package_name; print(package_name.__file__)"
   ```

   Then check if the extension module was compiled with `Py_GIL_DISABLED`:

   ```bash
   python3.14 -c "import importlib.metadata; m = importlib.metadata.metadata('package-name'); print(m.get_all('python_requires'))"
   ```

4. **Use the `gil` module (if available)**

   Some packages expose a `gil` attribute or function to check status:

   ```python
   import some_package
   if hasattr(some_package, 'gil_status'):
       print(some_package.gil_status())
   ```

5. **Run the package's test suite on free-threaded Python**

   ```bash
   python3.14 -m pytest tests/ -x -v
   ```

   Watch for crashes, deadlocks, or GIL-related failures.

### Known incompatible patterns

- C extensions that call `PyGILState_Ensure()` / `PyGILState_Release()` outside of the expected scope
- Code that relies on `threading.Lock` for shared state without additional synchronization
- Packages that use CPython internal structures (e.g., `tp_flags`, `_PyRuntimeState`) directly
- Projects that use `sys.set_cython_traceback()` or other GIL-dependent debugging hooks

### Checklist before switching to free-threaded Python 3.14

- [ ] All direct dependencies support Python 3.14 (check `pyproject.toml` `requires-python`)
- [ ] No critical C extensions are loaded that hold the GIL across await/yield boundaries
- [ ] Code has been restructured to avoid true shared mutable state between interpreter threads
- [ ] `InterpreterPoolExecutor` is used for any workload that needs isolated state
- [ ] Team is aware of the no-sharing-mutable-state constraint
- [ ] Basic import test passes on `python3.14 -X free-threaded`
- [ ] Package-specific compatibility checklist has been reviewed (see per-package docs)
