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


def test_main_success_prints_scanned_and_exits_zero(capsys) -> None:
    """A clean run prints a single greppable scanned=N summary line and exits 0."""
    code = check_requires.main()

    assert code == 0
    out, err = capsys.readouterr()
    assert out == ""
    assert any(line.startswith("scanned=") for line in err.splitlines())


def test_zero_resources_fails_closed(monkeypatch, capsys) -> None:
    """Zero resources from discover([]) is a hard failure naming the pattern."""
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: set())

    code = check_requires.main()

    assert code == 2
    out, err = capsys.readouterr()
    assert out == ""
    assert "scanned=0" in err
    assert "discover([])" in err


def test_zero_manifests_fails_closed(monkeypatch, capsys, tmp_path) -> None:
    """Zero claude-all.json manifests is a hard failure naming the pattern."""
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: {"skills/foo-skill"})
    monkeypatch.setattr(check_requires, "SRC", tmp_path)

    code = check_requires.main()

    assert code == 2
    out, err = capsys.readouterr()
    assert out == ""
    assert "scanned=1" in err
    assert "claude-all.json" in err
    assert "rglob" in err


def test_zero_snippets_fails_closed(monkeypatch, capsys, tmp_path) -> None:
    """Zero instruction snippets is a hard failure naming the pattern."""
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: {"skills/foo-skill"})
    empty_instructions = tmp_path / "instructions"
    empty_instructions.mkdir()
    monkeypatch.setattr(check_requires, "INSTRUCTIONS_DIR", empty_instructions)

    code = check_requires.main()

    assert code == 2
    out, err = capsys.readouterr()
    assert out == ""
    assert "scanned=1" in err
    assert "claude_md.md" in err
    assert "glob" in err


def test_genuine_failure_still_fails(monkeypatch, capsys) -> None:
    """An actual dangling require still exits 1 with its finding unchanged."""
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: {"skills/foo-skill"})
    monkeypatch.setattr(
        check_requires,
        "find_violations",
        lambda known: ["skills/x: requires 'nope' — no such resource"],
    )
    monkeypatch.setattr(
        check_requires, "find_undeclared_instruction_refs", lambda known, **kwargs: []
    )

    code = check_requires.main()

    assert code == 1
    out, err = capsys.readouterr()
    assert "no such resource" in out
    assert "scanned=1" in err
