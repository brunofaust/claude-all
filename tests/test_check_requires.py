"""Tests for the `check_requires` gate's instruction-reference rule.

A standalone instruction snippet has no agent or skill of its own to carry a
dependency, so every resource it names must be declared in its `claude-all.json`
or installing the instruction ships a rule pointing at nothing.
"""

from __future__ import annotations

import importlib.util
import json
import re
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


def test_main_success_prints_summary(capsys) -> None:
    """A successful run prints a single greppable summary line with the count."""
    code = check_requires.main()

    assert code == 0
    out, _ = capsys.readouterr()
    match = re.search(
        r"check_requires: inspected (\d+) units \((\d+) manifests, (\d+) snippets",
        out,
    )
    assert match, f"summary line not found in output: {out!r}"
    units, manifests, snippets = int(match.group(1)), int(match.group(2)), int(match.group(3))
    assert units > 0
    assert manifests + snippets == units


def test_main_zero_discovery_fails(monkeypatch, capsys, tmp_path: Path) -> None:
    """Zero units discovered is a hard failure naming the patterns that matched nothing."""
    empty_src = tmp_path / "src"
    empty_instr = tmp_path / "instructions"
    monkeypatch.setattr(check_requires, "SRC", empty_src)
    monkeypatch.setattr(check_requires, "INSTRUCTIONS_DIR", empty_instr)
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: set())

    code = check_requires.main()

    assert code == 2
    _out, err = capsys.readouterr()
    assert "zero units discovered" in err
    assert "claude-all.json" in err
    assert "claude_md.md" in err


def test_main_genuine_failure_still_fails(monkeypatch, capsys, tmp_path: Path) -> None:
    """An existing genuine failure still exits 1 with the finding printed."""
    src = tmp_path / "src" / "claude_all"
    src.mkdir(parents=True)
    (src / "claude-all.json").write_text("{}")
    instr = tmp_path / "instructions"
    instr.mkdir()
    monkeypatch.setattr(check_requires, "SRC", tmp_path / "src")
    monkeypatch.setattr(check_requires, "INSTRUCTIONS_DIR", instr)
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: set())
    monkeypatch.setattr(
        check_requires,
        "find_violations",
        lambda known: ["fake: requires 'x' — no such resource"],
    )

    code = check_requires.main()

    assert code == 1
    out, err = capsys.readouterr()
    assert "fake: requires 'x'" in out
    assert "requires finding(s)" in err
