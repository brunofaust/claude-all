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
import subprocess
import sys
import types
from collections.abc import Callable
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import check_md_links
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


DiscoverFn = Callable[[list[str]], list[types.SimpleNamespace]]


class FakeCliModule(types.ModuleType):
    """Stand-in module whose `discover` is a plain callable attribute."""

    discover: DiscoverFn


class FakePackageModule(types.ModuleType):
    cli: FakeCliModule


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

    def test_readme_coverage_helper_still_returns_human_lines(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        _make_tree(tmp_path, monkeypatch, readme_links=False)
        assert check_readme_coverage() == [
            "README.md: undocumented -> skills/ok (add a row linking src/ok/SKILL.md)"
        ]


def _make_tree(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, *, readme_links: bool) -> None:
    """Hermetic root: README + one resource file + stubbed discover()/item."""
    monkeypatch.setattr(check_md_links, "ROOT", tmp_path)
    cli = FakeCliModule("claude_all.cli")
    tmp_path.mkdir(parents=True, exist_ok=True)
    (tmp_path / "README.md").write_text(
        "[ok](src/ok/SKILL.md)\n" if readme_links else "no resource rows\n",
        encoding="utf-8",
    )
    ok_dir = tmp_path / "src" / "ok"
    ok_dir.mkdir(parents=True, exist_ok=True)
    (ok_dir / "SKILL.md").write_text("# ok\n", encoding="utf-8")
    (tmp_path / "vendored.json").write_text('{"vendored": []}', encoding="utf-8")

    def discover(filters: list[str]) -> list[types.SimpleNamespace]:
        return [
            types.SimpleNamespace(
                kind="skills",
                name="ok",
                src=tmp_path / "src" / "ok" / "SKILL.md",
            )
        ]

    cli.discover = discover
    package = FakePackageModule("claude_all")
    package.cli = cli
    monkeypatch.setitem(sys.modules, "claude_all", package)
    monkeypatch.setitem(sys.modules, "claude_all.cli", cli)


def _stub_tracked(monkeypatch: pytest.MonkeyPatch, paths: list[Path]) -> None:
    monkeypatch.setattr(check_md_links, "tracked_markdown", lambda: list(paths))


class TestMainJsonMode:
    """`--json` is additive: same findings and exit codes, machine-readable stdout."""

    def test_json_clean_tree(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        _make_tree(tmp_path, monkeypatch, readme_links=True)
        page = tmp_path / "page.md"
        page.write_text("[ok](src/ok/SKILL.md)\n", encoding="utf-8")
        _stub_tracked(monkeypatch, [page])

        assert main(["--json"]) == 0
        captured = capsys.readouterr()
        payload = json.loads(captured.out)
        assert payload == {
            "ok": True,
            "counts": {
                "markdown_files_scanned": 1,
                "links_checked": 1,
                "links_resolved": 1,
                "resources_checked": 1,
                "vendored_files_skipped": 0,
                "broken_links": 0,
                "unlinked_resources": 0,
            },
            "broken_links": [],
            "unlinked_resources": [],
        }
        assert captured.err == ""

    def test_json_broken_link(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        _make_tree(tmp_path, monkeypatch, readme_links=True)
        page = tmp_path / "page.md"
        page.write_text("[bad](missing.md#frag)\n", encoding="utf-8")
        _stub_tracked(monkeypatch, [page])

        assert main(["--json"]) == 1
        captured = capsys.readouterr()
        payload = json.loads(captured.out)
        assert payload["ok"] is False
        assert payload["broken_links"] == [
            {"file": "page.md", "target": "missing.md#frag", "resolved": "missing.md"}
        ]
        assert payload["counts"]["links_checked"] == 1
        assert payload["counts"]["links_resolved"] == 0
        assert payload["counts"]["broken_links"] == 1
        assert (
            payload["counts"]["links_resolved"] + payload["counts"]["broken_links"]
            == payload["counts"]["links_checked"]
        )
        assert captured.err == "\n1 finding(s).\n"
        assert "broken-link" not in captured.out

    def test_json_unlinked_resource(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        _make_tree(tmp_path, monkeypatch, readme_links=False)
        page = tmp_path / "page.md"
        page.write_text("no links\n", encoding="utf-8")
        _stub_tracked(monkeypatch, [page])

        assert main(["--json"]) == 1
        payload = json.loads(capsys.readouterr().out)
        assert payload["ok"] is False
        assert payload["unlinked_resources"] == [{"path": "src/ok/SKILL.md"}]
        assert payload["counts"]["resources_checked"] == 1
        assert payload["counts"]["unlinked_resources"] == 1
        assert payload["broken_links"] == []

    def test_default_output_unchanged(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        _make_tree(tmp_path, monkeypatch, readme_links=False)
        page = tmp_path / "page.md"
        page.write_text("[bad](missing.md)\n[ok](src/ok/SKILL.md)\n", encoding="utf-8")
        _stub_tracked(monkeypatch, [page])

        assert main([]) == 1
        captured = capsys.readouterr()
        assert captured.out == (
            "page.md:1: broken-link -> missing.md\n"
            "README.md: undocumented -> skills/ok "
            "(add a row linking src/ok/SKILL.md)\n"
        )
        assert captured.err == "\n2 finding(s).\n"

    def test_json_counts_vendored_and_missing(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        _make_tree(tmp_path, monkeypatch, readme_links=True)
        vendored_dir = tmp_path / "src" / "vendored-skill"
        vendored_dir.mkdir(parents=True, exist_ok=True)
        vendored = vendored_dir / "SKILL.md"
        vendored.write_text("[bad](missing.md)\n", encoding="utf-8")
        registry_entry = {"path": "src/vendored-skill", "vendor_mode": "dir"}
        (tmp_path / "vendored.json").write_text(
            json.dumps({"vendored": [registry_entry]}), encoding="utf-8"
        )
        page = tmp_path / "page.md"
        page.write_text("[ok](src/ok/SKILL.md)\n", encoding="utf-8")
        _stub_tracked(monkeypatch, [page, vendored, tmp_path / "GONE.md"])

        assert main(["--json"]) == 0
        payload = json.loads(capsys.readouterr().out)
        assert payload["ok"] is True
        assert payload["counts"]["markdown_files_scanned"] == 1
        assert payload["counts"]["vendored_files_skipped"] == 1
        assert payload["counts"]["links_checked"] == 1
        assert payload["counts"]["links_resolved"] == 1
        assert payload["broken_links"] == []

    def test_json_counts_are_mixed_ok_and_broken(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        _make_tree(tmp_path, monkeypatch, readme_links=True)
        page = tmp_path / "page.md"
        page.write_text(
            "[ok](src/ok/SKILL.md)\n[bad](missing.md)\n[ext](https://example.com/x)\n",
            encoding="utf-8",
        )
        _stub_tracked(monkeypatch, [page])

        assert main(["--json"]) == 1
        payload = json.loads(capsys.readouterr().out)
        assert payload["counts"]["markdown_files_scanned"] == 1
        assert payload["counts"]["links_checked"] == 2
        assert payload["counts"]["links_resolved"] == 1
        assert payload["counts"]["broken_links"] == 1
        assert payload["counts"]["unlinked_resources"] == 0

    def test_json_and_default_exit_codes_match(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        _make_tree(tmp_path, monkeypatch, readme_links=False)
        page = tmp_path / "page.md"
        page.write_text("[bad](missing.md)\n", encoding="utf-8")
        _stub_tracked(monkeypatch, [page])

        assert main(["--json"]) == 1
        json_out = capsys.readouterr()
        assert main([]) == 1
        default_out = capsys.readouterr()
        assert json.loads(json_out.out)["ok"] is False
        assert default_out.out == (
            "page.md:1: broken-link -> missing.md\n"
            "README.md: undocumented -> skills/ok "
            "(add a row linking src/ok/SKILL.md)\n"
        )
        assert default_out.err == json_out.err == "\n2 finding(s).\n"

    def test_json_broken_link_in_subdirectory_resolves_against_its_dir(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        _make_tree(tmp_path, monkeypatch, readme_links=True)
        sub = tmp_path / "docs" / "guide"
        sub.mkdir(parents=True)
        page = sub / "page.md"
        page.write_text("[bad](../missing.md)\n[up](../../README.md)\n", encoding="utf-8")
        _stub_tracked(monkeypatch, [page])

        assert main(["--json"]) == 1
        payload = json.loads(capsys.readouterr().out)
        assert payload["broken_links"] == [
            {
                "file": "docs/guide/page.md",
                "target": "../missing.md",
                "resolved": "docs/missing.md",
            }
        ]
        assert payload["counts"]["links_checked"] == 2
        assert payload["counts"]["links_resolved"] == 1

    def test_json_local_only_sidecar_is_checked_and_counted(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        _make_tree(tmp_path, monkeypatch, readme_links=True)
        vendored_dir = tmp_path / "src" / "vendored-skill"
        vendored_dir.mkdir(parents=True, exist_ok=True)
        sidecar = vendored_dir / "ATTRIBUTION.md"
        sidecar.write_text("[bad](missing.md)\n", encoding="utf-8")
        registry_entry = {
            "path": "src/vendored-skill",
            "vendor_mode": "dir",
            "local_only": ["ATTRIBUTION.md"],
        }
        (tmp_path / "vendored.json").write_text(
            json.dumps({"vendored": [registry_entry]}), encoding="utf-8"
        )
        _stub_tracked(monkeypatch, [sidecar])

        assert main(["--json"]) == 1
        payload = json.loads(capsys.readouterr().out)
        assert payload["counts"]["markdown_files_scanned"] == 1
        assert payload["counts"]["vendored_files_skipped"] == 0
        assert payload["broken_links"] == [
            {
                "file": "src/vendored-skill/ATTRIBUTION.md",
                "target": "missing.md",
                "resolved": "src/vendored-skill/missing.md",
            }
        ]

    def test_script_json_flag_on_real_tree_emits_one_object(self) -> None:
        script = ROOT / "scripts" / "check_md_links.py"
        result = subprocess.run(
            [sys.executable, str(script), "--json"],
            capture_output=True,
            text=True,
            check=False,
        )
        payload = json.loads(result.stdout)
        assert set(payload) == {
            "ok",
            "counts",
            "broken_links",
            "unlinked_resources",
        }
        counts = payload["counts"]
        assert counts["links_resolved"] + counts["broken_links"] == counts["links_checked"]
        assert counts["broken_links"] == len(payload["broken_links"])
        assert counts["unlinked_resources"] == len(payload["unlinked_resources"])
        assert counts["markdown_files_scanned"] > 0
        assert counts["resources_checked"] > 0
        assert payload["ok"] == (result.returncode == 0)
        assert payload["ok"] == (not payload["broken_links"] and not payload["unlinked_resources"])
        if result.returncode:
            assert result.stderr.strip().endswith("finding(s).")
        else:
            assert result.stderr == ""

    def test_script_default_on_real_tree_human_output_only(self) -> None:
        script = ROOT / "scripts" / "check_md_links.py"
        result = subprocess.run(
            [sys.executable, str(script)],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode == 0:
            assert result.stdout == ""
            assert result.stderr == ""
        else:
            assert result.returncode == 1
            with pytest.raises(json.JSONDecodeError):
                json.loads(result.stdout)
            total = int(result.stderr.strip().removesuffix(" finding(s)."))
            assert result.stdout.count("\n") == total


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
