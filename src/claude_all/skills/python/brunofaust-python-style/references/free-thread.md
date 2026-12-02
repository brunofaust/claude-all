# Free-threading (no-GIL) — Python 3.14

> Reference page for the `brunofaust-python-style` skill. The main SKILL.md keeps a condensed summary; this file holds the full depth.

## What free-threading is

CPython's Global Interpreter Lock (GIL) lets only one thread execute Python bytecode at a time, so multi-threaded Python programs cannot run Python code in parallel on multiple cores. PEP 703 makes the GIL optional: a **free-threaded** build of CPython runs without the GIL, letting threads execute Python bytecode in parallel on multiple cores.

Free-threading is available starting with Python 3.13 (experimental free-threaded builds) and matures in Python 3.14. This skill's baseline stays at Python 3.12+, so free-threading is **opt-in documentation only** — no code in this skill requires it, and no baseline bump is implied by this reference.

Key concepts:

- **Free-threaded build**: CPython compiled with `--disable-gil`. The GIL is removed; multiple threads can run Python code simultaneously.
- **`PYTHON_GIL=0`**: environment variable that disables the GIL at runtime on a free-threaded build (or enables it on a default build where supported).
- **Free-threaded wheels**: distributions built with the `cp314t` ABI tag (the `t` suffix marks free-threaded). `pip` prefers them when installing into a free-threaded interpreter.
- **`sys._is_gil_enabled()`**: returns `True` if the GIL is enabled, `False` if the interpreter runs free-threaded.
- **`sysconfig`**: reports the `PYTHON_GIL` config variable and whether the build is free-threaded.

## When to use free-threading

Use free-threading when you need **true parallelism of Python code within a single process** and the alternatives are a poor fit:

- **CPU-bound parallel work** inside one process (parsing, math, data transformation) where `multiprocessing`/`ProcessPoolExecutor` overhead (pickling, memory duplication, IPC) is too high.
- **Many concurrent threads** doing mixed I/O and light CPU work where the GIL becomes the bottleneck and thread count is already high.
- **Replacing `multiprocessing` with `threading`** when shared in-process state (objects, caches, connections) must be accessed without pickling or serialization.
- **Async-adjacent workloads** that offload blocking calls to a thread pool and want those threads to run Python in parallel rather than serialized by the GIL.

Do **not** use free-threading when:

- The workload is I/O-bound and already served well by `asyncio` + a small thread pool — the GIL is not the bottleneck.
- You rely on C extensions that are not free-threaded compatible (see dependency compatibility below).
- You need the simplicity and battle-tested behavior of the GIL build; free-threaded builds are newer and some third-party code still assumes the GIL.

## Pros and cons

### Pros

- True multi-core parallelism for Python bytecode within one process.
- No pickling or IPC overhead compared with `multiprocessing`.
- Shared in-memory state accessible directly from multiple threads.
- Can reduce memory footprint vs. multiple processes.
- `threading` becomes a viable alternative to `asyncio`/`multiprocessing` for CPU-bound work.

### Cons

- Free-threaded builds are newer; some C extensions and third-party packages are not yet compatible or need rebuilds.
- Existing code that relies on GIL-induced atomicity (e.g. `list.append` from multiple threads being safe without a lock) can race; you must add explicit locking where needed.
- Reference-counting becomes more expensive (atomic operations), which can slow single-threaded code slightly.
- Debugging and profiling tools have less maturity on free-threaded builds.
- `Py_GIL_DISABLED` must be supported by every C extension your app uses; incompatible extensions crash or misbehave.

## How to implement it

### 1. Use a free-threaded interpreter

Build CPython from source with the GIL disabled:

```bash
./configure --disable-gil --enable-optimizations
make -j$(nproc)
make install
```

Or use a Python distributor that ships free-threaded builds (e.g. python.org free-threaded installers, conda-forge `python=3.14` with the free-threaded variant, Docker images tagged `-free-threaded`).

### 2. Disable the GIL at runtime

On a free-threaded build, the GIL is disabled by default. To confirm or to toggle it:

```bash
# Disable the GIL (free-threaded mode)
PYTHON_GIL=0 python myapp.py

# Enable the GIL (fall back to GIL behavior on a free-threaded build that allows it)
PYTHON_GIL=1 python myapp.py
```

### 3. Verify the GIL state at runtime

```python
import sys
import sysconfig

print("GIL enabled:", sys._is_gil_enabled())
print("Free-threaded build:", sysconfig.get_config_var("PYTHON_GIL"))
print("ABI tag:", sys.implementation.cache_tag)  # e.g. 'cpython-314' vs 'cpython-314t'
```

`sys._is_gil_enabled()` returns `False` when running free-threaded. `sysconfig.get_config_var("PYTHON_GIL")` reports whether the build supports disabling the GIL.

### 4. Install free-threaded wheels

Free-threaded distributions carry the `cp314t` ABI tag. `pip` selects them automatically on a free-threaded interpreter:

```bash
pip install mypackage
# pip prefers cp314t / free-threaded wheels when available
```

If no free-threaded wheel exists, `pip` falls back to the pure-Python wheel or builds from source. Prefer packages that publish free-threaded wheels; otherwise rebuild C extensions from source against the free-threaded headers.

Example `pyproject.toml` snippet (reference only — skill baseline remains 3.12):

```toml
[project]
requires-python = ">=3.12"
dependencies = [
    # prefer packages shipping cp314t wheels when on a free-threaded build
    "polars",
    "orjson",
]
```

## How to check dependency compatibility

### Import under a no-GIL build

Create a free-threaded virtualenv and import each dependency:

```bash
python3.14t -m venv .venv-ft
source .venv-ft/bin/activate
pip install -r requirements.txt
python -c "import sys, polars, orjson; print(sys._is_gil_enabled())"
```

If an import fails or crashes, the package is not free-threaded compatible (usually a C extension issue).

### Use pyfree_threaded

`pyfree_threaded` is a tool that inspects whether a package supports free-threaded CPython:

```bash
pip install pyfree_threaded
pyfree_threaded polars orjson
```

It reports which distributions ship free-threaded wheels (`cp314t`) and which lack them.

### Test with the GIL disabled

Run your test suite under `PYTHON_GIL=0` to surface races that only appear without GIL serialization:

```bash
PYTHON_GIL=0 python -m pytest tests/ -n auto
```

Focus on:

- Shared mutable state accessed from multiple threads.
- `threading` usage and any code assuming GIL-atomic operations.
- C extension calls that may hold or assume the GIL.

### Identify GIL-dependent C extensions

C extensions built against the GIL build can crash or corrupt state under free-threading. Check each compiled dependency:

- Does it publish a `cp314t` wheel? If not, it may not be free-threaded safe.
- Does it call GIL-dependent CPython C-API functions (e.g. `PyGILState_*`, `PyEval_*` without releasing the GIL)?
- Does it use static/global mutable state accessed without locks?

Audit compiled dependencies:

```bash
# List all installed packages (inspect each for compiled extensions separately)
pip list --format=freeze

# Inspect wheel tags for a package
pip download --no-deps --only-binary=:all: --platform manylinux_2_17_x86_64 --abi cp314t mypackage
# If no file downloads, no cp314t wheel exists
```

When a dependency lacks free-threaded support:

- Pin it to a version that publishes `cp314t` wheels, or
- Build it from source against the free-threaded headers, or
- Isolate it in a separate process (`multiprocessing`/`ProcessPoolExecutor`) that keeps the GIL, or
- Avoid free-threading until the dependency is compatible.

## Relationship to this skill's baselines

This skill's baseline remains **Python 3.12+**. Free-threading requires Python 3.13+ (experimental) or 3.14+, so:

- Do **not** add free-threaded-only syntax or APIs to code that must run on the 3.12 baseline.
- `concurrent.futures.InterpreterPoolExecutor` (PEP 734, Python 3.14) is covered in [`references/async-patterns.md`](async-patterns.md) as "not available on the 3.12 baseline" — the same constraint applies to free-threading features.
- Treat free-threading as an operational deployment choice, not a code change: run your existing 3.12-compatible code on a free-threaded interpreter after verifying dependency compatibility.
