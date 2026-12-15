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

import check_md_links
from check_md_links import (
    CODE_SPAN,
    LINK,
    check_links,
    check_readme_coverage,
    collect_coverage_results,
    collect_link_results,
    format_broken_link,
    format_unlinked_resource,
    is_vendored,
    main,
    strip_code_blocks,
)
from vendor_sync import clone_upstream

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from claude_all.cli import Item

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
        assert check_links(registry=[]) == []


def set_up_tree(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, *, readme: str, files: dict[str, str]
) -> None:
    """Point the gate at a synthetic tree: ROOT, tracked files, README, registry."""
    for rel, content in files.items():
        dest = tmp_path / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(content, encoding="utf-8")
    (tmp_path / "vendored.json").write_text(json.dumps({"vendored": []}), encoding="utf-8")
    (tmp_path / "README.md").write_text(readme, encoding="utf-8")
    monkeypatch.setattr(check_md_links, "ROOT", tmp_path)
    monkeypatch.setattr(
        "check_md_links.tracked_markdown",
        lambda: [tmp_path / rel for rel in files],
    )


def fake_discover(items: list[Item]) -> object:
    def discover(_filters: list[str]) -> list[Item]:
        return items

    return discover


class TestLinkCollectors:
    def test_counts_and_broken_detail(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        set_up_tree(
            tmp_path,
            monkeypatch,
            readme="",
            files={
                "docs/a.md": (
                    "[ok](../b.md) [bad](missing.md) [bad2](sub/nope.md#frag)\n"
                    "[web](https://example.com) [anchor](#top) "
                    "[mail](mailto:a@example.com) [abs](/x.md)\n"
                ),
                "b.md": "[back](docs/a.md)\n",
                # Pure anchor: bare target after '#' is empty, uncounted.
                "c.md": "[self](#section) [tel](tel:123)\nplain text\n",
            },
        )
        results = collect_link_results([])
        assert results["counts"] == {
            "markdown_files_scanned": 3,
            "links_checked": 4,
            "links_resolved": 2,
            "files_skipped_vendored": 0,
        }
        assert results["broken_links"] == [
            {
                "file": "docs/a.md",
                "line": 1,
                "target": "missing.md",
                "resolved_path": "docs/missing.md",
            },
            {
                "file": "docs/a.md",
                "line": 1,
                "target": "sub/nope.md#frag",
                "resolved_path": "docs/sub/nope.md",
            },
        ]
        assert [format_broken_link(entry) for entry in results["broken_links"]] == check_links([])

    def test_vendored_skipped_but_local_only_scanned(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        set_up_tree(
            tmp_path,
            monkeypatch,
            readme="",
            files={
                "src/v/SKILL.md": "[bad](missing.md)\n",
                "src/v/ATTRIBUTION.md": "[bad](missing.md)\n[ok](SKILL.md)\n",
                "src/v/GONE.md": "[bad](missing.md)\n",
                "own.md": "[ok](src/v/SKILL.md)\n",
            },
        )
        # The tracked file deleted from disk is GONE.md: remove it after layout.
        (tmp_path / "src/v/GONE.md").unlink()
        registry = [
            {
                "path": "src/v",
                "vendor_mode": "dir",
                "files": ["GONE.md"],
                "local_only": ["ATTRIBUTION.md"],
            }
        ]
        results = collect_link_results(registry)
        assert results["counts"] == {
            "markdown_files_scanned": 2,
            "links_checked": 3,
            "links_resolved": 2,
            "files_skipped_vendored": 2,
        }
        assert results["broken_links"] == [
            {
                "file": "src/v/ATTRIBUTION.md",
                "line": 1,
                "target": "missing.md",
                "resolved_path": "src/v/missing.md",
            }
        ]

    def test_missing_file_skipped_not_scanned(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        missing = tmp_path / "GONE.md"
        monkeypatch.setattr(check_md_links, "ROOT", tmp_path)
        monkeypatch.setattr("check_md_links.tracked_markdown", lambda: [missing])
        results = collect_link_results([])
        assert results["counts"] == {
            "markdown_files_scanned": 0,
            "links_checked": 0,
            "links_resolved": 0,
            "files_skipped_vendored": 0,
        }
        assert results["broken_links"] == []
        assert check_links(registry=[]) == []

    def test_resolved_path_escaping_repo_stays_relative(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        set_up_tree(
            tmp_path,
            monkeypatch,
            readme="",
            files={"docs/a.md": "[out](../../outside.md)\n"},
        )
        results = collect_link_results([])
        assert results["broken_links"] == [
            {
                "file": "docs/a.md",
                "line": 1,
                "target": "../../outside.md",
                "resolved_path": "outside.md",
            }
        ]
        assert not Path(results["broken_links"][0]["resolved_path"]).is_absolute()
        # Neither an absolute local path nor a ../-escaping relative one.
        assert "../" not in results["broken_links"][0]["resolved_path"]
        assert str(tmp_path) not in results["broken_links"][0]["resolved_path"]


class TestCoverageCollector:
    def test_unlinked_resource_entry(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
        linked = tmp_path / "src/a/SKILL.md"
        unlinked = tmp_path / "src/b/SKILL.md"
        for path in (linked, unlinked):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("# x\n", encoding="utf-8")
        (tmp_path / "README.md").write_text("| [a](src/a/SKILL.md) | x |\n", encoding="utf-8")
        monkeypatch.setattr(check_md_links, "ROOT", tmp_path)
        items = [
            Item(kind="skills", subcategory="cat", name="a", src=linked),
            Item(kind="skills", subcategory="cat", name="b", src=unlinked),
        ]
        monkeypatch.setattr("claude_all.cli.discover", fake_discover(items))
        results = collect_coverage_results()
        assert results["counts"] == {"resources_checked": 2}
        assert results["unlinked_resources"] == [
            {"path": "src/b/SKILL.md", "kind": "skills", "name": "b"}
        ]
        assert [
            format_unlinked_resource(entry) for entry in results["unlinked_resources"]
        ] == check_readme_coverage()


class TestJsonMain:
    def _setup(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        *,
        readme: str,
        files: dict[str, str],
        items: list[Item],
    ) -> None:
        set_up_tree(tmp_path, monkeypatch, readme=readme, files=files)
        monkeypatch.setattr("claude_all.cli.discover", fake_discover(items))

    def test_json_clean_tree(
        self,
        monkeypatch: pytest.MonkeyPatch,
        tmp_path: Path,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        src = tmp_path / "src/a/SKILL.md"
        self._setup(
            tmp_path,
            monkeypatch,
            readme="| [a](src/a/SKILL.md) | x |\n",
            files={
                "src/a/SKILL.md": "# A\n[readme](../../README.md)\n",
                "README.md": "",
            },
            items=[Item(kind="skills", subcategory="cat", name="a", src=src)],
        )
        code = main(["--json"])
        captured = capsys.readouterr()
        assert code == 0
        assert captured.err == ""
        assert json.loads(captured.out) == {
            "pass": True,
            "counts": {
                "markdown_files_scanned": 2,
                "links_checked": 2,
                "links_resolved": 2,
                "resources_checked": 1,
                "files_skipped_vendored": 0,
            },
            "broken_links": [],
            "unlinked_resources": [],
        }

    def test_json_broken_link(
        self,
        monkeypatch: pytest.MonkeyPatch,
        tmp_path: Path,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        self._setup(
            tmp_path,
            monkeypatch,
            readme="",
            files={"docs/a.md": "one\n[bad](missing.md)\n", "README.md": ""},
            items=[],
        )
        code = main(["--json"])
        captured = capsys.readouterr()
        assert code == 1
        assert captured.err == "\n1 finding(s).\n"
        payload = json.loads(captured.out)
        assert payload == {
            "pass": False,
            "counts": {
                "markdown_files_scanned": 2,
                "links_checked": 1,
                "links_resolved": 0,
                "resources_checked": 0,
                "files_skipped_vendored": 0,
            },
            "broken_links": [
                {
                    "file": "docs/a.md",
                    "line": 2,
                    "target": "missing.md",
                    "resolved_path": "docs/missing.md",
                }
            ],
            "unlinked_resources": [],
        }
        # stdout is exactly one JSON object (json.loads consumed it whole).
        assert captured.out.strip().startswith("{")
        # No absolute local path leaks into machine-readable output.
        assert str(tmp_path) not in captured.out
        assert not Path(payload["broken_links"][0]["resolved_path"]).is_absolute()

    def test_json_unlinked_resource(
        self,
        monkeypatch: pytest.MonkeyPatch,
        tmp_path: Path,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        src = tmp_path / "src/b/SKILL.md"
        self._setup(
            tmp_path,
            monkeypatch,
            readme="no rows here\n",
            files={"src/b/SKILL.md": "# B\n", "README.md": ""},
            items=[Item(kind="skills", subcategory="cat", name="b", src=src)],
        )
        code = main(["--json"])
        captured = capsys.readouterr()
        assert code == 1
        assert captured.err == "\n1 finding(s).\n"
        payload = json.loads(captured.out)
        assert payload["pass"] is False
        assert payload["counts"]["resources_checked"] == 1
        assert payload["unlinked_resources"] == [
            {"path": "src/b/SKILL.md", "kind": "skills", "name": "b"}
        ]
        assert payload["broken_links"] == []

    def test_json_counts_vendored_skipped(
        self,
        monkeypatch: pytest.MonkeyPatch,
        tmp_path: Path,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        self._setup(
            tmp_path,
            monkeypatch,
            readme="",
            files={
                "src/v/SKILL.md": "[bad](missing.md)\n",
                "src/v/ATTRIBUTION.md": "[bad](missing.md)\n",
                "own.md": "[ok](src/v/SKILL.md)\n",
                "README.md": "",
            },
            items=[],
        )
        (tmp_path / "vendored.json").write_text(
            json.dumps(
                {
                    "vendored": [
                        {
                            "path": "src/v",
                            "vendor_mode": "dir",
                            "local_only": ["ATTRIBUTION.md"],
                        }
                    ]
                }
            ),
            encoding="utf-8",
        )
        code = main(["--json"])
        captured = capsys.readouterr()
        assert code == 1
        payload = json.loads(captured.out)
        assert payload["counts"] == {
            "markdown_files_scanned": 3,
            "links_checked": 2,
            "links_resolved": 1,
            "resources_checked": 0,
            "files_skipped_vendored": 1,
        }
        assert payload["broken_links"] == [
            {
                "file": "src/v/ATTRIBUTION.md",
                "line": 1,
                "target": "missing.md",
                "resolved_path": "src/v/missing.md",
            }
        ]

    def test_json_broken_link_escaping_repo_is_relative(
        self,
        monkeypatch: pytest.MonkeyPatch,
        tmp_path: Path,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        self._setup(
            tmp_path,
            monkeypatch,
            readme="",
            files={"docs/a.md": "[out](../../outside.md)\n", "README.md": ""},
            items=[],
        )
        code = main(["--json"])
        captured = capsys.readouterr()
        assert code == 1
        payload = json.loads(captured.out)
        assert payload["broken_links"] == [
            {
                "file": "docs/a.md",
                "line": 1,
                "target": "../../outside.md",
                "resolved_path": "outside.md",
            }
        ]
        assert str(tmp_path) not in captured.out
        assert not Path(payload["broken_links"][0]["resolved_path"]).is_absolute()
        assert "../" not in payload["broken_links"][0]["resolved_path"]

    def test_default_clean_tree_unaffected_and_exit_parity(
        self,
        monkeypatch: pytest.MonkeyPatch,
        tmp_path: Path,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        src = tmp_path / "src/a/SKILL.md"
        self._setup(
            tmp_path,
            monkeypatch,
            readme="| [a](src/a/SKILL.md) | x |\n",
            files={
                "src/a/SKILL.md": "# A\n",
                "README.md": "",
            },
            items=[Item(kind="skills", subcategory="cat", name="a", src=src)],
        )
        human_code = main([])
        human = capsys.readouterr()
        json_code = main(["--json"])
        as_json = capsys.readouterr()

        assert human_code == json_code == 0
        assert human.out == ""
        assert human.err == ""
        assert as_json.err == ""
        assert json.loads(as_json.out)["pass"] is True

    def test_default_mode_unaffected_and_exit_parity(
        self,
        monkeypatch: pytest.MonkeyPatch,
        tmp_path: Path,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        src = tmp_path / "src/b/SKILL.md"
        self._setup(
            tmp_path,
            monkeypatch,
            readme="no rows\n",
            files={
                "docs/a.md": "[bad](missing.md)\n",
                "src/b/SKILL.md": "# B\n",
                "README.md": "",
            },
            items=[Item(kind="skills", subcategory="cat", name="b", src=src)],
        )
        human_code = main([])
        human = capsys.readouterr()
        json_code = main(["--json"])
        as_json = capsys.readouterr()

        assert human_code == json_code == 1
        assert human.out == (
            "docs/a.md:1: broken-link -> missing.md\n"
            "README.md: undocumented -> skills/b "
            "(add a row linking src/b/SKILL.md)\n"
        )
        assert human.err == "\n2 finding(s).\n"
        assert as_json.err == human.err
        payload = json.loads(as_json.out)
        assert payload["pass"] is False
        assert len(payload["broken_links"]) == 1
        assert len(payload["unlinked_resources"]) == 1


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
