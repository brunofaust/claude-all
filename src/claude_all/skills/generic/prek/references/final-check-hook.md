# final_check.py — Claude Code hook pattern

> Reference page for the `prek` skill.


This hook runs prek on files changed during a Claude Code session, without requiring
a `git commit`. Place in `.claude/hooks/final_check.py`.

```python
#!/usr/bin/env python3
"""Run prek on files changed during this Claude Code session."""

import os
import subprocess
import sys
from pathlib import Path

PROJECT = Path(__file__).parent.parent.parent

session_id = os.environ.get("CLAUDE_SESSION_ID", "default")
tracking_file = Path(f"/tmp/{PROJECT.name}_changes_{session_id}.txt")

if not tracking_file.exists():
    sys.exit(0)

raw = tracking_file.read_text().splitlines()
tracking_file.unlink(missing_ok=True)
all_files = {f for f in raw if f.strip() and Path(f).exists()}

# Exclude worktree paths — git check-attr resolves paths relative to the main
# repo root and exits 128 when given absolute paths from a different worktree.
files = [f for f in all_files if "/.claude/worktrees/" not in f and "/.worktrees/" not in f]
if not files:
    sys.exit(0)

result = subprocess.run(
    ["uv", "run", "prek", "run", "--files", *files],
    cwd=PROJECT,
    capture_output=True,
    text=True,
    env=os.environ,
)
if result.returncode != 0:
    combined = result.stdout + result.stderr
    lines = combined.splitlines()
    # Filter out check-added-large-files failures — it calls `git check-attr`
    # which exits 128 outside a commit context (prek 0.4.1 bug).
    # This hook is enforced correctly during real `git commit` runs.
    real_failures = [
        l for l in lines if "Failed to run hook" in l and "check-added-large-files" not in l
    ]
    if real_failures or "check-added-large-files" not in combined:
        print("prek failed on changed files. Fix and re-run.", file=sys.stderr)
        print("\n".join(lines[-50:]), file=sys.stderr)
        sys.exit(2)

sys.exit(0)
```

______________________________________________________________________
