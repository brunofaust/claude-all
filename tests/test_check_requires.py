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


def _setup_repo(
    tmp_path: Path,
    monkeypatch,
    manifests: list[tuple[str, dict]] | None = None,
    snippets: list[tuple[str, str]] | None = None,
) -> None:
    """Create a minimal src/claude_all tree under tmp_path."""
    src = tmp_path / "src"
    claude_all = src / "claude_all"
    claude_all.mkdir(parents=True)
    monkeypatch.setattr(check_requires, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(check_requires, "SRC", src)
    monkeypatch.setattr(check_requires, "INSTRUCTIONS_DIR", claude_all / "instructions")

    if manifests:
        for rel, config in manifests:
            path = claude_all / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(config), encoding="utf-8")

    if snippets:
        for rel, body in snippets:
            path = claude_all / "instructions" / rel / "claude_md.md"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(body, encoding="utf-8")


def test_main_success_prints_scanned_and_exits_zero(tmp_path: Path, monkeypatch, capsys) -> None:
    """Successful run prints scanned=N to stderr and exits 0."""
    _setup_repo(
        tmp_path,
        monkeypatch,
        manifests=[("claude-all.json", {"requires": []})],
        snippets=[("demo", "")],
    )
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: set())

    exit_code = check_requires.main()
    captured = capsys.readouterr()

    assert exit_code == 0
    assert "scanned=2" in captured.err.splitlines()
    assert captured.out == ""


def test_main_zero_discovery_fails_nonzero_with_pattern_message(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    """Zero discovery exits non-zero and names the pattern that matched nothing."""
    src = tmp_path / "src"
    claude_all = src / "claude_all"
    claude_all.mkdir(parents=True)
    # Intentionally: no manifests, no instruction snippets.
    monkeypatch.setattr(check_requires, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(check_requires, "SRC", src)
    monkeypatch.setattr(check_requires, "INSTRUCTIONS_DIR", claude_all / "instructions")
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: set())

    exit_code = check_requires.main()
    captured = capsys.readouterr()

    assert exit_code != 0
    assert "scanned=0" in captured.err.splitlines()
    assert "zero discovery" in captured.err.lower()
    assert "claude-all.json" in captured.err
    assert "*.claude-all.json" in captured.err
    assert "*/claude_md.md" in captured.err
    assert captured.out == ""


def test_main_genuine_failure_still_exits_1(tmp_path: Path, monkeypatch, capsys) -> None:
    """Existing genuine failure still exits 1 unchanged."""
    _setup_repo(
        tmp_path,
        monkeypatch,
        manifests=[("claude-all.json", {"requires": ["nonexistent/resource"]})],
    )
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: set())

    exit_code = check_requires.main()
    captured = capsys.readouterr()

    assert exit_code == 1
    assert "nonexistent/resource" in captured.out
    assert "scanned=1" in captured.err.splitlines()
