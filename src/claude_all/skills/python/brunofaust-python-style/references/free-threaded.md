# Free-threaded Python 3.14 (PEP 703)

> Reference page for the `brunofaust-python-style` skill. The main SKILL.md keeps a condensed summary; this file holds the full depth.

Python 3.14 offers a free-threaded (no-GIL) CPython build via [PEP 703](https://peps.python.org/pep-0703/). It is an opt-in interpreter build: the Global Interpreter Lock is disabled, so threads can run Python code in parallel on multiple cores instead of being serialised by the GIL.

This reference covers when to consider it, the trade-offs, how to implement it, and how to check whether your dependencies are compatible.

## When to use

Use the free-threaded build when your workload is **CPU-bound and genuinely parallelisable across threads**, and you already spend time working around the GIL:

- Heavy numeric or data-processing work done in pure-Python threads (not already offloaded to C extensions, Polars, or NumPy that release the GIL).
- I/O-bound services where the GIL still serialises CPU work between await points, and you want true thread-level parallelism without adding processes.
- Replacing `multiprocessing` with `threading` to avoid process startup cost and IPC complexity.

Do **not** use it just because it is new. Async asyncio code (`async def`, `TaskGroup`, `run_in_thread`) already handles concurrency well on the regular build, and the free-threaded build adds compatibility risk. If your bottleneck is I/O or you use libraries that release the GIL (Polars, NumPy, cryptography), the regular build is the safer default.

## Pros and cons

| Pros | Cons |
| --- | --- |
| True multi-core parallelism in threads; no GIL serialisation of Python bytecode. | Not all third-party packages ship free-threaded wheels; some extensions crash or deadlock. |
| Can replace `multiprocessing` with lighter `threading` in CPU-bound paths. | C extensions built for the GIL build may segfault under the free-threaded build unless rebuilt with the free-threaded ABI (`cp314t`). |
| Simpler shared-memory concurrency (no pickling, no IPC). | Debugging is harder — data races and deadlocks appear that cannot occur under the GIL. |
| Lower memory than multiple processes for some workloads. | `sys._is_gil_enabled()` is False, so code that assumes the GIL (e.g. lazy in-memory caches without locks) can corrupt state. |

## How to implement

### 1. Install the free-threaded CPython 3.14 build

Use a Python manager that ships free-threaded builds (e.g. `uv python install 3.14t --preview` or `pyenv` with the `t` variant), or build CPython from source with `--disable-gil`. The interpreter is a separate installation from the regular 3.14 build; they can coexist.

```bash
uv python install 3.14t --preview
uv python pin 3.14t
```

### 2. Create a dedicated virtual environment

Always use a fresh virtualenv for the free-threaded build. Never reuse an env created with the regular interpreter, because extension modules compiled against the GIL build are not compatible.

```bash
uv venv --python 3.14t
source .venv/bin/activate
```

### 3. Detect the free-threaded build at runtime

Use the interpreter's runtime flags so your code and tests can branch on whether the GIL is enabled:

```python
import sys


def is_free_threaded() -> bool:
    """Return True when running under the free-threaded (no-GIL) CPython build.

    CPython 3.14 exposes ``sys._is_gil_enabled()``; it returns ``False`` on the
    free-threaded build and ``True`` on the regular build. Older interpreters do
    not have the function, so the default assumes the GIL is enabled.
    """
    return not getattr(sys, "_is_gil_enabled", lambda: True)()


def gil_enabled() -> bool:
    """Return True when the GIL is enabled."""
    return getattr(sys, "_is_gil_enabled", lambda: True)()
```

The `getattr(..., lambda: ...)` guards keep the module importable on older interpreters (3.13 and below) where these functions do not exist.

### 4. Guard GIL-dependent code

If you rely on the GIL for implicit atomicity (e.g. unsynchronised dict/list mutation from multiple threads), add explicit locks under the free-threaded build:

```python
import threading
import sys

_free_threaded = not getattr(sys, "_is_gil_enabled", lambda: True)()
_lock = threading.Lock() if _free_threaded else None


class Counter:
    def __init__(self) -> None:
        self._value = 0

    def increment(self) -> None:
        if _lock is not None:
            with _lock:
                self._value += 1
        else:
            # GIL build: the GIL makes this simple increment effectively atomic.
            self._value += 1
```

Prefer designing code that is correct under both builds rather than branching everywhere: use locks, queues, or immutable data where threads share mutable state.

## How to check dependency compatibility

Compatibility must be checked in layers — no single signal is sufficient on its own.

### Layer 1: Run the project's test suite under the free-threaded build (definitive)

This is the only check that proves your code and its dependencies work together without the GIL. Install your project and its dev/test dependencies into the free-threaded venv and run the full suite:

```bash
uv venv --python 3.14t
source .venv/bin/activate
uv sync --all-groups
python -m pytest -q
```

Watch for crashes, segfaults, deadlocks, and intermittent failures that only appear with real thread parallelism. Run with concurrency (`pytest -n auto`) to exercise threading paths more aggressively.

### Layer 2: Check PyPI free-threaded wheel/ABI tags

Free-threaded CPython 3.14 uses the `cp314t` ABI tag and `abi3`-style free-threaded wheels. For each direct dependency, confirm it publishes a free-threaded wheel (filename contains `cp314t`) or documents free-threaded support. Wheels without the `t` tag are built for the GIL build and may not load under the free-threaded interpreter.

Tools such as `pip` resolve the correct tag automatically when you install under the free-threaded interpreter — if a package has no compatible wheel, `pip` will fall back to building from source (which requires a C compiler and the free-threaded CPython headers).

### Layer 3: Run `pip check` for dependency consistency

After installing into the free-threaded venv, run:

```bash
pip check
```

This verifies that installed packages are mutually consistent (no missing or conflicting requirements). It does **not** prove GIL-safety, but it catches mismatched or broken installs that would produce confusing failures under either build.

### Layer 4: Add runtime detection to tests

Guard tests that assume the GIL so they skip or adapt under the free-threaded build:

```python
import sys
import pytest


_skip_if_free_threaded = pytest.mark.skipif(
    not getattr(sys, "_is_gil_enabled", lambda: True)(),
    reason="test assumes GIL serialisation",
)


@_skip_if_free_threaded
def test_dict_mutation_is_atomic_under_gil() -> None:
    ...
```

And add a smoke test that asserts the interpreter is detected correctly:

```python
def test_free_threaded_detection() -> None:
    import sys

    assert not getattr(sys, "_is_gil_enabled", lambda: True)() in (True, False)
```

### Recommended order

1. Install free-threaded CPython 3.14 and create a dedicated venv.
2. `uv sync --all-groups` into that venv.
3. `pip check` for consistency.
4. Run the full test suite under the free-threaded interpreter (the definitive check).
5. Confirm key dependencies ship `cp314t` wheels or document free-threaded support.
6. Add runtime-detection guards to any test that assumes GIL behaviour.

## Decision checklist

Before adopting the free-threaded build in `myapp`:

- [ ] The workload is CPU-bound and benefits from true thread parallelism.
- [ ] Async alone (`asyncio`, `TaskGroup`, `run_in_thread`) does not meet the requirement.
- [ ] All direct dependencies publish `cp314t` wheels or build cleanly from source.
- [ ] The full test suite passes under the free-threaded interpreter.
- [ ] Shared mutable state between threads is protected by locks or is immutable.
- [ ] No code relies on GIL-implied atomicity without an explicit lock.
- [ ] CI runs tests under both the regular and free-threaded builds.
