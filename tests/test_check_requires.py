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


def manifest(root: Path, name: str, body: str) -> None:
    folder = root / name
    folder.mkdir(parents=True)
    (folder / "claude-all.json").write_text(body, encoding="utf-8")


def test_count_inspected_requires_counts_entries_skipping_bad_manifests(tmp_path: Path) -> None:
    """Only list ``requires`` entries count, once per occurrence.

    Args:
        tmp_path: pytest's per-test temporary directory.
    """
    manifest(tmp_path, "a", json.dumps({"requires": ["skills/a", "skills/a", "agents/b"]}))
    manifest(tmp_path, "b", "{not json")
    manifest(tmp_path, "c", json.dumps({"requires": "skills/a"}))
    manifest(tmp_path, "d", json.dumps({}))
    manifest(tmp_path, "e", json.dumps(["skills/a"]))

    assert check_requires.count_inspected_requires(tmp_path) == 3


def test_count_inspected_requires_skips_non_utf8_manifest(tmp_path: Path) -> None:
    folder = tmp_path / "bad"
    folder.mkdir()
    (folder / "claude-all.json").write_bytes(b"{\xff}")
    manifest(tmp_path, "a", json.dumps({"requires": ["skills/a"]}))

    assert check_requires.count_inspected_requires(tmp_path) == 1


def stub_main(monkeypatch: pytest.MonkeyPatch, findings: list[str], count: int) -> list[Path]:
    counted_roots: list[Path] = []
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: set(KNOWN))
    monkeypatch.setattr(check_requires, "find_violations", lambda _known: list(findings))
    monkeypatch.setattr(check_requires, "find_undeclared_instruction_refs", lambda _known: [])

    def fake_count(root: Path) -> int:
        counted_roots.append(root)
        return count

    monkeypatch.setattr(check_requires, "count_inspected_requires", fake_count)
    return counted_roots


def test_main_success_prints_scanned_count_to_stderr(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A clean run reports its ``requires`` count on stderr."""
    counted_roots = stub_main(monkeypatch, [], 3)

    assert check_requires.main() == 0

    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.splitlines() == ["scanned=3"]
    assert counted_roots == [check_requires.SRC / "claude_all"]


def test_main_failure_keeps_existing_output_without_scanned_line(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A failing run keeps its output and adds no count line."""
    counted_roots = stub_main(monkeypatch, ["x: dangling"], 3)

    assert check_requires.main() == 1

    captured = capsys.readouterr()
    assert captured.out == "x: dangling\n"
    assert "1 requires finding(s)" in captured.err
    assert "scanned=" not in captured.err
    assert counted_roots == []


def test_main_zero_inspected_still_exits_zero(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Zero inspected entries is still a successful run."""
    stub_main(monkeypatch, [], 0)

    assert check_requires.main() == 0

    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.splitlines() == ["scanned=0"]
