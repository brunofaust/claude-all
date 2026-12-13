# Free-threaded Python 3.14 — reference

> Reference page for the `brunofaust-python-style` skill. The main SKILL.md keeps a condensed summary; this file holds the full depth.

Free-threaded Python 3.14 is the no-GIL build described in [PEP 703](https://peps.python.org/pep-0703/). It is shipped as a separate `python3.14t` interpreter (the `t` suffix marks it as free-threaded, built with `Py_GIL_DISABLED`), and free-threaded wheels carry the `cp314t` ABI tag.

The `brunofaust-python-style` skill keeps its baseline at Python 3.12+ — see `SKILL.md` line 17 — and does **not** require switching to free-threaded Python. This reference explains when it makes sense, its trade-offs, how to use it, and how to verify that your dependencies are compatible.

## When to use free-threaded Python 3.14

Use free-threaded Python when your workload is CPU-bound and genuinely benefits from running multiple threads in parallel on the same machine. Good fit:

- Compute-heavy pipelines that currently shard work across multiple processes to escape the GIL (e.g. data processing, image/audio transforms, model inference batches).
- Long-running services where per-request CPU work blocks the GIL and you want to avoid the memory overhead of multi-process concurrency.
- Async code that offloads blocking work to threads via `run_in_thread()` / `asyncio.to_thread()` and wants those threads to run in parallel rather than serialized behind the GIL.

Do **not** switch for these reasons:

- You have an I/O-bound async service. The GIL is released during I/O waits already, so free-threading buys little and adds risk.
- You want "free" parallelism without auditing shared state. Removing the GIL exposes data races that were previously hidden.
- You need to support older Python versions or runtimes that only ship the regular GIL build.

## Pros and cons

### Pros

- True multi-threaded CPU parallelism within a single process — no GIL serialization of Python bytecode.
- Lower memory footprint than a multi-process design for the same parallelism (no per-process interpreter duplication).
- Simpler concurrency model than `multiprocessing` (shared memory, no pickling of messages between workers).

### Cons

- Smaller ecosystem: not every dependency ships free-threaded wheels yet; pure-Python wheels are usually fine, but C extensions must be rebuilt for `cp314t`.
- Data races on shared mutable state become possible. Code that relied on the GIL as an implicit lock can corrupt state or crash.
- Debugging race conditions is harder than debugging single-threaded or multi-process code.
- The `python3.14t` interpreter is a separate installation; you must manage both the regular and free-threaded builds in CI and local dev.

## How to implement it

Install the free-threaded interpreter alongside (not instead of) the regular one:

```bash
# Example with uv (adjust the tool to your installer)
uv python install 3.14t --preview
```

Run your project under `python3.14t` instead of `python3.14`:

```bash
python3.14t -m venv .venv
source .venv/bin/activate
uv sync --frozen
# run the app / tests as usual
```

Control the GIL at runtime with the `PYTHON_GIL` environment variable on the free-threaded build:

```bash
PYTHON_GIL=0 python3.14t myapp/main.py    # free-threaded (no GIL)
PYTHON_GIL=1 python3.14t myapp/main.py    # GIL enabled on the free-threaded build
```

Keep the project's baseline pins at Python 3.12 — `prek` `language_version`, ruff `target-version`, and mypy `python_version` stay unchanged. The free-threaded build is an **opt-in runtime**, not a new language baseline.

## How to check if dependencies are compatible

A dependency is compatible with free-threaded Python 3.14 if it either:

1. ships a free-threaded wheel tagged `cp314t`, or
2. is pure-Python (no compiled extensions), which works under any interpreter build.

### Check wheel tags

Inspect the built or downloaded wheel filename. Free-threaded wheels for Python 3.14 carry the `cp314t` tag:

```
somepackage-1.2.3-cp314t-cp314t-manylinux_2_17_x86_64.manylinux2014_x86_64.whl
```

If you only see `cp314` (no `t`) or `cp314-none-any` (pure Python), the package does **not** ship a dedicated free-threaded build — pure-Python is still fine, C extensions are not.

### Check PyPI free-threaded build availability

On a package's PyPI page, look at the "Files" section for wheels with `cp314t` in the filename. If none exist for a C-extension dependency, that dependency will not import under `python3.14t` until the maintainer publishes a free-threaded wheel or you build from source.

### Check with uv free-threaded resolution

uv can resolve and install free-threaded builds when you target the `3.14t` interpreter:

```bash
uv python install 3.14t --preview
uv --python 3.14t sync
```

uv will prefer `cp314t` wheels for that interpreter and report an incompatibility if a required package has no compatible build.

### Practical workflow

1. Pin your dependencies with `uv` (see `SKILL.md` "Preferred libraries" — uv over pip).
2. Install Python 3.14t.
3. Create a `python3.14t` virtualenv and sync dependencies.
4. Run your test suite under `python3.14t`; any import failure on a C extension flags an incompatible dependency.
5. For each incompatible dependency: check PyPI for a `cp314t` wheel, ask the maintainer, build from source, or find a replacement. Do not ship free-threaded runtime until every dependency passes this check.
