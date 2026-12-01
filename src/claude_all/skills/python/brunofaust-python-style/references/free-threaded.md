# Free-threaded Python 3.14 (no-GIL) — reference

> Reference page for the `brunofaust-python-style` skill. The main SKILL.md keeps a condensed summary; this file holds the full depth.

## Overview

Python 3.14 ships an experimental **free-threaded CPython** build (`--disable-gil`) that removes the Global Interpreter Lock, letting multiple threads run Python bytecode in parallel. On the skill's current 3.12+ baseline this is **not** the default interpreter — it is an opt-in, separately-built CPython. This page covers when to use it, the trade-offs, how to enable it, and how to check whether your dependencies are compatible.

## When to use free-threaded Python 3.14

Use the free-threaded build only when all of the following hold:

- **You are CPU-bound, not I/O-bound.** The GIL removal helps CPU-heavy workloads (numerical processing, data transformations, image/audio manipulation, parsing) where threads currently serialise on the GIL. Async I/O workloads (the skill's default, `async def` + uvloop) already overlap waiting without threads, so free-threading adds little there.
- **You need true thread-level parallelism in Python code.** `multiprocessing` works around the GIL but pays process-startup and IPC costs; free threads share memory and avoid that overhead.
- **You can tolerate an experimental interpreter.** Free-threaded CPython 3.14 is opt-in and not yet the universal default; some C extensions still assume the GIL.
- **You are on Python 3.13 or 3.14** (free-threaded builds exist for both; 3.14 is the skill's target floor). Do not attempt this on the 3.12 baseline — there is no free-threaded 3.12.

Do **not** switch to free-threaded Python "just because it is newer." The skill's async-first design already handles concurrency well on the regular 3.12+ build; free-threading is a specialised tool for CPU-bound thread parallelism, not a general speed-up.

## Pros and cons

| Pros | Cons |
| --- | --- |
| Threads run Python bytecode in parallel — no GIL serialisation for CPU-bound work. | Experimental; not all C extensions are GIL-safe yet (may crash or deadlock). |
| Shared memory between threads — no `multiprocessing` process-startup or IPC cost. | Slight per-interpreter overhead on the free-threaded build even for single-threaded code. |
| Simpler concurrency model than `multiprocessing` (no pickling, no `Manager`/`Queue` marshalling). | Debugging race conditions is harder; code that "worked" under the GIL may now expose latent data races. |
| `threading` + `queue` become viable for CPU-bound pipelines alongside `asyncio`. | Dependency compatibility must be audited per package (see below). |
| Compatible with the same `asyncio`/uvloop async code — use threads for CPU work, async for I/O. | Not every package ships a free-threaded wheel; you may need to build from source. |

## How to implement / enable it

1. **Install the free-threaded interpreter.** With `uv` (the skill's dependency tool):

```bash
# Python 3.14 free-threaded build
uv python install 3.14 --preview --threaded
# or via the python-build-standalone flavour name, depending on uv version
uv python list | grep 3.14
```

   Verify it:

```bash
uv python --version           # 3.14.x
python3.14t -c "import sys; print(sys._is_gil_enabled())"  # False → free-threaded
```

   The free-threaded binary is commonly named `python3.14t` (the `t` suffix marks "threaded"/no-GIL).

2. **Create a project environment using it.**

```bash
uv venv --python 3.14t .venv
uv lock --python 3.14
uv sync
```

3. **Keep async for I/O, threads for CPU.** The skill's async-first rule still applies: network/DB/S3 calls stay `async def` + uvloop; only CPU-heavy kernels move to `threading`/`ThreadPoolExecutor`. Do not rewrite async I/O to threads.

```python
# CPU-bound kernel — safe to parallelise with threads under free-threaded CPython
from concurrent.futures import ThreadPoolExecutor

def _cpu_heavy(chunk): ...
with ThreadPoolExecutor() as pool:
    results = list(pool.map(_cpu_heavy, chunks))
```

4. **Pin the interpreter in project config** so everyone and CI use the same build. In `pyproject.toml` (the skill keeps its pins at 3.12+; this is a per-project opt-in, not a skill baseline change):

```toml
[tool.uv]
python = "3.14t"
```

5. **Test under both builds.** Run the test suite on the regular 3.14 build and the free-threaded `3.14t` build; free-threading can surface race conditions that never appear under the GIL.

## How to check dependency compatibility

Free-threaded CPython needs GIL-aware C extensions. A wheel tagged `abi3` / `cp314` built for the regular build may still assume the GIL.

1. **Check the wheel's free-threaded tag.** Free-threaded wheels carry the `t` ABI tag (`cp314t`, e.g. `package-1.0-cp314-cp314t-manylinux_2_17_x86_64.manylinux2014_x86_64.whl`). Absence of a `cp314t` wheel means the package is **not** distributing a free-threaded build.

2. **Query PyPI per package.**

```bash
uv pip index versions <package>   # inspect available files/tags
python3.14t -m pip download <package> --no-deps --only-binary :all:
# if the download fails, no free-threaded wheel exists → must build from source
```

3. **Test imports under the free-threaded interpreter.**

```bash
python3.14t -c "import <package>; print(<package>.__version__)"
python3.14t -m pytest tests/   # run the suite under 3.14t
```

4. **Use `py-free-threaded` / `gil` inspection.** The `sys._is_gil_enabled()` call returns `False` on a free-threaded build; guard code that must know:

```python
import sys
if not sys._is_gil_enabled():
    # free-threaded: threads can run Python in parallel
    ...
```

5. **Audit C extensions.** Any C extension your project compiles itself (or that a dependency ships as source) must release the GIL around blocking C work and must not mutate shared Python objects without locking. Pure-Python packages need no changes.

6. **Fallback.** If a critical dependency lacks a free-threaded wheel and cannot be rebuilt, keep that dependency (and the code that uses it) on the regular GIL build; do not force the whole project to `3.14t` for one incompatible package.

## Relationship to the skill baseline

The `brunofaust-python-style` skill keeps its baseline at **Python 3.12+** (see SKILL.md "Core principles") and its pinned tool versions (ruff `target-version = "py312"`, mypy `python_version = "3.12"`, prek `language_version = "python3.12"`) unchanged. Free-threaded Python 3.14 is an **opt-in, per-project** decision documented here — it is not a skill-wide baseline change. When a project does adopt `3.14t`, treat it as a separate interpreter environment with its own lockfile and CI matrix entry, alongside the standard 3.12+/3.14 build.
