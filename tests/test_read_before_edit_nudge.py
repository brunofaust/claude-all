"""Tests for the `read-before-edit-nudge.py` PreToolUse reminder hook."""

from __future__ import annotations

import json
import subprocess
import sys
import uuid
from pathlib import Path

import pytest

HOOK_PATH = (
    Path(__file__).resolve().parent.parent
    / "src"
    / "claude_all"
    / "hooks"
    / "read-before-edit-nudge.py"
)


def run_hook(command: str, session_id: str) -> subprocess.CompletedProcess[str]:
    payload = {"tool_name": "Bash", "session_id": session_id, "tool_input": {"command": command}}
    return subprocess.run(
        [sys.executable, str(HOOK_PATH)],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.mark.parametrize(
    "command", ["cat src/app.py", "cd repo && sed -n 1,40p README.md", "head -20 config.toml"]
)
def test_viewing_a_source_file_nudges_once_per_session(command: str) -> None:
    session_id = uuid.uuid4().hex

    first = run_hook(command, session_id)
    second = run_hook(command, session_id)

    assert first.returncode == 0
    assert "Read tool" in json.loads(first.stdout)["hookSpecificOutput"]["additionalContext"]
    assert second.returncode == 0
    assert second.stdout == ""


@pytest.mark.parametrize(
    "command", ["git log --oneline | head -5", "cat <<EOF > notes.md\nx\nEOF", "ls src", "not json"]
)
def test_other_commands_stay_silent(command: str) -> None:
    result = run_hook(command, uuid.uuid4().hex)

    assert result.returncode == 0
    assert result.stdout == ""


def test_malformed_payload_never_breaks_the_turn() -> None:
    result = subprocess.run(
        [sys.executable, str(HOOK_PATH)], input="{", capture_output=True, text=True, check=False
    )

    assert result.returncode == 0
    assert result.stdout == ""
