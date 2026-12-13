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


def test_success_prints_summary_line(monkeypatch, capsys) -> None:
    """A clean run prints one greppable summary line with the inspected count."""
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: {"skills/foo", "agents/bar"})
    monkeypatch.setattr(check_requires, "find_violations", lambda known: ([], 4))
    monkeypatch.setattr(check_requires, "find_undeclared_instruction_refs", lambda known: ([], 2))

    code = check_requires.main()

    assert code == 0
    out = capsys.readouterr().out
    assert "check_requires: inspected 8 units" in out
    assert "resources=2" in out
    assert "manifests=4" in out
    assert "snippets=2" in out


def test_zero_discovery_fails_nonzero_naming_pattern(monkeypatch, capsys) -> None:
    """A discovery path that matches nothing is a hard failure naming the pattern."""
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: set())
    monkeypatch.setattr(check_requires, "find_violations", lambda known: ([], 0))
    monkeypatch.setattr(check_requires, "find_undeclared_instruction_refs", lambda known: ([], 0))

    code = check_requires.main()

    assert code == 2
    err = capsys.readouterr().err
    assert "zero" in err.lower()
    assert "discover" in err


def test_zero_manifests_fails_nonzero_naming_pattern(monkeypatch, capsys) -> None:
    """Zero claude-all.json manifests is a hard failure naming the rglob pattern."""
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: {"skills/foo"})
    monkeypatch.setattr(check_requires, "find_violations", lambda known: ([], 0))
    monkeypatch.setattr(check_requires, "find_undeclared_instruction_refs", lambda known: ([], 0))

    code = check_requires.main()

    assert code == 2
    err = capsys.readouterr().err
    assert "zero claude-all.json manifests" in err.lower()
    assert "rglob" in err.lower()


def test_zero_snippets_fails_nonzero_naming_pattern(monkeypatch, capsys) -> None:
    """Zero instruction snippets is a hard failure naming the glob pattern."""
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: {"skills/foo"})
    monkeypatch.setattr(check_requires, "find_violations", lambda known: ([], 1))
    monkeypatch.setattr(check_requires, "find_undeclared_instruction_refs", lambda known: ([], 0))

    code = check_requires.main()

    assert code == 2
    err = capsys.readouterr().err
    assert "zero instruction snippets" in err.lower()
    assert "glob" in err.lower()


def test_genuine_failure_still_fails(monkeypatch, capsys) -> None:
    """A real validation failure still exits 1 with its findings on stdout."""
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: {"skills/foo"})
    monkeypatch.setattr(
        check_requires,
        "find_violations",
        lambda known: (
            ["src/claude_all/x/claude-all.json: requires 'nope' — no such resource"],
            1,
        ),
    )
    monkeypatch.setattr(check_requires, "find_undeclared_instruction_refs", lambda known: ([], 1))

    code = check_requires.main()

    assert code == 1
    out = capsys.readouterr().out
    assert "no such resource" in out
