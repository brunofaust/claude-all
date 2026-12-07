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


def test_main_success_prints_inspected_count(capsys) -> None:
    """A successful run prints one greppable summary line with the inspected count."""
    code = check_requires.main()

    assert code == 0
    captured = capsys.readouterr()
    match = re.search(r"check_requires: inspected (\d+) unit\(s\)", captured.out)
    assert match is not None, f"no summary line in stdout: {captured.out!r}"
    assert int(match.group(1)) > 0, "expected at least one inspected unit"


def test_main_zero_discovery_exits_2(tmp_path: Path, capsys) -> None:
    """Zero discovery exits 2 with a message naming the patterns that matched nothing."""
    empty_root = tmp_path / "root"
    empty_root.mkdir()
    empty_instructions = tmp_path / "instructions"
    empty_instructions.mkdir()

    code = check_requires.main(root=empty_root, instructions_dir=empty_instructions)

    assert code == 2
    captured = capsys.readouterr()
    assert "check_requires: inspected 0 unit(s)" in captured.out
    assert "claude-all.json" in captured.err
    assert "claude_md.md" in captured.err


def test_main_genuine_failure_still_fails(tmp_path: Path, capsys) -> None:
    """A manifest with a dangling requires entry still exits 1 with the same message."""
    bad_root = tmp_path / "bad"
    bad_root.mkdir()
    (bad_root / "claude-all.json").write_text(json.dumps({"requires": ["nonexistent/thing"]}))
    empty_instructions = tmp_path / "instructions"
    empty_instructions.mkdir()

    code = check_requires.main(root=bad_root, instructions_dir=empty_instructions)

    assert code == 1
    captured = capsys.readouterr()
    assert "nonexistent/thing" in captured.out
    assert "no such resource" in captured.out
