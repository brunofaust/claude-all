"""The committed Claude and Codex marketplaces match the resources the installer discovers."""

from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location(
    "build_marketplace", ROOT / "scripts" / "build_marketplace.py"
)
assert SPEC is not None and SPEC.loader is not None
build_marketplace = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(build_marketplace)


def test_committed_marketplaces_are_in_sync() -> None:
    for path, text in build_marketplace.outputs().items():
        assert path.read_text(encoding="utf-8") == text, (
            "regenerate: uv run python scripts/build_marketplace.py"
        )


@pytest.mark.parametrize("path", build_marketplace.outputs())
def test_every_entry_resolves(path: Path) -> None:
    """Catches name clashes, dangling dependencies and paths missing after a copy to the cache."""
    plugins = json.loads(path.read_text(encoding="utf-8"))["plugins"]
    names = [plugin["name"] for plugin in plugins]
    assert len(names) == len(set(names))
    for plugin in plugins:
        source = plugin["source"]
        root = ROOT / (source["path"] if isinstance(source, dict) else source)
        files = re.findall(r"\$\{CLAUDE_PLUGIN_ROOT\}/([^\"\\]+)", json.dumps(plugin))
        for relative in [*plugin.get("skills", []), *plugin.get("agents", []), *files]:
            assert (root / relative).exists(), f"{plugin['name']}: {relative}"
        assert set(plugin.get("dependencies", [])) <= set(names), plugin["name"]


def test_mcp_secrets_come_from_the_environment() -> None:
    meta = {"command": "npx", "args": ["db", "keychain:DB_URL"], "env": {"K": "keychain:K"}}
    server = build_marketplace.mcp_server(meta, codex=True)
    assert server == {
        "command": "sh",
        "args": ["-c", 'exec npx db "$DB_URL"'],
        "env_vars": ["DB_URL", "K"],
    }
    assert "env_vars" not in build_marketplace.mcp_server(meta, codex=False)
