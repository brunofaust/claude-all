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

import pytest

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
    snippet(
        tmp_path,
        "Load `foo-skill`; see `demo`; set `MY_FLAG=1`.\n",
        ["skills/foo-skill"],
    )

    findings, _ = check_requires.find_undeclared_instruction_refs(KNOWN, tmp_path)

    assert findings == []


def test_shipped_instructions_declare_every_reference() -> None:
    """Every shipped instruction requires each resource it names."""
    known = check_requires.load_resource_keys()

    findings, _ = check_requires.find_undeclared_instruction_refs(known)

    assert findings == []


def test_success_prints_scanned_count_and_exits_zero(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """A clean run prints ``scanned=N`` to stderr and exits 0."""
    root = tmp_path / "resources"
    root.mkdir()
    (root / "claude-all.json").write_text(
        json.dumps({"requires": ["skills/foo-skill"]}), encoding="utf-8"
    )
    instr_dir = tmp_path / "instructions"
    instr_dir.mkdir()
    snippet_dir = instr_dir / "demo"
    snippet_dir.mkdir()
    (snippet_dir / "claude_md.md").write_text("Load `foo-skill`.\n", encoding="utf-8")
    (snippet_dir / "claude-all.json").write_text(
        json.dumps({"requires": ["skills/foo-skill"]}), encoding="utf-8"
    )

    rc = check_requires.main(known=KNOWN, root=root, instructions_dir=instr_dir)

    assert rc == 0
    err = capsys.readouterr().err
    assert "scanned=2" in err


def test_zero_discovery_fails_exits_two_naming_patterns(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Zero discovered units is a hard failure naming the unmatched patterns."""
    empty_root = tmp_path / "no_resources"
    empty_instructions = tmp_path / "no_instructions"

    rc = check_requires.main(known=KNOWN, root=empty_root, instructions_dir=empty_instructions)

    assert rc == 2
    err = capsys.readouterr().err
    assert "zero discovery" in err
    assert '"claude-all.json"' in err
    assert '"*.claude-all.json"' in err
    assert '"*/claude_md.md"' in err


def test_genuine_failure_still_exits_one(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """A real requires violation still exits 1 with its finding message."""
    root = tmp_path / "resources"
    root.mkdir()
    (root / "claude-all.json").write_text(
        json.dumps({"requires": ["no-such-resource"]}), encoding="utf-8"
    )

    rc = check_requires.main(known=KNOWN, root=root, instructions_dir=tmp_path / "no_instr")

    assert rc == 1
    captured = capsys.readouterr()
    assert "no-such-resource" in captured.out
    assert "scanned=1" in captured.err
