# Free-Threaded Python 3.14

> Reference page for the `brunofaust-python-style` skill. The main SKILL.md keeps a condensed summary; this file holds the full depth.

## What is Free-Threaded Python 3.14?

Python 3.14 introduces an **experimental free-threaded build** compiled without the Global Interpreter Lock (GIL). In free-threaded mode, `sys._is_gil_enabled()` returns `False`, and pure Python code achieves true thread-level parallelism across multiple threads.

**Key distinction**: Free-threaded Python differs from `InterpreterPoolExecutor` (PEP 734). The latter uses subinterpreters each with their own GIL, while free-threaded Python eliminates the GIL entirely for true thread-level parallelism.

## When to Use Free-Threaded Python

| Scenario | Use Free-Threaded? | Reason |
|---|---|---|
| Pure Python CPU-bound work | ✅ Yes | True thread-level parallelism without GIL contention |
| C extensions that release the GIL | ⚠️ Conditional | Works if extensions properly release the GIL; otherwise deadlocks or correctness bugs |
| C extensions that hold the GIL | ❌ No | Will cause deadlocks or silent correctness bugs |
| I/O-bound work | ❌ No | No benefit over regular Python; use `run_in_thread()` instead |
| Shared mutable state across threads | ❌ No | Data races risk without GIL protection |
| Need compatibility with existing C extensions | ❌ No | Requires all dependencies to be GIL-aware |

## Implementation Pattern

### Detecting Free-Threaded Mode

```python
import sys

def is_free_threaded() -> bool:
    """Check if running on a free-threaded Python build."""
    return sys._is_gil_enabled() is False
```

### Conditional Code Path

```python
if is_free_threaded():
    # Use true thread-level parallelism for CPU-bound pure Python work
    # - Multiple threads run truly in parallel
    # - No GIL contention
    # - Must verify all C extensions are GIL-aware
    executor = "free-threaded mode"
else:
    # Use InterpreterPoolExecutor (PEP 734) for CPU-bound pure Python
    # - Subinterpreters each have their own GIL
    # - Better compatibility with existing C extensions
    executor = "InterpreterPoolExecutor (PEP 734)"
```

### Example: Parallel Pure Python Computation

```python
import threading
from typing import List

def compute_factorial(n: int) -> int:
    """CPU-bound pure Python computation."""
    result = 1
    for i in range(2, n + 1):
        result *= i
    return result

def compute_parallel(numbers: List[int]) -> List[int]:
    """Compute factorials in parallel using free-threaded Python."""
    results = [None] * len(numbers)

    def _worker(idx: int, n: int) -> None:
        results[idx] = compute_factorial(n)

    threads = []
    for i, n in enumerate(numbers):
        t = threading.Thread(target=_worker, args=(i, n))
        t.start()
        threads.append(t)

    for t in threads:
        t.join()

    return results
```

## Pros and Cons

### Pros

- **True thread-level parallelism** for pure Python CPU-bound work
- **No GIL contention** — multiple threads can execute Python bytecode simultaneously
- **Lower overhead** than `ProcessPoolExecutor` (no fork/spawn serialization)
- **Same API** as regular threading — minimal code changes required

### Cons

- **Experimental** — may change between Python 3.14.x releases
- **C extension compatibility** — extensions that don't release the GIL will cause deadlocks or silent correctness bugs
- **Tooling support** — debuggers, profilers, and C extension build tools may not yet support free-threaded Python
- **Data races** — incorrect GIL state assumptions can lead to race conditions in multi-threaded code
- **Third-party library compatibility** — some libraries may not be tested or optimized for free-threaded builds

## Dependency Compatibility Guidelines

### Check if Dependencies Are Compatible

1. **Verify GIL behavior**: Check each dependency's documentation or source to see if it properly releases the GIL during CPU-bound operations
2. **Test in free-threaded mode**: Run your test suite with `PYTHON_GIL=0` (or on a free-threaded build) and observe for failures
3. **Check for known issues**: Look for reported incompatibilities with free-threaded Python 3.14

### Common Dependency Patterns

| Dependency Type | Compatibility | Action |
|---|---|---|
| Pure Python only | ✅ Compatible | No changes needed |
| C extensions releasing GIL | ✅ Compatible | Verify with testing |
| C extensions holding GIL | ❌ Incompatible | Avoid free-threaded build |
| Mixed (some release, some hold) | ⚠️ Conditional | Test thoroughly; pin to 3.12 if issues arise |

### Compatibility Matrix Template

```markdown
| Dependency | Version | GIL Behavior | Free-Threaded Compatible |
|---|---|---|---|
| example-lib | 1.2.3 | releases GIL | Yes |
| example-c-ext | 2.0.0 | holds GIL | No |
| orjson | 3.8.0 | releases GIL | Yes |
| polars | 1.0.0 | releases GIL | Yes (with caveats) |
```

### Migration Strategy

1. **Start with a compatibility test suite** that runs the same tests on both regular and free-threaded Python
2. **Identify failing dependencies** and either update them or find alternatives
3. **Pin language_version** to 3.14 only after all transitive dependencies are verified compatible
4. **Maintain 3.12 fallback** — keep the project floor at 3.12 until free-threaded Python stabilizes

## Checking Free-Threaded Python at Runtime

```python
import sys

def check_gil_status() -> str:
    """Return human-readable GIL status."""
    if sys._is_gil_enabled():
        return "GIL enabled (regular Python 3.14+)"
    else:
        return "GIL disabled (free-threaded Python 3.14+)"

# Usage
print(check_gil_status())
```

## Relationship to InterpreterPoolExecutor (PEP 734)

| Feature | Free-Threaded Python | InterpreterPoolExecutor (PEP 734) |
|---|---|---|
| GIL state | Disabled entirely | Each interpreter has its own GIL |
| Parallelism model | True thread-level | Subinterpreter-level isolation |
| C extension compatibility | Requires GIL-aware extensions | Better compatibility (each interpreter isolated) |
| Overhead | Lower | Higher (interpreter setup) |
| Use case | Pure Python CPU-bound | CPU-bound with mixed extensions |
| Python version | 3.14 experimental | 3.14+ |

> **Recommendation**: Use `InterpreterPoolExecutor` (PEP 734) as the default for CPU-bound work when compatibility with C extensions is needed. Switch to free-threaded Python only when all dependencies are verified GIL-aware and you need maximum pure Python parallelism.

## Migration Checklist

- [ ] Verify `sys._is_gil_enabled()` returns `False` on target runtime
- [ ] Test all direct and transitive dependencies in free-threaded mode
- [ ] Identify and resolve any C extension GIL issues
- [ ] Pin `language_version` to 3.14 in `claude-all.json`
- [ ] Run full test suite under free-threaded Python
- [ ] Document any known incompatibilities
- [ ] Maintain 3.12 fallback until free-threaded Python stabilizes

## Further Reading

- [PEP 734 - InterpreterPoolExecutor](https://peps.python.org/pep-0734/)
- [Python 3.14 release notes](https://docs.python.org/3.14/whatsnew/3.14.html)
- [GIL-free Python builds discussion](https://discuss.python.org/t/gil-free-builds/)
