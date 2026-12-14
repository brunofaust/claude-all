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


def _monkeypatch_paths(monkeypatch, root: Path) -> Path:
    """Point check_requires' module globals at a temp repo root and return it."""
    src = root / "src"
    instructions = src / "claude_all" / "instructions"
    monkeypatch.setattr(check_requires, "REPO_ROOT", root)
    monkeypatch.setattr(check_requires, "SRC", src)
    monkeypatch.setattr(check_requires, "INSTRUCTIONS_DIR", instructions)
    return instructions


def test_main_success_prints_inspected_count(tmp_path: Path, monkeypatch, capsys) -> None:
    """A successful run prints one summary line with the inspected count and exits 0."""
    root = tmp_path / "repo"
    src = root / "src"
    (src / "claude_all").mkdir(parents=True)
    (src / "claude_all" / "claude-all.json").write_text(
        json.dumps({"requires": []}), encoding="utf-8"
    )
    instructions = _monkeypatch_paths(monkeypatch, root)
    (instructions / "demo").mkdir(parents=True)
    (instructions / "demo" / "claude_md.md").write_text("hello, no refs.\n", encoding="utf-8")

    code = check_requires.main()

    out = capsys.readouterr()
    assert code == 0
    assert "inspected 2 unit(s), 0 findings" in out.out


def test_main_zero_discovery_fails_closed(tmp_path: Path, monkeypatch, capsys) -> None:
    """A run that discovers nothing exits 2 naming the glob pattern that matched."""
    root = tmp_path / "repo"
    (root / "src" / "claude_all" / "instructions").mkdir(parents=True)
    _monkeypatch_paths(monkeypatch, root)

    code = check_requires.main()

    out = capsys.readouterr()
    assert code == 2
    assert "zero units inspected" in out.err
    assert "claude-all.json" in out.err


def test_main_genuine_failure_still_exits_1(tmp_path: Path, monkeypatch, capsys) -> None:
    """A dangling `requires` entry still fails with exit 1 and its message."""
    root = tmp_path / "repo"
    src = root / "src"
    (src / "claude_all").mkdir(parents=True)
    (src / "claude_all" / "claude-all.json").write_text(
        json.dumps({"requires": ["no-such-resource"]}), encoding="utf-8"
    )
    _monkeypatch_paths(monkeypatch, root)

    code = check_requires.main()

    out = capsys.readouterr()
    assert code == 1
    assert "no-such-resource" in out.out
