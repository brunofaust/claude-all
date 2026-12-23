"""Tests for the markdown link + README-coverage gate.

The gate exists because four cross-skill links shipped broken — one in an
already-merged PR. So the tests that matter are the ones proving it BITES: a
check that can only ever report "clean" is the vacuous pass this repo keeps
hunting. Every positive case is paired with the no-false-positive case that
made the first version of this checker report 18 findings, all of them wrong.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from check_md_links import (
    CODE_SPAN,
    LINK,
    check_links,
    is_vendored,
    strip_code_blocks,
)
from vendor_sync import clone_upstream

ROOT = Path(__file__).resolve().parent.parent


def test_vendor_clone_supports_pinned_commit_refs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    commit = "4ec6f84b61cd3c931046c3e6e398f3ae7de372f7"
    destination = tmp_path / "upstream"
    calls: list[tuple[list[str], Path | None]] = []

    def record_git(args: list[str], cwd: Path | None = None) -> str:
        calls.append((args, cwd))
        return commit if args == ["rev-parse", "HEAD"] else ""

    monkeypatch.setattr("vendor_sync.run_git", record_git)

    assert clone_upstream("https://example.com/myorg/myapp", commit, destination) == commit
    assert calls == [
        (
            [
                "clone",
                "--filter=blob:none",
                "--no-checkout",
                "https://example.com/myorg/myapp",
                str(destination),
            ],
            None,
        ),
        (["fetch", "--depth", "1", "origin", commit], destination),
        (["checkout", "--detach", "FETCH_HEAD"], destination),
        (["rev-parse", "HEAD"], destination),
    ]


def targets(line: str) -> list[str]:
    """Link targets a line actually offers, after inline code is discounted."""
    return LINK.findall(CODE_SPAN.sub("", line))


class TestLinkExtraction:
    def test_plain_link_is_found(self) -> None:
        assert targets("see [the audit](references/audit.md) first") == ["references/audit.md"]

    def test_code_labelled_link_keeps_its_target(self) -> None:
        # The README's generated rows look like [`name`](path) — stripping the
        # code span must not take the link with it.
        assert targets("| [`code-quality`](src/a/b.md) | x |") == ["src/a/b.md"]

    def test_bold_labelled_link_keeps_its_target(self) -> None:
        assert targets("| [**frontend**](src/a/b.md) |") == ["src/a/b.md"]

    def test_inline_code_generic_is_not_a_link(self) -> None:
        # `def first[T](...)` reads as [T](...) — 3 of the original false positives.
        assert targets("| PEP 695 | `def first[T](...)` |") == []

    def test_image_is_not_a_link(self) -> None:
        assert targets("![shield](https://img.example.com/b.svg)") == []


class TestStripCodeBlocks:
    def test_fenced_content_is_dropped(self) -> None:
        text = "intro\n```python\n[a](nope.md)\n```\n[b](yes.md)\n"
        kept = [line for _, line in strip_code_blocks(text)]
        assert "[a](nope.md)" not in kept
        assert "[b](yes.md)" in kept

    def test_line_numbers_survive_the_fence(self) -> None:
        # A finding is useless if it points at the wrong line.
        text = "one\n```\nfenced\n```\n[b](yes.md)\n"
        assert (5, "[b](yes.md)") in strip_code_blocks(text)

    def test_tilde_fence_is_honoured(self) -> None:
        text = "~~~\n[a](nope.md)\n~~~\n"
        assert [line for _, line in strip_code_blocks(text)] == []


class TestIsVendored:
    def test_dir_mode_exempts_the_whole_tree(self) -> None:
        registry = [{"path": "src/x/skill", "vendor_mode": "dir"}]
        root = Path(is_vendored.__globals__["ROOT"])
        assert is_vendored(root / "src/x/skill/AGENTS.md", registry)

    def test_local_only_file_stays_checked(self) -> None:
        # ATTRIBUTION.md sits inside a vendored dir but is OURS — a broken link
        # in it is our bug, so the exemption must not swallow it.
        registry = [
            {
                "path": "src/x/skill",
                "vendor_mode": "dir",
                "local_only": ["ATTRIBUTION.md"],
            }
        ]
        root = Path(is_vendored.__globals__["ROOT"])
        assert not is_vendored(root / "src/x/skill/ATTRIBUTION.md", registry)

    def test_files_mode_exempts_only_listed_files(self) -> None:
        registry = [{"path": "src/x/skill", "files": ["SKILL.md"]}]
        root = Path(is_vendored.__globals__["ROOT"])
        assert is_vendored(root / "src/x/skill/SKILL.md", registry)
        assert not is_vendored(root / "src/x/skill/OTHER.md", registry)

    def test_unrelated_path_is_never_exempt(self) -> None:
        registry = [{"path": "src/x/skill", "vendor_mode": "dir"}]
        root = Path(is_vendored.__globals__["ROOT"])
        assert not is_vendored(root / "README.md", registry)


class TestCheckLinks:
    def test_tracked_file_missing_from_disk_is_skipped(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        # tracked-but-deleted file must be skipped, not crash read_text()
        missing = tmp_path / "GONE.md"
        monkeypatch.setattr("check_md_links.tracked_markdown", lambda: [missing])
        result = check_links(registry=[])
        assert result["broken_links"] == []
        assert result["files_scanned"] == 0
        assert result["links_examined"] == 0
        assert result["vendored_skipped"] == 0


def test_non_vendored_routes_use_discoverable_skill_names() -> None:
    """Local routing prose names active Claude skills, not retired aliases."""
    registry = json.loads((ROOT / "vendored.json").read_text(encoding="utf-8"))["vendored"]
    retired_names = {"react-correctness", "react-testing", "web-security"}
    canonical_aliases: dict[str, str] = {}
    for entry in registry:
        if entry.get("kind") != "skill" or entry.get("vendor_mode") != "dir":
            continue
        skill_path = ROOT / entry["path"] / "SKILL.md"
        frontmatter_name = next(
            line.removeprefix("name:").strip()
            for line in skill_path.read_text(encoding="utf-8").splitlines()
            if line.startswith("name:")
        )
        directory_name = Path(entry["path"]).name
        if directory_name != frontmatter_name:
            canonical_aliases[directory_name] = frontmatter_name

    stale_names = retired_names | canonical_aliases.keys()
    findings: list[str] = []
    for path in sorted((ROOT / "src" / "claude_all").rglob("*.md")):
        if is_vendored(path, registry):
            continue
        text = path.read_text(encoding="utf-8")
        for stale_name in sorted(stale_names):
            if f"`{stale_name}`" in text:
                findings.append(f"{path.relative_to(ROOT)} routes to `{stale_name}`")

    assert findings == []


def test_readme_uses_vendored_skill_frontmatter_names() -> None:
    """README labels match the Claude frontmatter names users can invoke."""
    registry = json.loads((ROOT / "vendored.json").read_text(encoding="utf-8"))["vendored"]
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    findings: list[str] = []
    for entry in registry:
        if entry.get("kind") != "skill" or entry.get("vendor_mode") != "dir":
            continue
        skill_path = ROOT / entry["path"] / "SKILL.md"
        frontmatter_name = next(
            line.removeprefix("name:").strip()
            for line in skill_path.read_text(encoding="utf-8").splitlines()
            if line.startswith("name:")
        )
        if f"[{frontmatter_name}]({entry['path']}/SKILL.md)" not in readme:
            findings.append(frontmatter_name)

    assert findings == []


def test_vendored_local_only_entries_exist() -> None:
    """The vendoring registry does not promise sidecars that are absent on disk."""
    registry = json.loads((ROOT / "vendored.json").read_text(encoding="utf-8"))["vendored"]
    missing = [
        f"{entry['id']}:{relative_path}"
        for entry in registry
        for relative_path in entry.get("local_only", [])
        if not (ROOT / entry["path"] / relative_path).exists()
    ]

    assert missing == []


def test_claude_hook_examples_use_timeout_seconds() -> None:
    """Authored Claude settings examples do not encode millisecond-scale values."""
    timeout_field = re.compile(r'"timeout"\s*:\s*(\d+)')
    findings: list[str] = []
    for path in sorted((ROOT / "src" / "claude_all").rglob("*.md")):
        for value in timeout_field.findall(path.read_text(encoding="utf-8")):
            if int(value) > 600:
                findings.append(f"{path.relative_to(ROOT)}: timeout={value}")

    assert findings == []


class TestJsonOutput:
    """Tests for the --json output mode."""

    def _make_fake_item(self, kind: str, subcategory: str, name: str, src: Path):
        """Create a fake Item-like object for testing."""
        from dataclasses import dataclass

        @dataclass
        class FakeItem:
            kind: str
            subcategory: str
            name: str
            src: Path

        return FakeItem(kind, subcategory, name, src)

    def test_json_clean_tree(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """--json on a clean tree emits valid JSON with pass=true and no findings."""
        # Create a minimal clean repo structure
        (tmp_path / "README.md").write_text("# Test\n\n[skill](skills/test/SKILL.md)\n")
        (tmp_path / "skills" / "test").mkdir(parents=True)
        (tmp_path / "skills" / "test" / "SKILL.md").write_text("---\nname: test\n---\n")
        (tmp_path / "vendored.json").write_text('{"vendored": []}')
        monkeypatch.chdir(tmp_path)
        # Add project src to path BEFORE importing check_md_links
        monkeypatch.syspath_prepend(str(ROOT / "src"))
        monkeypatch.setattr("check_md_links.ROOT", tmp_path)
        # Mock tracked_markdown to return our test files
        monkeypatch.setattr(
            "check_md_links.tracked_markdown",
            lambda: [tmp_path / "README.md", tmp_path / "skills" / "test" / "SKILL.md"],
        )
        # Mock discover to return only our test skill, which IS linked in README
        test_skill = self._make_fake_item(
            "skills", "test", "test", tmp_path / "skills" / "test" / "SKILL.md"
        )
        monkeypatch.setattr("claude_all.cli.discover", lambda _: [test_skill])
        # Enable JSON mode
        monkeypatch.setattr("sys.argv", ["check_md_links.py", "--json"])

        import io
        import sys

        from check_md_links import main

        old_stdout = sys.stdout
        sys.stdout = io.StringIO()
        try:
            exit_code = main()
            output = sys.stdout.getvalue()
        finally:
            sys.stdout = old_stdout

        assert exit_code == 0
        data = json.loads(output)
        assert data["pass"] is True
        assert data["broken_links"] == []
        assert data["unlinked_resources"] == []
        assert "files_scanned" in data
        assert "links_examined" in data
        assert "resources_checked" in data
        assert "vendored_skipped" in data

    def test_json_with_broken_link(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """--json with a broken link emits pass=false and includes the broken link details."""
        (tmp_path / "README.md").write_text("# Test\n")
        (tmp_path / "test.md").write_text("See [broken](does_not_exist.md)\n")
        (tmp_path / "vendored.json").write_text('{"vendored": []}')
        monkeypatch.chdir(tmp_path)
        monkeypatch.syspath_prepend(str(ROOT / "src"))
        monkeypatch.setattr("check_md_links.ROOT", tmp_path)
        monkeypatch.setattr(
            "check_md_links.tracked_markdown",
            lambda: [tmp_path / "README.md", tmp_path / "test.md"],
        )
        # Mock discover to return empty (no resources to check)
        monkeypatch.setattr("claude_all.cli.discover", lambda _: [])
        # Enable JSON mode
        monkeypatch.setattr("sys.argv", ["check_md_links.py", "--json"])

        import io
        import sys

        from check_md_links import main

        old_stdout = sys.stdout
        sys.stdout = io.StringIO()
        try:
            exit_code = main()
            output = sys.stdout.getvalue()
        finally:
            sys.stdout = old_stdout

        assert exit_code == 1
        data = json.loads(output)
        assert data["pass"] is False
        assert len(data["broken_links"]) == 1
        bl = data["broken_links"][0]
        assert bl["file"] == "test.md"
        assert bl["line_number"] == 1
        assert bl["raw_target"] == "does_not_exist.md"
        assert "does_not_exist.md" in bl["resolved_path"]
        assert data["unlinked_resources"] == []

    def test_json_with_unlinked_resource(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """--json with an unlinked resource emits pass=false and includes the resource path."""
        (tmp_path / "README.md").write_text("# Test\n")
        (tmp_path / "skills" / "test").mkdir(parents=True)
        (tmp_path / "skills" / "test" / "SKILL.md").write_text("---\nname: test-skill\n---\n")
        (tmp_path / "vendored.json").write_text('{"vendored": []}')
        monkeypatch.chdir(tmp_path)
        monkeypatch.syspath_prepend(str(ROOT / "src"))
        monkeypatch.setattr("check_md_links.ROOT", tmp_path)
        monkeypatch.setattr(
            "check_md_links.tracked_markdown",
            lambda: [tmp_path / "README.md", tmp_path / "skills" / "test" / "SKILL.md"],
        )
        # Mock discover to return our test skill, which is NOT linked in README
        test_skill = self._make_fake_item(
            "skills", "test", "test-skill", tmp_path / "skills" / "test" / "SKILL.md"
        )
        monkeypatch.setattr("claude_all.cli.discover", lambda _: [test_skill])
        # Enable JSON mode
        monkeypatch.setattr("sys.argv", ["check_md_links.py", "--json"])

        import io
        import sys

        from check_md_links import main

        old_stdout = sys.stdout
        sys.stdout = io.StringIO()
        try:
            exit_code = main()
            output = sys.stdout.getvalue()
        finally:
            sys.stdout = old_stdout

        assert exit_code == 1
        data = json.loads(output)
        assert data["pass"] is False
        assert data["broken_links"] == []
        assert len(data["unlinked_resources"]) == 1
        assert data["unlinked_resources"][0]["path"] == "skills/test/SKILL.md"

    def test_default_output_unchanged(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Default (non-JSON) output is byte-identical to before."""
        (tmp_path / "README.md").write_text("# Test\n\n[skill](skills/test/SKILL.md)\n")
        (tmp_path / "skills" / "test").mkdir(parents=True)
        (tmp_path / "skills" / "test" / "SKILL.md").write_text("---\nname: test\n---\n")
        (tmp_path / "vendored.json").write_text('{"vendored": []}')
        monkeypatch.chdir(tmp_path)
        monkeypatch.syspath_prepend(str(ROOT / "src"))
        monkeypatch.setattr("check_md_links.ROOT", tmp_path)
        monkeypatch.setattr(
            "check_md_links.tracked_markdown",
            lambda: [tmp_path / "README.md", tmp_path / "skills" / "test" / "SKILL.md"],
        )
        # Mock discover to return only our test skill, which IS linked in README
        test_skill = self._make_fake_item(
            "skills", "test", "test", tmp_path / "skills" / "test" / "SKILL.md"
        )
        monkeypatch.setattr("claude_all.cli.discover", lambda _: [test_skill])
        # Default mode (no --json)
        monkeypatch.setattr("sys.argv", ["check_md_links.py"])

        import io
        import sys

        from check_md_links import main

        old_stdout = sys.stdout
        old_stderr = sys.stderr
        sys.stdout = io.StringIO()
        sys.stderr = io.StringIO()
        try:
            exit_code = main()
            stdout_output = sys.stdout.getvalue()
            stderr_output = sys.stderr.getvalue()
        finally:
            sys.stdout = old_stdout
            sys.stderr = old_stderr

        assert exit_code == 0
        assert stdout_output == ""
        assert stderr_output == ""

    def test_human_output_with_broken_link(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Human output format for broken links matches original."""
        (tmp_path / "README.md").write_text("# Test\n")
        (tmp_path / "test.md").write_text("See [broken](does_not_exist.md)\n")
        (tmp_path / "vendored.json").write_text('{"vendored": []}')
        monkeypatch.chdir(tmp_path)
        monkeypatch.syspath_prepend(str(ROOT / "src"))
        monkeypatch.setattr("check_md_links.ROOT", tmp_path)
        monkeypatch.setattr(
            "check_md_links.tracked_markdown",
            lambda: [tmp_path / "README.md", tmp_path / "test.md"],
        )
        monkeypatch.setattr("claude_all.cli.discover", lambda _: [])
        monkeypatch.setattr("sys.argv", ["check_md_links.py"])

        import io
        import sys

        from check_md_links import main

        old_stdout = sys.stdout
        old_stderr = sys.stderr
        sys.stdout = io.StringIO()
        sys.stderr = io.StringIO()
        try:
            exit_code = main()
            stdout_output = sys.stdout.getvalue()
            stderr_output = sys.stderr.getvalue()
        finally:
            sys.stdout = old_stdout
            sys.stderr = old_stderr

        assert exit_code == 1
        assert "test.md:1: broken-link -> does_not_exist.md" in stdout_output
        assert "1 finding(s)." in stderr_output

    def test_human_output_with_unlinked_resource(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Human output format for unlinked resources matches original (kind/name/path)."""
        (tmp_path / "README.md").write_text("# Test\n")
        (tmp_path / "skills" / "test").mkdir(parents=True)
        (tmp_path / "skills" / "test" / "SKILL.md").write_text("---\nname: test-skill\n---\n")
        (tmp_path / "vendored.json").write_text('{"vendored": []}')
        monkeypatch.chdir(tmp_path)
        monkeypatch.syspath_prepend(str(ROOT / "src"))
        monkeypatch.setattr("check_md_links.ROOT", tmp_path)
        monkeypatch.setattr(
            "check_md_links.tracked_markdown",
            lambda: [tmp_path / "README.md", tmp_path / "skills" / "test" / "SKILL.md"],
        )
        test_skill = self._make_fake_item(
            "skills", "test", "test-skill", tmp_path / "skills" / "test" / "SKILL.md"
        )
        monkeypatch.setattr("claude_all.cli.discover", lambda _: [test_skill])
        monkeypatch.setattr("sys.argv", ["check_md_links.py"])

        import io
        import sys

        from check_md_links import main

        old_stdout = sys.stdout
        old_stderr = sys.stderr
        sys.stdout = io.StringIO()
        sys.stderr = io.StringIO()
        try:
            exit_code = main()
            stdout_output = sys.stdout.getvalue()
            stderr_output = sys.stderr.getvalue()
        finally:
            sys.stdout = old_stdout
            sys.stderr = old_stderr

        assert exit_code == 1
        assert (
            "README.md: undocumented -> skills/test-skill (add a row linking skills/test/SKILL.md)"
            in stdout_output
        )
        assert "1 finding(s)." in stderr_output

    def test_exit_codes_identical_both_modes_broken_link(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Exit codes are identical in JSON and human mode for broken link."""
        (tmp_path / "README.md").write_text("# Test\n")
        (tmp_path / "test.md").write_text("See [broken](does_not_exist.md)\n")
        (tmp_path / "vendored.json").write_text('{"vendored": []}')
        monkeypatch.chdir(tmp_path)
        monkeypatch.syspath_prepend(str(ROOT / "src"))
        monkeypatch.setattr("check_md_links.ROOT", tmp_path)
        monkeypatch.setattr(
            "check_md_links.tracked_markdown",
            lambda: [tmp_path / "README.md", tmp_path / "test.md"],
        )
        monkeypatch.setattr("claude_all.cli.discover", lambda _: [])

        import io
        import sys

        from check_md_links import main

        # Test JSON mode
        monkeypatch.setattr("sys.argv", ["check_md_links.py", "--json"])
        old_stdout = sys.stdout
        sys.stdout = io.StringIO()
        try:
            exit_json = main()
        finally:
            sys.stdout = old_stdout

        # Test human mode
        monkeypatch.setattr("sys.argv", ["check_md_links.py"])
        old_stdout = sys.stdout
        old_stderr = sys.stderr
        sys.stdout = io.StringIO()
        sys.stderr = io.StringIO()
        try:
            exit_human = main()
        finally:
            sys.stdout = old_stdout
            sys.stderr = old_stderr

        assert exit_json == exit_human == 1

    def test_exit_codes_identical_both_modes_unlinked_resource(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Exit codes are identical in JSON and human mode for unlinked resource."""
        (tmp_path / "README.md").write_text("# Test\n")
        (tmp_path / "skills" / "test").mkdir(parents=True)
        (tmp_path / "skills" / "test" / "SKILL.md").write_text("---\nname: test-skill\n---\n")
        (tmp_path / "vendored.json").write_text('{"vendored": []}')
        monkeypatch.chdir(tmp_path)
        monkeypatch.syspath_prepend(str(ROOT / "src"))
        monkeypatch.setattr("check_md_links.ROOT", tmp_path)
        monkeypatch.setattr(
            "check_md_links.tracked_markdown",
            lambda: [tmp_path / "README.md", tmp_path / "skills" / "test" / "SKILL.md"],
        )
        test_skill = self._make_fake_item(
            "skills", "test", "test-skill", tmp_path / "skills" / "test" / "SKILL.md"
        )
        monkeypatch.setattr("claude_all.cli.discover", lambda _: [test_skill])

        import io
        import sys

        from check_md_links import main

        # Test JSON mode
        monkeypatch.setattr("sys.argv", ["check_md_links.py", "--json"])
        old_stdout = sys.stdout
        sys.stdout = io.StringIO()
        try:
            exit_json = main()
        finally:
            sys.stdout = old_stdout

        # Test human mode
        monkeypatch.setattr("sys.argv", ["check_md_links.py"])
        old_stdout = sys.stdout
        old_stderr = sys.stderr
        sys.stdout = io.StringIO()
        sys.stderr = io.StringIO()
        try:
            exit_human = main()
        finally:
            sys.stdout = old_stdout
            sys.stderr = old_stderr

        assert exit_json == exit_human == 1

    def test_exit_codes_identical_both_modes_clean(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Exit codes are identical in JSON and human mode for clean tree."""
        (tmp_path / "README.md").write_text("# Test\n\n[skill](skills/test/SKILL.md)\n")
        (tmp_path / "skills" / "test").mkdir(parents=True)
        (tmp_path / "skills" / "test" / "SKILL.md").write_text("---\nname: test\n---\n")
        (tmp_path / "vendored.json").write_text('{"vendored": []}')
        monkeypatch.chdir(tmp_path)
        monkeypatch.syspath_prepend(str(ROOT / "src"))
        monkeypatch.setattr("check_md_links.ROOT", tmp_path)
        monkeypatch.setattr(
            "check_md_links.tracked_markdown",
            lambda: [tmp_path / "README.md", tmp_path / "skills" / "test" / "SKILL.md"],
        )
        test_skill = self._make_fake_item(
            "skills", "test", "test", tmp_path / "skills" / "test" / "SKILL.md"
        )
        monkeypatch.setattr("claude_all.cli.discover", lambda _: [test_skill])

        import io
        import sys

        from check_md_links import main

        # Test JSON mode
        monkeypatch.setattr("sys.argv", ["check_md_links.py", "--json"])
        old_stdout = sys.stdout
        sys.stdout = io.StringIO()
        try:
            exit_json = main()
        finally:
            sys.stdout = old_stdout

        # Test human mode
        monkeypatch.setattr("sys.argv", ["check_md_links.py"])
        old_stdout = sys.stdout
        old_stderr = sys.stderr
        sys.stdout = io.StringIO()
        sys.stderr = io.StringIO()
        try:
            exit_human = main()
        finally:
            sys.stdout = old_stdout
            sys.stderr = old_stderr

        assert exit_json == exit_human == 0
