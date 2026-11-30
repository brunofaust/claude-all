# Free-threading — Python 3.14

> Reference page for the `brunofaust-python-style` skill. The main SKILL.md keeps a condensed summary; this file holds the full depth.

Python 3.14 introduces **free-thread mode**, which disables the global interpreter lock (GIL) to improve multi-threading performance. This reference covers when to use it, its trade-offs, how to enable it, and how to verify dependency compatibility.

---

## When to Use

Use free-thread mode when:

- Your application is **CPU-bound and thread-heavy**, and the GIL is the primary bottleneck.
- You are already using `threading` or `concurrent.futures.ThreadPoolExecutor` and want to scale across multiple cores without process-based overhead.
- You are willing to audit and fix your code for **thread safety** (no shared mutable state, proper locking, atomic operations).
- You are targeting Python 3.14+ exclusively and can control the runtime environment (e.g., CI, containers, embedded scripts).

**Do not use** free-thread mode if:

- Your code relies on GIL-protected shared state without explicit synchronization.
- You are using third-party C extensions that are not free-thread aware — they may crash or deadlock.
- You need deterministic GIL behavior for debugging or profiling purposes.
- You are supporting Python 3.12 or 3.13 compatibility without conditional logic.

---

## Pros and Cons

### Pros

- **True parallelism** — multiple threads can execute Python bytecode simultaneously, leverall multiple CPU cores.
- **Reduced overhead** — no need to spawn processes (multiprocessing) to bypass the GIL; lower memory footprint.
- **Better performance** for workloads that are both CPU-bound and I/O-bound with threading.
- **Simpler migration** from single-threaded code — just add the `-X free-threading` flag or `PYTHON_GIL=0` environment variable.

### Cons

- **Thread-safety requirements** — all shared mutable state must be properly synchronized; race conditions become possible.
- **C extension compatibility** — many popular C extensions (e.g., NumPy, Pandas, heavy users of the C API) are not free-thread aware and may crash or silently misbehave.
- **Debugging complexity** — race conditions are non-deterministic and harder to reproduce than GIL-related bottlenecks.
- **Third-party library failures** — libraries that assume the GIL may raise exceptions or produce incorrect results.
- **Not a silver bullet** — I/O-bound workloads may see little to no benefit, and the overhead of thread coordination can reduce performance in some cases.

---

## Implementation

### Enabling Free-Thread Mode

There are two ways to enable free-thread mode in Python 3.14:

1. **Command-line flag**:

   ```bash
   python -X free-threading my_script.py
   ```

2. **Environment variable**:

   ```bash
   PYTHON_GIL=0 python my_script.py
   ```

### Verifying Free-Thread Mode is Active

```python
import sys

# Python 3.14+ has the `sys.free_threaded` flag
if hasattr(sys, "free_threaded") and sys.free_threaded:
    print("Free-thread mode is active")
else:
    print("Free-thread mode is NOT active (running with GIL)")
```

### Example: Thread-Safe Counter

```python
import threading

# Safe for free-thread mode: each thread has its own counter
def increment_local(counter):
    for _ in range(100000):
        with threading.Lock():
            counter.value += 1

# Not safe: shared mutable state without synchronization
# counter = 0
# for _ in range(10):
#     t = threading.Thread(target=increment, args=(counter,))
#     t.start()
#     t.join()
```

### Conditional Support for Older Python Versions

```python
import sys

PY314 = sys.version_info >= (3, 14)

if PY314:
    # Enable free-thread mode
    import subprocess
    subprocess.run([sys.executable, "-X", "free-threading", "--version"])
```

---

## Checking Dependency Compatibility

Not all libraries work correctly in free-thread mode. Follow these steps to verify:

### 1. Check the Library's Free-Thread Status

Many libraries explicitly document free-thread support. Look for:

- Documentation mentioning "no-GIL", "free-threading", or `sys.free_threaded`.
- GitHub issues or release notes mentioning Python 3.14 GIL changes.
- `pyproject.toml` or `setup.cfg` classifiers indicating Python 3.14 compatibility.

### 2. Run a Compatibility Test

```python
import sys

def test_library_import(library_name):
    try:
        __import__(library_name)
        print(f"✓ {library_name} imports successfully")
        if hasattr(sys, "free_threaded") and sys.free_threaded:
            print(f"  (running in free-thread mode)")
        return True
    except ImportError as e:
        print(f"✗ {library_name} import failed: {e}")
        return False

# Example usage
test_library_import("json")      # stdlib, should work
test_library_import("orjson")    # typically free-thread aware
test_library_import("numpy")     # may have issues
test_library_import("pandas")    # may have issues
```

### 3. Stress Test with Multiple Threads

```python
import threading
import sys

def stress_test(library_name, iterations=100):
    """Test if a library works correctly with multiple threads."""
    errors = []

    def worker():
        try:
            for _ in range(iterations):
                getattr(__import__(library_name), "some_function")()
        except Exception as e:
            errors.append(str(e))

    threads = [threading.Thread(target=worker) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    if errors:
        print(f"✗ {library_name} had {len(errors)} errors in free-thread mode:")
        for err in errors[:5]:
            print(f"  - {err}")
        return False
    print(f"✓ {library_name} passed stress test")
    return True

# Only run if in free-thread mode
if hasattr(sys, "free_threaded") and sys.free_threaded:
    stress_test("json")
```

### 4. Known Incompatibilities

Be aware of these common issues in free-thread mode:

- **C extensions holding the GIL** — e.g., older versions of NumPy, Pandas, scikit-learn.
- **Thread-local state that is not truly thread-local** — `threading.local()` may behave differently.
- **Database drivers** — some synchronous drivers assume GIL protection.
- **Async libraries** — may have unexpected interactions with threaded execution.

### 5. Recommended Safe Libraries (Python 3.14+)

- `orjson` — fast JSON with free-thread awareness.
- `structlog` — thread-safe logging.
- `anyio` — async-friendly, GIL-independent.
- `multiprocessing` — still works, and with free-thread mode may have reduced overhead.

---

## Additional Notes

- Free-thread mode is **3.14+ only**. Code running on 3.12 or 3.13 will either ignore the flag or raise an error.
- The `-X free-threading` flag is **ignored on Python < 3.14**.
- Consider adding `from __future__ import annotations` and `TYPE_CHECKING` guards when writing code that conditionally uses free-thread features, since annotations are evaluated eagerly on the 3.12 baseline.
- Update your `pyproject.toml` `requires-python` to `>=3.14` if your project exclusively targets free-thread mode, or keep `>=3.12` with conditional logic.
