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
from unittest.mock import patch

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

    findings = check_requires.find_undeclared_instruction_refs(KNOWN, root, root)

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

    assert check_requires.find_undeclared_instruction_refs(KNOWN, root, root) == []


def test_shipped_instructions_declare_every_reference() -> None:
    """Every shipped instruction requires each resource it names."""
    # Use the actual repo's src for discover
    src = REPO_ROOT / "src"
    known = check_requires.load_resource_keys(src)

    assert (
        check_requires.find_undeclared_instruction_refs(
            known, src / "claude_all" / "instructions", REPO_ROOT
        )
        == []
    )


def test_main_success_prints_scanned(capsys: pytest.CaptureFixture) -> None:
    """Normal success prints 'scanned=N' to stderr and exits 0."""
    # Use the real repo root
    exit_code = check_requires.main(["--root", str(REPO_ROOT)])

    assert exit_code == 0
    captured = capsys.readouterr()
    assert "scanned=" in captured.err
    assert captured.out == ""


def test_main_zero_glob_fails_closed(capsys: pytest.CaptureFixture) -> None:
    """Zero claude-all.json matches exits 2 with clear message."""
    with patch.object(Path, "rglob", return_value=iter([])):
        exit_code = check_requires.main(["--root", str(REPO_ROOT)])

    assert exit_code == 2
    captured = capsys.readouterr()
    assert "CANNOT CHECK" in captured.err
    assert "matched zero claude-all.json" in captured.err
    assert captured.out == ""


def test_main_empty_discover_fails_closed(capsys: pytest.CaptureFixture) -> None:
    """Empty discover() exits 2 with clear message instead of false dangling findings."""
    with patch("claude_all.cli.discover", return_value=[]):
        exit_code = check_requires.main(["--root", str(REPO_ROOT)])

    assert exit_code == 2
    captured = capsys.readouterr()
    assert "CANNOT CHECK" in captured.err
    assert "discover() returned zero resources" in captured.err
    assert captured.out == ""


def test_main_genuine_failure_still_exits_1(capsys: pytest.CaptureFixture) -> None:
    """A genuine dangling require still exits 1 with findings."""
    # Mock find_violations to return a finding
    finding = (
        "src/claude_all/agents/test/claude-all.json: "
        "requires 'skills/nonexistent' — no such resource"
    )
    with patch.object(
        check_requires,
        "find_violations",
        return_value=[finding],
    ):
        exit_code = check_requires.main(["--root", str(REPO_ROOT)])

    assert exit_code == 1
    captured = capsys.readouterr()
    assert "requires 'skills/nonexistent'" in captured.out
    assert "1 requires finding(s)" in captured.err
    assert "scanned=" not in captured.err  # no scanned line on failure
