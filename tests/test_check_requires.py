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


def install_main_tree(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    *,
    requires: list[str] | None = None,
    known: set[str] | None = None,
) -> Path:
    """Build a minimal repo tree and point the gate at it; return ``src``."""
    root = tmp_path / "repo"
    src = root / "src"
    claude_all = src / "claude_all"
    skill_dir = claude_all / "skills" / "generic" / "foo-skill"
    skill_dir.mkdir(parents=True)
    (skill_dir / "claude-all.json").write_text(
        json.dumps({"requires": requires or []}), encoding="utf-8"
    )
    instructions = claude_all / "instructions" / "demo"
    instructions.mkdir(parents=True)
    (instructions / "claude_md.md").write_text("Load `foo-skill`.\n", encoding="utf-8")
    (instructions / "claude-all.json").write_text(
        json.dumps({"requires": ["skills/foo-skill"]}), encoding="utf-8"
    )
    keys = KNOWN if known is None else known
    monkeypatch.setattr(check_requires, "REPO_ROOT", root)
    monkeypatch.setattr(check_requires, "SRC", src)
    monkeypatch.setattr(check_requires, "INSTRUCTIONS_DIR", claude_all / "instructions")
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: keys)
    return src


def test_main_success_prints_scanned_and_exits_zero(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """A clean run prints ``scanned=N`` on stderr (manifest count) and exits 0."""
    install_main_tree(tmp_path, monkeypatch)

    assert check_requires.main() == 0
    captured = capsys.readouterr()
    # Two claude-all.json manifests: the skill's and the instruction's.
    assert captured.err.splitlines() == ["scanned=2 manifests, 1 snippets, 3 resources"]
    assert captured.out == ""


def test_main_zero_manifests_fails_closed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Zero manifests matched by the rglob pattern exits 2 and names it."""
    src = install_main_tree(tmp_path, monkeypatch)
    for manifest in (src / "claude_all").rglob("claude-all.json"):
        manifest.unlink()

    assert check_requires.main() == 2
    captured = capsys.readouterr()
    assert "scanned=0 manifests, 1 snippets, 3 resources" in captured.err
    assert "**/claude-all.json" in captured.err


def test_main_empty_resource_keys_fails_closed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """An empty ``discover([])`` key set exits 2 and names that pattern."""
    install_main_tree(tmp_path, monkeypatch, known=set())

    assert check_requires.main() == 2
    captured = capsys.readouterr()
    assert "scanned=2 manifests, 1 snippets, 0 resources" in captured.err
    assert "discover([])" in captured.err


def test_main_zero_snippets_fails_closed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Zero ``*/claude_md.md`` snippets exits 2 and names that pattern."""
    src = install_main_tree(tmp_path, monkeypatch)
    for found in (src / "claude_all" / "instructions").rglob("claude_md.md"):
        found.unlink()

    assert check_requires.main() == 2
    captured = capsys.readouterr()
    assert "scanned=2 manifests, 0 snippets, 3 resources" in captured.err
    assert "*/claude_md.md" in captured.err


def test_main_all_zero_discovery_names_each_pattern(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """All three discoveries empty exits 2 naming every zero pattern."""
    src = install_main_tree(tmp_path, monkeypatch, known=set())
    for manifest in (src / "claude_all").rglob("claude-all.json"):
        manifest.unlink()
    for found in (src / "claude_all" / "instructions").rglob("claude_md.md"):
        found.unlink()

    assert check_requires.main() == 2
    captured = capsys.readouterr()
    assert "scanned=0 manifests, 0 snippets, 0 resources" in captured.err
    assert "discover([])" in captured.err
    assert "**/claude-all.json" in captured.err
    assert "*/claude_md.md" in captured.err
    assert captured.out == ""


def test_main_zero_discovery_takes_precedence_over_findings(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Zero discovery exits 2 even when a manifest also has a dangling ``requires``."""
    src = install_main_tree(tmp_path, monkeypatch, requires=["skills/no-such-skill"])
    for found in (src / "claude_all" / "instructions").rglob("claude_md.md"):
        found.unlink()

    assert check_requires.main() == 2
    captured = capsys.readouterr()
    assert "scanned=2 manifests, 0 snippets, 3 resources" in captured.err
    assert "*/claude_md.md" in captured.err
    assert captured.out == ""


def test_main_inspects_only_the_counted_manifests(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Files deleted before counting are not validated (single enumeration)."""
    src = install_main_tree(tmp_path, monkeypatch, requires=["skills/no-such-skill"])
    for manifest in (src / "claude_all").rglob("claude-all.json"):
        manifest.unlink()

    assert check_requires.main() == 2
    captured = capsys.readouterr()
    assert "scanned=0 manifests, 1 snippets, 3 resources" in captured.err
    assert "**/claude-all.json" in captured.err
    assert captured.out == ""


def test_main_genuine_finding_still_exits_one(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """A dangling ``requires`` keeps exit 1 and the unchanged finding text."""
    install_main_tree(tmp_path, monkeypatch, requires=["skills/no-such-skill"])

    assert check_requires.main() == 1
    captured = capsys.readouterr()
    assert "scanned=2 manifests, 1 snippets, 3 resources" in captured.err
    assert "requires 'skills/no-such-skill' — no such resource" in captured.out
    assert "1 requires finding(s)" in captured.err
