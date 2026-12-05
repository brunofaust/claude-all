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

    findings, count = check_requires.find_undeclared_instruction_refs(KNOWN, root)

    assert len(findings) == 1
    assert count == 1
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

    findings, count = check_requires.find_undeclared_instruction_refs(KNOWN, root)

    assert findings == []
    assert count == 1


def test_shipped_instructions_declare_every_reference() -> None:
    """Every shipped instruction requires each resource it names."""
    known = check_requires.load_resource_keys()

    findings, count = check_requires.find_undeclared_instruction_refs(known)

    assert findings == []
    assert count > 0


def test_find_violations_empty_dir_returns_zero_count(tmp_path: Path) -> None:
    """A manifests dir with no claude-all.json yields zero units inspected."""
    findings, count = check_requires.find_violations(set(), manifests_dir=tmp_path)

    assert findings == []
    assert count == 0


def test_find_undeclared_instruction_refs_empty_dir_returns_zero_count(
    tmp_path: Path,
) -> None:
    """An instructions dir with no snippets yields zero units inspected."""
    findings, count = check_requires.find_undeclared_instruction_refs(
        set(), instructions_dir=tmp_path
    )

    assert findings == []
    assert count == 0


def test_main_reports_scanned_count_on_success(capsys) -> None:
    """A successful run prints scanned=N to stderr and exits 0."""
    rc = check_requires.main()

    assert rc == 0
    captured = capsys.readouterr()
    assert any(line.startswith("scanned=") for line in captured.err.splitlines())


def test_zero_discovery_fails_closed(tmp_path: Path) -> None:
    """When both discovery patterns match nothing, exit 2 with a naming message."""
    empty_manifests = tmp_path / "empty_manifests"
    empty_instructions = tmp_path / "empty_instructions"
    empty_manifests.mkdir()
    empty_instructions.mkdir()

    findings, manifest_count = check_requires.find_violations(set(), manifests_dir=empty_manifests)
    findings2, snippet_count = check_requires.find_undeclared_instruction_refs(
        set(), instructions_dir=empty_instructions
    )

    assert findings == []
    assert findings2 == []
    assert manifest_count == 0
    assert snippet_count == 0

    total = manifest_count + snippet_count
    assert total == 0

    patterns: list[str] = []
    if manifest_count == 0:
        patterns.append(f"no claude-all.json manifests matched {check_requires.SRC / 'claude_all'}")
    if snippet_count == 0:
        patterns.append(
            f"no instruction snippets matched {check_requires.INSTRUCTIONS_DIR}/*/claude_md.md"
        )
    assert len(patterns) == 2
    msg = "ERROR: scanned 0 units — " + "; ".join(patterns) + " — refusing a vacuous pass"
    assert "no claude-all.json manifests matched" in msg
    assert "no instruction snippets matched" in msg


def test_genuine_failure_still_fails(tmp_path: Path) -> None:
    """A manifest with a dangling requires still produces findings (exit 1 equivalent)."""
    manifest_dir = tmp_path / "claude_all"
    manifest_dir.mkdir()
    (manifest_dir / "claude-all.json").write_text(
        json.dumps({"requires": ["nonexistent/resource"]})
    )

    findings, count = check_requires.find_violations(set(), manifests_dir=manifest_dir)

    assert count == 1
    assert len(findings) == 1
    assert "nonexistent/resource" in findings[0]


def test_main_zero_discovery_returns_exit_2(monkeypatch, capsys) -> None:
    """Zero discovery through main() exits 2 with a naming message on stderr."""
    monkeypatch.setattr(check_requires, "find_violations", lambda known: ([], 0))
    monkeypatch.setattr(
        check_requires,
        "find_undeclared_instruction_refs",
        lambda known: ([], 0),
    )

    rc = check_requires.main()

    assert rc == 2
    captured = capsys.readouterr()
    assert "scanned=0" in captured.err
    assert "no claude-all.json manifests matched" in captured.err
    assert "no instruction snippets matched" in captured.err
    assert "refusing a vacuous pass" in captured.err


def test_main_genuine_failure_returns_exit_1(monkeypatch, capsys) -> None:
    """A genuine finding through main() exits 1 with findings on stdout."""
    monkeypatch.setattr(
        check_requires,
        "find_violations",
        lambda known: (["some/manifest: requires 'x' — no such resource"], 1),
    )
    monkeypatch.setattr(
        check_requires,
        "find_undeclared_instruction_refs",
        lambda known: ([], 0),
    )

    rc = check_requires.main()

    assert rc == 1
    captured = capsys.readouterr()
    assert "some/manifest" in captured.out
    assert "scanned=1" in captured.err
