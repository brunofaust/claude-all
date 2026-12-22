#!/usr/bin/env python3
"""Write the Claude and Codex plugin marketplaces: one plugin per resource.

Entries point at the installer's own files, so nothing is moved or copied.
"""

import json
import re
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from claude_all.cli import Item, discover, load_requires, state_key  # noqa: E402

CLAUDE_FILE = ROOT / ".claude-plugin" / "marketplace.json"
CODEX_FILE = ROOT / ".agents" / "plugins" / "marketplace.json"
README_ROW = re.compile(r"^\| \[`?[^`\]]+`?\]\((src/[^)]+)\) .*\| ([^|]+) \|$", re.MULTILINE)
LABELS = {
    "agents": "Agent",
    "skills": "Skill",
    "hooks": "Hook",
    "instructions": "Instruction",
}
SUBAGENT_CONTEXT = (
    'import json,sys; print(json.dumps({"hookSpecificOutput": {'
    '"hookEventName": "SubagentStart", '
    '"additionalContext": open(sys.argv[1], encoding="utf-8").read()}}))'
)


def hook_group(meta: Mapping[str, object], command: str) -> dict[str, list[object]]:
    handler = {"type": "command", "command": command, "timeout": meta["timeout"]}
    return {str(meta["event"]): [{"matcher": meta["matcher"], "hooks": [handler]}]}


def plugin_entry(
    item: Item, descriptions: Mapping[str, str], names: Mapping[str, str], codex: bool
) -> dict[str, object] | None:
    folder = item.src.parent
    # Codex loads a skill only from below the plugin root, so the root is its category.
    root = folder.parent if item.kind == "skills" else folder
    prefix = "${CLAUDE_PLUGIN_ROOT}/" + (f"{folder.name}/" if item.kind == "skills" else "")
    parts: dict[str, object] = {}
    hooks: dict[str, list[object]] = {}
    requires = load_requires(item)
    if item.kind == "skills":
        parts["skills"] = [f"./{folder.name}"]
    elif item.kind == "agents":
        if codex:
            return None  # Codex plugins cannot carry agents
        parts["agents"] = ["./agent.md"]
    elif item.kind == "hooks":
        meta = json.loads((folder / "hooks.json").read_text())[item.name]
        if codex and not meta.get("codex", True):
            return None
        hooks |= hook_group(meta, f'python3 "{prefix}{item.src.name}"')
        requires = meta.get("requires", [])
    if (folder / "hook.json").exists():
        meta = json.loads((folder / "hook.json").read_text())
        hooks |= hook_group(meta, f'python3 "{prefix}hook.py"')
    if (folder / "claude_md.md").exists():
        # Plugins cannot edit CLAUDE.md/AGENTS.md, so the snippet is printed into context.
        meta = {"event": "SessionStart", "matcher": "", "timeout": 5}
        assert "SessionStart" not in hooks, f"{item.name}: hook.json already uses SessionStart"
        hooks |= hook_group(meta, f'cat "{prefix}claude_md.md"')
    if item.kind == "instructions":
        # Subagents do not get SessionStart context, and Claude needs JSON for this event.
        meta = {"event": "SubagentStart", "matcher": "", "timeout": 5}
        hooks |= hook_group(meta, f"python3 -c '{SUBAGENT_CONTEXT}' \"{prefix}claude_md.md\"")
    if hooks:
        parts["hooks"] = {"hooks": hooks} if codex else hooks

    source = f"./{root.relative_to(ROOT)}"
    description = f"{LABELS[item.kind]}: {descriptions[str(item.src.relative_to(ROOT))]}"
    # Listed, not `dependencies`: the user picks every plugin, nothing is pulled in.
    if related := [names[key] for key in requires if not (codex and key.startswith("agents/"))]:
        description += f" Works with: {', '.join(related)}."
    entry: dict[str, object] = {
        "name": item.name,
        "description": description,
        "category": item.subcategory,
        "source": {"source": "local", "path": source} if codex else source,
    }
    if codex:
        entry["policy"] = {"installation": "AVAILABLE", "authentication": "ON_INSTALL"}
    return entry | parts


def render(items: Sequence[Item], codex: bool) -> str:
    descriptions = dict(README_ROW.findall((ROOT / "README.md").read_text(encoding="utf-8")))
    names = {state_key(it.kind, it.name): it.name for it in items}
    entries = [plugin_entry(it, descriptions, names, codex) for it in items]
    head: dict[str, object] = {"name": "claude-all"}
    if codex:
        head["interface"] = {"displayName": "claude-all"}
    else:
        head["owner"] = {"name": "Bruno Faust"}
        head["description"] = "Agents, skills, hooks and instructions; install only what you want"
    document = head | {"plugins": [entry for entry in entries if entry]}
    return json.dumps(document, indent=2, ensure_ascii=False) + "\n"


def outputs() -> dict[Path, str]:
    # Third-party plugins, MCP servers and tools come only from the CLI installer.
    items = [item for item in discover([]) if item.kind in LABELS]
    return {CLAUDE_FILE: render(items, codex=False), CODEX_FILE: render(items, codex=True)}


def main() -> int:
    for path, text in outputs().items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        print(f"{path.relative_to(ROOT)}: {len(json.loads(text)['plugins'])} plugins")
    return 0


if __name__ == "__main__":
    sys.exit(main())
