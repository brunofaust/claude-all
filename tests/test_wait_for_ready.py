"""Tests for the `wait-for-ready` PreToolUse hook.

Pipes a synthetic Bash payload on stdin and asserts on stdout. The hook's nudge
must name the readiness probe that PROBE_RE matched, e.g. `curl` or `pg_isready`,
so a user can tell why the command was flagged.
"""

import json
import subprocess
import sys
from pathlib import Path

import pytest

HOOK_PATH = (
    Path(__file__).resolve().parent.parent
    / "src"
    / "claude_all"
    / "skills"
    / "generic"
    / "wait-for-ready"
    / "hook.py"
)


def run_hook(command: str, cwd: Path) -> tuple[int, str]:
    payload = json.dumps({"tool_name": "Bash", "tool_input": {"command": command}})
    proc = subprocess.run(
        [sys.executable, str(HOOK_PATH)],
        input=payload,
        capture_output=True,
        text=True,
        cwd=str(cwd),
        timeout=30,
    )
    return proc.returncode, proc.stdout


def nudge_contains(stdout: str, needle: str) -> bool:
    return needle in stdout


@pytest.mark.parametrize(
    "command,needle",
    [
        ("sleep 1; curl -fsS http://localhost:8000/health", "curl"),
        ("sleep 1 && pg_isready -h db", "pg_isready"),
    ],
)
def test_nudge_names_matched_probe(command: str, needle: str, tmp_path: Path) -> None:
    """The nudge must contain the probe text that PROBE_RE matched."""
    _, out = run_hook(command, tmp_path)
    assert nudge_contains(out, needle), f"nudge missing {needle!r} on: {command!r}\nstdout={out!r}"


def test_no_probe_unchanged(tmp_path: Path) -> None:
    """A long sleep with no probe keeps the old reason text (no probe naming)."""
    _, out = run_hook("sleep 10 && echo done", tmp_path)
    assert "paired with a readiness probe" not in out
    assert "blocking `sleep 10`" in out


def test_no_sleep_no_nudge(tmp_path: Path) -> None:
    """A command without a sleep must not fire."""
    _, out = run_hook("curl -fsS http://localhost:8000/health", tmp_path)
    assert "wait-for-ready" not in out
