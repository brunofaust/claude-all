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


def test_clean_run_reports_resource_count_on_stderr(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A clean run prints one stderr summary with the resource count and exits 0."""
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: KNOWN)
    monkeypatch.setattr(check_requires, "find_violations", lambda known: [])
    monkeypatch.setattr(check_requires, "find_undeclared_instruction_refs", lambda known: [])

    assert check_requires.main() == 0

    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "check_requires: scanned=3 resource(s), all requires resolve\n"


def test_zero_discovery_does_not_claim_resources_resolved(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Zero discovered resources print a 'nothing was checked' summary, not a pass."""
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: set())
    monkeypatch.setattr(check_requires, "find_violations", lambda known: [])
    monkeypatch.setattr(check_requires, "find_undeclared_instruction_refs", lambda known: [])

    assert check_requires.main() == 0

    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "check_requires: scanned=0 resource(s), nothing was checked\n"


def test_findings_exit_1_with_unchanged_output(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A run with findings prints them on stdout, a summary on stderr, and exits 1."""
    finding = (
        "claude-all/src/claude_all/skills/demo/claude-all.json: "
        "requires 'skills/gone' — no such resource"
    )
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: KNOWN)
    monkeypatch.setattr(check_requires, "find_violations", lambda known: [finding])
    monkeypatch.setattr(check_requires, "find_undeclared_instruction_refs", lambda known: [])

    assert check_requires.main() == 1

    captured = capsys.readouterr()
    assert captured.out == f"{finding}\n"
    assert captured.err == (
        "\n1 requires finding(s) — a dependency manifest points at a resource the installer "
        "cannot discover, or an instruction names one it does not require.\n"
    )
    assert "scanned=" not in captured.err


def test_checker_functions_remain_available() -> None:
    """The three gate functions stay importable under their existing names."""
    for name in ("find_violations", "load_resource_keys", "main"):
        assert callable(getattr(check_requires, name))


def test_shipped_instructions_declare_every_reference() -> None:
    """Every shipped instruction requires each resource it names."""
    known = check_requires.load_resource_keys()

    assert check_requires.find_undeclared_instruction_refs(known) == []
