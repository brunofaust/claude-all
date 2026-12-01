# Free-threading (PEP 703 / no-GIL) — full reference

> Reference page for the `brunofaust-python-style` skill. The main SKILL.md keeps a condensed summary; this file holds the full depth.

Python 3.14 introduces an experimental **free-threaded** build (PEP 703, "no-GIL") where the global interpreter lock is disabled, letting threads run Python bytecode in parallel on multiple cores. This reference covers when to use it, its pros and cons, how to adopt it, and how to check whether your dependencies are compatible.

The skill's baseline stays **Python 3.12+**. Free-threading is an opt-in 3.14 feature — do not change `target-version = "py312"` in ruff config, do not change `default_language_version.python = "3.12"` in `prek.toml.example`, and do not raise the "Python 3.12+" statement in SKILL.md. Use this file to evaluate free-threading for CPU-bound workloads on a per-project basis.

## When to Use

**Use free-threading when:**

- Your workload is genuinely **CPU-bound** in pure Python (math, parsing, data transformation, serialization) and you want true multi-core parallelism without the `multiprocessing` overhead of separate processes.
- You already pay the thread-synchronization cost (locks, queues) and the GIL is the remaining bottleneck.
- You run on the free-threaded CPython 3.14 build (`python3.14t` / `python3.14 --disable-gil`) and your dependencies are confirmed compatible.
- You can test under both the GIL and no-GIL builds and keep CI green on both.

**Do NOT use free-threading when:**

- Your workload is I/O-bound (network, disk, database). Async + `run_in_thread()` already releases the GIL around blocking calls; free-threading adds complexity for no gain. → `async-patterns.md`
- You rely on C extensions or Cython modules that manipulate Python objects without holding the GIL — they can segfault or corrupt state under no-GIL.
- Your team cannot support testing on two interpreter builds (GIL and no-GIL).
- You need `InterpreterPoolExecutor` (PEP 734, 3.14) — that is a separate feature from free-threading; see `async-patterns.md` "InterpreterPoolExecutor".

## Pros and Cons

| Pros | Cons |
|------|------|
| True multi-core parallelism for CPU-bound pure-Python code without process overhead. | Not all C extensions / Cython modules are thread-safe without the GIL — risk of crashes and data corruption. |
| Shared memory between threads (no pickling, no `multiprocessing` serialization cost). | You must audit and test every dependency; `pip install` alone does not guarantee safety. |
| Simpler concurrency model than `multiprocessing` for shared-state workloads. | Debugging race conditions is harder than with the GIL serializing access. |
| `threading` becomes a viable alternative to `asyncio` for CPU-bound parallelism. | Free-threaded 3.14 is experimental/opt-in; tooling and library support are still maturing. |
| Can drop `asyncio.to_thread()` / thread-pool offload for pure-Python CPU work. | Your project baseline stays 3.12+, so free-threading cannot be assumed in library code you ship. |

## How to Implement

### 1. Use a free-threaded Python 3.14 interpreter

Install the free-threaded build (no-GIL) of Python 3.14. On most installers this is the `python3.14t` binary or a `python3.14 --disable-gil` build:

```bash
# Example — exact command depends on your Python installer (uv, pyenv, conda, …)
uv python install 3.14t
python3.14t -V
# Python 3.14.x (main, free-threading)
```

Verify the GIL is disabled at runtime:

```python
import sys

if sys._is_gil_enabled():
    print("GIL enabled — not free-threaded")
else:
    print("GIL disabled — free-threaded")
```

Or from the shell:

```bash
python3.14t -c "import sys; print(sys._is_gil_enabled())"
# False
```

### 2. Mark your project as free-threading compatible

In `pyproject.toml`, declare that your project supports the free-threaded build:

```toml
[project]
requires-python = ">=3.12"
# ...

[tool.uv]
# When you are confident all dependencies support no-GIL, opt in:
# python = "3.14t"
```

Do not lower `requires-python` below 3.12 — the skill baseline remains 3.12+. Free-threading support is additive: your code must keep running on the regular 3.12 GIL build.

### 3. Write thread-safe code

Without the GIL, data races that were previously impossible become possible:

- Prefer **immutable data** and **immutable parameter types** (`Mapping`, `Sequence` from `collections.abc`, not `dict`/`list`) for shared state. → Core principles in SKILL.md.
- Avoid module-level mutable globals. Pass context objects instead.
- Protect shared mutable state with explicit locks (`threading.Lock`) or use `queue.Queue` for producer/consumer patterns.
- Do not assume `list.append`, `dict[key] = value`, or `+=` on integers are atomic — they are not under no-GIL.

```python
import threading
from collections.abc import Mapping


class Counter:
    """Thread-safe counter safe under both GIL and no-GIL builds."""

    def __init__(self) -> None:
        self._value = 0
        self._lock = threading.Lock()

    def increment(self, amount: int = 1) -> None:
        with self._lock:
            self._value += amount

    def value(self) -> int:
        with self._lock:
            return self._value
```

### 4. Keep async as the default

Free-threading does not replace async. Keep custom functions `async def`, use `uvloop.run()` at entry points, and offload blocking calls through `run_in_thread()`. Free-threading is an additional tool for CPU-bound parallelism, not a reason to de-async your codebase. → `async-patterns.md`

## How to Check Dependency Compatibility

There is no automated repo-wide tool for this — check manually per dependency:

1. **Check the interpreter build** — confirm you are on the free-threaded build:
   ```bash
   python3.14t -c "import sys; print('GIL enabled:', sys._is_gil_enabled())"
   ```

2. **Check `sysconfig` for the no-GIL flag:**
   ```bash
   python3.14t -c "import sysconfig; print(sysconfig.get_config_var('Py_GIL_DISABLED'))"
   # 1 means the GIL is disabled
   ```

3. **Import smoke-test each dependency under the free-threaded build** — run your test suite and import every top-level dependency with `python3.14t`:
   ```bash
   python3.14t -m pytest tests/ -q
   ```

4. **Audit C extensions and Cython** — dependencies shipping C extensions (`_cffi_backend`, `orjson`, `polars`, `xxhash`, etc.) must be built against the free-threaded ABI (`cp314t` / `abi3t`). Reinstall them under `python3.14t` and check for wheels tagged `manylinux…cp314t` or rebuild from source. Pure-Python packages are generally safe.

5. **Run `pip check`** under the free-threaded build to catch broken installs:
   ```bash
   python3.14t -m pip check
   ```

6. **Test concurrency explicitly** — add a test that exercises shared state from multiple threads under the no-GIL build and asserts no corruption. Run it under both the GIL and no-GIL interpreters.

7. **Pin the interpreter in CI** — add a `python3.14t` job to your CI matrix alongside the regular 3.12 job so regressions are caught before merge.

If a dependency is not compatible, either wait for an upstream no-GIL build, isolate it in a subprocess (`multiprocessing`), or keep the project on the regular GIL build for now. Do not ship free-threading support for dependencies you have not verified.

## Decision Summary

| Question | Answer for this skill |
|----------|----------------------|
| Python baseline | Stays **3.12+** — no change to `pyproject-toml.md`, `prek.toml.example`, or SKILL.md line 17 |
| Free-threading | Opt-in 3.14 feature only; advisory, not enforced |
| Checker added | No — purely advisory documentation |
| When to adopt | CPU-bound pure-Python workloads with verified dependency compatibility |

See also: [`async-patterns.md`](async-patterns.md) for async, threading, and `InterpreterPoolExecutor` patterns.
