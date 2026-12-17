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


def _write_manifest(root: Path, requires: list[str] | None = None) -> Path:
    folder = root / "src" / "claude_all"
    folder.mkdir(parents=True)
    (folder / "claude-all.json").write_text(
        json.dumps({"requires": requires or ["skills/foo-skill"]})
    )
    return root / "src"


def _write_snippet(instructions: Path, body: str, requires: list[str] | None = None) -> None:
    folder = instructions / "demo"
    folder.mkdir(parents=True)
    (folder / "claude_md.md").write_text(body, encoding="utf-8")
    if requires is not None:
        (folder / "claude-all.json").write_text(json.dumps({"requires": requires}))


def _mount(tmp_path: Path, monkeypatch, src: Path, instructions: Path) -> None:
    """Point the module's path constants at the temp tree so discovery lands there."""
    monkeypatch.setattr(check_requires, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(check_requires, "SRC", src)
    monkeypatch.setattr(check_requires, "INSTRUCTIONS_DIR", instructions)


def test_main_success_prints_scanned_line(tmp_path: Path, monkeypatch, capsys) -> None:
    """A populated tree exits 0 and prints one greppable scanned= summary line."""
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: {"skills/foo-skill"})
    src = _write_manifest(tmp_path)
    _write_snippet(tmp_path / "instructions", "Load `foo-skill`; see `demo`.", ["skills/foo-skill"])
    _mount(tmp_path, monkeypatch, src, tmp_path / "instructions")

    rc = check_requires.main()

    assert rc == 0
    out = capsys.readouterr().out
    assert "scanned=manifests=1, requires=1, snippets=1, resources=1" in out, out


def test_main_zero_resources_fails_closed_naming_pattern(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    """discover([]) returning zero resources is a hard failure naming the pattern."""
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: set())
    src = _write_manifest(tmp_path)
    _write_snippet(tmp_path / "instructions", "Load `foo-skill`.")
    _mount(tmp_path, monkeypatch, src, tmp_path / "instructions")

    rc = check_requires.main()

    assert rc == 2
    err = capsys.readouterr().err
    assert "discover([])" in err
    assert "no resources" in err


def test_main_zero_manifests_fails_closed_naming_pattern(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    """Zero claude-all.json manifests is a hard failure naming the pattern."""
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: {"skills/foo-skill"})
    src = tmp_path / "src"
    src.mkdir(parents=True)
    _write_snippet(tmp_path / "instructions", "Load `foo-skill`.")
    _mount(tmp_path, monkeypatch, src, tmp_path / "instructions")

    rc = check_requires.main()

    assert rc == 2
    err = capsys.readouterr().err
    assert "claude-all.json" in err
    assert "manifests" in err


def test_main_zero_snippets_fails_closed_naming_pattern(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    """Zero instruction snippets is a hard failure naming the pattern."""
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: {"skills/foo-skill"})
    src = _write_manifest(tmp_path)
    _mount(tmp_path, monkeypatch, src, tmp_path / "instructions")

    rc = check_requires.main()

    assert rc == 2
    err = capsys.readouterr().err
    assert "claude_md.md" in err
    assert "snippets" in err


def test_main_genuine_dangling_require_still_exits_1(tmp_path: Path, monkeypatch, capsys) -> None:
    """A real dangling require still fails with exit 1 and the existing message."""
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: {"skills/foo-skill"})
    src = _write_manifest(tmp_path, requires=["skills/missing-skill"])
    _write_snippet(tmp_path / "instructions", "plain text, no code spans", [])
    _mount(tmp_path, monkeypatch, src, tmp_path / "instructions")

    rc = check_requires.main()

    assert rc == 1
    out = capsys.readouterr().out
    assert "requires 'skills/missing-skill'" in out
    assert "scanned=manifests=1, requires=1, snippets=1, resources=1" in out
