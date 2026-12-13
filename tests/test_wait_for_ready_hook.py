"""Tests for the `wait-for-ready` PreToolUse hook.

Pipes a synthetic Bash payload on stdin and asserts the nudge message names the
matched readiness probe in the poll-by-delay reason.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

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


def nudge_text(command: str) -> str | None:
    result = run_hook(command)
    assert result.returncode == 0, (result.returncode, result.stdout, result.stderr)
    if not result.stdout.strip():
        return None
    data = json.loads(result.stdout)
    return data["hookSpecificOutput"]["additionalContext"]


def test_poll_by_delay_nudge_names_curl_probe() -> None:
    message = nudge_text("sleep 1; curl -fsS http://localhost:8000/health")
    assert message is not None
    assert "curl" in message
    assert "(poll-by-delay)" in message


def test_poll_by_delay_nudge_names_pg_isready_probe() -> None:
    message = nudge_text("sleep 1 && pg_isready -h db")
    assert message is not None
    assert "pg_isready" in message
    assert "(poll-by-delay)" in message


def test_short_standalone_sleep_without_probe_is_not_nudged() -> None:
    assert nudge_text("sleep 1") is None
