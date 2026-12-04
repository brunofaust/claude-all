#!/usr/bin/env python3
"""PreToolUse reminder — viewing a file through Bash does not count as reading it. Fires on
`Bash`, once per session, when a command views a source file with cat/head/tail/sed -n/less.
Edit and Write refuse a file the Read tool has not opened, so a Bash view followed by an edit
costs a failed call and a retry.
"""

from __future__ import annotations

import contextlib
import json
import re
import sys
import tempfile
from pathlib import Path

FLAG_TEMPLATE = "claude-all-read-before-edit-nudge-{session_id}.flag"
VIEW_RE = re.compile(
    r"(?:^|&&|;)\s*(?:cat|head|tail|less|bat|nl|sed\s+-n)\b[^|;&<>]*?"
    r"[\w./-]+\.(?:py|ts|tsx|js|jsx|md|json|toml|ya?ml|tf|sql|sh|css|html)\b"
)
MESSAGE = (
    "[read-before-edit] A Bash view (cat/head/sed -n) does not register the file as read. "
    "If you will Edit or Write this file, open it with the Read tool first, and re-read it "
    "after a formatter or hook rewrites it; otherwise the edit is refused and retried."
)


def main() -> int:
    """Emit the once-per-session reminder; always allow the command."""
    try:
        data = json.load(sys.stdin)
        command = data["tool_input"]["command"]
        session_id = str(data["session_id"])
    except (json.JSONDecodeError, KeyError, TypeError, ValueError):
        return 0
    if data.get("tool_name") != "Bash" or not isinstance(command, str):
        return 0
    if not VIEW_RE.search(command):
        return 0
    flag = Path(tempfile.gettempdir()) / FLAG_TEMPLATE.format(session_id=session_id)
    if flag.exists():
        return 0
    with contextlib.suppress(OSError):
        flag.write_text("1", encoding="utf-8")
    json.dump(
        {"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": MESSAGE}},
        sys.stdout,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
