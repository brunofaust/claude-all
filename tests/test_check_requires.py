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

    findings, _ = check_requires.find_undeclared_instruction_refs(KNOWN, root)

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

    findings, count = check_requires.find_undeclared_instruction_refs(KNOWN, root)

    assert findings == []
    assert count == 1


def test_shipped_instructions_declare_every_reference() -> None:
    """Every shipped instruction requires each resource it names."""
    known, _ = check_requires.load_resource_keys()

    findings, _ = check_requires.find_undeclared_instruction_refs(known)

    assert findings == []


def test_main_clean_exit_zero_and_scanned_line(tmp_path: Path, monkeypatch, capsys) -> None:
    """A populated tree prints the scanned= line and exits 0."""
    src = tmp_path / "src"
    claude_all = src / "claude_all"
    claude_all.mkdir(parents=True)
    instructions = claude_all / "instructions"
    instructions.mkdir()

    # Top-level manifest only (no claude-all.json under instructions/, since
    # find_violations rglobs everything under SRC/claude_all).
    (claude_all / "claude-all.json").write_text(json.dumps({"requires": []}), encoding="utf-8")

    snippet_dir = instructions / "demo"
    snippet_dir.mkdir()
    (snippet_dir / "claude_md.md").write_text("No refs here.\n", encoding="utf-8")

    monkeypatch.setattr(check_requires, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(check_requires, "SRC", src)
    monkeypatch.setattr(check_requires, "INSTRUCTIONS_DIR", instructions)
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: ({"skills/foo-skill"}, 1))

    rc = check_requires.main()

    captured = capsys.readouterr()
    assert rc == 0
    assert "scanned=manifests=1, requires=0, snippets=1, resources=1" in captured.out


def test_main_zero_manifests_exit_2(tmp_path: Path, monkeypatch, capsys) -> None:
    """Zero manifests matched → exit 2, message names the rglob pattern."""
    src = tmp_path / "src"
    claude_all = src / "claude_all"
    claude_all.mkdir(parents=True)
    instructions = claude_all / "instructions"
    instructions.mkdir()

    (instructions / "demo").mkdir()
    (instructions / "demo" / "claude_md.md").write_text("x\n", encoding="utf-8")

    monkeypatch.setattr(check_requires, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(check_requires, "SRC", src)
    monkeypatch.setattr(check_requires, "INSTRUCTIONS_DIR", instructions)
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: ({"skills/foo-skill"}, 1))

    rc = check_requires.main()

    captured = capsys.readouterr()
    assert rc == 2
    assert "scanned=manifests=0" in captured.out
    assert "rglob" in captured.err


def test_main_zero_snippets_exit_2(tmp_path: Path, monkeypatch, capsys) -> None:
    """Zero instruction snippets matched → exit 2, message names the glob pattern."""
    src = tmp_path / "src"
    claude_all = src / "claude_all"
    claude_all.mkdir(parents=True)
    instructions = claude_all / "instructions"
    instructions.mkdir()

    (claude_all / "claude-all.json").write_text(json.dumps({"requires": []}), encoding="utf-8")

    monkeypatch.setattr(check_requires, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(check_requires, "SRC", src)
    monkeypatch.setattr(check_requires, "INSTRUCTIONS_DIR", instructions)
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: ({"skills/foo-skill"}, 1))

    rc = check_requires.main()

    captured = capsys.readouterr()
    assert rc == 2
    assert ", snippets=0" in captured.out
    assert "glob" in captured.err


def test_main_zero_resources_exit_2(tmp_path: Path, monkeypatch, capsys) -> None:
    """Zero resources discovered → exit 2, message names discover()."""
    src = tmp_path / "src"
    claude_all = src / "claude_all"
    claude_all.mkdir(parents=True)
    instructions = claude_all / "instructions"
    instructions.mkdir()

    (claude_all / "claude-all.json").write_text(json.dumps({"requires": []}), encoding="utf-8")
    (instructions / "demo").mkdir()
    (instructions / "demo" / "claude_md.md").write_text("x\n", encoding="utf-8")

    monkeypatch.setattr(check_requires, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(check_requires, "SRC", src)
    monkeypatch.setattr(check_requires, "INSTRUCTIONS_DIR", instructions)
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: (set(), 0))

    rc = check_requires.main()

    captured = capsys.readouterr()
    assert rc == 2
    assert "resources=0" in captured.out
    assert "discover" in captured.err


def test_main_genuine_failure_exit_1(tmp_path: Path, monkeypatch, capsys) -> None:
    """A dangling requires entry still exits 1 with its existing message."""
    src = tmp_path / "src"
    claude_all = src / "claude_all"
    claude_all.mkdir(parents=True)
    instructions = claude_all / "instructions"
    instructions.mkdir()

    (claude_all / "claude-all.json").write_text(
        json.dumps({"requires": ["skills/nonexistent"]}), encoding="utf-8"
    )

    snippet_dir = instructions / "demo"
    snippet_dir.mkdir()
    (snippet_dir / "claude_md.md").write_text("No refs.\n", encoding="utf-8")

    monkeypatch.setattr(check_requires, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(check_requires, "SRC", src)
    monkeypatch.setattr(check_requires, "INSTRUCTIONS_DIR", instructions)
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: (set(), 1))

    rc = check_requires.main()

    captured = capsys.readouterr()
    assert rc == 1
    assert "requires 'skills/nonexistent' — no such resource" in captured.out
