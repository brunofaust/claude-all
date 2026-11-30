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


def _setup_tmp_repo(tmp_path: Path, manifest: bool = True, snippet: bool = True) -> Path:
    """Create a minimal src/claude_all tree under tmp_path and return tmp_path."""
    src = tmp_path / "src"
    claude_all = src / "claude_all"
    claude_all.mkdir(parents=True)
    if manifest:
        (claude_all / "claude-all.json").write_text('{"requires": []}\n', encoding="utf-8")
    if snippet:
        snippet_dir = claude_all / "instructions" / "demo"
        snippet_dir.mkdir(parents=True)
        (snippet_dir / "claude_md.md").write_text("hi\n", encoding="utf-8")
        (snippet_dir / "claude-all.json").write_text('{"requires": []}\n', encoding="utf-8")
    return tmp_path


def test_main_success_prints_scanned(monkeypatch, capsys, tmp_path: Path) -> None:
    """Normal run prints scanned=N to stderr and exits 0."""
    root = _setup_tmp_repo(tmp_path, manifest=True, snippet=True)
    monkeypatch.setattr(check_requires, "SRC", root / "src")
    monkeypatch.setattr(
        check_requires, "INSTRUCTIONS_DIR", root / "src" / "claude_all" / "instructions"
    )
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: {"skills/foo-skill"})
    monkeypatch.setattr(check_requires, "find_violations", lambda known, manifests=None: [])
    monkeypatch.setattr(check_requires, "find_undeclared_instruction_refs", lambda known, **kw: [])

    exit_code = check_requires.main()

    assert exit_code == 0
    captured = capsys.readouterr()
    import re

    match = re.search(r"scanned=(\d+)", captured.err)
    assert match is not None, f"expected scanned=N in stderr, got: {captured.err!r}"
    assert int(match.group(1)) == 3


def test_main_zero_discovery_fails(monkeypatch, capsys, tmp_path: Path) -> None:
    """Zero-discovery run exits 2 with a message naming the glob patterns."""
    root = _setup_tmp_repo(tmp_path, manifest=False, snippet=False)
    monkeypatch.setattr(check_requires, "SRC", root / "src")
    monkeypatch.setattr(
        check_requires, "INSTRUCTIONS_DIR", root / "src" / "claude_all" / "instructions"
    )
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: set())
    monkeypatch.setattr(check_requires, "find_violations", lambda known, manifests=None: [])
    monkeypatch.setattr(check_requires, "find_undeclared_instruction_refs", lambda known, **kw: [])

    exit_code = check_requires.main()

    assert exit_code == 2
    captured = capsys.readouterr()
    assert "scanned=0" in captured.err
    assert "zero units inspected" in captured.err
    assert "claude-all.json" in captured.err
    assert "claude_md.md" in captured.err


def test_main_genuine_failure_still_fails(monkeypatch, capsys, tmp_path: Path) -> None:
    """A real finding still exits 1 with the finding on stdout."""
    root = _setup_tmp_repo(tmp_path, manifest=True, snippet=True)
    monkeypatch.setattr(check_requires, "SRC", root / "src")
    monkeypatch.setattr(
        check_requires, "INSTRUCTIONS_DIR", root / "src" / "claude_all" / "instructions"
    )
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: {"skills/foo-skill"})
    monkeypatch.setattr(
        check_requires,
        "find_violations",
        lambda known, manifests=None: [
            "src/claude_all/foo/claude-all.json: requires 'bar' — no such resource "
            "(renamed/deleted?)"
        ],
    )
    monkeypatch.setattr(check_requires, "find_undeclared_instruction_refs", lambda known, **kw: [])

    exit_code = check_requires.main()

    assert exit_code == 1
    captured = capsys.readouterr()
    assert "requires 'bar' — no such resource" in captured.out
    import re

    assert re.search(r"scanned=\d+", captured.err)
