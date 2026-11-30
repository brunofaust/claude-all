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

import pytest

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
    manifest = root / "claude-all.json"
    manifest.write_text(
        json.dumps({"requires": requires if requires is not None else []}),
        encoding="utf-8",
    )
    return manifest


def _write_snippet(root: Path, body: str, requires: list[str] | None = None) -> Path:
    folder = root / "demo"
    folder.mkdir(parents=True)
    (folder / "claude_md.md").write_text(body, encoding="utf-8")
    if requires is not None:
        _write_manifest(folder, requires)
    return folder


def test_main_success_prints_scanned_and_exits_zero(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys
) -> None:
    """A clean run prints scanned=N to stderr and exits 0."""

    src = tmp_path / "src"
    (src / "claude_all" / "instructions").mkdir(parents=True)
    _write_manifest(src / "claude_all", [])
    _write_snippet(src / "claude_all" / "instructions", "Load `demo`\n", [])

    monkeypatch.setattr(check_requires, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(check_requires, "SRC", src)
    monkeypatch.setattr(check_requires, "INSTRUCTIONS_DIR", src / "claude_all" / "instructions")
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: {"instructions/demo"})

    rc = check_requires.main()
    out, err = capsys.readouterr()

    assert rc == 0
    assert out == ""
    assert f"scanned={3}" in err  # 2 manifests + 1 snippet


def test_main_zero_discovery_exits_two_and_names_patterns(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys
) -> None:
    """Discovery matching zero units is a hard failure naming the patterns."""

    empty = tmp_path / "empty"
    (empty / "claude_all").mkdir(parents=True)
    (empty / "instructions").mkdir(parents=True)

    monkeypatch.setattr(check_requires, "REPO_ROOT", empty)
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: set())
    monkeypatch.setattr(check_requires, "SRC", empty)
    monkeypatch.setattr(check_requires, "INSTRUCTIONS_DIR", empty / "instructions")

    rc = check_requires.main()
    out, err = capsys.readouterr()

    assert rc == 2
    assert out == ""
    assert "scanned=0" in err
    assert "claude-all.json" in err
    assert "*.claude-all.json" in err
    assert "claude_md.md" in err


def test_main_genuine_failure_still_exits_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys
) -> None:
    """A dangling `requires` entry still exits 1 with its finding."""

    src = tmp_path / "src"
    (src / "claude_all").mkdir(parents=True)
    _write_manifest(src / "claude_all", ["nonexistent/thing"])

    monkeypatch.setattr(check_requires, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(check_requires, "SRC", src)
    monkeypatch.setattr(check_requires, "INSTRUCTIONS_DIR", src / "claude_all" / "instructions")
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: set())

    rc = check_requires.main()
    out, err = capsys.readouterr()

    assert rc == 1
    assert "nonexistent/thing" in out
    assert f"scanned={1}" in err
