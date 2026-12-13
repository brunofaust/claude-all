# Free-threaded Python (no-GIL) — reference

> Reference page for the `brunofaust-python-style` skill. The main SKILL.md keeps a condensed summary; this file holds the full depth.

## What free-threading is

CPython 3.14 introduces a free-threaded build (CPython without the Global Interpreter Lock, PEP 703). Multiple Python threads can run Python code in parallel on multiple cores at the same time, without the GIL serializing bytecode execution. The interpreter build is identified by the `t` ABI tag suffix — e.g. `3.14t` — and is installed alongside, not instead of, the regular `3.14` build.

This is an **opt-in interpreter choice**, not a language change. Your code does not need to be rewritten to run under a free-threaded interpreter; regular single-threaded and async programs keep working unchanged. The baseline of this project remains Python 3.12+ (see `prek.toml` `default_language_version.python = "3.12"` and `pyproject.toml` `requires-python = ">=3.12"`), so free-threading is documented here as a 3.14t-only option you can adopt per project, not as a new project-wide floor.

## When to use free-threading

**Use it when:**
- Your workload is CPU-bound and genuinely parallelizable across cores (data processing, image/audio transforms, numerical computation, serialization at scale), and you currently pay a GIL tax on multi-threaded work.
- You run many threads that do mostly-Python work and want true core-level parallelism without shipping separate processes.
- You control the runtime environment (you install the interpreter yourself) and can pin a `3.14t` build in CI and deployment.

**Do not use it when:**
- Your work is I/O-bound (network, database, disk). Async already overlaps I/O without threads; free-threading adds complexity for no gain there.
- You depend on C extensions that are not free-thread compatible. A single incompatible extension serializes everything that touches it and can crash the interpreter if it assumes the GIL.
- You need to support older Python versions or run on managed runtimes that only ship regular builds.
- You want "free speed" for async code — async code already runs on one thread and free-threading does not make `await` faster.

## Pros and cons

### Pros

- True multi-core parallelism for Python-level, CPU-bound work without the GIL.
- No need to spawn processes or use `multiprocessing` for shared-memory parallel work; threads share memory naturally.
- Async code continues to work unchanged — free-threading is orthogonal to `asyncio`.

### Cons

- Only the `3.14t` interpreter build provides it; regular `3.14` and older versions still have the GIL.
- C extensions must be rebuilt and verified for free-thread compatibility (`cp314t` ABI / `abi3` with the free-threaded flag). Incompatible extensions can deadlock or crash.
- Some stdlib and third-party modules still assume the GIL internally; behavior can differ between regular and free-threaded builds.
- Debugging race conditions in multi-threaded Python is harder than in single-threaded or async code.
- Tooling (linters, type checkers, prek hooks) must run under `3.14t` too if you want them to validate free-threaded execution.

## How to implement it

### Install the free-threaded interpreter

Use `uv` to install a free-threaded Python:

```bash
uv python install 3.14t
uv python pin 3.14t   # in a project that opts into free-threading
```

Or with the `uv` project-local Python:

```bash
uv python install 3.14t --preview
```

### Detect free-threading at runtime

```python
import sys

if hasattr(sys, "_is_gil_enabled"):
    gil_enabled = sys._is_gil_enabled()
else:
    # Python < 3.13t or a regular build: the GIL is always present
    gil_enabled = True

print(f"GIL enabled: {gil_enabled}")
```

`sys._is_gil_enabled()` returns `False` on a free-threaded build where the GIL is disabled, `True` otherwise. It is available from Python 3.13t onward.

### Write free-thread-safe code

- Prefer immutable data and avoid shared mutable state between threads.
- Protect shared mutable state with `threading.Lock` or use `queue.Queue` for hand-off.
- Do not rely on the GIL to make operations atomic (e.g. `list.append` is no longer guaranteed atomic without the GIL).
- Keep async code async; do not replace `await` with threads just because free-threading exists.

### Keep the 3.12 baseline

The project pins Python 3.12 everywhere. Free-threading requires `3.14t`, so adopting it is a per-project, opt-in decision. Do not change `prek.toml`, `pyproject.toml`, or the SKILL.md core principle (`Python 3.12+`) to raise the floor to `3.14t`.

## Checking dependency compatibility

Because the project standardizes on `uv`, use `uv` to check whether your dependencies work under free-threaded Python 3.14:

```bash
uv pip compile --python-version 3.14t
```

This resolves and compiles your dependency requirements as if targeting a `3.14t` interpreter, surfacing packages that lack free-thread-compatible wheels.

### What to look for

1. **ABI tags:** Free-threaded wheels carry the `cp314t` ABI tag (or `abi3` built with the free-threaded flag). A regular `cp314` wheel is not usable on a `3.14t` interpreter.
2. **`--only-binary :all:`:** Prefer wheels over source builds so you inspect the shipped ABI tag rather than compiling from source:
   ```bash
   uv pip compile --python-version 3.14t --only-binary :all:
   ```
3. **Test import under `3.14t`:** Install the locked set into a `3.14t` venv and import each top-level package; failures or crashes point at incompatible C extensions.
4. **`sys._is_gil_enabled()` check in CI:** Assert the interpreter is free-threaded in the test environment so compatibility checks actually run against `3.14t`.

If a dependency is incompatible, pin it to a version with a `cp314t` wheel, find a free-threaded alternative, or keep that project on the regular `3.14`/`3.12` build.
