# Free-threaded Python 3.14 (PEP 703)

> Reference page for the `brunofaust-python-style` skill. The main SKILL.md keeps a condensed summary; this file holds the full depth.

## What free-threaded Python is

Free-threaded CPython is a build of the interpreter made with the `--disable-gil` configure flag. It makes the Global Interpreter Lock optional, so multiple Python threads can execute bytecode in parallel on multiple cores instead of being serialised by the GIL.

The baseline of this skill is **Python 3.12+ with the GIL enabled** (`requires-python = ">=3.12"` in `pyproject.toml`). Free-threaded Python 3.14 is additive: it is an alternative runtime you can opt into for specific workloads, not a replacement for the default build.

## When to use it

Use free-threaded Python only when the workload genuinely benefits from **true thread-level parallelism**:

- **CPU-bound parallel work** that currently uses `multiprocessing` only to escape the GIL, where threads sharing memory would be simpler and cheaper (no pickling, no shared-memory serialization).
- **Mixed async + thread workloads** where blocking calls already run in `run_in_thread()` and you want those threads to run in parallel rather than being GIL-serialised.
- **Shared-state caching** where many threads read and occasionally update a common in-memory structure, and you want to avoid the overhead of `multiprocessing.Manager` or separate processes.

Do **not** use it for:

- Purely I/O-bound async code — `asyncio` already handles concurrency well without threads; free-threading adds complexity for no gain.
- Code that relies on GIL-guaranteed atomicity (e.g. assuming `list.append`, `dict[key] = value`, or `counter += 1` are atomic). Without the GIL these are race conditions.
- Codebases whose dependencies are not confirmed free-threaded compatible (see "Checking dependency compatibility" below).

## Pros and cons

### Pros

- **True parallelism** for CPU-bound threads — multiple cores can run Python bytecode simultaneously.
- **Shared memory between threads** — no pickling or `multiprocessing` serialization overhead; threads share objects directly.
- **Simpler model than multiprocessing** — no process boundaries, no `if __name__ == "__main__"` guards, no pickling of arguments/results.
- **Works alongside asyncio** — blocking calls dispatched to a thread pool can run in parallel while the event loop continues.

### Cons

- **Not all C extensions are thread-safe.** Extensions built assuming the GIL may corrupt data or crash without it.
- **Subtle race conditions** — code that "worked" under the GIL because operations happened to be atomic can break under free-threading.
- **Single-threaded performance cost** — free-threaded builds use immortal objects and per-object reference counting, which can make single-threaded code slightly slower than the GIL build.
- **Build/toolchain complexity** — you need a free-threaded interpreter and free-threaded wheels for your dependencies.
- **Harder debugging** — data races and heisenbugs are more difficult to reproduce than GIL-serialised failures.

## How to implement it

Implementing free-threaded Python means building or installing a free-threaded CPython interpreter, then running your application on it. It is **not** about rewriting application code to be "thread-safe" — that is a separate concern.

### Building free-threaded CPython 3.14 from source

```bash
# Download and unpack CPython 3.14 source
./configure --disable-gil --enable-shared --prefix="$HOME/.local/python/3.14t"
make -j$(nproc)
make install
```

Key flags:

| Flag | Purpose |
|------|---------|
| `--disable-gil` | Build the free-threaded interpreter (the GIL becomes optional at runtime) |
| `--enable-shared` | Build a shared `libpython` so embedders can link against it |
| `--prefix` | Install to a location that does not interfere with the system Python |

After installation, the interpreter supports runtime GIL control:

```bash
# Run with the GIL disabled (free-threaded mode)
python3.14t -X gil=0 myapp/main.py

# Or via environment variable
PYTHON_GIL=0 python3.14t myapp/main.py

# Check whether the GIL is enabled in the running interpreter
python3.14t -c "import sys; print(sys._is_gil_enabled())"
```

### Installing a prebuilt free-threaded Python

If you use `uv` to manage Python versions (this skill's preferred dependency tool):

```bash
# Install a free-threaded CPython 3.14 (the 't' suffix denotes the free-threaded build)
uv python install 3.14t

# Use it for a project
uv python pin 3.14t
```

With `pip`, free-threaded wheels are resolved automatically when you run on a free-threaded interpreter, or you can request them explicitly:

```bash
pip install --free-threaded myapp-package
```

### Application-level notes

Free-threading does not remove the need for thread safety. When you opt in:

- Audit shared mutable state for race conditions (collections, caches, counters).
- Prefer immutable data structures and `threading.Lock` where shared mutation is unavoidable.
- Keep `asyncio` as the primary concurrency model; use threads only for blocking I/O or CPU-bound parallel work via `run_in_thread()`.
- Do not assume stdlib operations are atomic without the GIL.

## Checking dependency compatibility

Before running a project under free-threaded Python, verify that your dependencies work without the GIL.

### 1. Install free-threaded wheels

When you install dependencies into an environment using the free-threaded interpreter, `pip` (and `uv`) prefer free-threaded wheels tagged with the `t` ABI suffix (e.g. `cp314t`). Request them explicitly to confirm availability:

```bash
# With a free-threaded interpreter active
pip install --free-threaded -r requirements.txt
```

If a package has no free-threaded wheel, `pip` may fall back to building from source. A source build of a C extension does **not** guarantee thread safety — it only means the extension compiled.

### 2. Run the test suite under the free-threaded interpreter

Execute the full test suite (unit + integration) with the free-threaded interpreter and the GIL disabled:

```bash
uv run --python 3.14t pytest -n auto
```

Concurrency-oriented test runners (e.g. `pytest-xdist` with `-n auto`) are especially valuable here because they exercise shared state from multiple threads, which is where free-threaded regressions surface.

### 3. Check for compatibility markers

- Free-threaded wheels carry the `t` ABI tag in their filename (e.g. `package-1.0.0-cp314-cp314t-manylinux_2_17_x86_64.manylinux2014_x86_64.whl`). The `t` indicates the wheel was built for a free-threaded interpreter.
- For packages you maintain, build and publish free-threaded wheels alongside the regular ones so consumers on free-threaded Python can install them without compiling from source.
- Watch upstream project documentation and issue trackers for explicit "free-threaded" / "no-GIL" support statements; absence of a statement means compatibility is unverified.

### 4. Decision flow

```
Is the workload CPU-bound and thread-parallelisable?
  No  -> Stay on the regular GIL build (Python 3.12+ baseline)
  Yes ->
    Are all dependencies confirmed free-threaded compatible?
      No  -> Pin incompatible packages, find alternatives, or stay on the GIL build
      Yes -> Build/install free-threaded CPython 3.14, run with PYTHON_GIL=0,
             run the test suite under it, then deploy
```

## Example

Using generic placeholders per the skill's naming conventions:

```bash
# Install free-threaded Python for the myapp project
uv python install 3.14t
uv python pin 3.14t --project myapp

# Install dependencies with free-threaded wheels
uv sync --project myapp

# Run tests under the free-threaded interpreter with the GIL disabled
PYTHON_GIL=0 uv run --project myapp pytest -n auto

# Start the application free-threaded
PYTHON_GIL=0 uv run --project myapp myapp/main.py
```

## Summary

Free-threaded Python 3.14 is an opt-in runtime for workloads that need true thread-level parallelism. It is **not** the skill's baseline (that remains Python 3.12+ with the GIL). Adopt it only when you have a CPU-bound parallelism need, all dependencies are confirmed free-threaded compatible, and you have validated the change by running the full test suite under the free-threaded interpreter with the GIL disabled.
