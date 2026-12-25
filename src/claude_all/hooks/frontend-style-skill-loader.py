#!/usr/bin/env python3
"""SessionStart reminder to load the brunofaust-frontend-style skill. Fires once per session.
Emits only when a package.json at the root, one folder down, or under apps/ or packages/
depends on a frontend framework, so backend Node projects stay silent.
"""

from __future__ import annotations

import contextlib
import json
import os
import sys
import tempfile
from pathlib import Path

FLAG_TEMPLATE = "claude-all-brunofaust-frontend-start-{session_id}.flag"
MANIFESTS = ("package.json", "*/package.json", "apps/*/package.json", "packages/*/package.json")
FRAMEWORKS = frozenset(
    {"react", "preact", "next", "vue", "nuxt", "svelte", "astro", "solid-js", "@angular/core"}
)


def looks_like_frontend_project(cwd: str) -> bool:
    """True if a package.json near the session's cwd depends on a frontend framework."""
    for pattern in MANIFESTS:
        for manifest in Path(cwd).glob(pattern):
            try:
                data = json.loads(manifest.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue  # unreadable or malformed manifest: not evidence of a frontend
            if not isinstance(data, dict):
                continue
            for key in ("dependencies", "devDependencies", "peerDependencies"):
                section = data.get(key)
                if isinstance(section, dict) and FRAMEWORKS & section.keys():
                    return True
    return False


def main() -> int:
    """Emit the once-per-session skill-load reminder for frontend projects."""
    try:
        data = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0  # malformed input — never break the turn

    if not looks_like_frontend_project(data.get("cwd") or os.getcwd()):
        return 0  # match narrowly — silent in other sessions

    session_id = data.get("session_id") or "no-session"
    flag = os.path.join(tempfile.gettempdir(), FLAG_TEMPLATE.format(session_id=session_id))
    if os.path.exists(flag):
        return 0  # already reminded this session
    # best-effort flag write: unwritable FS → skip the dedup, never crash
    with contextlib.suppress(OSError), open(flag, "w", encoding="utf-8") as handle:
        handle.write("session-start")

    json.dump(
        {
            "hookSpecificOutput": {
                "hookEventName": "SessionStart",
                "additionalContext": (
                    "Session start (frontend project detected): before writing or editing "
                    "frontend code, invoke the brunofaust-frontend-style skill (Skill tool) and "
                    "read the matching references/<topic>.md — don't rely on the inline summary "
                    "alone. It is the entry point for React, hooks, state, tests, browser "
                    "security, accessibility and performance."
                ),
            }
        },
        sys.stdout,
    )
    return 0  # non-blocking reminder, once per session


if __name__ == "__main__":
    sys.exit(main())
