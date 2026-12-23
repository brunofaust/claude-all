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

    findings, _count = check_requires.find_undeclared_instruction_refs(KNOWN, root)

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

    assert check_requires.find_undeclared_instruction_refs(KNOWN, root) == ([], 1)


def test_shipped_instructions_declare_every_reference() -> None:
    """Every shipped instruction requires each resource it names."""
    known = check_requires.load_resource_keys()

    findings, count = check_requires.find_undeclared_instruction_refs(known)

    assert findings == []
    assert count >= 1


def test_main_clean_run_prints_scanned_and_exits_zero(monkeypatch, capsys) -> None:
    """A clean run prints a single scanned=N line and exits 0."""
    monkeypatch.setattr(check_requires, "find_violations", lambda known: ([], 3))
    monkeypatch.setattr(check_requires, "find_undeclared_instruction_refs", lambda known: ([], 2))

    assert check_requires.main() == 0

    out, err = capsys.readouterr()
    assert out == ""
    assert "scanned=5" in err


def test_main_zero_discovery_exits_two(monkeypatch, capsys) -> None:
    """Zero discovery is a hard failure naming the patterns that matched nothing."""
    monkeypatch.setattr(check_requires, "find_violations", lambda known: ([], 0))
    monkeypatch.setattr(check_requires, "find_undeclared_instruction_refs", lambda known: ([], 0))

    assert check_requires.main() == 2

    _out, err = capsys.readouterr()
    assert "scanned=0" in err
    assert "zero discovery" in err
    assert "src/claude_all/**/claude-all.json" in err
    assert "src/claude_all/instructions/*/claude_md.md" in err


def test_main_genuine_failure_still_exits_one(monkeypatch, capsys) -> None:
    """A genuine validation failure still exits 1 with its findings unchanged."""
    monkeypatch.setattr(
        check_requires,
        "find_violations",
        lambda known: (
            ["src/claude_all/skills/x/claude-all.json: requires 'nope' — no such resource"],
            1,
        ),
    )
    monkeypatch.setattr(check_requires, "find_undeclared_instruction_refs", lambda known: ([], 0))

    assert check_requires.main() == 1

    out, err = capsys.readouterr()
    assert "nope" in out
    assert "scanned=1" in err
