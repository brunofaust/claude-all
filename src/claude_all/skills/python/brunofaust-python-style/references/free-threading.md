# Free-threading (no-GIL) — full reference

> Reference page for the `brunofaust-python-style` skill. The main SKILL.md keeps a condensed summary; this file holds the full depth.

## Free-threading

Free-threading is CPython without the Global Interpreter Lock (GIL), defined by **PEP 703**. Python 3.14 ships the option to build CPython with `--disable-gil`, producing a free-threaded interpreter (`python3.14t` on most installers) where multiple threads can run Python code in parallel on the same process. Python 3.14 itself is **not** no-GIL by default — free-threading requires a dedicated build and install.

This reference covers when to use free-threading, its pros and cons, how to adopt it in a project, and how to check whether dependencies are compatible.

## When to use free-threading

Free-threading is a fit for CPU-bound, multi-threaded workloads where true parallelism matters more than single-thread speed:

| Situation | Free-threading | Default (GIL) CPython |
| --- | --- | --- |
| CPU-bound pure Python across many cores | Yes — threads run in parallel | No — threads share one GIL |
| Blocking I/O already handled by `asyncio` | No benefit — async is simpler | Recommended baseline |
| C extensions that already release the GIL | Limited added value | Works fine |
| Latency-sensitive single-threaded code | Avoid — free-threaded builds can be slower per-thread | Recommended baseline |
| Workloads needing shared mutable state | Use with care — race conditions now possible | GIL serialises access |

Prefer `asyncio` for I/O-bound work and keep Python 3.12+ (the skill's baseline) with the GIL as the default. Adopt free-threading only when profiling shows the GIL is the bottleneck and the target environment can install a free-threaded build.

## Pros and cons

**Pros**

- Threads execute Python bytecode in parallel on multiple cores without the GIL serialising them.
- Simpler concurrency model than `multiprocessing` for shared-memory, CPU-bound tasks (no pickling of arguments/results).
- Lower memory overhead than multiple processes for concurrent workers.
- Drop-in for code that already uses `threading` / `concurrent.futures.ThreadPoolExecutor` — no rewrite to `asyncio` required.

**Cons**

- Free-threaded CPython builds are typically slower on single-threaded code than the default GIL build.
- Not all C extensions are compatible; extensions that assume the GIL protects internal state can crash or corrupt data.
- Shared mutable state between threads now requires explicit locking (`threading.Lock`, queues, etc.); the GIL no longer provides incidental serialisation.
- Requires installing and maintaining a separate `--disable-gil` Python build alongside the standard one.
- Tooling (linters, type checkers, test runners) must run under the free-threaded interpreter to validate compatibility.

## How to implement

1. **Install a free-threaded Python 3.14.** Build CPython with `./configure --disable-gil` or use an installer that provides a `python3.14t` free-threaded build. Confirm with:

```bash
python3.14t -c "import sys; print(sys._is_gil_enabled())"
# False on a free-threaded build
```

2. **Pin the interpreter in `pyproject.toml` / CI.** Document that the project supports free-threading and test under both the default and free-threaded builds. Do not make free-threading the default unless the whole team and all dependencies support it.

3. **Review shared mutable state.** Any module-level or instance data read and written by multiple threads needs explicit synchronisation now that the GIL no longer serialises access:

```python
import threading


class Counter:
    def __init__(self) -> None:
        self._value = 0
        self._lock = threading.Lock()

    def increment(self) -> None:
        with self._lock:
            self._value += 1
```

4. **Use `ThreadPoolExecutor` as before.** Code that already submits CPU-bound work to threads can run under the free-threaded build with little change; measure before and after.

5. **Keep the 3.12+ GIL build as the baseline.** The skill treats Python 3.12+ as the floor. Free-threading is an opt-in 3.14-only feature, not a replacement for the default interpreter.

## How to check dependency compatibility

Compatibility must be verified per dependency, because free-threading moves thread-safety assumptions from the interpreter to each extension and package.

1. **Check the interpreter flag.** A free-threaded build reports `sys._is_gil_enabled() == False`. Packages that hard-code GIL assumptions may fail under it.

2. **Look for a free-threaded build tag.** Wheels compatible with free-threaded CPython carry the `abi3` / `t` tag (e.g. `cp314t-cp314t-manylinux...`). A package publishing `cp314t` wheels has been built and tested for free-threading; wheels tagged only `cp314` are for the GIL build and may not be safe.

3. **Test imports under the free-threaded interpreter.** Run the project's test suite with `python3.14t -m pytest` and watch for crashes, segfaults, or hangs in C extensions (numpy, pandas, polars, orjson, etc.).

4. **Run the dependency's own compatibility check.** Some projects ship a `--disable-gil` test mode or document known issues; check the dependency's release notes and issue tracker for "free-threaded" / "nogil" / "PEP 703" mentions.

5. **Prefer pure-Python or GIL-aware extensions.** Pure-Python packages generally work under free-threading without changes. C extensions that release the GIL around blocking calls are usually safe; extensions that mutate shared C state without locks are not.

6. **Record the decision.** Add a row to the project's dependency matrix noting which packages are verified under `python3.14t`, which are not, and which require a lock or a fallback to the GIL build.

---

**Related but different:** `InterpreterPoolExecutor` (PEP 734, subinterpreters) in [`references/async-patterns.md`](async-patterns.md) is a separate 3.14 feature. Free-threading (PEP 703) removes the GIL from one interpreter; subinterpreters give each interpreter its own GIL. Do not conflate them.
