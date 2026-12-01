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
import types
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from check_md_links import (
    CODE_SPAN,
    LINK,
    check_links,
    check_readme_coverage,
    is_vendored,
    main,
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
        assert check_links(registry=[]) == (
            [],
            {
                "markdown_files_scanned": 0,
                "links_resolved": 0,
                "files_skipped_vendored": 0,
            },
        )

    def test_check_links_returns_structured_records(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        # check_links now returns (records, counts) instead of formatted strings.
        md = tmp_path / "doc.md"
        md.write_text("see [missing](nope.md) for details\n")
        monkeypatch.setattr("check_md_links.tracked_markdown", lambda: [md])
        monkeypatch.setattr("check_md_links.ROOT", tmp_path)
        records, counts = check_links(registry=[])
        assert counts == {
            "markdown_files_scanned": 1,
            "links_resolved": 1,
            "files_skipped_vendored": 0,
        }
        assert len(records) == 1
        assert records[0]["file"] == "doc.md"
        assert records[0]["line"] == 1
        assert records[0]["link_target"] == "nope.md"
        assert records[0]["resolved_path"] == str((md.parent / "nope.md").resolve())

    def test_check_links_counts_vendored_skips(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        md = tmp_path / "doc.md"
        md.write_text("see [missing](nope.md) for details\n")
        monkeypatch.setattr("check_md_links.tracked_markdown", lambda: [md])
        monkeypatch.setattr("check_md_links.ROOT", tmp_path)
        registry = [{"path": ".", "vendor_mode": "dir"}]
        records, counts = check_links(registry=registry)
        assert records == []
        assert counts == {
            "markdown_files_scanned": 0,
            "links_resolved": 0,
            "files_skipped_vendored": 1,
        }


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


class TestCheckReadmeCoverageRecords:
    def test_returns_structured_records_and_count(self, monkeypatch: pytest.MonkeyPatch) -> None:
        # check_readme_coverage returns (records, count); each record has path/kind/name.
        class FakeItem:
            kind = "skills"
            name = "fake-skill"
            src = ROOT / "src/claude_all/skills/generic/fake-skill/SKILL.md"

        fake_cli = types.SimpleNamespace(discover=lambda filters: [FakeItem()])
        monkeypatch.setitem(sys.modules, "claude_all.cli", fake_cli)

        records, resources_checked = check_readme_coverage()
        assert resources_checked == 1
        assert len(records) == 1
        assert records[0]["path"] == "src/claude_all/skills/generic/fake-skill/SKILL.md"
        assert records[0]["kind"] == "skills"
        assert records[0]["name"] == "fake-skill"


class TestJsonMode:
    def _run_json(
        self, monkeypatch, broken_links, unlinked_resources, link_counts, resources_checked
    ):
        monkeypatch.setattr(
            "check_md_links.check_links",
            lambda registry: (broken_links, link_counts),
        )
        monkeypatch.setattr(
            "check_md_links.check_readme_coverage",
            lambda: (unlinked_resources, resources_checked),
        )
        code = main(["--json"])
        return code

    def test_json_clean_tree(self, monkeypatch: pytest.MonkeyPatch, capsys) -> None:
        code = self._run_json(
            monkeypatch,
            broken_links=[],
            unlinked_resources=[],
            link_counts={
                "markdown_files_scanned": 3,
                "links_resolved": 10,
                "files_skipped_vendored": 1,
            },
            resources_checked=5,
        )
        assert code == 0
        captured = capsys.readouterr()
        assert captured.err == ""
        data = json.loads(captured.out)
        assert data == {
            "passed": True,
            "counts": {
                "markdown_files_scanned": 3,
                "links_resolved": 10,
                "resources_checked": 5,
                "files_skipped_vendored": 1,
            },
            "broken_links": [],
            "unlinked_resources": [],
        }

    def test_json_broken_link(self, monkeypatch: pytest.MonkeyPatch, capsys) -> None:
        broken = [
            {
                "file": "src/foo/bar.md",
                "line": 7,
                "link_target": "nope.md",
                "resolved_path": "/abs/repo/src/foo/nope.md",
            }
        ]
        code = self._run_json(
            monkeypatch,
            broken_links=broken,
            unlinked_resources=[],
            link_counts={
                "markdown_files_scanned": 3,
                "links_resolved": 10,
                "files_skipped_vendored": 1,
            },
            resources_checked=5,
        )
        assert code == 1
        captured = capsys.readouterr()
        assert captured.err == ""
        data = json.loads(captured.out)
        assert data == {
            "passed": False,
            "counts": {
                "markdown_files_scanned": 3,
                "links_resolved": 10,
                "resources_checked": 5,
                "files_skipped_vendored": 1,
            },
            "broken_links": broken,
            "unlinked_resources": [],
        }

    def test_json_unlinked_resource(self, monkeypatch: pytest.MonkeyPatch, capsys) -> None:
        unlinked = [
            {
                "path": "src/claude_all/skills/generic/fake-skill/SKILL.md",
                "kind": "skills",
                "name": "fake-skill",
            }
        ]
        code = self._run_json(
            monkeypatch,
            broken_links=[],
            unlinked_resources=unlinked,
            link_counts={
                "markdown_files_scanned": 3,
                "links_resolved": 10,
                "files_skipped_vendored": 1,
            },
            resources_checked=5,
        )
        assert code == 1
        captured = capsys.readouterr()
        assert captured.err == ""
        data = json.loads(captured.out)
        assert data == {
            "passed": False,
            "counts": {
                "markdown_files_scanned": 3,
                "links_resolved": 10,
                "resources_checked": 5,
                "files_skipped_vendored": 1,
            },
            "broken_links": [],
            "unlinked_resources": unlinked,
        }

    def test_json_stdout_only_no_stderr_diagnostics(
        self, monkeypatch: pytest.MonkeyPatch, capsys
    ) -> None:
        # Diagnostics (if any) go to stderr; --json emits only JSON on stdout.
        self._run_json(
            monkeypatch,
            broken_links=[],
            unlinked_resources=[],
            link_counts={
                "markdown_files_scanned": 0,
                "links_resolved": 0,
                "files_skipped_vendored": 0,
            },
            resources_checked=0,
        )
        captured = capsys.readouterr()
        assert captured.err == ""
        json.loads(captured.out)  # must be valid JSON

    def test_default_output_unaffected(self, monkeypatch: pytest.MonkeyPatch, capsys) -> None:
        # Without --json, human output and exit codes are unchanged.
        monkeypatch.setattr(
            "check_md_links.check_links",
            lambda registry: (
                [
                    {
                        "file": "src/foo/bar.md",
                        "line": 7,
                        "link_target": "nope.md",
                        "resolved_path": "/abs/repo/src/foo/nope.md",
                    }
                ],
                {
                    "markdown_files_scanned": 1,
                    "links_resolved": 1,
                    "files_skipped_vendored": 0,
                },
            ),
        )
        monkeypatch.setattr(
            "check_md_links.check_readme_coverage",
            lambda: (
                [
                    {
                        "path": "src/claude_all/skills/generic/fake-skill/SKILL.md",
                        "kind": "skills",
                        "name": "fake-skill",
                    }
                ],
                1,
            ),
        )
        code = main([])
        assert code == 1
        captured = capsys.readouterr()
        assert captured.out == (
            "src/foo/bar.md:7: broken-link -> nope.md\n"
            "README.md: undocumented -> skills/fake-skill "
            "(add a row linking src/claude_all/skills/generic/fake-skill/SKILL.md)\n"
        )
        assert captured.err == "\n2 finding(s).\n"
