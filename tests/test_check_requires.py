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


def build_tree(
    tmp_path: Path,
    *,
    manifests: list[list[str]] | None = None,
    snippets: list[str] | None = None,
    instruction_manifests: bool = True,
) -> tuple[Path, Path]:
    """Build manifests and snippets under ``tmp_path``; return ``(src, instructions)``."""
    src = tmp_path / "src"
    package = src / "claude_all"
    package.mkdir(parents=True)
    for index, requires in enumerate(manifests or []):
        folder = package / "skills" / f"skill-{index}"
        folder.mkdir(parents=True)
        (folder / "claude-all.json").write_text(
            json.dumps({"requires": requires}), encoding="utf-8"
        )
    instructions = package / "instructions"
    for index, body in enumerate(snippets or []):
        folder = instructions / f"demo-{index}"
        folder.mkdir(parents=True)
        (folder / "claude_md.md").write_text(body, encoding="utf-8")
        if instruction_manifests:
            (folder / "claude-all.json").write_text(
                json.dumps({"requires": ["skills/foo-skill"]}), encoding="utf-8"
            )
    instructions.mkdir(parents=True, exist_ok=True)
    return src, instructions


def point_at(
    monkeypatch: pytest.MonkeyPatch,
    src: Path,
    instructions: Path,
    known: set[str],
) -> None:
    """Point the checker's ``SRC``/``INSTRUCTIONS_DIR``/keys at a fixture tree."""
    monkeypatch.setattr(check_requires, "SRC", src)
    monkeypatch.setattr(check_requires, "INSTRUCTIONS_DIR", instructions)
    monkeypatch.setattr(check_requires, "REPO_ROOT", src.parent)
    monkeypatch.setattr(check_requires, "load_resource_keys", lambda: set(known))


def test_main_success_prints_scanned_line(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Clean run: bare ``scanned=N`` on stderr, empty stdout, exit 0."""
    src, instructions = build_tree(
        tmp_path,
        manifests=[["skills/foo-skill"], []],
        snippets=["Load `foo-skill`.\n"],
    )
    point_at(monkeypatch, src, instructions, KNOWN)

    assert check_requires.main() == 0

    captured = capsys.readouterr()
    assert captured.out == ""
    # 3 known + 3 manifests in the rglob (incl. the instruction's own) + 1 snippet.
    assert captured.err.splitlines() == ["scanned=7"]


@pytest.mark.parametrize(
    "known,manifests,snippets,needle",
    [
        (KNOWN, [], ["Load `foo-skill`.\n"], "claude-all.json"),
        (KNOWN, [["skills/foo-skill"]], [], "claude_md.md"),
        (set(), [["skills/foo-skill"]], ["Load `foo-skill`.\n"], "discover"),
    ],
    ids=["zero-manifests", "zero-snippets", "zero-known-resources"],
)
def test_main_zero_discovery_fails_closed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    known: set[str],
    manifests: list[list[str]],
    snippets: list[str],
    needle: str,
) -> None:
    """Zero in any discovery exits 2 and names the empty pattern on stderr."""
    src, instructions = build_tree(
        tmp_path, manifests=manifests, snippets=snippets, instruction_manifests=False
    )
    point_at(monkeypatch, src, instructions, known)

    assert check_requires.main() == 2

    captured = capsys.readouterr()
    assert captured.out == ""
    assert f"scanned={len(known) + len(manifests) + len(snippets)}" in captured.err.splitlines()
    assert needle in captured.err


def test_main_all_zero_discovery_names_every_pattern(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """All inputs empty: ``scanned=0``, exit 2, every empty pattern named."""
    src, instructions = build_tree(tmp_path, instruction_manifests=False)
    point_at(monkeypatch, src, instructions, set())

    assert check_requires.main() == 2

    captured = capsys.readouterr()
    assert captured.out == ""
    assert "scanned=0" in captured.err.splitlines()
    assert captured.err.count("CANNOT CHECK:") == 3
    assert "claude-all.json" in captured.err
    assert "claude_md.md" in captured.err
    assert "discover([])" in captured.err


def test_relative_path_falls_back_outside_root(tmp_path: Path) -> None:
    """A path outside the root stays absolute instead of raising ValueError."""
    outside = tmp_path / "elsewhere" / "claude-all.json"

    assert check_requires.relative_path(outside, tmp_path / "root") == outside
    assert check_requires.relative_path(tmp_path / "a.txt", tmp_path) == Path("a.txt")


def test_main_genuine_failure_still_exits_1(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A dangling ``requires`` keeps the existing finding on stdout and exit 1."""
    src, instructions = build_tree(
        tmp_path,
        manifests=[["skills/gone"]],
        snippets=["Load `foo-skill`.\n"],
        instruction_manifests=False,
    )
    point_at(monkeypatch, src, instructions, KNOWN)

    assert check_requires.main() == 1

    captured = capsys.readouterr()
    assert "skills/gone" in captured.out
    assert "scanned=5" in captured.err.splitlines()
    assert "requires finding" in captured.err
