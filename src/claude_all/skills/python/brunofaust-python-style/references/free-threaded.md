# Free-threaded Python (no-GIL) — full reference

> Reference page for the `brunofaust-python-style` skill. The main SKILL.md keeps a condensed summary; this file holds the full depth.

CPython 3.14 ships an optional free-threaded build (PEP 703) that removes the global interpreter lock (GIL), so threads can run Python code in true parallel. It is a build/runtime opt-in — not syntax, not a flag you set inside code — and it is distinct from per-interpreter GIL isolation (PEP 734 subinterpreters).

## When to use

Use free-threaded CPython when your workload benefits from multiple threads running Python bytecode at the same time. The ticket below maps common situations to whether it helps.

| Situation | Free-threaded helps? | Notes |
| --------- | -------------------- | ----- |
| CPU-bound pure Python crunched across threads | Yes | Threads run Python bytecode in parallel without the GIL serializing them. |
| Blocking I/O (file, network, DB) | No | Async I/O already overlaps waits without threads; free-threading adds no value here. |
| C extensions that release the GIL | Little added value | Those extensions already run outside the GIL; threads got parallelism already. |
| Shared mutable state between threads | Yes | Free-threading lets threads mutate shared Python objects concurrently — but you must still guard that state. |
| Running on the 3.12 / regular 3.14 build | No | Free-threading needs the free-threaded CPython build; it cannot be turned on at runtime on a regular build. |

## Pros and cons

Pros:

- **True parallelism** — multiple threads execute Python bytecode at the same time on multiple cores.
- **Shared memory** — threads share the process address space, so no serialization cost between workers as with subprocesses.
- **Less overhead than processes** — threads are cheaper to create and communicate with than `multiprocessing` workers.

Cons:

- **Incompatible C extensions** — extensions built for the regular ABI may crash or misbehave in a free-threaded interpreter; they need wheels tagged `cp314t` or a source rebuild.
- **New races** — shared mutable state is now genuinely concurrent, so race conditions and reference-count bugs appear that the GIL previously masked.
- **Per-thread overhead** — the free-threaded runtime has bookkeeping costs that can make single-threaded code slightly slower.
- **Only CPU-bound multi-thread workloads win** — async I/O and blocking I/O do not benefit, so most async services see no gain.
- **Requires wheel rebuilds** — dependencies must ship or build free-threaded wheels; pure-Python packages are fine.

## How to implement

1. **Install a free-threaded CPython 3.14 build.** With `uv`: `uv python install 3.14 --preview` (or build CPython from source with `./configure --disable-gil`). The interpreter is often named `python3.14t`, and free-threaded wheels carry the `cp314t` ABI tag (`abi3` wheels also work).
2. **Run with the GIL disabled.** Set `PYTHON_GIL=0` in the environment, or pass the interpreter flag if your build exposes it. Do not try to toggle it from inside Python — it is fixed at startup.
3. **Verify the GIL is off.** Use `sys._is_gil_enabled()` (guarded with `getattr`, since it exists from 3.13), or run `python -VV` and look for `free-threaded` in the build string.
4. **Write thread-safe code.** Prefer immutable `Mapping`/`Sequence` parameters, pass context objects instead of module globals, and use `threading.Lock` only around genuinely shared mutable state. Avoid `contextlib.suppress(Exception)`.

Example (`myapp/main.py`):

```python
"""Free-threaded worker: CPU-bound pure Python across threads."""

from __future__ import annotations

import threading
from collections.abc import Mapping, Sequence
from typing import Any


def process_chunk(chunk: Sequence[float]) -> float:
    """Pure function over immutable input — safe to call from many threads."""
    total = 0.0
    for value in chunk:
        total += value
    return total


def run_threads(data: Mapping[str, Sequence[float]]) -> dict[str, float]:
    """Run one worker thread per key; each thread touches only its own slice."""
    results: dict[str, float] = {}
    lock = threading.Lock()
    threads: list[threading.Thread] = []

    def worker(key: str, chunk: Sequence[float]) -> None:
        result = process_chunk(chunk)
        with lock:
            results[key] = result

    for key, chunk in data.items():
        thread = threading.Thread(target=worker, args=(key, chunk))
        threads.append(thread)
        thread.start()

    for thread in threads:
        thread.join()

    return results


if __name__ == "__main__":
    import sys

    gil_enabled = getattr(sys, "_is_gil_enabled", lambda: None)()
    print(f"GIL enabled: {gil_enabled}")
    sample: Mapping[str, Sequence[float]] = {"a": [1.0, 2.0], "b": [3.0, 4.0]}
    print(run_threads(sample))
```

## How to check dependency compatibility

1. **Confirm the interpreter is free-threaded.** Run `python -VV` and look for `free-threaded` in the output, or call `sys._is_gil_enabled()` and expect `False`.
2. **Inspect installed wheel ABI tags.** Pure-Python wheels are fine. Free-threaded CPython accepts wheels tagged `cp314t` and `abi3`; wheels built only for the regular `cp314` ABI are incompatible and must be rebuilt from source or replaced.
3. **Run the test suite under `PYTHON_GIL=0`.** Crashes, hangs, and wrong results under free-threading point at C extensions or code that relied on GIL-implied atomicity.
4. **For incompatible dependencies:** prefer a pure-Python replacement, pin a version that ships a free-threaded wheel, build the package from source against the free-threaded interpreter, or isolate the offending dependency in a subprocess / `InterpreterPoolExecutor` so it never runs in the free-threaded process.

## Related

- [`references/async-patterns.md`](async-patterns.md) covers subinterpreters / `InterpreterPoolExecutor` (PEP 734), which is per-interpreter GIL isolation — a different mechanism from removing the GIL entirely.
