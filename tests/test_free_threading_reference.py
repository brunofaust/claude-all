"""Tests for the brunofaust-python-style free-threading reference (BDN-1).

The gate exists because an unwired reference is undiscoverable and a reference
that contradicts the 3.12+ baseline or the owned-thread rules misleads the
model that reads it. Each check asserts the behaviour the ticket asks for:
the file exists and is linked, it covers the opt-in criteria, and the
edit-time reminder names it.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = ROOT / "src" / "claude_all" / "skills" / "python" / "brunofaust-python-style"
REFERENCE = SKILL_DIR / "references" / "free-threading.md"


def test_skill_table_links_free_threading_reference() -> None:
    skill = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    assert "](references/free-threading.md)" in skill


def test_free_threading_reference_covers_ticket_topics() -> None:
    text = REFERENCE.read_text(encoding="utf-8")
    for heading in (
        "## When to use it",
        "## Pros and cons",
        "## Implementation",
        "## Dependency compatibility check",
        "## Thread-safety audit",
        "## Coexistence with the owned thread wrappers",
    ):
        assert heading in text, heading
    for library in ("Polars", "orjson", "uvloop", "xxhash", "Pydantic", "aiobotocore", "PyJWT"):
        assert library in text, library
    for mechanism in ("3.14t", "cp314t", "sys._is_gil_enabled()", "uv sync --locked"):
        assert mechanism in text, mechanism
    # The startup snippet asserts (fails loudly on a GIL build), guards the
    # 3.13+-only attribute, and the dependency check runs in the locked venv
    # after importing the real entry point.
    assert 'assert sysconfig.get_config_var("Py_GIL_DISABLED") == 1' in text
    assert "3.13+" in text
    assert "uv run python -c" in text


def test_free_threading_reference_keeps_baseline_and_owned_wrappers() -> None:
    text = REFERENCE.read_text(encoding="utf-8")
    # Conditional opt-in: the 3.12+ baseline is stated, not raised.
    assert "stays Python 3.12+" in text
    # Sits alongside the owned wrapper; raw primitives stay banned outside it.
    assert "run_in_thread()" in text
    assert "InterpreterPoolExecutor" in text
    assert "stay banned" in text


def test_async_patterns_and_enforcement_cross_link() -> None:
    async_patterns = (SKILL_DIR / "references" / "async-patterns.md").read_text(encoding="utf-8")
    assert "](free-threading.md)" in async_patterns
    enforcement = (SKILL_DIR / "references" / "enforcement.md").read_text(encoding="utf-8")
    assert "free-threading.md" in enforcement
    # The 3.12-baseline caveat for InterpreterPoolExecutor is untouched.
    assert "not available on the 3.12 baseline" in async_patterns


def run_hook(tmp_path: Path, file_path: str) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "TMPDIR": str(tmp_path)}
    payload = json.dumps({"session_id": "bdn-1-test", "tool_input": {"file_path": file_path}})
    return subprocess.run(
        [sys.executable, str(SKILL_DIR / "hook.py")],
        input=payload,
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )


def test_hook_reminder_names_free_threading(tmp_path: Path) -> None:
    result = run_hook(tmp_path, "src/myapp/service.py")
    assert result.returncode == 0
    context = json.loads(result.stdout)["hookSpecificOutput"]["additionalContext"]
    assert "free-threading" in context


def test_hook_reminder_unchanged_for_non_python_and_dedup(tmp_path: Path) -> None:
    assert run_hook(tmp_path, "README.md").stdout == ""
    first = run_hook(tmp_path, "src/myapp/service.py")
    assert first.returncode == 0
    # Same session within the hour: the dedup flag suppresses a second reminder.
    assert run_hook(tmp_path, "src/myapp/service.py").stdout == ""
