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

    findings, _ = check_requires.find_undeclared_instruction_refs(KNOWN, root)

    assert findings == []


def test_shipped_instructions_declare_every_reference() -> None:
    """Every shipped instruction requires each resource it names."""
    known = check_requires.load_resource_keys()

    findings, _ = check_requires.find_undeclared_instruction_refs(known)

    assert findings == []


def test_find_violations_zero_discovery(tmp_path: Path) -> None:
    """A manifests directory that matches nothing returns zero count and no findings."""
    findings, count = check_requires.find_violations({"skills/foo-skill"}, tmp_path)

    assert findings == []
    assert count == 0


def test_main_zero_discovery_exits_nonzero(monkeypatch, capsys) -> None:
    """main() exits 2 and names the pattern when the dependency scan matches nothing."""
    monkeypatch.setattr(check_requires, "find_violations", lambda known: ([], 0))

    code = check_requires.main()

    out, err = capsys.readouterr()
    assert code == 2
    assert "matched zero files" in err
    assert "claude-all.json" in err
    assert out == ""


def test_main_success_prints_scanned_summary(monkeypatch, capsys) -> None:
    """A successful run prints one greppable scanned=N summary line to stderr."""
    monkeypatch.setattr(check_requires, "find_violations", lambda known: ([], 3))
    monkeypatch.setattr(
        check_requires,
        "find_undeclared_instruction_refs",
        lambda known, instructions_dir=None: ([], 0),
    )

    code = check_requires.main()

    out, err = capsys.readouterr()
    assert code == 0
    assert "scanned=3" in err
    assert out == ""


def test_main_genuine_failure_still_exits_one(monkeypatch, capsys) -> None:
    """An existing genuine failure still exits 1 with findings printed to stdout."""
    monkeypatch.setattr(
        check_requires,
        "find_violations",
        lambda known: (["src/claude_all/skills/x/claude-all.json: bad"], 1),
    )
    monkeypatch.setattr(
        check_requires,
        "find_undeclared_instruction_refs",
        lambda known, instructions_dir=None: ([], 0),
    )

    code = check_requires.main()

    out, err = capsys.readouterr()
    assert code == 1
    assert "bad" in out
    assert "requires finding(s)" in err
