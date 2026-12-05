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


def test_success_prints_scanned_count(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """A clean run reports `scanned=N` on stderr and exits 0."""

    root = tmp_path / "repo"
    (root / "claude_all" / "instructions" / "demo").mkdir(parents=True)
    (root / "claude_all" / "instructions" / "demo" / "claude_md.md").write_text(
        "plain snippet, no references\n", encoding="utf-8"
    )

    rc = check_requires.main(root=root)

    assert rc == 0
    assert "scanned=1" in capsys.readouterr().err


def test_zero_discovery_exits_2(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """A root with no manifests or snippets fails closed with exit 2."""

    root = tmp_path / "empty"

    rc = check_requires.main(root=root)

    assert rc == 2
    err = capsys.readouterr().err
    assert "zero units inspected" in err
    assert "claude-all.json" in err
    assert "claude_md.md" in err


def test_genuine_failure_still_fails(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """A manifest requiring an unknown resource still exits 1 with the finding."""

    root = tmp_path / "repo"
    (root / "claude_all").mkdir(parents=True)
    (root / "claude_all" / "claude-all.json").write_text(
        json.dumps({"requires": ["skills/does-not-exist"]}), encoding="utf-8"
    )

    rc = check_requires.main(root=root)

    assert rc == 1
    out = capsys.readouterr().out
    assert "skills/does-not-exist" in out
    assert "no such resource" in out
