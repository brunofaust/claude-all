"""Tests for the `wait-for-ready` PreToolUse hook.

Pipes a synthetic Bash payload on stdin and asserts the nudge text names the
matched readiness probe in the poll-by-delay reason.
"""

from __future__ import annotations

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


def run_hook(command: str) -> subprocess.CompletedProcess[str]:
    payload = json.dumps({"tool_name": "Bash", "tool_input": {"command": command}})
    return subprocess.run(
        [sys.executable, str(HOOK_PATH)],
        input=payload,
        capture_output=True,
        text=True,
        check=False,
    )


def nudge_text(result: subprocess.CompletedProcess[str]) -> str:
    """Extract the additionalContext from the hook's JSON stdout."""
    output = json.loads(result.stdout)
    return output["hookSpecificOutput"]["additionalContext"]


@pytest.mark.parametrize(
    "command, probe",
    [
        ("sleep 1; curl -fsS http://localhost:8000/health", "curl"),
        ("sleep 1 && pg_isready -h db", "pg_isready"),
    ],
)
def test_poll_by_delay_names_matched_probe(command: str, probe: str) -> None:
    result = run_hook(command)

    assert result.returncode == 0, result.stderr
    assert probe in nudge_text(result)


def test_long_sleep_without_probe_unchanged() -> None:
    """A long sleep with no probe still fires, with no probe name in the text."""
    result = run_hook("sleep 10")

    assert result.returncode == 0, result.stderr
    text = nudge_text(result)
    assert "a blocking `sleep 10`" in text
    assert "readiness probe" not in text


def test_short_standalone_sleep_does_not_fire() -> None:
    """A short sleep with no probe produces no nudge at all."""
    result = run_hook("sleep 1")

    assert result.returncode == 0
    assert result.stdout.strip() == ""
