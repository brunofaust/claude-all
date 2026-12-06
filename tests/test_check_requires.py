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

    findings, inspected = check_requires.find_undeclared_instruction_refs(KNOWN, root)

    assert len(findings) == 1
    assert inspected == 1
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

    findings, inspected = check_requires.find_undeclared_instruction_refs(KNOWN, root)

    assert findings == []
    assert inspected == 1


def test_shipped_instructions_declare_every_reference() -> None:
    """Every shipped instruction requires each resource it names."""
    known = check_requires.load_resource_keys()

    findings, inspected = check_requires.find_undeclared_instruction_refs(known)

    assert findings == []
    assert inspected >= 0


def test_clean_run_prints_inspected_count_and_exits_zero(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    """A clean run prints an inspected-count summary line and exits 0."""
    src = tmp_path / "src"
    src.mkdir()
    claude_all = src / "claude_all"
    claude_all.mkdir()
    (claude_all / "claude-all.json").write_text(json.dumps({"requires": []}))

    instructions = tmp_path / "src" / "claude_all" / "instructions"
    instructions.mkdir(parents=True)
    (instructions / "demo").mkdir()
    (instructions / "demo" / "claude_md.md").write_text("hello\n")
    (instructions / "demo" / "claude-all.json").write_text(json.dumps({"requires": []}))

    monkeypatch.setattr(check_requires, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(check_requires, "SRC", src)
    monkeypatch.setattr(check_requires, "INSTRUCTIONS_DIR", instructions)
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: set())

    rc = check_requires.main()
    captured = capsys.readouterr()

    assert rc == 0
    assert captured.out.startswith("check_requires: inspected")
    assert "units" in captured.out


def test_zero_discovery_exits_nonzero_and_names_patterns(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    """A zero-discovery run exits non-zero and names the unmatched pattern(s)."""
    src = tmp_path / "src"
    src.mkdir()
    instructions = tmp_path / "instructions"
    instructions.mkdir()

    monkeypatch.setattr(check_requires, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(check_requires, "SRC", src)
    monkeypatch.setattr(check_requires, "INSTRUCTIONS_DIR", instructions)
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: set())

    rc = check_requires.main()
    captured = capsys.readouterr()

    assert rc != 0
    assert "zero units discovered" in captured.err
    assert "claude-all.json" in captured.err
    assert "claude_md.md" in captured.err


def test_genuine_failure_still_exits_one(tmp_path: Path, monkeypatch, capsys) -> None:
    """A genuine dangling dependency still exits 1 with the unchanged message."""
    src = tmp_path / "src"
    src.mkdir()
    claude_all = src / "claude_all"
    claude_all.mkdir()
    (claude_all / "claude-all.json").write_text(json.dumps({"requires": ["nonexistent/resource"]}))

    instructions = tmp_path / "src" / "claude_all" / "instructions"
    instructions.mkdir(parents=True)

    monkeypatch.setattr(check_requires, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(check_requires, "SRC", src)
    monkeypatch.setattr(check_requires, "INSTRUCTIONS_DIR", instructions)
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: set())

    rc = check_requires.main()
    captured = capsys.readouterr()

    assert rc == 1
    assert "nonexistent/resource" in captured.out
    assert "requires finding(s)" in captured.err
