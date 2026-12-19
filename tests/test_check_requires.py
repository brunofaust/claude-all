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


def test_main_success_prints_scanned_summary(capsys) -> None:
    """A healthy run exits 0 and prints one greppable scanned= line to stdout."""
    code = check_requires.main()
    out, err = capsys.readouterr()

    assert code == 0
    assert out.startswith("scanned=manifests=")
    assert "requires=" in out
    assert "snippets=" in out
    assert "resources=" in out
    assert err == ""


def test_main_zero_manifests_exits_2(monkeypatch, tmp_path, capsys) -> None:
    """Zero manifests discovered is a hard failure naming the rglob pattern."""
    empty_src = tmp_path / "src"
    empty_src.mkdir(parents=True)
    monkeypatch.setattr(check_requires, "SRC", empty_src)

    code = check_requires.main()
    out, err = capsys.readouterr()

    assert code == 2
    assert "rglob('claude-all.json')" in err
    assert str(empty_src / "claude_all") in err
    assert "scanned=" not in out


def test_main_zero_snippets_exits_2(monkeypatch, tmp_path, capsys) -> None:
    """Zero instruction snippets discovered is a hard failure naming the glob pattern."""
    empty_instructions = tmp_path / "instructions"
    empty_instructions.mkdir(parents=True)
    monkeypatch.setattr(check_requires, "INSTRUCTIONS_DIR", empty_instructions)

    code = check_requires.main()
    out, err = capsys.readouterr()

    assert code == 2
    assert "glob('*/claude_md.md')" in err
    assert str(empty_instructions) in err
    assert "scanned=" not in out


def test_main_zero_resources_exits_2(monkeypatch, capsys) -> None:
    """Zero resources discovered via discover([]) is a hard failure naming discover([])."""
    import claude_all.cli as cli_module

    monkeypatch.setattr(cli_module, "discover", lambda _: [])

    code = check_requires.main()
    out, err = capsys.readouterr()

    assert code == 2
    assert "discover([])" in err
    assert "scanned=" not in out


def test_main_findings_still_exit_1(monkeypatch, capsys) -> None:
    """A genuine finding still exits 1, prints the finding, and omits scanned=."""
    monkeypatch.setattr(
        check_requires,
        "find_violations",
        lambda known: ["skills/zz/claude-all.json: requires 'no/such-resource' — no such resource"],
    )

    code = check_requires.main()
    out, _err = capsys.readouterr()

    assert code == 1
    assert "no/such-resource" in out
    assert "scanned=" not in out
