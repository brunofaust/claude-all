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


def test_dangling_require_message_is_unchanged(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A dangling ``requires`` entry is reported with the unchanged message."""
    monkeypatch.setattr(check_requires, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(check_requires, "SRC", tmp_path / "src")
    folder = tmp_path / "src" / "claude_all" / "skills" / "demo"
    folder.mkdir(parents=True)
    (folder / "claude-all.json").write_text(json.dumps({"requires": ["skills/gone"]}))

    findings = check_requires.find_violations(KNOWN)

    assert findings == [
        "src/claude_all/skills/demo/claude-all.json: requires 'skills/gone' — no such "
        "resource (renamed/deleted? a built-in like /code-review does not belong in requires)"
    ]


def test_clean_run_prints_inspected_count_to_stderr(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A clean run exits 0 and prints the inspected count to stderr only."""
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: set(KNOWN))
    monkeypatch.setattr(check_requires, "find_violations", lambda known: [])
    monkeypatch.setattr(check_requires, "find_undeclared_instruction_refs", lambda known: [])

    assert check_requires.main() == 0

    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.count("\n") == 1
    assert "scanned=3 " in captured.err


def test_zero_discovery_run_says_nothing_was_checked(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A run that discovers no resources exits 0 and says nothing was checked."""
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: set())
    monkeypatch.setattr(check_requires, "find_violations", lambda known: [])
    monkeypatch.setattr(check_requires, "find_undeclared_instruction_refs", lambda known: [])

    assert check_requires.main() == 0

    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == "scanned=0 resource(s) inspected, nothing was checked\n"


def test_failing_run_prints_findings_and_no_inspected_count(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A run with a finding exits 1, prints it on stdout, and prints no count."""
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: set(KNOWN))
    monkeypatch.setattr(
        check_requires, "find_violations", lambda known: ["x/claude-all.json: boom"]
    )
    monkeypatch.setattr(check_requires, "find_undeclared_instruction_refs", lambda known: [])

    assert check_requires.main() == 1

    captured = capsys.readouterr()
    assert captured.out == "x/claude-all.json: boom\n"
    assert "scanned=" not in captured.err
    assert "1 requires finding(s)" in captured.err
