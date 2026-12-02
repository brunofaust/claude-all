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
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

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
        assert check_links(registry=[]) == []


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


class TestMainJson:
    """Tests for the gate's ``--json`` mode of ``main``."""

    def _write_temp_md(self, tmp_path: Path, content: str) -> Path:
        # The scanner computes ``path.relative_to(ROOT)``, so the fixture must
        # live under the repo root. Cleaned up in a ``finally`` by the caller.
        under_root = ROOT / f"tmp_mdlink_{tmp_path.name}.md"
        under_root.write_text(content)
        return under_root

    def test_json_clean_tree(self, monkeypatch: pytest.MonkeyPatch, capsys) -> None:
        monkeypatch.setattr("check_md_links.tracked_markdown", lambda: [])
        monkeypatch.setattr("claude_all.cli.discover", lambda filters: [])
        code = main(["--json"])
        captured = capsys.readouterr()
        report = json.loads(captured.out)
        assert report["pass"] is True
        assert report["counts"] == {
            "markdown_files_scanned": 0,
            "links_checked": 0,
            "links_broken": 0,
            "resources_checked": 0,
            "resources_unlinked": 0,
            "files_skipped_vendored": 0,
        }
        assert report["broken_links"] == []
        assert report["unlinked_resources"] == []
        assert code == 0
        # No findings -> nothing on stderr either.
        assert captured.err == ""

    def test_json_broken_link(
        self, monkeypatch: pytest.MonkeyPatch, capsys, tmp_path: Path
    ) -> None:
        under_root = self._write_temp_md(tmp_path, "see [missing](nope.md) for details\n")
        try:
            monkeypatch.setattr("check_md_links.tracked_markdown", lambda: [under_root])
            monkeypatch.setattr("claude_all.cli.discover", lambda filters: [])
            code = main(["--json"])
            captured = capsys.readouterr()
            report = json.loads(captured.out)
            assert report["pass"] is False
            assert report["counts"] == {
                "markdown_files_scanned": 1,
                "links_checked": 1,
                "links_broken": 1,
                "resources_checked": 0,
                "resources_unlinked": 0,
                "files_skipped_vendored": 0,
            }
            assert len(report["broken_links"]) == 1
            bl = report["broken_links"][0]
            assert bl["file"] == under_root.relative_to(ROOT).as_posix()
            assert bl["line"] == 1
            assert bl["target"] == "nope.md"
            assert not Path(bl["resolved"]).exists()
            assert code == 1
            # stdout is JSON only; the finding-count diagnostic goes to stderr.
            assert captured.out.strip() == json.dumps(report, indent=2)
            assert "finding(s)." in captured.err
        finally:
            under_root.unlink(missing_ok=True)

    def test_json_unlinked_resource(self, monkeypatch: pytest.MonkeyPatch, capsys) -> None:
        monkeypatch.setattr("check_md_links.tracked_markdown", lambda: [])
        fake_src = ROOT / "src" / "claude_all" / "skills" / "zzz-nonexistent" / "SKILL.md"
        item = SimpleNamespace(
            kind="skills",
            subcategory="zzz",
            name="zzz-nonexistent",
            src=fake_src,
        )
        monkeypatch.setattr("claude_all.cli.discover", lambda filters: [item])
        code = main(["--json"])
        captured = capsys.readouterr()
        report = json.loads(captured.out)
        assert report["pass"] is False
        assert report["counts"]["resources_checked"] == 1
        assert report["counts"]["resources_unlinked"] == 1
        assert report["unlinked_resources"] == [fake_src.relative_to(ROOT).as_posix()]
        assert report["broken_links"] == []
        assert code == 1

    def test_default_output_unaffected(
        self, monkeypatch: pytest.MonkeyPatch, capsys, tmp_path: Path
    ) -> None:
        under_root = self._write_temp_md(tmp_path, "see [missing](nope.md)\n")
        try:
            monkeypatch.setattr("check_md_links.tracked_markdown", lambda: [under_root])
            monkeypatch.setattr("claude_all.cli.discover", lambda filters: [])
            code = main([])
            captured = capsys.readouterr()
            expected = f"{under_root.relative_to(ROOT).as_posix()}:1: broken-link -> nope.md\n"
            assert captured.out == expected
            assert code == 1
            assert "\n1 finding(s)." in captured.err
        finally:
            under_root.unlink(missing_ok=True)

    def test_exit_codes_identical_in_both_modes(
        self, monkeypatch: pytest.MonkeyPatch, capsys, tmp_path: Path
    ) -> None:
        # The same input must yield the same exit code whether --json is used or not.
        under_root = self._write_temp_md(tmp_path, "see [missing](nope.md)\n")
        try:
            monkeypatch.setattr("check_md_links.tracked_markdown", lambda: [under_root])
            monkeypatch.setattr("claude_all.cli.discover", lambda filters: [])
            json_code = main(["--json"])
            captured_json = capsys.readouterr()
            default_code = main([])
            captured_default = capsys.readouterr()
            assert json_code == default_code
            # stdout differs in shape but both are single-report outputs.
            assert captured_default.out == (
                f"{under_root.relative_to(ROOT).as_posix()}:1: broken-link -> nope.md\n"
            )
            assert json.loads(captured_json.out)["pass"] is False
        finally:
            under_root.unlink(missing_ok=True)


def test_check_readme_coverage_backward_compat(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # check_readme_coverage must keep returning list[str] with the original
    # human-readable format (backward compatibility for callers/tests).
    monkeypatch.setattr("claude_all.cli.discover", lambda filters: [])
    assert check_readme_coverage() == []
