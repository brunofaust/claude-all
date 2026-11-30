# Free-threaded Python — PEP 703

> Reference page for the `brunofaust-python-style` skill. The main SKILL.md keeps
> a condensed summary; this file holds the full depth.

> **Note:** This file covers PEP 703 (free-threaded Python, no GIL), which is distinct
> from PEP 734 (`InterpreterPoolExecutor`) covered in `references/async-patterns.md` lines 400-435.
> The project's baseline is Python 3.12+, but free-threaded mode requires Python 3.14+.

## When to Use

Free-threaded Python (PEP 703) removes the Global Interpreter Lock (GIL) from a Python
interpreter, allowing true parallelism across multiple threads within a single process.

Use free-threaded Python when:

- You have CPU-bound Python code that is limited by the GIL (pure math, parsing, etc.)
- You want to avoid the overhead of `ProcessPoolExecutor` or spawning multiple processes
- Your code and all dependencies are compatible with a GIL-free interpreter
- You are already targeting Python 3.14+ as your project floor

**Do not use free-threaded Python when:**

- You rely on third-party C extensions that hold the GIL and are not PEP 703 compatible
- You need to share mutable state between threads without explicit synchronization
- You are on Python < 3.14 (the project baseline is 3.12+, but free-threaded mode is
  only available from 3.14+)
- Your codebase expects the GIL's serialization behavior for thread safety

## Core Concepts

### PEP 703 — Free-threaded Interpreter

- The GIL is removed at interpreter startup when `PYTHON_GIL=0` is set or when the
  interpreter is created with `free-threaded` mode
- All threads run in the same process but no longer contend for the GIL
- Each thread can execute Python bytecode in parallel on multiple CPU cores
- The `sys._current_frames()` and `threading` module behave similarly, but without GIL contention

### Key differences from the default (GIL-enabled) Python:

| Aspect                  | GIL-enabled Python          | Free-threaded Python (PEP 703) |
| ----------------------- | --------------------------- | ------------------------------ |
| Thread parallelism      | Only one thread runs at a time | Multiple threads run truly in parallel |
| GIL management          | Implicit, automatic         | Must be managed via `PYTHON_GIL=0` |
| C extension compatibility | Most C extensions work as-is | C extensions holding the GIL may fail or serialize |
| Shared mutable state      | Safer (GIL provides serialization) | Requires explicit synchronization |
| Performance for CPU-bound | Limited by GIL              | Can scale with core count |

### Enabling free-threaded mode

```bash
# Method 1: Environment variable at startup
PYTHON_GIL=0 python your_script.py

# Method 2: Interpreter configuration
export PYTHON_GIL=0
python -X gil=0 your_script.py

# Method 3: Shebang line
#!/usr/bin/env PYTHON_GIL=0 python
```

## Pros and Cons

### Pros

- **True parallelism for CPU-bound Python code** — no GIL contention, can scale with core count
- **Lower overhead than ProcessPoolExecutor** — sub-interpreters within one process
- **Better memory sharing** — no need to pickle data between processes
- **Future-proof** — PEP 703 is the direction for Python's concurrency model

### Cons

- **C extension incompatibility** — many popular C extensions (numpy, pandas, database drivers, etc.) hold the GIL and may not work correctly or may deadlock
- **Requires Python 3.14+** — not available on the 3.12+ baseline
- **Explicit synchronization needed** — race conditions were previously hidden by the GIL
- **Debugging complexity** — thread interleaving is less predictable than GIL-serialized execution
- **Package compatibility uncertainty** — third-party packages may need updates for PEP 703

## Implementation Guidance

### 1. Project Setup

Update `pyproject.toml` to set the minimum Python version:

```toml
[project]
requires-python = ">=3.14"

[tool.ruff]
target-version = py314
```

### 2. Enable Free-threaded Mode

Add to your project's startup or CI configuration:

```bash
# In CI/CD or deployment scripts
PYTHON_GIL=0 poetry run your-command

# Or set it globally
export PYTHON_GIL=0
```

### 3. Check Dependency Compatibility

Run a compatibility check to identify C extensions that may not work:

```python
import sys
import _thread

# Check if we're running in free-threaded mode
is_free_threaded = sys._current_frames()  # may raise AttributeError in GIL mode

# List extensions that may have issues
import subprocess
result = subprocess.run(
    ["python", "-c", "import sys; print(sys.version)"],
    capture_output=True, text=True
)
print(result.stdout)
```

### 4. Test Critical Paths

Verify that your core dependencies work in free-threaded mode:

```bash
PYTHON_GIL=0 python -m pytest tests/ -x -q
```

### 5. Handle C Extension Issues

If a C extension doesn't work in free-threaded mode:

- Check if the extension author has PEP 703 compatibility updates
- Consider falling back to `ProcessPoolExecutor` for that component
- Add a runtime guard:

```python
import os
import sys

def is_free_threaded_compatible() -> bool:
    """Check if the environment supports free-threaded operation."""
    try:
        # Attempt an operation that would fail with GIL-holding C extensions
        ...
        return True
    except Exception:
        return False

if not is_free_threaded_compatible():
    # Fallback to ProcessPoolExecutor or single-threaded mode
    ...
```

## Dependency Compatibility Checks

### How to check if dependencies are compatible with free-threaded Python

1. **Run your test suite in free-threaded mode:**

   ```bash
   PYTHON_GIL=0 python -m pytest tests/ -x -q
   ```

2. **Check for common C extension issues:**

   - `numpy`, `pandas`, `scipy` — may hold the GIL internally
   - Database drivers (psycopg2, pymysql, aiomysql) — check for PEP 703 compatibility
   - HTTP clients, crypto libraries — vary by package
   - Any C extension using `PyGILState_Ensure()` may need updates

3. **Use the `sys._is_gil_enabled()` diagnostic:**

   ```python
   import sys
   gil_enabled = sys._is_gil_enabled()  # True in GIL mode, False in free-threaded
   ```

4. **Consult the Python 703 compatibility wiki:** Check which packages have been updated for PEP 703 compatibility.

5. **Runtime guard pattern:**

   ```python
   import sys

   def check_gil_mode():
       """Warn if running in unexpected mode."""
       if not sys._is_gil_enabled():
           print(
               "WARNING: Running in free-threaded mode (GIL disabled). "
               "Some C extensions may not work correctly.",
               file=sys.stderr,
           )
   ```

### Compatibility table for common packages

| Package          | PEP 703 Status     | Notes                        |
| ---------------- | ------------------ | ---------------------------- |
| `numpy`          | Partial / WIP      | May work in some cases       |
| `pandas`         | Partial / WIP      | May work in some cases       |
| `psycopg2`       | Unknown            | Check package issue tracker  |
| `pyarrow`        | Unknown            | Check package issue tracker  |
| `aiohttp`        | Generally compatible | Pure Python                |
| `structlog`      | Fully compatible    | Pure Python                  |
| `orjson`         | Fully compatible    | Pure Python                  |
| `polars`         | Partial            | C extension, YMMV            |

> **Note:** This table is a working document — check each package's issue tracker for
> the latest PEP 703 compatibility status.

## Best Practices Summary

1. **Set the Python floor to 3.14** — free-threaded mode is only available from Python 3.14+
2. **Update `target-version = py314`** in ruff configuration
3. **Run your full test suite in free-threaded mode** before deploying
4. **Have a fallback plan** — be prepared to revert to GIL-enabled mode if critical dependencies fail
5. **Document C extension compatibility** — maintain a list of which packages are known to work
6. **Use explicit synchronization** — don't rely on the GIL for thread safety
7. **Test with `PYTHON_GIL=0` in CI** — catch incompatibilities early
8. **Monitor `sys._is_gil_enabled()`** — be aware of the GIL state at runtime
9. **Consider `ProcessPoolExecutor` as fallback** — for C extension-dependent code paths
10. **Update dependencies regularly** — PEP 703 compatibility is actively being added to many packages
