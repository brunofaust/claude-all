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


def test_success_prints_scanned_and_exits_zero(tmp_path: Path, monkeypatch, capsys) -> None:
    """A run that inspects units prints ``scanned=N`` and exits 0.

    Args:
        tmp_path: pytest's per-test temporary directory.
        monkeypatch: pytest fixture for monkeypatching module attributes.
        capsys: pytest fixture for capturing stdout/stderr.
    """
    src = tmp_path / "src"
    (src / "claude_all").mkdir(parents=True)
    (src / "claude_all" / "claude-all.json").write_text(
        json.dumps({"requires": []}), encoding="utf-8"
    )
    instructions = src / "claude_all" / "instructions"
    (instructions / "demo").mkdir(parents=True)
    (instructions / "demo" / "claude_md.md").write_text("Just a note.\n", encoding="utf-8")

    monkeypatch.setattr(check_requires, "SRC", src)
    monkeypatch.setattr(check_requires, "INSTRUCTIONS_DIR", instructions)
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: {"instructions/demo"})
    monkeypatch.setattr(check_requires, "find_violations", lambda known: [])

    code = check_requires.main()
    out = capsys.readouterr()

    assert code == 0
    assert "scanned=2" in out.out


def test_zero_discovery_fails_naming_patterns(tmp_path: Path, monkeypatch, capsys) -> None:
    """A run that discovers nothing exits non-zero and names the unmatched patterns."""
    empty_src = tmp_path / "src"
    empty_src.mkdir()
    empty_instr = tmp_path / "instructions"
    empty_instr.mkdir()

    monkeypatch.setattr(check_requires, "SRC", empty_src)
    monkeypatch.setattr(check_requires, "INSTRUCTIONS_DIR", empty_instr)
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: set())

    code = check_requires.main()
    out = capsys.readouterr()

    assert code != 0
    assert "zero units discovered" in out.err
    assert "claude-all.json" in out.err
    assert "*.claude-all.json" in out.err
    assert "*/claude_md.md" in out.err


def test_genuine_failure_still_exits_one(monkeypatch, capsys) -> None:
    """A real validation failure still exits 1 with its findings unchanged."""
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: set())
    monkeypatch.setattr(
        check_requires,
        "find_violations",
        lambda known: [
            "src/claude_all/skills/x/claude-all.json: requires 'nope' — no such resource "
            "(renamed/deleted? a built-in like /code-review does not belong in requires)"
        ],
    )
    monkeypatch.setattr(
        check_requires,
        "find_undeclared_instruction_refs",
        lambda known, instructions_dir=None: [],
    )

    code = check_requires.main()
    out = capsys.readouterr()

    assert code == 1
    assert "nope" in out.out
