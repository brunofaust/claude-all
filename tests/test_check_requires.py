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


def test_find_violations_counts_inspected_entries(tmp_path: Path, monkeypatch) -> None:
    """find_violations returns the number of requires entries examined."""
    base = tmp_path / "claude_all"
    (base / "skill-a").mkdir(parents=True)
    (base / "skill-a" / "claude-all.json").write_text(
        json.dumps({"requires": ["skills/foo", "skills/bar"]})
    )
    (base / "skill-b").mkdir(parents=True)
    (base / "skill-b" / "claude-all.json").write_text(json.dumps({"requires": ["skills/baz"]}))
    (base / "skill-c").mkdir(parents=True)
    (base / "skill-c" / "claude-all.json").write_text(json.dumps({"requires": "not-a-list"}))

    monkeypatch.setattr(check_requires, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(check_requires, "SRC", tmp_path)

    findings, n_inspected = check_requires.find_violations(
        {"skills/foo", "skills/bar", "skills/baz"}
    )

    assert len(findings) == 1
    assert "`requires` must be a list" in findings[0]
    assert n_inspected == 3


def test_find_violations_count_includes_non_string_deps(tmp_path: Path, monkeypatch) -> None:
    """Non-string dependencies are still counted as inspected entries."""
    base = tmp_path / "claude_all"
    (base / "skill-a").mkdir(parents=True)
    (base / "skill-a" / "claude-all.json").write_text(
        json.dumps({"requires": ["skills/foo", 42, None]})
    )

    monkeypatch.setattr(check_requires, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(check_requires, "SRC", tmp_path)

    findings, n_inspected = check_requires.find_violations({"skills/foo"})

    assert len(findings) == 2
    assert n_inspected == 3


def test_main_success_prints_summary(monkeypatch, capsys) -> None:
    """On success, main prints the inspected count and exits 0."""
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: {"skills/foo"})
    monkeypatch.setattr(check_requires, "find_violations", lambda known: ([], 5))
    monkeypatch.setattr(check_requires, "find_undeclared_instruction_refs", lambda known: [])

    assert check_requires.main() == 0

    captured = capsys.readouterr()
    assert "Inspected 5 resources" in captured.out
    assert captured.err == ""


def test_main_success_zero_resources(monkeypatch, capsys) -> None:
    """On success with zero inspected resources, the summary still prints."""
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: set())
    monkeypatch.setattr(check_requires, "find_violations", lambda known: ([], 0))
    monkeypatch.setattr(check_requires, "find_undeclared_instruction_refs", lambda known: [])

    assert check_requires.main() == 0

    captured = capsys.readouterr()
    assert "Inspected 0 resources" in captured.out
    assert captured.err == ""


def test_main_failure_unchanged(monkeypatch, capsys) -> None:
    """On a finding, main exits 1 with the unchanged stderr message."""
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: {"skills/foo"})
    monkeypatch.setattr(check_requires, "find_violations", lambda known: (["some/finding"], 5))
    monkeypatch.setattr(check_requires, "find_undeclared_instruction_refs", lambda known: [])

    assert check_requires.main() == 1

    captured = capsys.readouterr()
    assert "some/finding" in captured.out
    assert "requires finding(s)" in captured.err
