# Free-threaded CPython 3.14 (no GIL) — optional, opt-in

> Reference page for the `brunofaust-python-style` skill. The main SKILL.md keeps a condensed summary; this file holds the full depth.

Free-threaded CPython (`3.14t`) is an opt-in build of Python 3.14 that runs without the global interpreter lock (GIL). It is **not** the default interpreter, and it does **not** change the Python 3.12+ baseline in SKILL.md. Treat it as an optional runtime for specific CPU-bound workloads, adopted per project and verified per dependency.

Background: PEP 703 (making the GIL optional) and PEP 779 (criteria for supported free-threaded Python, which moved the build to supported status in 3.14).

### When to use it

Use the free-threaded build only when all of these hold:

- The hot path is **CPU-bound pure Python** (parsing, math, transformation loops) that today runs in a thread pool and is serialised by the GIL.
- The work shares data between threads, so `ProcessPoolExecutor` would need expensive pickling. Use [`InterpreterPoolExecutor`](async-patterns.md#interpreterpoolexecutor) if you want isolated workers instead.
- Every runtime dependency on that path publishes `cp314t` wheels, or is pure Python (see the compatibility check below).
- The team is prepared to test for thread-safety bugs that the GIL used to hide.

Do **not** use it for I/O-bound async code. An asyncio event loop is single-threaded; the free-threaded build gives it nothing. Keep `await`-based I/O on the default build.

### Pros and cons

| Pros | Cons |
| ---- | ---- |
| Threads run Python bytecode in parallel, so `run_in_thread` / `ThreadPoolExecutor` can scale CPU-bound pure-Python work across cores | Single-threaded code is typically a bit slower, and memory use is higher, than the default build (size depends on workload; measure before adopting) |
| No pickling or process start-up cost for shared-state parallelism | Extensions must declare free-threading support; C extensions without it either re-enable the GIL or fail to import |
| Same language and stdlib as 3.14 — no syntax changes | Missing `cp314t` wheels force source builds or block the upgrade entirely |
| Free-threaded wheels are now published for many popular packages | Races that were harmless under the GIL (for example, check-then-act on shared containers) become real bugs |
| | Not a fit for I/O-bound asyncio code, which stays single-threaded per loop |

### How to implement it

1. **Install a free-threaded interpreter.** With `uv`, install the `3.14t` build and create the environment with it:

   ```bash
   uv python install 3.14t
   uv venv --python 3.14t .venv
   ```

   The binary is named `python3.14t` (`python3.14t -VV` reports the free-threaded build).

2. **Keep the default toolchain unchanged.** The project's Python floor and the prek `language_version` pin stay as they are; the free-threaded interpreter is used only by the environment that needs it. Keep the default CI job on the standard build so the baseline stays green. An optional CI job on `python3.14t` is a reasonable addition; it must not replace the default one.

3. **Confirm the runtime really has the GIL off.** Check at startup, in a test, or in a debug command:

   ```python
   import sys
   import sysconfig


   def is_free_threaded_build() -> bool:
       """True when this interpreter was compiled with free-threading support."""
       return bool(sysconfig.get_config_var("Py_GIL_DISABLED"))


   def gil_enabled() -> bool:
       """True when the GIL is active at runtime (always True on the default build)."""
       return sys._is_gil_enabled()  # private helper, available since 3.13
   ```

   `sysconfig` `Py_GIL_DISABLED` tells you the build; `sys._is_gil_enabled()` tells you the runtime state. On `3.14t` the GIL is off by default.

4. **Control the GIL explicitly when needed.** Use the `PYTHON_GIL` environment variable (`PYTHON_GIL=0` disables it, `PYTHON_GIL=1` enables it) or the `-X gil=0` / `-X gil=1` command-line option. Prefer setting it in the process environment rather than in code, and record it in the deployment configuration so the runtime is reproducible.

5. **Keep shared state safe.** Use `threading.Lock` around compound updates to shared mutable objects, prefer immutable inputs (`Mapping` / `Sequence` parameters, Pydantic models with frozen configuration) and return new values instead of mutating shared ones. Run thread-pool tests repeatedly to surface races.

6. **Verify, don't assume.** Benchmark the same workload on the default 3.14 build and on `3.14t`, with the thread count you will run in production. Adopt the free-threaded build only where the measured gain is real.

### How to check dependency compatibility

A free-threaded interpreter loads only extensions built for it. Check every runtime dependency before switching:

1. **Look for `cp314t` wheels on PyPI.** On a package's *Download files* page, a free-threaded wheel carries the ABI tag `cp314t` (for example `...-cp314-cp314t-manylinux_2_17_x86_64.whl`). Pure-Python wheels (`py3-none-any`) work on any build.

2. **Check from the command line, without installing.** Ask pip to fetch only binary wheels for the free-threaded ABI and report failures:

   ```bash
   python3.14t -m pip download <package> --only-binary=:all: \
       --python-version 3.14 --implementation cp --abi cp314t \
       --platform manylinux_2_28_x86_64 --platform manylinux_2_17_x86_64 \
       --platform musllinux_1_2_x86_64 --platform macosx_11_0_arm64 \
       --platform win_amd64 \
       --no-deps -d /tmp/wheel-check
   ```

   `--platform` matches the wheel's platform tag exactly, so pass every tag you ship to. A package that publishes only `manylinux_2_28` or `musllinux` wheels is missed by a single `manylinux_2_17` tag, so list the tags your targets need (newer manylinux, musllinux, macOS, Windows) rather than one. Adjust the list to your targets. A failure for all listed tags means no matching wheel: either the package is missing a free-threaded build or it needs a source build. To check the whole dependency tree, run the same `--only-binary=:all:` option against the requirements file.

3. **Run the test suite on the free-threaded build.** Installation is not enough. Import every extension module and run the thread-pool code paths. Any warning that the GIL was re-enabled means a dependency does not declare free-threading support, so the process is not running free-threaded as intended.

4. **Record the result.** Keep a short list of dependencies with their `cp314t` status in the project docs. Re-check it when upgrading a dependency, because a package can drop or add free-threaded wheels between releases.

This is a manual, how-to check. The skill ships no checker for it; the decision to add tooling is a separate change.

### Related

- [`async-patterns.md`](async-patterns.md) — `run_in_thread`, `InterpreterPoolExecutor` (PEP 734) and when each applies.
- [`enforcement.md`](enforcement.md) — the existing AST-based lint checks.
