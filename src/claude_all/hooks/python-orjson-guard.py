#!/usr/bin/env python3
"""PreToolUse hook — block stdlib ``json`` in production Python (prefer orjson). Fires on
`Edit`/`Write`/`MultiEdit`. When the new Python content imports or calls stdlib ``json``
(``import json`` / ``from json import`` / ``json.loads`` / ``json.dumps`` / ``json.load`` /
``json.dump``), the edit is **BLOCKED** (exit 2) so Claude rewrites using ``orjson`` — the
codec the brunofaust-python-style skill mandates.
"""

from __future__ import annotations

import json
import os
import re
import sys

__all__ = ["main"]

# stdlib json import or call — the construct orjson replaces.
_BANNED_RE: re.Pattern[str] = re.compile(
    r"^import json$|^from json import|(?<![A-Za-z_])json\.(loads|dumps|load|dump)\(",
    re.MULTILINE,
)
# A `# guard:allow` comment anywhere in the content bypasses the guard.
_ALLOW_RE: re.Pattern[str] = re.compile(r"#\s?guard:allow")

_MESSAGE = (
    "stdlib `json` is banned by brunofaust-python-style — use `orjson.loads` / "
    "`orjson.dumps`. Replace `json.loads(s)` with `orjson.loads(s)` and `json.dumps(o)` with "
    "`orjson.dumps(o).decode()` (orjson returns bytes; `indent=2` is "
    "`option=orjson.OPT_INDENT_2`, `sort_keys=True` is `option=orjson.OPT_SORT_KEYS`). "
    "(One serde/codec boundary may keep it: add `# guard:allow` "
    "or set CLAUDE_ALL_ALLOW_STDLIB_JSON=1.)"
)


def _is_exempt(path: str) -> bool:
    """True if the guard should skip this path (non-.py or a stdlib-legit dir). Args: path: The
    ``file_path`` from the tool input.
    """
    norm = path.replace("\\", "/")
    if not norm.endswith(".py"):
        return True
    parts = norm.split("/")
    base = parts[-1]
    if base.startswith("test_"):
        return True
    return bool({"tests", "scripts", "migrations", "alembic"} & set(parts))


def _edited_text(tool_name: str, tool_input: dict[str, object]) -> str:
    if tool_name == "MultiEdit":
        edits = tool_input.get("edits", [])
        if isinstance(edits, list):
            return "\n".join(str(e.get("new_string", "")) for e in edits if isinstance(e, dict))
        return ""
    return str(tool_input.get("new_string") or tool_input.get("content") or "")


def _block(reason: str) -> int:
    """Print the block reason to stderr (shown to Claude) and return exit code 2."""
    print(f"[python-orjson-guard] BLOCKED — {reason}", file=sys.stderr)
    return 2


def main() -> int:
    if os.environ.get("CLAUDE_ALL_ALLOW_STDLIB_JSON") == "1":
        return 0

    try:
        data = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0

    tool_name = data.get("tool_name", "")
    if tool_name not in {"Edit", "Write", "MultiEdit"}:
        return 0

    tool_input = data.get("tool_input", {})
    if not isinstance(tool_input, dict):
        return 0

    file_path = tool_input.get("file_path", "")
    if not isinstance(file_path, str) or _is_exempt(file_path):
        return 0

    content = _edited_text(tool_name, tool_input)

    if _ALLOW_RE.search(content):
        return 0
    if _BANNED_RE.search(content):
        return _block(_MESSAGE)
    return 0


if __name__ == "__main__":
    sys.exit(main())
