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


def _run_main(
    monkeypatch, src_dir: Path, instructions_dir: Path, known: set[str]
) -> tuple[int, str, str]:
    """Run ``main()`` with patched discovery roots and resource set.

    Returns ``(exit_code, stdout, stderr)``.
    """
    repo_root = src_dir.parent
    monkeypatch.setattr(check_requires, "REPO_ROOT", repo_root)
    monkeypatch.setattr(check_requires, "SRC", src_dir)
    monkeypatch.setattr(check_requires, "INSTRUCTIONS_DIR", instructions_dir)
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: known)

    real_stdout_write = sys.stdout.write
    real_stderr_write = sys.stderr.write

    stdout_buf: list[str] = []
    stderr_buf: list[str] = []

    def capture_stdout(text: str) -> int:
        stdout_buf.append(text)
        return len(text)

    def capture_stderr(text: str) -> int:
        stderr_buf.append(text)
        return len(text)

    monkeypatch.setattr(sys.stdout, "write", capture_stdout)
    monkeypatch.setattr(sys.stderr, "write", capture_stderr)

    try:
        code = check_requires.main()
    finally:
        monkeypatch.setattr(sys.stdout, "write", real_stdout_write)
        monkeypatch.setattr(sys.stderr, "write", real_stderr_write)

    return code, "".join(stdout_buf), "".join(stderr_buf)


def test_main_success_prints_scanned(monkeypatch, tmp_path: Path) -> None:
    """A successful run prints ``scanned=N`` to stderr and exits 0."""
    src_dir = tmp_path / "src"
    claude_all_dir = src_dir / "claude_all"
    claude_all_dir.mkdir(parents=True)
    instructions_dir = claude_all_dir / "instructions"
    instructions_dir.mkdir()

    # A valid manifest with no dangling requires
    (claude_all_dir / "claude-all.json").write_text(json.dumps({"requires": ["skills/foo-skill"]}))

    code, stdout, stderr = _run_main(monkeypatch, src_dir, instructions_dir, KNOWN)

    assert code == 0
    assert stdout == ""
    assert f"scanned={1}" in stderr


def test_main_zero_discovery_fails(monkeypatch, tmp_path: Path) -> None:
    """Zero discovered units exits 2 with a clear message naming the patterns."""
    src_dir = tmp_path / "src"
    claude_all_dir = src_dir / "claude_all"
    claude_all_dir.mkdir(parents=True)
    instructions_dir = claude_all_dir / "instructions"
    instructions_dir.mkdir()

    code, _stdout, stderr = _run_main(monkeypatch, src_dir, instructions_dir, set())

    assert code == 2
    assert "scanned=0" in stderr
    assert "ERROR" in stderr
    assert "claude-all.json" in stderr
    assert "claude_md.md" in stderr


def test_main_genuine_failure_still_fails(monkeypatch, tmp_path: Path) -> None:
    """A manifest with a dangling requires entry still exits 1 with findings."""
    src_dir = tmp_path / "src"
    claude_all_dir = src_dir / "claude_all"
    claude_all_dir.mkdir(parents=True)
    instructions_dir = claude_all_dir / "instructions"
    instructions_dir.mkdir()

    manifest = claude_all_dir / "claude-all.json"
    manifest.write_text(json.dumps({"requires": ["nonexistent/resource"]}))

    code, stdout, stderr = _run_main(monkeypatch, src_dir, instructions_dir, KNOWN)

    assert code == 1
    assert "nonexistent/resource" in stdout
    assert "scanned=1" in stderr
