"""Tests for the `check_requires` gate's instruction-reference rule.

A standalone instruction snippet has no agent or skill of its own to carry a
dependency, so every resource it names must be declared in its `claude-all.json`
or installing the instruction ships a rule pointing at nothing.

Also tests main() for: normal success (scanned=N), zero-discovery failure (exit 2),
and existing genuine failure still fails (exit 1).
"""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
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

    findings, _ = check_requires.find_undeclared_instruction_refs(KNOWN, root)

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

    findings, _ = check_requires.find_undeclared_instruction_refs(KNOWN, root)

    assert findings == []


def test_shipped_instructions_declare_every_reference() -> None:
    """Every shipped instruction requires each resource it names."""
    known, _ = check_requires.load_resource_keys()

    findings, _ = check_requires.find_undeclared_instruction_refs(known)

    assert findings == []


def _run_check_requires(
    tmp_path: Path, mock_discover_items: list[tuple[str, str]]
) -> subprocess.CompletedProcess:
    """Run check_requires.py via subprocess with a mock discover module."""
    # Copy the script to tmp_path/scripts/ so __file__ resolves to tmp_path as REPO_ROOT
    script_src = REPO_ROOT / "scripts" / "check_requires.py"
    script_dir = tmp_path / "scripts"
    script_dir.mkdir(parents=True, exist_ok=True)
    script_dst = script_dir / "check_requires.py"
    script_dst.write_text(script_src.read_text(encoding="utf-8"), encoding="utf-8")

    # Create a mock claude_all.cli module
    mock_cli_dir = tmp_path / "src" / "claude_all"
    mock_cli_dir.mkdir(parents=True, exist_ok=True)
    mock_cli = mock_cli_dir / "cli.py"
    items_code = "\n".join(
        f'    items.append(Item("{kind}", "{name}"))' for kind, name in mock_discover_items
    )
    mock_cli.write_text(
        f"""
class Item:
    def __init__(self, kind, name):
        self.kind = kind
        self.name = name

def discover(_):
    items = []
{items_code}
    return items

def state_key(kind, name):
    return f"{{kind}}/{{name}}"
""",
        encoding="utf-8",
    )

    env = {**os.environ, "PYTHONPATH": str(tmp_path / "src")}
    return subprocess.run(
        [sys.executable, str(script_dst)],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        env=env,
    )


def test_main_normal_success() -> None:
    """Normal success: prints scanned=N to stderr, exits 0."""
    # Run against the actual repo
    script = REPO_ROOT / "scripts" / "check_requires.py"
    result = subprocess.run(
        [sys.executable, str(script)],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert "scanned=" in result.stderr
    # The actual repo has 36 manifests
    assert "scanned=36" in result.stderr


def test_main_zero_discovery_manifests(tmp_path: Path) -> None:
    """Zero-discovery for manifests: exits 2 with message naming the pattern."""
    # Create a temp dir with no manifests at all (not even for snippets)
    # Just create a snippet without its manifest
    (tmp_path / "src" / "claude_all" / "instructions" / "test-inst").mkdir(parents=True)
    (tmp_path / "src" / "claude_all" / "instructions" / "test-inst" / "claude_md.md").write_text(
        "", encoding="utf-8"
    )
    # Note: no claude-all.json for the snippet

    result = _run_check_requires(tmp_path, [("skills", "foo-skill")])

    assert result.returncode == 2
    assert "ZERO DISCOVERY" in result.stderr
    assert "rglob('claude-all.json')" in result.stderr


def test_main_zero_discovery_snippets(tmp_path: Path) -> None:
    """Zero-discovery for snippets: exits 2 with message naming the pattern."""
    # Create a temp dir with manifests but no snippets
    (tmp_path / "src" / "claude_all" / "skills" / "test-skill").mkdir(parents=True)
    (tmp_path / "src" / "claude_all" / "skills" / "test-skill" / "claude-all.json").write_text(
        json.dumps({"requires": []}), encoding="utf-8"
    )

    result = _run_check_requires(tmp_path, [("skills", "foo-skill")])

    assert result.returncode == 2
    assert "ZERO DISCOVERY" in result.stderr
    assert "glob('*/claude_md.md')" in result.stderr


def test_main_zero_discovery_installer(tmp_path: Path) -> None:
    """Zero-discovery for installer resources: exits 2 with message naming the pattern."""
    # Create a temp dir with manifests and snippets but mock discover to return empty
    (tmp_path / "src" / "claude_all" / "skills" / "test-skill").mkdir(parents=True)
    (tmp_path / "src" / "claude_all" / "skills" / "test-skill" / "claude-all.json").write_text(
        json.dumps({"requires": []}), encoding="utf-8"
    )
    (tmp_path / "src" / "claude_all" / "instructions" / "test-inst").mkdir(parents=True)
    (tmp_path / "src" / "claude_all" / "instructions" / "test-inst" / "claude_md.md").write_text(
        "", encoding="utf-8"
    )
    (tmp_path / "src" / "claude_all" / "instructions" / "test-inst" / "claude-all.json").write_text(
        json.dumps({"requires": []}), encoding="utf-8"
    )

    result = _run_check_requires(tmp_path, [])

    assert result.returncode == 2
    assert "ZERO DISCOVERY" in result.stderr
    assert "discover([])" in result.stderr


def test_main_genuine_failure_still_fails(tmp_path: Path) -> None:
    """Existing genuine failure (dangling require) still exits 1 with findings."""
    # Create a manifest with a dangling require
    (tmp_path / "src" / "claude_all" / "skills" / "test-skill").mkdir(parents=True)
    (tmp_path / "src" / "claude_all" / "skills" / "test-skill" / "claude-all.json").write_text(
        json.dumps({"requires": ["skills/nonexistent"]}), encoding="utf-8"
    )
    (tmp_path / "src" / "claude_all" / "instructions" / "test-inst").mkdir(parents=True)
    (tmp_path / "src" / "claude_all" / "instructions" / "test-inst" / "claude_md.md").write_text(
        "", encoding="utf-8"
    )
    (tmp_path / "src" / "claude_all" / "instructions" / "test-inst" / "claude-all.json").write_text(
        json.dumps({"requires": []}), encoding="utf-8"
    )

    result = _run_check_requires(tmp_path, [("skills", "test-skill")])

    assert result.returncode == 1
    assert "requires 'skills/nonexistent'" in result.stdout
    assert "1 requires finding(s)" in result.stderr
