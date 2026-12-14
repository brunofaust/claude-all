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

import check_md_links
from check_md_links import (
    CODE_SPAN,
    LINK,
    check_links,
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


def setup_json_tree(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    *,
    link_lines: list[str],
    readme_linked: bool,
    vendored_file: bool = False,
    registry: list[dict] | None = None,
) -> tuple[Path, Path]:
    """Stub check_md_links at *tmp_path*; return (root, fixture base)."""
    root = tmp_path / "ROOT"
    base = root / "tree"
    base.mkdir(parents=True)
    (base / "target.md").write_text("# target\n", encoding="utf-8")
    (base / "page.md").write_text("\n".join(link_lines) + "\n", encoding="utf-8")
    vendored_path = base / "SKILL.md"
    if vendored_file:
        vendored_path.write_text("[broken](missing.md)\n", encoding="utf-8")

    reg: list[dict] = registry if registry is not None else []
    if vendored_file:
        reg = [{"path": "tree", "files": ["SKILL.md"]}]

    tracked = [base / "page.md", base / "target.md"]
    if vendored_file:
        tracked.append(vendored_path)
    monkeypatch.setattr(check_md_links, "tracked_markdown", lambda: tracked)
    monkeypatch.setattr(check_md_links, "ROOT", root)

    orig_read_text = Path.read_text

    def fake_read_text(self: Path, encoding: str | None = None) -> str:
        if self.name == "vendored.json" and self.parent == root:
            return json.dumps({"vendored": reg})
        if self.name == "README.md" and self.parent == root:
            rel_target = (base / "target.md").relative_to(root).as_posix()
            return f"[target]({rel_target})\n" if readme_linked else "# README\n"
        return orig_read_text(self, encoding)

    monkeypatch.setattr(Path, "read_text", fake_read_text)

    import types

    fake_cli = types.ModuleType("claude_all.cli")

    def fake_discover(filters: list[str]) -> list[SimpleNamespace]:
        return [SimpleNamespace(kind="skills", name="target", src=base / "target.md")]

    fake_cli.__dict__["discover"] = fake_discover
    monkeypatch.setitem(sys.modules, "claude_all.cli", fake_cli)
    if "claude_all" not in sys.modules:
        pkg = types.ModuleType("claude_all")
        monkeypatch.setitem(sys.modules, "claude_all", pkg)
    return root, base


class TestJsonMode:
    def test_json_clean_tree(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        setup_json_tree(
            monkeypatch,
            tmp_path,
            link_lines=["see [t](target.md)"],
            readme_linked=True,
            vendored_file=True,
        )
        assert main(["--json"]) == 0
        out, err = capsys.readouterr()
        assert err == ""
        payload = json.loads(out)
        assert payload["ok"] is True
        assert payload["broken_links"] == []
        assert payload["unlinked_resources"] == []
        counts = payload["counts"]
        assert counts["markdown_files_scanned"] >= 2
        assert counts["links_resolved"] == 1
        assert counts["resources_checked"] == 1
        assert counts["vendored_skipped"] == 1

    def test_json_broken_link(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        root, base = setup_json_tree(
            monkeypatch,
            tmp_path,
            link_lines=["see [t](missing.md#frag)"],
            readme_linked=True,
        )
        assert main(["--json"]) == 1
        out, err = capsys.readouterr()
        assert err == ""
        assert out.count("\n") == 1 and out.startswith("{")
        payload = json.loads(out)
        assert payload["ok"] is False
        assert len(payload["broken_links"]) == 1
        record = payload["broken_links"][0]
        assert record["file"] == (base / "page.md").relative_to(root).as_posix()
        assert record["line"] == 1
        assert record["target"] == "missing.md#frag"
        assert record["resolved_path"] == (base / "missing.md").relative_to(root).as_posix()
        assert "#" not in record["resolved_path"]
        assert payload["counts"]["markdown_files_scanned"] >= 1

    def test_json_unlinked_resource(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        _root, base = setup_json_tree(
            monkeypatch,
            tmp_path,
            link_lines=["see [t](target.md)"],
            readme_linked=False,
        )
        rel_target = (base / "target.md").relative_to(Path(check_md_links.ROOT)).as_posix()
        assert main(["--json"]) == 1
        out, err = capsys.readouterr()
        assert err == ""
        payload = json.loads(out)
        assert payload["ok"] is False
        assert payload["broken_links"] == []
        assert payload["unlinked_resources"] == [rel_target]
        assert payload["counts"]["resources_checked"] == 1

    def test_json_broken_link_outside_root_never_discloses_absolute_path(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        setup_json_tree(
            monkeypatch,
            tmp_path,
            # escapes the patched root into a sibling "outside" tree
            link_lines=["see [t](../../../outside/secret.md)"],
            readme_linked=True,
        )
        assert main(["--json"]) == 1
        out, err = capsys.readouterr()
        assert err == ""
        payload = json.loads(out)
        assert payload["ok"] is False
        assert len(payload["broken_links"]) == 1
        record = payload["broken_links"][0]
        assert record["target"] == "../../../outside/secret.md"
        resolved = record["resolved_path"]
        # the JSON must carry a traversal form, never an absolute local path
        assert not Path(resolved).is_absolute()
        assert str(Path(check_md_links.ROOT)) not in out
        assert str(tmp_path) not in out
        assert ".." in resolved.split("/")
        assert resolved.endswith("outside/secret.md")
        assert record["file"].endswith("page.md")
        assert not Path(record["file"]).is_absolute()

    def test_posix_path_distinct_outside_paths_stay_distinct(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        # two outside-root paths sharing a basename must not collapse
        root, _base = setup_json_tree(monkeypatch, tmp_path, link_lines=[], readme_linked=True)
        a = check_md_links.posix_path(root / ".." / "a" / "secret.md")
        b = check_md_links.posix_path(root / ".." / "b" / "secret.md")
        assert a == "../a/secret.md"
        assert b == "../b/secret.md"
        assert a != b

    def test_default_mode_unchanged_on_unlinked_resource(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        _root, base = setup_json_tree(
            monkeypatch,
            tmp_path,
            link_lines=["see [t](target.md)"],
            readme_linked=False,
        )
        rel_target = (base / "target.md").relative_to(Path(check_md_links.ROOT)).as_posix()
        assert main([]) == 1
        out, err = capsys.readouterr()
        # byte-identical to the pre-change human line + stderr count
        assert out == f"README.md: undocumented -> skills/target (add a row linking {rel_target})\n"
        assert err == "\n1 finding(s).\n"

    def test_modes_agree_on_exit_code_and_findings(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        # acceptance: exit codes identical in both modes for the same input,
        # and the JSON records name every finding the human mode reports.
        _root, base = setup_json_tree(
            monkeypatch,
            tmp_path,
            link_lines=["see [t](missing.md)"],
            readme_linked=False,
        )
        rel_target = (base / "target.md").relative_to(Path(check_md_links.ROOT)).as_posix()

        assert main([]) == 1
        human_out, human_err = capsys.readouterr()
        rel_page = (base / "page.md").relative_to(Path(check_md_links.ROOT)).as_posix()
        assert human_out == (
            f"{rel_page}:1: broken-link -> missing.md\n"
            f"README.md: undocumented -> skills/target (add a row linking {rel_target})\n"
        )
        assert human_err == "\n2 finding(s).\n"

        assert main(["--json"]) == 1
        json_out, json_err = capsys.readouterr()
        assert json_err == ""
        payload = json.loads(json_out)
        assert payload["ok"] is False
        assert len(payload["broken_links"]) == 1
        assert payload["unlinked_resources"] == [rel_target]
        counts = payload["counts"]
        assert counts["markdown_files_scanned"] == 2
        assert counts["links_resolved"] == 0
        assert counts["resources_checked"] == 1
        assert counts["vendored_skipped"] == 0

    def test_default_mode_unchanged_on_broken_link(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        _root, base = setup_json_tree(
            monkeypatch,
            tmp_path,
            link_lines=["see [t](missing.md)"],
            readme_linked=True,
        )
        rel_page = (base / "page.md").relative_to(Path(check_md_links.ROOT)).as_posix()
        assert main([]) == 1
        out, err = capsys.readouterr()
        assert err == "\n1 finding(s).\n"
        # stdout is exactly the pre-change human finding line
        assert out == f"{rel_page}:1: broken-link -> missing.md\n"
        assert "README.md: undocumented" not in out

    def test_default_mode_unchanged_on_clean_tree(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        setup_json_tree(
            monkeypatch,
            tmp_path,
            link_lines=["see [t](target.md)"],
            readme_linked=True,
        )
        assert main([]) == 0
        out, err = capsys.readouterr()
        assert out == ""
        assert err == ""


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
