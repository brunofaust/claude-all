"""Tests for the `check_requires` gate's instruction-reference rule.

A standalone instruction snippet has no agent or skill of its own to carry a
dependency, so every resource it names must be declared in its `claude-all.json`
or installing the instruction ships a rule pointing at nothing.
"""

from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "check_requires.py"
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


def test_success_prints_inspected_count() -> None:
    """A clean run over the real repo prints one greppable summary line with the count."""
    result = subprocess.run(
        [sys.executable, str(SCRIPT)], capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stderr
    assert re.search(r"^check-requires: inspected \d+ unit\(s\)$", result.stdout, re.M)


def test_discovery_count_is_zero_on_empty_dirs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """_discovery_count reports zero when neither pattern matches anything."""
    empty_src = tmp_path / "src"
    empty_instr = tmp_path / "instructions"
    empty_src.mkdir()
    empty_instr.mkdir()
    monkeypatch.setattr(check_requires, "SRC", empty_src)
    monkeypatch.setattr(check_requires, "INSTRUCTIONS_DIR", empty_instr)

    count, desc = check_requires.discovery_count()

    assert count == 0
    assert str(empty_src) in desc
    assert str(empty_instr) in desc
    assert "claude-all.json" in desc
    assert "*/claude_md.md" in desc


def test_zero_discovery_fails_closed_naming_pattern(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Zero discovered units is a hard failure (exit 2) naming the patterns that matched nothing."""
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: {"skills/foo-skill"})
    monkeypatch.setattr(check_requires, "find_violations", lambda known: [])
    monkeypatch.setattr(check_requires, "find_undeclared_instruction_refs", lambda known: [])
    monkeypatch.setattr(
        check_requires,
        "discovery_count",
        lambda: (
            0,
            "manifest rglobs ('claude-all.json', '*.claude-all.json') under <src>/claude_all "
            "and instruction snippet glob '*/claude_md.md' under <src>/claude_all/instructions",
        ),
    )

    code = check_requires.main()

    assert code == 2
    err = capsys.readouterr().err
    assert "zero units discovered" in err
    assert "no files matched" in err
    assert "claude-all.json" in err
    assert "*.claude-all.json" in err
    assert "*/claude_md.md" in err


def test_genuine_failure_still_exits_one_unchanged(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A real dangling `requires` entry still exits 1 with the unchanged failure message."""
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: {"skills/foo-skill"})
    monkeypatch.setattr(
        check_requires,
        "find_violations",
        lambda known: [
            "src/claude_all/skills/bug/claude-all.json: requires 'no-such-resource' — "
            "no such resource (renamed/deleted? "
            "a built-in like /code-review does not belong in requires)"
        ],
    )
    monkeypatch.setattr(check_requires, "find_undeclared_instruction_refs", lambda known: [])
    monkeypatch.setattr(check_requires, "discovery_count", lambda: (1, "some patterns"))

    code = check_requires.main()

    assert code == 1
    out, err = capsys.readouterr()
    assert "no-such-resource" in out
    assert "does not belong in requires" in out
    assert "1 requires finding(s)" in err
    assert "inspected" not in out  # summary line is only printed on the success path
