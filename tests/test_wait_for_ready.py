"""Tests for the `wait-for-ready` PreToolUse hook.

Pipes a synthetic Bash payload on stdin and asserts the nudge's
`additionalContext` names the matched readiness probe when a fixed
sleep is paired with one.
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


def nudge_message(result: subprocess.CompletedProcess[str]) -> str:
    data = json.loads(result.stdout)
    return data["hookSpecificOutput"]["additionalContext"]


@pytest.mark.parametrize(
    "command, probe",
    [
        ("sleep 1; curl -fsS http://localhost:8000/health", "curl"),
        ("sleep 1 && pg_isready -h db", "pg_isready"),
    ],
)
def test_poll_by_delay_nudge_names_the_matched_probe(command: str, probe: str) -> None:
    result = run_hook(command)
    assert result.returncode == 0, (result.returncode, result.stdout, result.stderr)
    message = nudge_message(result)
    assert f"readiness probe (`{probe}`)" in message, message


def test_poll_by_delay_nudge_keeps_rest_of_message_unchanged() -> None:
    result = run_hook("sleep 1; curl -fsS http://localhost:8000/health")
    message = nudge_message(result)
    assert message.startswith("[wait-for-ready] Detected a fixed `sleep` paired with")
    assert "(poll-by-delay)" in message


def test_no_probe_behaviour_is_unchanged() -> None:
    """A long sleep with no probe still nudges with the blocking-sleep reason,
    and a short sleep with no probe produces no nudge at all."""
    result = run_hook("sleep 10")
    assert result.returncode == 0, (result.returncode, result.stdout, result.stderr)
    message = nudge_message(result)
    assert "readiness probe" not in message
    assert "a blocking `sleep 10` in the main session" in message

    result = run_hook("sleep 1")
    assert result.returncode == 0
    assert result.stdout.strip() == ""
