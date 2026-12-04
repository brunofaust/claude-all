#!/usr/bin/env python3
"""PreToolUse hook — block catastrophic / irreversible shell commands. Fires on the `Bash` tool."""

from __future__ import annotations

import json
import re
import sys

__all__ = ["main"]


# `rm -rf <dir>` of these is routine cleanup — never block it.
SAFE_RM_DIRS: frozenset[str] = frozenset(
    [
        "node_modules",
        "dist",
        "build",
        "out",
        ".next",
        ".nuxt",
        ".turbo",
        ".cache",
        ".parcel-cache",
        "coverage",
        ".venv",
        "venv",
        "__pycache__",
        ".pytest_cache",
        ".mypy_cache",
        ".ruff_cache",
        "target",
        ".gradle",
        ".terraform",
    ]
)

# Explicit, auditable override markers. GUARD_OK=1 must be a leading env
# assignment (optionally after other assignments); `# guard:allow` must be a
# trailing comment — a mere mention inside a quoted string must NOT bypass.
OVERRIDE_RE: re.Pattern[str] = re.compile(
    r"^\s*(?:\w+=\S*\s+)*GUARD_OK=1\b|(?:^|\s)#\s?guard:allow\s*$"
)

# (compiled regex, human reason) — BLOCK these (exit 2).
BLOCK_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    # Flag character classes are case-insensitive ([a-zA-Z], [rRfF]) so `rm -R /`
    # and `rm -Rf ~` are caught; target matching stays case-sensitive. The dash is
    # MANDATORY — `-?` would let a bare filename containing r/f (`rm tempfile ~/x`)
    # match as a flag and hard-block a plain delete. The trailing group accepts
    # `*` / `\*` so `rm -rf /*` (and `rm -rf /\*`) is also blocked.
    (
        re.compile(
            r"\brm\s+(-[a-zA-Z]*\s+)*-[a-zA-Z]*[rRfF][a-zA-Z]*\s+"
            r"(-[a-zA-Z]+\s+)*(/|~|\$HOME)(\s|/|\\?\*|$)"
        ),
        "recursive delete of / ~ or $HOME",
    ),
    (
        re.compile(
            r"\brm\s+(-[a-zA-Z]*\s+)*-[a-zA-Z]*[rRfF][a-zA-Z]*\s+"
            r"(-[a-zA-Z]+\s+)*(\*|\.|\.\.)(\s|$)"
        ),
        "recursive delete of '*', '.', or '..' (whole tree)",
    ),
    (
        re.compile(r"\brm\s+(-[a-zA-Z]*\s+)*-[a-zA-Z]*[rRfF][a-zA-Z]*\s+(--no-preserve-root)"),
        "rm --no-preserve-root",
    ),
    (re.compile(r"\b(mkfs|fdisk|wipefs)\b"), "disk format / partition"),
    (re.compile(r"\bdd\b[^\n]*\bof=/dev/(sd|nvme|disk|hd)"), "dd write to a raw disk device"),
    (re.compile(r">\s*/dev/(sd|nvme|disk|hd)\w*"), "redirect to a raw disk device"),
    (re.compile(r":\s*\(\s*\)\s*\{\s*:\s*\|\s*:\s*&\s*\}\s*;\s*:"), "fork bomb"),
    (
        re.compile(r"\b(DROP|TRUNCATE)\s+(TABLE|DATABASE|SCHEMA)\b", re.IGNORECASE),
        "destructive SQL (DROP/TRUNCATE)",
    ),
    (
        re.compile(r"\bgit\s+push\b[^\n]*(--force(?!-with-lease)|\s-f\b)"),
        "git push --force (history rewrite; use --force-with-lease)",
    ),
    (re.compile(r"\bgit\s+reset\s+--hard\b"), "git reset --hard (discards uncommitted work)"),
    (
        re.compile(r"\bgit\s+clean\s+[^\n]*(?:-[a-z]*f[a-z]*\b|--force\b)"),
        "git clean -f (deletes untracked files)",
    ),
    (
        # Flags before the subcommand (`git -C <path> stash`, `git --no-pager
        # stash`) are matched by the optional `-flag [value]` group so they don't
        # slip past the `\bgit\s+stash\b` anchor. The negative lookahead is the
        # whole point: `pop`/`apply`/`list`/`show`/`branch` all operate on an
        # EXISTING stash (restore or read-only) and must stay allowed — trapping
        # already-stashed work with no recovery path would be worse than the bug
        # this blocks. Only stash-creating (`stash`, `push`, `save`, `-u`,
        # `--include-untracked`) and stash-destroying (`drop`, `clear`) forms hit
        # this pattern.
        re.compile(
            r"\bgit\s+(?:-[\w-]+(?:[ =]\S+)?\s+)*stash\b(?!\s+(?:pop|apply|list|show|branch)\b)"
        ),
        "git stash (removes changes from a shared working tree — another session's "
        "uncommitted work can be silently pulled out from under it; to revert-proof "
        "an edit instead, copy the file to a scratchpad, edit there, then copy back; to "
        "park work, commit it as WIP on a branch or move to a task worktree with "
        "`wt switch --create <branch>` / `git worktree add`)",
    ),
    (
        re.compile(r"\bdocker\s+system\s+prune\b[^\n]*(--volumes|-a)"),
        "docker system prune (volumes/all)",
    ),
    (re.compile(r"\bdocker\s+volume\s+rm\b"), "docker volume rm (data loss)"),
    (
        re.compile(r"\bdocker(\s+compose|-compose)\s+down\b[^\n]*(-v|--volumes)"),
        "docker compose down -v (removes volumes)",
    ),
    (re.compile(r"\bkubectl\s+delete\b"), "kubectl delete (cluster resource removal)"),
    (re.compile(r"\bterraform\s+destroy\b"), "terraform destroy (tears down infra)"),
    (
        re.compile(r"\baws\s+s3\s+(rb|rm)\b[^\n]*(--recursive|--force|s3://)"),
        "aws s3 bucket/recursive delete",
    ),
    (
        re.compile(r"\baws\s+\w[\w-]*\s+(delete|terminate|destroy|purge)-[\w-]+"),
        "aws ...delete/terminate/purge resource",
    ),
]

# (compiled regex, human reason) — WARN only (exit 0 + additionalContext, non-blocking).
WARN_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (
        re.compile(r"\brm\s+(-[a-zA-Z]*\s+)*-[a-zA-Z]*[rRfF][a-zA-Z]*\s"),
        "broad recursive delete (rm -rf)",
    ),
    (re.compile(r"\bchmod\s+-R\s+777\b"), "chmod -R 777 (world-writable)"),
    (
        # match a pipe into any shell: sh, bash, zsh, dash, ksh
        re.compile(r"\b(curl|wget)\b[^\n]*\|\s*(sudo\s+)?\w*sh\b"),
        "pipe-to-shell install (supply-chain risk)",
    ),
    (re.compile(r"\bgit\s+checkout\s+(--\s+)?\.\s*$"), "git checkout . (discards local changes)"),
]


# A command that re-executes text (pipe to a shell, `bash -c`, eval, xargs, ssh) is
# never masked: its quoted text and heredoc bodies are code.
EXECUTES_TEXT_RE: re.Pattern[str] = re.compile(
    r"\|\s*(?:sudo\s+)?\w*sh\b|\b\w*sh\s+-\w*c\b|\b(?:eval|xargs|ssh|source)\b"
)
# Heredoc whose opening line starts with a text sink (file write, commit/PR message).
INERT_HEREDOC_RE: re.Pattern[str] = re.compile(
    r"^(?P<head>[ \t]*(?:cat|tee|git|gh)\b[^\n]*<<-?[ \t]*['\"]?(?P<tag>\w+)['\"]?[^\n]*\n)"
    r".*?^[ \t]*(?P=tag)[ \t]*$",
    re.MULTILINE | re.DOTALL,
)
# Quoted text after a message flag or a print/search command; `$(`/backtick still execute.
INERT_QUOTED_RE: re.Pattern[str] = re.compile(
    r"(?P<lead>(?:(?<=\s)(?:-m|--message|--body|--title|--notes|--grep|-e)[ =]"
    r"|\b(?:echo|printf|grep|rg)\s+(?:-[\w-]+\s+)*))"
    r"(?:\"(?:[^\"\\$`]|\\.)*\"|'[^']*')"
)


def executable_text(command: str) -> str:
    """Drop text that is only mentioned, never run, so a commit message can say `git stash`."""
    if EXECUTES_TEXT_RE.search(command):
        return command
    command = INERT_HEREDOC_RE.sub(lambda match: match["head"], command)
    return INERT_QUOTED_RE.sub(lambda match: match["lead"] + "''", command)


def rm_rf_targets_are_safe(command: str) -> bool:
    found_safe = False
    for m in re.finditer(r"\brm\s+(?:-[a-zA-Z]+\s+)*(.+?)(?:&&|;|\||$)", command):
        targets = m.group(1).split()
        # strip flags
        targets = [t for t in targets if not t.startswith("-")]
        if not targets:
            return False
        for t in targets:
            base = t.strip("'\"").rstrip("/").rsplit("/", 1)[-1]
            if base not in SAFE_RM_DIRS:
                return False
            found_safe = True
    return found_safe


def main() -> int:
    try:
        data = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0

    if data.get("tool_name") != "Bash":
        return 0

    command: str = data.get("tool_input", {}).get("command", "")
    if not command:
        return 0

    if OVERRIDE_RE.search(command):
        return 0  # explicit, auditable override

    command = executable_text(command)

    # Allow routine `rm -rf <build-dir>` even though it matches a block/warn pattern.
    rm_is_safe = ("rm " in command) and rm_rf_targets_are_safe(command)

    for pattern, reason in BLOCK_PATTERNS:
        if pattern.search(command):
            if rm_is_safe and reason.startswith(("recursive delete", "rm")):
                continue
            print(
                f"[destructive-guard] BLOCKED — {reason}.\n"
                "This command is catastrophic/irreversible and was NOT run. If it is "
                "genuinely intended, surface it to the user, get an explicit yes, then re-run "
                "with `GUARD_OK=1 ` prefixed (or a `# guard:allow` comment).",
                file=sys.stderr,
            )
            return 2  # BLOCK

    for pattern, reason in WARN_PATTERNS:
        if pattern.search(command):
            # Scope the safe-rm skip to rm-related warnings only — a routine
            # `rm -rf node_modules` must not suppress unrelated warnings
            # (pipe-to-shell, chmod 777, ...) elsewhere in the same command.
            if rm_is_safe and reason.startswith(("broad recursive delete", "recursive delete")):
                continue
            json.dump(
                {
                    "hookSpecificOutput": {
                        "hookEventName": "PreToolUse",
                        "additionalContext": (
                            f"[destructive-guard] Warning — {reason}. Proceed only if you've "
                            "confirmed this is intended and scoped correctly."
                        ),
                    }
                },
                sys.stdout,
            )
            return 0  # non-blocking warning surfaced as a system reminder

    return 0


if __name__ == "__main__":
    sys.exit(main())
