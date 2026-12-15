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


def wire_tree(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    *,
    known: set[str] = KNOWN,
    manifests: int = 1,
    snippets: int = 1,
) -> None:
    """Point the checker at a clean tmp tree and stub ``discover()`` keys."""
    claude_all = tmp_path / "src" / "claude_all"
    instructions = claude_all / "instructions"
    instructions.mkdir(parents=True)
    for index in range(manifests):
        folder = claude_all / f"res{index}"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "claude-all.json").write_text(json.dumps({"requires": []}))
    for index in range(snippets):
        folder = instructions / f"snip{index}"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "claude_md.md").write_text("No resource is named here.\n")
    monkeypatch.setattr(check_requires, "SRC", tmp_path / "src")
    monkeypatch.setattr(check_requires, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(check_requires, "INSTRUCTIONS_DIR", instructions)
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: set(known))


def test_main_success_prints_one_scanned_line(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A clean tmp tree exits 0 with exactly one ``scanned=`` line on stderr."""
    wire_tree(tmp_path, monkeypatch, manifests=2, snippets=1)

    assert check_requires.main() == 0

    captured = capsys.readouterr()
    scanned = [line for line in captured.err.splitlines() if line.startswith("scanned=")]
    assert scanned == ["scanned=2 resources=3 snippets=1"]
    assert captured.out == ""


def test_main_genuine_finding_still_exits_1(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A dangling ``requires`` exits 1 with the existing finding and summary."""
    wire_tree(tmp_path, monkeypatch)
    (tmp_path / "src" / "claude_all" / "res0" / "claude-all.json").write_text(
        json.dumps({"requires": ["skills/ghost"]})
    )

    assert check_requires.main() == 1

    captured = capsys.readouterr()
    assert "requires 'skills/ghost' — no such resource" in captured.out
    assert "1 requires finding(s)" in captured.err
    assert "scanned=1 resources=3 snippets=1" in captured.err.splitlines()


@pytest.mark.parametrize(
    ("known", "manifests", "snippets", "expected_line", "expected_pattern"),
    [
        pytest.param(
            KNOWN, 0, 1, "scanned=0 resources=3 snippets=1", "claude-all.json", id="manifests"
        ),
        pytest.param(
            set(), 1, 1, "scanned=1 resources=0 snippets=1", "discover([])", id="resources"
        ),
        pytest.param(
            KNOWN, 1, 0, "scanned=1 resources=3 snippets=0", "claude_md.md", id="snippets"
        ),
    ],
)
def test_main_zero_discovery_fails_closed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    known: set[str],
    manifests: int,
    snippets: int,
    expected_line: str,
    expected_pattern: str,
) -> None:
    """Any zero denominator exits 2 naming the unmatched pattern."""
    wire_tree(tmp_path, monkeypatch, known=known, manifests=manifests, snippets=snippets)

    assert check_requires.main() == 2

    captured = capsys.readouterr()
    assert expected_line in captured.err.splitlines()
    assert expected_pattern in captured.err


def test_main_undeclared_instruction_ref_exits_1(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """An undeclared snippet reference found via ``main()`` exits 1."""
    wire_tree(tmp_path, monkeypatch)
    snippet_dir = tmp_path / "src" / "claude_all" / "instructions" / "snip0"
    (snippet_dir / "claude_md.md").write_text("Load `foo-skill`.\n")

    assert check_requires.main() == 1

    captured = capsys.readouterr()
    assert "names `foo-skill` but its claude-all.json does not require skills/foo-skill" in (
        captured.out
    )
    assert "scanned=1 resources=3 snippets=1" in captured.err.splitlines()


def test_main_malformed_manifest_counts_as_inspected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A manifest that is not valid JSON was still scanned: exit 1, not 2."""
    wire_tree(tmp_path, monkeypatch)
    (tmp_path / "src" / "claude_all" / "res0" / "claude-all.json").write_text("{not json")

    assert check_requires.main() == 1

    captured = capsys.readouterr()
    assert "not valid JSON" in captured.out
    assert "scanned=1 resources=3 snippets=1" in captured.err.splitlines()
    assert "CANNOT CHECK" not in captured.err


def test_main_zero_discovery_takes_precedence_over_findings(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Zero resources plus a dangling ``requires`` exits 2, findings still printed."""
    wire_tree(tmp_path, monkeypatch, known=set())
    (tmp_path / "src" / "claude_all" / "res0" / "claude-all.json").write_text(
        json.dumps({"requires": ["skills/ghost"]})
    )

    assert check_requires.main() == 2

    captured = capsys.readouterr()
    assert "requires 'skills/ghost' — no such resource" in captured.out
    assert "scanned=1 resources=0 snippets=1" in captured.err.splitlines()
    assert "CANNOT CHECK" in captured.err
    assert "discover([])" in captured.err
