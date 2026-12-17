"""Tests for the `check_requires` gate's instruction-reference rule.

A standalone instruction snippet has no agent or skill of its own to carry a
dependency, so every resource it names must be declared in its `claude-all.json`
or installing the instruction ships a rule pointing at nothing.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location(
    "check_requires", REPO_ROOT / "scripts" / "check_requires.py"
)
assert SPEC is not None and SPEC.loader is not None
check_requires = importlib.util.module_from_spec(SPEC)
sys.modules["check_requires"] = check_requires
SPEC.loader.exec_module(check_requires)

KNOWN = {"skills/foo-skill", "agents/bar-agent", "instructions/demo"}


def snippet(root: Path, body: str, requires: list[str] | None = None) -> Path:
    folder = root / "demo"
    folder.mkdir(parents=True)
    (folder / "claude_md.md").write_text(body, encoding="utf-8")
    if requires is not None:
        (folder / "claude-all.json").write_text(json.dumps({"requires": requires}))
    return root


def test_undeclared_reference_is_reported(tmp_path: Path) -> None:
    """A named resource missing from ``requires`` is a finding.

    Args:
        tmp_path: pytest's per-test temporary directory.
    """
    root = snippet(tmp_path, "Load `foo-skill`; delegate to `bar-agent`.\n", ["agents/bar-agent"])

    findings = check_requires.find_undeclared_instruction_refs(KNOWN, root)

    assert len(findings) == 1
    assert "`foo-skill`" in findings[0]
    assert "skills/foo-skill" in findings[0]


def test_declared_and_non_resource_tokens_pass(tmp_path: Path) -> None:
    """Declared resources, the snippet itself and plain code spans are fine.

    Args:
        tmp_path: pytest's per-test temporary directory.
    """
    root = snippet(
        tmp_path,
        "Load `foo-skill`; see `demo`; set `MY_FLAG=1`.\n",
        ["skills/foo-skill"],
    )

    assert check_requires.find_undeclared_instruction_refs(KNOWN, root) == []


def test_shipped_instructions_declare_every_reference() -> None:
    """Every shipped instruction requires each resource it names."""
    known = check_requires.load_resource_keys()

    assert check_requires.find_undeclared_instruction_refs(known) == []


def _write_manifest(root: Path, requires: list[str]) -> None:
    (root / "claude-all.json").write_text(json.dumps({"requires": requires}), encoding="utf-8")


def _write_snippet(instructions: Path, name: str, body: str, requires: list[str]) -> None:
    folder = instructions / name
    folder.mkdir(parents=True)
    (folder / "claude_md.md").write_text(body, encoding="utf-8")
    _write_manifest(folder, requires)


def _patch_to_tmp(monkeypatch, tmp_path: Path) -> None:
    """Point the module's path constants at a tmp tree."""
    monkeypatch.setattr(check_requires, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(check_requires, "SRC", tmp_path / "src")
    monkeypatch.setattr(check_requires, "INSTRUCTIONS_DIR", tmp_path / "instructions")


def test_main_success_prints_scanned_line(tmp_path: Path, monkeypatch, capsys) -> None:
    """A populated tree exits 0 and prints a single greppable scanned= line."""
    (tmp_path / "src" / "claude_all").mkdir(parents=True)
    _write_manifest(tmp_path / "src" / "claude_all", ["skills/foo"])
    _write_snippet(tmp_path / "instructions", "demo", "Load `skills/foo`.\n", ["skills/foo"])

    _patch_to_tmp(monkeypatch, tmp_path)
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: {"skills/foo"})

    rc = check_requires.main()
    captured = capsys.readouterr()

    assert rc == 0
    assert "scanned=manifests=1, requires=1, snippets=1, resources=1" in captured.out


def test_main_zero_manifests_exits_2(tmp_path: Path, monkeypatch, capsys) -> None:
    """Zero manifests matched is a hard failure naming the rglob pattern."""
    (tmp_path / "src").mkdir(parents=True)  # no src/claude_all → no manifests
    _write_snippet(tmp_path / "instructions", "demo", "x\n", [])

    _patch_to_tmp(monkeypatch, tmp_path)
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: {"skills/foo"})

    rc = check_requires.main()
    captured = capsys.readouterr()

    assert rc == 2
    assert "rglob 'claude-all.json'" in captured.err
    assert "matched nothing" in captured.err


def test_main_zero_resources_exits_2(tmp_path: Path, monkeypatch, capsys) -> None:
    """Zero resources from discover() is a hard failure naming the pattern."""
    (tmp_path / "src" / "claude_all").mkdir(parents=True)
    _write_manifest(tmp_path / "src" / "claude_all", ["skills/foo"])
    _write_snippet(tmp_path / "instructions", "demo", "x\n", [])

    _patch_to_tmp(monkeypatch, tmp_path)
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: set())

    rc = check_requires.main()
    captured = capsys.readouterr()

    assert rc == 2
    assert "discover([])" in captured.err
    assert "no resources" in captured.err


def test_main_zero_snippets_exits_2(tmp_path: Path, monkeypatch, capsys) -> None:
    """Zero instruction snippets matched is a hard failure naming the glob pattern."""
    (tmp_path / "src" / "claude_all").mkdir(parents=True)
    _write_manifest(tmp_path / "src" / "claude_all", ["skills/foo"])
    # instructions/ left empty → no snippets

    _patch_to_tmp(monkeypatch, tmp_path)
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: {"skills/foo"})

    rc = check_requires.main()
    captured = capsys.readouterr()

    assert rc == 2
    assert "glob '*/claude_md.md'" in captured.err
    assert "matched nothing" in captured.err


def test_main_genuine_failure_still_exits_1(tmp_path: Path, monkeypatch, capsys) -> None:
    """A dangling requires entry still exits 1 with the existing message."""
    (tmp_path / "src" / "claude_all").mkdir(parents=True)
    _write_manifest(tmp_path / "src" / "claude_all", ["skills/nonexistent"])
    _write_snippet(tmp_path / "instructions", "demo", "x\n", [])

    _patch_to_tmp(monkeypatch, tmp_path)
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: {"skills/foo"})

    rc = check_requires.main()
    captured = capsys.readouterr()

    assert rc == 1
    assert "requires 'skills/nonexistent' — no such resource" in captured.out
