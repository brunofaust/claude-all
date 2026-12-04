"""Tests for the `destructive-command-guard.py` PreToolUse hook.

Pipes a synthetic Bash payload on stdin and asserts the exit code (0 allow, 2 block).
Pins the stash addition: recovery/read-only forms (pop, apply, list, show, branch)
must never block, or already-stashed work gets trapped.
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
    / "hooks"
    / "destructive-command-guard.py"
)


def run_hook(command: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    payload = json.dumps({"tool_name": "Bash", "tool_input": {"command": command}})
    return subprocess.run(
        [sys.executable, str(HOOK_PATH)],
        input=payload,
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )


# The eight forms from the task's semantics table, plus the flag-before-subcommand
# and stash-branch-recovery variants that a naive lookahead gets wrong.
BLOCKED_STASH_COMMANDS = [
    "git stash",
    "git stash push",
    "git stash save wip",
    "git stash -u",
    "git stash --include-untracked",
    "git stash drop",
    "git stash clear",
    "git -C /repo stash",  # flags before the subcommand must not slip past the anchor
    "git --no-pager stash",
]

ALLOWED_STASH_COMMANDS = [
    "git stash pop",
    "git stash apply",
    "git stash apply stash@{0}",
    "git stash list",
    "git stash show",
    "git stash show -p",
    "git -C /repo stash pop",  # flags before the subcommand must not defeat the negative lookahead
    "git --no-pager stash list",
    "git stash branch recovery-branch",  # restores an EXISTING stash — recovery, not removal
    "git stash branch recovery-branch stash@{0}",
]


@pytest.mark.parametrize("command", BLOCKED_STASH_COMMANDS)
def test_git_stash_creating_or_destroying_forms_are_blocked(command: str) -> None:
    result = run_hook(command)
    assert result.returncode == 2, (result.returncode, result.stdout, result.stderr)
    assert "git stash" in result.stderr


@pytest.mark.parametrize("command", ALLOWED_STASH_COMMANDS)
def test_git_stash_recovery_or_readonly_forms_stay_allowed(command: str) -> None:
    result = run_hook(command)
    assert result.returncode == 0, (result.returncode, result.stdout, result.stderr)
    assert "git stash" not in result.stderr
    assert "git stash" not in result.stdout


def test_git_stash_override_still_bypasses_the_block() -> None:
    """`GUARD_OK=1` prefix still lets a genuinely-intended `git stash` through."""
    result = run_hook("GUARD_OK=1 git stash")
    assert result.returncode == 0, (result.returncode, result.stdout, result.stderr)


def test_git_stash_guard_allow_comment_still_bypasses_the_block() -> None:
    """The `# guard:allow` trailing-comment override still bypasses the block."""
    result = run_hook("git stash  # guard:allow")
    assert result.returncode == 0, (result.returncode, result.stdout, result.stderr)


MENTIONS_ONLY = [
    'git commit -m "explain why git stash is blocked"',
    "git commit -m 'never run terraform destroy here'",
    'gh pr create --title "ban kubectl delete" --body "docs only"',
    'grep -rn "git stash" src',
    "echo 'rm -rf / is blocked'",
    "cat > notes.md <<'EOF'\nDo not run git stash or terraform destroy.\nEOF",
    "git commit -F - <<EOF\ndocs: mention docker volume rm\nEOF",
]

STILL_EXECUTED = [
    'bash -c "git stash"',
    "echo 'git stash' | sh",
    'echo "$(git stash)"',
    "bash <<EOF\ngit stash\nEOF",
    "cat <<EOF | bash\nterraform destroy\nEOF",
    "ssh host 'kubectl delete pod x'",
    'git commit -m "wip" && git stash',
    "cat > f <<EOF\ntext\nEOF\ngit stash",
    "xargs -I{} sh -c '{}' <<EOF\ngit stash\nEOF",
]


@pytest.mark.parametrize("command", MENTIONS_ONLY)
def test_mentioning_a_command_in_text_is_allowed(command: str) -> None:
    result = run_hook(command)

    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("command", STILL_EXECUTED)
def test_text_that_is_executed_still_blocks(command: str) -> None:
    result = run_hook(command)

    assert result.returncode == 2, command
