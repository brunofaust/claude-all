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
from typing import Any
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location(
    "check_requires", REPO_ROOT / "scripts" / "check_requires.py"
)
assert SPEC is not None and SPEC.loader is not None
check_requires: Any = importlib.util.module_from_spec(SPEC)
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


# ---- main() tests ----


def _make_item(kind: str, name: str, subcategory: str = "test"):
    """Create a mock Item for discover()."""
    from dataclasses import dataclass

    @dataclass
    class Item:
        kind: str
        subcategory: str
        name: str
        src: Path

    return Item(
        kind=kind, subcategory=subcategory, name=name, src=Path(f"{kind}/{subcategory}/{name}")
    )


def _patch_repo_roots(tmp_path: Path):
    """Context manager to patch REPO_ROOT, SRC, INSTRUCTIONS_DIR to tmp_path."""

    class RepoRootPatcher:
        def __init__(self, tmp_path: Path):
            self.tmp_path = tmp_path
            self.original_repo_root = check_requires.REPO_ROOT
            self.original_src = check_requires.SRC
            self.original_instructions_dir = check_requires.INSTRUCTIONS_DIR

        def __enter__(self):
            check_requires.REPO_ROOT = self.tmp_path
            check_requires.SRC = self.tmp_path / "src"
            check_requires.INSTRUCTIONS_DIR = self.tmp_path / "src" / "claude_all" / "instructions"

        def __exit__(self, *args):
            check_requires.REPO_ROOT = self.original_repo_root
            check_requires.SRC = self.original_src
            check_requires.INSTRUCTIONS_DIR = self.original_instructions_dir

    return RepoRootPatcher(tmp_path)


def test_main_success_prints_scanned_summary(tmp_path: Path, capsys) -> None:
    """Normal success: main() exits 0 and prints scanned summary to stderr."""
    mock_items: list[Any] = [
        _make_item("agents", "name", "cat"),
        _make_item("skills", "name", "cat"),
    ]

    # Create structure under tmp_path
    # Note: the instruction's claude-all.json is also counted as a manifest
    src_base = tmp_path / "src" / "claude_all"
    (src_base / "agents" / "cat" / "name").mkdir(parents=True)
    (src_base / "skills" / "cat" / "name").mkdir(parents=True)
    (src_base / "instructions" / "demo").mkdir(parents=True)

    (src_base / "agents" / "cat" / "name" / "claude-all.json").write_text(
        json.dumps({"requires": []})
    )
    (src_base / "skills" / "cat" / "name" / "claude-all.json").write_text(
        json.dumps({"requires": []})
    )
    (src_base / "instructions" / "demo" / "claude_md.md").write_text("Hello\n")
    (src_base / "instructions" / "demo" / "claude-all.json").write_text(
        json.dumps({"requires": []})
    )

    with _patch_repo_roots(tmp_path), patch("claude_all.cli.discover", return_value=mock_items):
        exit_code = check_requires.main()

    assert exit_code == 0
    captured = capsys.readouterr()
    # Summary printed to stderr (3 manifests: agents, skills, instructions; 1 instruction)
    assert "scanned=3 manifests, 1 instructions" in captured.err
    # No findings printed to stdout
    assert captured.out == ""


def test_main_zero_installer_discovery_exits_2(capsys) -> None:
    """Zero installer resource discovery: main() exits 2 with clear message."""
    mock_items: list[Any] = []

    with patch("claude_all.cli.discover", return_value=mock_items):
        exit_code = check_requires.main()

    assert exit_code == 2
    captured = capsys.readouterr()
    assert "Zero discovery: installer resource discovery matched nothing" in captured.err
    assert captured.out == ""


def test_main_zero_manifest_discovery_exits_2(tmp_path: Path, capsys) -> None:
    """Zero manifest discovery: main() exits 2 with clear message."""
    # Create structure with NO manifests at all (not even in instructions)
    src_base = tmp_path / "src" / "claude_all"
    (src_base / "instructions" / "demo").mkdir(parents=True)
    (src_base / "instructions" / "demo" / "claude_md.md").write_text("Hello\n")
    # No claude-all.json for the instruction - that's fine, declared will be empty

    mock_items: list[Any] = [
        _make_item("agents", "name", "cat"),
        _make_item("skills", "name", "cat"),
    ]

    with _patch_repo_roots(tmp_path), patch("claude_all.cli.discover", return_value=mock_items):
        exit_code = check_requires.main()

    assert exit_code == 2
    captured = capsys.readouterr()
    assert "Zero discovery: manifest discovery matched nothing" in captured.err
    assert captured.out == ""


def test_main_zero_instruction_discovery_exits_2(tmp_path: Path, capsys) -> None:
    """Zero instruction discovery: main() exits 2 with clear message."""
    # Create structure with manifests but no instruction snippets
    src_base = tmp_path / "src" / "claude_all"
    (src_base / "agents" / "cat" / "name").mkdir(parents=True)
    (src_base / "skills" / "cat" / "name").mkdir(parents=True)
    # No instructions dir

    (src_base / "agents" / "cat" / "name" / "claude-all.json").write_text(
        json.dumps({"requires": []})
    )
    (src_base / "skills" / "cat" / "name" / "claude-all.json").write_text(
        json.dumps({"requires": []})
    )

    mock_items: list[Any] = [
        _make_item("agents", "name", "cat"),
        _make_item("skills", "name", "cat"),
    ]

    with _patch_repo_roots(tmp_path), patch("claude_all.cli.discover", return_value=mock_items):
        exit_code = check_requires.main()

    assert exit_code == 2
    captured = capsys.readouterr()
    assert "Zero discovery: instruction discovery matched nothing" in captured.err
    assert captured.out == ""


def test_main_genuine_failure_exits_1(tmp_path: Path, capsys) -> None:
    """Genuine finding: main() exits 1 and prints findings (no scanned line)."""
    src_base = tmp_path / "src" / "claude_all"
    (src_base / "agents" / "cat" / "name").mkdir(parents=True)
    (src_base / "skills" / "cat" / "name").mkdir(parents=True)
    (src_base / "instructions" / "demo").mkdir(parents=True)

    # Manifest with dangling require
    (src_base / "agents" / "cat" / "name" / "claude-all.json").write_text(
        json.dumps({"requires": ["skills/nonexistent"]})
    )
    (src_base / "skills" / "cat" / "name" / "claude-all.json").write_text(
        json.dumps({"requires": []})
    )
    (src_base / "instructions" / "demo" / "claude_md.md").write_text("Hello\n")
    (src_base / "instructions" / "demo" / "claude-all.json").write_text(
        json.dumps({"requires": []})
    )

    mock_items: list[Any] = [
        _make_item("agents", "name", "cat"),
        _make_item("skills", "name", "cat"),
    ]

    with _patch_repo_roots(tmp_path), patch("claude_all.cli.discover", return_value=mock_items):
        exit_code = check_requires.main()

    assert exit_code == 1
    captured = capsys.readouterr()
    # Findings printed to stdout
    assert "requires 'skills/nonexistent'" in captured.out
    # Summary printed to stderr
    assert "requires finding(s)" in captured.err
    # NO scanned line on failure
    assert "scanned=" not in captured.err
