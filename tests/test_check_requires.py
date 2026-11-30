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


def point_gate_at(
    monkeypatch: pytest.MonkeyPatch, root: Path, instructions: Path, known: set[str]
) -> None:
    """Aim the gate's module-level discovery roots at a temp tree.

    Args:
        monkeypatch: pytest's fixture for scoped attribute patches.
        root: temp directory standing in for ``src``; its parent is the repo root.
        instructions: temp directory standing in for ``instructions``.
        known: resource keys returned instead of asking the installer.
    """
    monkeypatch.setattr(check_requires, "REPO_ROOT", root.parent)
    monkeypatch.setattr(check_requires, "SRC", root)
    monkeypatch.setattr(check_requires, "INSTRUCTIONS_DIR", instructions)
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: set(known))


def test_clean_run_prints_scanned_summary(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A clean run exits 0 and reports the inspected count on stderr only.

    Args:
        tmp_path: pytest's per-test temporary directory.
        monkeypatch: pytest's fixture for scoped attribute patches.
        capsys: pytest's fixture capturing stdout and stderr.
    """
    src = tmp_path / "src"
    manifest_dir = src / "claude_all" / "agents" / "demo"
    manifest_dir.mkdir(parents=True)
    (manifest_dir / "claude-all.json").write_text(json.dumps({"requires": []}))
    instructions = tmp_path / "instructions"
    snippet(instructions, "No resource named here.\n")
    point_gate_at(monkeypatch, src, instructions, KNOWN)

    assert check_requires.main() == 0

    captured = capsys.readouterr()
    assert captured.out == ""
    assert "scanned=2 requires unit(s): manifests=1 snippets=1" in captured.err.splitlines()


def test_zero_discovery_fails_loudly(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A discovery step that matches nothing exits 2 and names its pattern.

    Args:
        tmp_path: pytest's per-test temporary directory.
        monkeypatch: pytest's fixture for scoped attribute patches.
        capsys: pytest's fixture capturing stdout and stderr.
    """
    src = tmp_path / "src"
    (src / "claude_all").mkdir(parents=True)
    instructions = tmp_path / "instructions"
    snippet(instructions, "No resource named here.\n")
    point_gate_at(monkeypatch, src, instructions, KNOWN)

    assert check_requires.main() == 2

    err = capsys.readouterr().err
    assert "src/claude_all/**/claude-all.json" in err
    assert "instructions/*/claude_md.md" not in err


def test_zero_snippets_fails_loudly(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Manifests alone are not enough: an empty instructions dir exits 2.

    Args:
        tmp_path: pytest's per-test temporary directory.
        monkeypatch: pytest's fixture for scoped attribute patches.
        capsys: pytest's fixture capturing stdout and stderr.
    """
    src = tmp_path / "src"
    manifest_dir = src / "claude_all" / "agents" / "demo"
    manifest_dir.mkdir(parents=True)
    (manifest_dir / "claude-all.json").write_text(json.dumps({"requires": []}))
    instructions = tmp_path / "instructions"
    instructions.mkdir()
    point_gate_at(monkeypatch, src, instructions, KNOWN)

    assert check_requires.main() == 2

    err = capsys.readouterr().err
    assert "instructions/*/claude_md.md" in err


def test_genuine_dangling_requires_still_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A manifest requiring an unknown resource still exits 1 with the same finding.

    Args:
        tmp_path: pytest's per-test temporary directory.
        monkeypatch: pytest's fixture for scoped attribute patches.
        capsys: pytest's fixture capturing stdout and stderr.
    """
    src = tmp_path / "src"
    manifest_dir = src / "claude_all" / "agents" / "demo"
    manifest_dir.mkdir(parents=True)
    (manifest_dir / "claude-all.json").write_text(json.dumps({"requires": ["skills/missing"]}))
    instructions = tmp_path / "instructions"
    snippet(instructions, "No resource named here.\n")
    point_gate_at(monkeypatch, src, instructions, KNOWN)

    assert check_requires.main() == 1

    captured = capsys.readouterr()
    assert "requires 'skills/missing' — no such resource" in captured.out
    assert "scanned=" not in captured.err


def test_zero_resource_keys_fails_loudly(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """An installer that discovers no resources exits 2 and names the discovery call.

    Args:
        tmp_path: pytest's per-test temporary directory.
        monkeypatch: pytest's fixture for scoped attribute patches.
        capsys: pytest's fixture capturing stdout and stderr.
    """
    src = tmp_path / "src"
    manifest_dir = src / "claude_all" / "agents" / "demo"
    manifest_dir.mkdir(parents=True)
    (manifest_dir / "claude-all.json").write_text(json.dumps({"requires": []}))
    instructions = tmp_path / "instructions"
    snippet(instructions, "No resource named here.\n")
    point_gate_at(monkeypatch, src, instructions, set())

    assert check_requires.main() == 2

    captured = capsys.readouterr()
    assert "discover([]) resource keys" in captured.err
    assert "scanned=" not in captured.err


def test_undeclared_instruction_reference_still_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """An instruction naming an undeclared resource still exits 1 with the same finding.

    Args:
        tmp_path: pytest's per-test temporary directory.
        monkeypatch: pytest's fixture for scoped attribute patches.
        capsys: pytest's fixture capturing stdout and stderr.
    """
    src = tmp_path / "src"
    manifest_dir = src / "claude_all" / "agents" / "demo"
    manifest_dir.mkdir(parents=True)
    (manifest_dir / "claude-all.json").write_text(json.dumps({"requires": []}))
    instructions = tmp_path / "instructions"
    snippet(instructions, "Load `foo-skill` first.\n")
    point_gate_at(monkeypatch, src, instructions, KNOWN)

    assert check_requires.main() == 1

    captured = capsys.readouterr()
    assert (
        "names `foo-skill` but its claude-all.json does not require skills/foo-skill"
        in captured.out
    )
    assert "scanned=" not in captured.err
