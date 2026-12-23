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
    assert "`foo-skill`" in findings[0]
    assert "skills/foo-skill" in findings[0]
    assert count == 1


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
    known, _ = check_requires.load_resource_keys()

    findings, count = check_requires.find_undeclared_instruction_refs(known)

    assert findings == []
    assert count > 0


def test_main_success_prints_scanned_line(capsys) -> None:
    """main() prints scanned= summary on clean run and exits 0."""
    # Use the real repo - it has resources, manifests, and snippets
    exit_code = check_requires.main()

    assert exit_code == 0
    captured = capsys.readouterr()
    # scanned= line goes to stderr
    assert "scanned=" in captured.err
    assert "resources=" in captured.err
    assert "manifests=" in captured.err
    assert "snippets=" in captured.err
    # No findings on stdout
    assert captured.out == ""


def test_main_zero_discovery_discover(monkeypatch) -> None:
    """main() exits 2 when discover([]) returns empty."""
    # Monkeypatch discover to return empty list
    import claude_all.cli as cli_module

    def empty_discover(filters):
        return []

    monkeypatch.setattr(cli_module, "discover", empty_discover)

    exit_code = check_requires.main()

    assert exit_code == 2


def test_main_zero_discovery_manifests(monkeypatch) -> None:
    """main() exits 2 when rglob('claude-all.json') matches nothing."""
    import tempfile
    from pathlib import Path

    from claude_all.cli import Item

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        # Create the expected directory structure but no manifests
        (tmp_path / "claude_all").mkdir(parents=True)

        monkeypatch.setattr(check_requires, "SRC", tmp_path)
        monkeypatch.setattr(check_requires, "REPO_ROOT", tmp_path)
        # Also need to monkeypatch INSTRUCTIONS_DIR to avoid finding snippets
        monkeypatch.setattr(check_requires, "INSTRUCTIONS_DIR", tmp_path / "instructions")
        (tmp_path / "instructions").mkdir()

        # discover() finds from real repo; monkeypatch it too
        import claude_all.cli as cli_module

        def fake_discover(filters):
            return [Item(kind="skills", subcategory="test", name="foo", src=tmp_path / "foo.md")]

        monkeypatch.setattr(cli_module, "discover", fake_discover)

        exit_code = check_requires.main()

        assert exit_code == 2


def test_main_zero_discovery_snippets(monkeypatch) -> None:
    """main() exits 2 when glob('*/claude_md.md') matches nothing."""
    import tempfile
    from pathlib import Path

    from claude_all.cli import Item

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        # Create structure with manifests but no instruction snippets
        claude_all_dir = tmp_path / "claude_all"
        claude_all_dir.mkdir(parents=True)
        # Create a manifest
        (claude_all_dir / "claude-all.json").write_text(json.dumps({"requires": []}))

        instructions_dir = tmp_path / "instructions"
        instructions_dir.mkdir(parents=True)
        # No claude_md.md files

        monkeypatch.setattr(check_requires, "SRC", tmp_path)
        monkeypatch.setattr(check_requires, "REPO_ROOT", tmp_path)
        monkeypatch.setattr(check_requires, "INSTRUCTIONS_DIR", instructions_dir)

        # Monkeypatch discover to return at least one resource
        import claude_all.cli as cli_module

        def fake_discover(filters):
            return [Item(kind="skills", subcategory="test", name="foo", src=tmp_path / "foo.md")]

        monkeypatch.setattr(cli_module, "discover", fake_discover)

        exit_code = check_requires.main()

        assert exit_code == 2


def test_main_genuine_failure_exits_1(capsys, monkeypatch) -> None:
    """main() exits 1 with findings when there are dangling requires."""
    import tempfile
    from pathlib import Path

    from claude_all.cli import Item

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        # Create structure with a manifest that has a dangling require
        claude_all_dir = tmp_path / "claude_all"
        claude_all_dir.mkdir(parents=True)
        (claude_all_dir / "claude-all.json").write_text(
            json.dumps({"requires": ["skills/nonexistent"]})
        )

        instructions_dir = tmp_path / "instructions"
        instructions_dir.mkdir(parents=True)
        # Create a snippet to avoid zero-discovery on snippets
        snippet_dir = instructions_dir / "demo"
        snippet_dir.mkdir()
        (snippet_dir / "claude_md.md").write_text("Hello\n")
        (snippet_dir / "claude-all.json").write_text(json.dumps({"requires": []}))

        monkeypatch.setattr(check_requires, "SRC", tmp_path)
        monkeypatch.setattr(check_requires, "REPO_ROOT", tmp_path)
        monkeypatch.setattr(check_requires, "INSTRUCTIONS_DIR", instructions_dir)

        # Monkeypatch discover to return the skills that exist
        import claude_all.cli as cli_module

        def fake_discover(filters):
            return [
                Item(kind="skills", subcategory="test", name="foo", src=tmp_path / "foo.md"),
                Item(kind="skills", subcategory="test", name="bar", src=tmp_path / "bar.md"),
            ]

        monkeypatch.setattr(cli_module, "discover", fake_discover)

        exit_code = check_requires.main()

        assert exit_code == 1
        captured = capsys.readouterr()
        assert "requires 'skills/nonexistent'" in captured.out
        assert "finding(s)" in captured.err
