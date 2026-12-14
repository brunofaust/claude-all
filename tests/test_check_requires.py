"""Tests for the `check_requires` gate's instruction-reference rule.

A standalone instruction snippet has no agent or skill of its own to carry a
dependency, so every resource it names must be declared in its `claude-all.json`
or installing the instruction ships a rule pointing at nothing.
"""

from __future__ import annotations

import importlib.util
import json
import re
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


def test_main_success_prints_inspected_count(tmp_path: Path, capsys) -> None:
    """A clean run over the real repo prints one ``inspected=N`` line and exits 0."""
    code = check_requires.main()
    out, err = capsys.readouterr()

    assert code == 0
    assert err == ""
    match = re.search(r"^inspected=(\d+)$", out, re.MULTILINE)
    assert match is not None, f"expected an inspected=N line in stdout: {out!r}"
    assert int(match.group(1)) > 0


def test_main_zero_discovery_fails(monkeypatch, tmp_path: Path, capsys) -> None:
    """Zero discovered units exits 2 and names the unmatched pattern(s) on stderr."""
    # Import/cached the installer against the real tree before pointing SRC elsewhere.
    check_requires.load_resource_keys()

    empty_src = tmp_path / "src"
    empty_instructions = tmp_path / "instructions"
    empty_instructions.mkdir(parents=True)
    monkeypatch.setattr(check_requires, "SRC", empty_src)
    monkeypatch.setattr(check_requires, "INSTRUCTIONS_DIR", empty_instructions)

    code = check_requires.main()
    out, err = capsys.readouterr()

    assert code == 2
    assert out == ""
    assert "matched nothing" in err
    assert f"{empty_src / 'claude_all'}/**/claude-all.json" in err
    assert f"{empty_instructions}/*/claude_md.md" in err


def test_main_genuine_failure_exits_one(monkeypatch, tmp_path: Path, capsys) -> None:
    """A genuine finding still makes main() exit 1 with the findings message."""
    known = check_requires.load_resource_keys()
    target = next(iter(known))
    name = target.split("/", 1)[1]

    bad = tmp_path / "instructions"
    snippet_dir = bad / "undeclared"
    snippet_dir.mkdir(parents=True)
    (snippet_dir / "claude_md.md").write_text(f"Load `{name}`.\n", encoding="utf-8")

    monkeypatch.setattr(check_requires, "INSTRUCTIONS_DIR", bad)

    code = check_requires.main()
    out, err = capsys.readouterr()

    assert code == 1
    assert f"`{name}`" in out
    assert "requires finding(s)" in err
