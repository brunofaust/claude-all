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
        assert result["findings"] == []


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

    def _setup_test_repo(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
        """Create a minimal test repo structure under tmp_path and monkeypatch ROOT."""
        test_dir = tmp_path / "test_repo"
        test_dir.mkdir()
        # Create minimal vendored.json
        (test_dir / "vendored.json").write_text('{"vendored": []}')
        # Create minimal README.md
        (test_dir / "README.md").write_text("# README\n\nNo links here.")
        # Create src/claude_all for discover import
        src_dir = test_dir / "src" / "claude_all"
        src_dir.mkdir(parents=True)
        (src_dir / "__init__.py").write_text("")
        (src_dir / "cli.py").write_text("""
from dataclasses import dataclass
from pathlib import Path

@dataclass
class Item:
    kind: str
    subcategory: str
    name: str
    src: Path
    selected: bool = False
    installed: bool = False

def discover(filters):
    return []
""")
        # Monkeypatch ROOT in check_md_links
        import check_md_links

        monkeypatch.setattr(check_md_links, "ROOT", test_dir)
        # Add test src to path for discover import (parent of claude_all package)
        import sys

        sys.path.insert(0, str(test_dir / "src"))
        return test_dir

    def test_json_clean_tree(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
        """--json on a clean tree emits pass=true with counts and empty findings."""
        import check_md_links

        test_dir = self._setup_test_repo(tmp_path, monkeypatch)
        test_file = test_dir / "clean.md"
        test_file.write_text("[self](clean.md)")
        monkeypatch.setattr(check_md_links, "tracked_markdown", lambda: [test_file])
        # Mock check_readme_coverage to return no findings (avoids real discover import)
        monkeypatch.setattr(
            check_md_links,
            "check_readme_coverage",
            lambda: {"findings": [], "counts": {"resources_checked": 0}, "unlinked_resources": []},
        )

        import json
        import sys
        from io import StringIO

        # Capture stdout/stderr
        old_stdout = sys.stdout
        old_stderr = sys.stderr
        sys.stdout = StringIO()
        sys.stderr = StringIO()
        try:
            sys.argv = ["check_md_links.py", "--json"]
            exit_code = check_md_links.main()
            stdout = sys.stdout.getvalue()
            stderr = sys.stderr.getvalue()
        finally:
            sys.stdout = old_stdout
            sys.stderr = old_stderr

        assert exit_code == 0
        assert stderr == ""  # No diagnostics on stderr in JSON mode on success
        data = json.loads(stdout)
        assert data["pass"] is True
        assert data["counts"]["files_scanned"] == 1
        assert data["counts"]["links_examined"] == 1
        assert data["counts"]["files_skipped_vendored"] == 0
        assert data["counts"]["resources_checked"] == 0
        assert data["broken_links"] == []
        assert data["unlinked_resources"] == []

    def test_json_broken_link(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
        """--json with a broken link emits pass=false with broken_links details."""
        import check_md_links

        test_dir = self._setup_test_repo(tmp_path, monkeypatch)
        test_file = test_dir / "broken.md"
        test_file.write_text("[broken](nonexistent.md)")
        monkeypatch.setattr(check_md_links, "tracked_markdown", lambda: [test_file])
        # Mock check_readme_coverage to return no findings (avoids real discover import)
        monkeypatch.setattr(
            check_md_links,
            "check_readme_coverage",
            lambda: {"findings": [], "counts": {"resources_checked": 0}, "unlinked_resources": []},
        )

        import json
        import sys
        from io import StringIO

        old_stdout = sys.stdout
        old_stderr = sys.stderr
        sys.stdout = StringIO()
        sys.stderr = StringIO()
        try:
            sys.argv = ["check_md_links.py", "--json"]
            exit_code = check_md_links.main()
            stdout = sys.stdout.getvalue()
            stderr = sys.stderr.getvalue()
        finally:
            sys.stdout = old_stdout
            sys.stderr = old_stderr

        assert exit_code == 1
        assert stderr == ""  # No count line on stderr in JSON mode
        data = json.loads(stdout)
        assert data["pass"] is False
        assert len(data["broken_links"]) == 1
        bl = data["broken_links"][0]
        assert bl["file"] == "broken.md"
        assert bl["target"] == "nonexistent.md"
        assert bl["resolved_path"].endswith("nonexistent.md")
        assert data["unlinked_resources"] == []

    def test_json_unlinked_resource(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
        """--json with an unlinked resource emits pass=false with unlinked_resources details."""
        import check_md_links

        self._setup_test_repo(tmp_path, monkeypatch)

        import json
        import sys
        from io import StringIO

        # Mock tracked_markdown to return empty list (no markdown files to check)
        monkeypatch.setattr(check_md_links, "tracked_markdown", lambda: [])
        # Mock check_readme_coverage to return an unlinked resource
        monkeypatch.setattr(
            check_md_links,
            "check_readme_coverage",
            lambda: {
                "findings": [
                    "README.md: undocumented -> skills/test-skill "
                    "(add a row linking unlinked_skill/SKILL.md)"
                ],
                "counts": {"resources_checked": 1},
                "unlinked_resources": [
                    {"path": "unlinked_skill/SKILL.md", "kind": "skills", "name": "test-skill"}
                ],
            },
        )

        old_stdout = sys.stdout
        old_stderr = sys.stderr
        sys.stdout = StringIO()
        sys.stderr = StringIO()
        try:
            sys.argv = ["check_md_links.py", "--json"]
            exit_code = check_md_links.main()
            stdout = sys.stdout.getvalue()
            stderr = sys.stderr.getvalue()
        finally:
            sys.stdout = old_stdout
            sys.stderr = old_stderr

        assert exit_code == 1
        assert stderr == ""  # No count line on stderr in JSON mode
        data = json.loads(stdout)
        assert data["pass"] is False
        assert len(data["unlinked_resources"]) == 1
        ur = data["unlinked_resources"][0]
        assert ur["path"] == "unlinked_skill/SKILL.md"
        assert ur["kind"] == "skills"
        assert ur["name"] == "test-skill"
        assert data["broken_links"] == []
        assert data["counts"]["resources_checked"] == 1

    def test_default_output_unchanged(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture
    ) -> None:
        """Default (non-JSON) output and exit codes are unchanged."""
        import check_md_links

        test_dir = self._setup_test_repo(tmp_path, monkeypatch)
        test_file = test_dir / "broken.md"
        test_file.write_text("[broken](nonexistent.md)")
        monkeypatch.setattr(check_md_links, "tracked_markdown", lambda: [test_file])
        # Mock check_readme_coverage to return no findings (avoids real discover import)
        monkeypatch.setattr(
            check_md_links,
            "check_readme_coverage",
            lambda: {"findings": [], "counts": {"resources_checked": 0}, "unlinked_resources": []},
        )

        import sys

        sys.argv = ["check_md_links.py"]
        exit_code = check_md_links.main()
        captured = capsys.readouterr()

        assert exit_code == 1
        assert "broken.md:1: broken-link -> nonexistent.md" in captured.out
        assert "1 finding(s)." in captured.err
