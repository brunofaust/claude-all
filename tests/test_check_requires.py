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


def _setup_tree(
    tmp_path: Path,
    monkeypatch,
    manifest_requires: list[str],
    snippet_body: str = "",
    resources: set[str] | None = None,
) -> None:
    """Set up a tmp tree and monkeypatch the module's discovery globals."""
    src = tmp_path / "src"
    manifest = src / "claude_all" / "claude-all.json"
    manifest.parent.mkdir(parents=True)
    manifest.write_text(json.dumps({"requires": manifest_requires}), encoding="utf-8")
    instr = tmp_path / "instructions"
    snippet = instr / "demo" / "claude_md.md"
    snippet.parent.mkdir(parents=True)
    snippet.write_text(snippet_body, encoding="utf-8")
    if resources is None:
        resources = {"skills/foo-skill"}
    monkeypatch.setattr(check_requires, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(check_requires, "SRC", src)
    monkeypatch.setattr(check_requires, "INSTRUCTIONS_DIR", instr)
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: resources)


def test_main_success_prints_scanned_and_exits_zero(tmp_path, monkeypatch, capsys) -> None:
    """A populated tree prints the scanned= summary line and exits 0."""
    _setup_tree(tmp_path, monkeypatch, ["skills/foo-skill"], "plain text, no code spans\n")

    rc = check_requires.main()

    assert rc == 0
    out = capsys.readouterr().out
    assert "scanned=manifests=1, requires=1, snippets=1, resources=1" in out


def test_main_zero_manifests_exits_2_naming_pattern(tmp_path, monkeypatch, capsys) -> None:
    """Zero manifests matched is a hard failure naming the rglob pattern."""
    src = tmp_path / "src"
    instr = tmp_path / "instructions"
    (instr / "demo" / "claude_md.md").parent.mkdir(parents=True)
    (instr / "demo" / "claude_md.md").write_text("plain\n", encoding="utf-8")
    monkeypatch.setattr(check_requires, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(check_requires, "SRC", src)
    monkeypatch.setattr(check_requires, "INSTRUCTIONS_DIR", instr)
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: {"skills/foo-skill"})

    rc = check_requires.main()

    assert rc == 2
    err = capsys.readouterr().err
    assert "zero discovery" in err
    assert "claude-all.json" in err


def test_main_zero_snippets_exits_2_naming_pattern(tmp_path, monkeypatch, capsys) -> None:
    """Zero instruction snippets matched is a hard failure naming the glob pattern."""
    _setup_tree(tmp_path, monkeypatch, [], "")
    # Remove the snippet so the glob matches nothing.
    snippet = tmp_path / "instructions" / "demo" / "claude_md.md"
    snippet.unlink()
    (tmp_path / "instructions" / "demo").rmdir()
    (tmp_path / "instructions").rmdir()

    rc = check_requires.main()

    assert rc == 2
    err = capsys.readouterr().err
    assert "zero discovery" in err
    assert "claude_md.md" in err


def test_main_zero_resources_exits_2_naming_pattern(tmp_path, monkeypatch, capsys) -> None:
    """Zero resources from discover() is a hard failure naming discover()."""
    _setup_tree(tmp_path, monkeypatch, [], "plain\n", resources=set())

    rc = check_requires.main()

    assert rc == 2
    err = capsys.readouterr().err
    assert "zero discovery" in err
    assert "discover" in err


def test_main_dangling_requires_still_exits_1(tmp_path, monkeypatch, capsys) -> None:
    """A genuine dangling requires entry still exits 1 with the existing message."""
    _setup_tree(tmp_path, monkeypatch, ["missing/thing"], "plain text, no code spans\n")

    rc = check_requires.main()

    captured = capsys.readouterr()
    assert rc == 1
    assert "scanned=manifests=1, requires=1, snippets=1, resources=1" in captured.out
    assert "requires 'missing/thing' — no such resource" in captured.out
