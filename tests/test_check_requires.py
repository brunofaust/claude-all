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


def test_main_success_reports_scanned_count(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Success prints one scanned line to stderr and exits 0."""
    known = {"skills/foo-skill", "agents/bar-agent"}
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: known)  # type: ignore[attr-defined]
    monkeypatch.setattr(check_requires, "find_violations", lambda known: [])  # type: ignore[attr-defined]
    monkeypatch.setattr(  # type: ignore[attr-defined]
        check_requires, "find_undeclared_instruction_refs", lambda known: []
    )

    result = check_requires.main()

    captured = capsys.readouterr()
    assert result == 0
    assert captured.out == ""
    assert captured.err == "scanned=2 resource(s)\n"


def test_main_success_with_no_resources_still_exits_zero(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Zero resources still reports scanned=0 and exits 0."""
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: set())  # type: ignore[attr-defined]
    monkeypatch.setattr(check_requires, "find_violations", lambda known: [])  # type: ignore[attr-defined]
    monkeypatch.setattr(  # type: ignore[attr-defined]
        check_requires, "find_undeclared_instruction_refs", lambda known: []
    )

    result = check_requires.main()

    captured = capsys.readouterr()
    assert result == 0
    assert captured.out == ""
    assert captured.err == "scanned=0 resource(s)\n"


def test_main_findings_keep_existing_output_and_exit_one(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Findings keep existing output, exit 1, no scanned line."""
    monkeypatch.setattr(  # type: ignore[attr-defined]
        check_requires, "load_resource_keys", lambda: {"skills/foo-skill"}
    )
    monkeypatch.setattr(  # type: ignore[attr-defined]
        check_requires, "find_violations", lambda known: ["missing dep"]
    )
    monkeypatch.setattr(  # type: ignore[attr-defined]
        check_requires, "find_undeclared_instruction_refs", lambda known: []
    )

    result = check_requires.main()

    captured = capsys.readouterr()
    assert result == 1
    assert captured.out == "missing dep\n"
    assert captured.err == (
        "\n1 requires finding(s) — a dependency manifest points at a "
        "resource the installer cannot discover, or an instruction names one it "
        "does not require.\n"
    )
