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


def make_tree(root: Path, requires: list[str]) -> tuple[Path, Path]:
    """Build a fake ``src/claude_all`` with one manifest and one declared snippet.

    Args:
        root: pytest's per-test temporary directory.
        requires: the ``requires`` list written into the manifest.

    Returns:
        The fake ``src`` directory and the fake instructions directory.
    """
    src = root / "src"
    (src / "claude_all" / "skills" / "demo").mkdir(parents=True)
    (src / "claude_all" / "skills" / "demo" / "claude-all.json").write_text(
        json.dumps({"requires": requires})
    )
    instructions = src / "claude_all" / "instructions"
    (instructions / "demo").mkdir(parents=True)
    (instructions / "demo" / "claude_md.md").write_text("Load `foo-skill`.\n", encoding="utf-8")
    (instructions / "demo" / "claude-all.json").write_text(
        json.dumps({"requires": ["skills/foo-skill"]})
    )
    return src, instructions


def test_success_prints_scanned_summary_on_stderr(tmp_path: Path, capsys) -> None:
    """A healthy run exits 0 and prints one greppable ``scanned=`` line on stderr.

    Args:
        tmp_path: pytest's per-test temporary directory.
        capsys: pytest capture fixture.
    """
    src, instructions = make_tree(tmp_path, ["skills/foo-skill"])

    code = check_requires.run(KNOWN, src, instructions)

    captured = capsys.readouterr()
    assert code == 0
    assert captured.out == ""
    assert captured.err.strip() == ("scanned=3 manifests=2 companions=0 snippets=1 resource_keys=3")


def test_zero_snippets_is_a_hard_failure(tmp_path: Path, capsys) -> None:
    """An empty instructions glob fails even though manifests still match.

    Args:
        tmp_path: pytest's per-test temporary directory.
        capsys: pytest capture fixture.
    """
    src, _ = make_tree(tmp_path, ["skills/foo-skill"])
    empty = tmp_path / "renamed-instructions"
    empty.mkdir()

    code = check_requires.run(KNOWN, src, empty)

    captured = capsys.readouterr()
    assert code == 2
    assert "zero instruction snippets" in captured.err
    assert "'*/claude_md.md'" in captured.err
    assert "scanned=" not in captured.err


def test_zero_manifests_is_a_hard_failure(tmp_path: Path, capsys) -> None:
    """A tree with no ``claude-all.json`` manifest fails and names the pattern.

    Args:
        tmp_path: pytest's per-test temporary directory.
        capsys: pytest capture fixture.
    """
    src = tmp_path / "src"
    (src / "claude_all").mkdir(parents=True)
    instructions = tmp_path / "instructions"
    (instructions / "demo").mkdir(parents=True)
    (instructions / "demo" / "claude_md.md").write_text("plain text\n", encoding="utf-8")

    code = check_requires.run(KNOWN, src, instructions)

    captured = capsys.readouterr()
    assert code == 2
    assert "zero manifests" in captured.err
    assert "'claude-all.json'" in captured.err
    assert "scanned=" not in captured.err


def test_zero_resource_keys_is_a_hard_failure(tmp_path: Path, capsys) -> None:
    """An installer discovery that yields nothing fails and names its pattern.

    Args:
        tmp_path: pytest's per-test temporary directory.
        capsys: pytest capture fixture.
    """
    src, instructions = make_tree(tmp_path, ["skills/foo-skill"])

    code = check_requires.run(set(), src, instructions)

    captured = capsys.readouterr()
    assert code == 2
    assert "zero resources" in captured.err
    assert "'discover([])'" in captured.err
    assert "scanned=" not in captured.err


def test_zero_companions_alone_does_not_fail(tmp_path: Path, capsys) -> None:
    """No ``*.claude-all.json`` companions is the healthy state and stays green.

    Args:
        tmp_path: pytest's per-test temporary directory.
        capsys: pytest capture fixture.
    """
    src, instructions = make_tree(tmp_path, ["skills/foo-skill"])

    code = check_requires.run(KNOWN, src, instructions)

    captured = capsys.readouterr()
    assert code == 0
    assert "companions=0" in captured.err


def test_genuine_dangling_requires_still_fails(tmp_path: Path, capsys) -> None:
    """A manifest requiring a missing resource still prints its finding and exits 1.

    Args:
        tmp_path: pytest's per-test temporary directory.
        capsys: pytest capture fixture.
    """
    src, instructions = make_tree(tmp_path, ["skills/does-not-exist"])

    code = check_requires.run(KNOWN, src, instructions)

    captured = capsys.readouterr()
    assert code == 1
    assert "requires 'skills/does-not-exist' — no such resource" in captured.out
    assert "requires finding(s)" in captured.err
    assert "scanned=" not in captured.err


def test_companion_manifest_dangling_requires_still_fails(tmp_path: Path, capsys) -> None:
    """A ``*.claude-all.json`` companion is still validated, not just counted.

    Args:
        tmp_path: pytest's per-test temporary directory.
        capsys: pytest capture fixture.
    """
    src, instructions = make_tree(tmp_path, ["skills/foo-skill"])
    (src / "claude_all" / "skills" / "demo" / "demo.claude-all.json").write_text(
        json.dumps({"requires": ["skills/does-not-exist"]})
    )

    code = check_requires.run(KNOWN, src, instructions)

    captured = capsys.readouterr()
    assert code == 1
    assert "demo.claude-all.json: requires 'skills/does-not-exist'" in captured.out
    assert "companions=1" not in captured.err


def test_shipped_tree_prints_one_summary_line(capsys) -> None:
    """The real tree passes and prints exactly one ``scanned=`` line on stderr.

    Args:
        capsys: pytest capture fixture.
    """
    assert check_requires.main() == 0

    captured = capsys.readouterr()
    assert captured.out == ""
    lines = captured.err.strip().splitlines()
    assert len(lines) == 1
    assert lines[0].startswith("scanned=")


def test_discovery_errors_empty_when_every_stage_matches() -> None:
    """Non-empty stages produce no discovery errors."""
    manifest = Path("a/claude-all.json")
    snippet_path = Path("b/claude_md.md")

    assert check_requires.discovery_errors(KNOWN, [manifest], [snippet_path]) == []


def test_discovery_errors_name_each_empty_stage() -> None:
    """Each empty stage yields its own error; a populated stage yields none."""
    errors = check_requires.discovery_errors(set(), [], [])

    assert len(errors) == 3
    assert "zero resources" in errors[0]
    assert "zero manifests" in errors[1]
    assert "zero instruction snippets" in errors[2]
