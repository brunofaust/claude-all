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


def test_main_success_prints_scanned(capsys) -> None:
    """Real repo: main() exits 0 and prints one scanned= summary line to stdout."""
    rc = check_requires.main()
    captured = capsys.readouterr()
    assert rc == 0
    assert "scanned=" in captured.out
    assert "unit(s) inspected" in captured.out
    assert captured.err == ""


def test_main_zero_manifests_fails(monkeypatch, capsys, tmp_path) -> None:
    """Empty src dir: main() exits non-zero and stderr names the manifest pattern."""
    empty_src = tmp_path / "src"
    empty_src.mkdir()
    monkeypatch.setattr(check_requires, "SRC", empty_src)
    rc = check_requires.main()
    captured = capsys.readouterr()
    assert rc != 0
    assert "claude-all.json" in captured.err


def test_main_zero_snippets_fails(monkeypatch, capsys, tmp_path) -> None:
    """Empty instructions dir: main() exits non-zero and stderr names the snippet pattern."""
    empty_instr = tmp_path / "instructions"
    empty_instr.mkdir()
    monkeypatch.setattr(check_requires, "INSTRUCTIONS_DIR", empty_instr)
    rc = check_requires.main()
    captured = capsys.readouterr()
    assert rc != 0
    assert "claude_md.md" in captured.err


def test_main_genuine_failure_still_exits_1(monkeypatch, capsys) -> None:
    """A real dangling require still makes main() exit 1 with the findings message."""
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: set())
    rc = check_requires.main()
    captured = capsys.readouterr()
    assert rc == 1
    assert "requires finding(s)" in captured.err
