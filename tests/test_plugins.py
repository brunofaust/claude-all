"""Tests for third-party plugins that replace MCP servers the installer used to register."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from claude_all import cli

HOSTS = ("claude", "codex")


@pytest.fixture
def commands(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> list[str]:
    ran: list[str] = []

    def run(command: list[str], **_kwargs: object) -> subprocess.CompletedProcess[str]:
        ran.append(" ".join(command))
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(cli, "USER_CLAUDE_DIR", tmp_path / ".claude")
    monkeypatch.setattr(cli, "STATE_DIR", tmp_path)
    monkeypatch.setattr(cli, "STATE_FILE", tmp_path / "state.json")
    monkeypatch.setattr(cli.shutil, "which", lambda name: f"/usr/bin/{name}")
    monkeypatch.setattr(cli.subprocess, "run", run)
    return ran


def plugin(name: str) -> cli.Item:
    return next(it for it in cli.discover([]) if (it.kind, it.name) == ("plugins", name))


def test_install_reaches_both_hosts_and_replaces_the_recorded_mcp(commands: list[str]) -> None:
    for host in HOSTS:
        cli.record_install("mcps", "context7", None, host=host, scope="user")

    cli.install_item(plugin("context7"), cli.USER_CLAUDE_DIR)

    ref = "context7@claude-plugins-official"
    assert commands == [
        "claude plugin marketplace add anthropics/claude-plugins-official",
        f"claude plugin install {ref} --scope user",
        f"claude plugin update {ref} --scope user",
        "claude mcp remove context7 --scope user",
        "codex plugin marketplace add anthropics/claude-plugins-official",
        "codex plugin marketplace upgrade claude-plugins-official",
        f"codex plugin add {ref}",
        "codex mcp remove context7",
    ]
    installs = cli.load_state()["installs"]
    assert set(installs) == {"plugins/context7"}
    assert set(installs["plugins/context7"]["scopes"]["user"]["hosts"]) == set(HOSTS)


def test_install_leaves_an_mcp_the_installer_did_not_record(commands: list[str]) -> None:
    cli.install_item(plugin("context7"), cli.USER_CLAUDE_DIR)

    assert not [command for command in commands if " mcp remove " in command]


def test_plugin_codex_cannot_load_is_skipped_there(commands: list[str]) -> None:
    message = cli.install_item(plugin("pg-aiguide"), cli.USER_CLAUDE_DIR)

    assert "skipped Codex plugin pg-aiguide" in message
    assert not [command for command in commands if command.startswith("codex")]


@pytest.mark.parametrize(
    ("scope", "removed"),
    [
        ("user", ["claude mcp remove gone --scope user", "codex mcp remove gone"]),
        ("project", []),
    ],
)
def test_removal_unregisters_only_user_scope_mcps(
    commands: list[str], scope: str, removed: list[str]
) -> None:
    for host in HOSTS:
        cli.record_install("mcps", "gone", None, host=host, scope=scope)

    cli.prune_installs(cli.stale_installs())

    assert commands == removed
    assert cli.load_state()["installs"] == {}
