"""Frontend skill translations keep structural parity with the English SKILL.md."""

from __future__ import annotations

import fnmatch
import json
import re
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
FRONTEND = REPO_ROOT / "src" / "claude_all" / "skills" / "frontend"
FOLDERS = [
    "brunofaust-frontend-style",
    "composition-patterns",
    "react-best-practices",
    "react-view-transitions",
    "web-design-guidelines",
]
LOCALES = ["pt-br", "es"]
# Dir-mode vendored skills: the sync deletes dir files not upstream and not
# in local_only (scripts/vendor_sync.py), so translations must register there.
DIR_MODE_FOLDERS = ["composition-patterns", "react-best-practices", "react-view-transitions"]

XML_TAG = re.compile(r"<[A-Za-z/][^>]*>")
CODE_SPAN = re.compile(r"`[^`]*`")
LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")


def translation_path(folder: str, locale: str) -> Path:
    return FRONTEND / folder / f"SKILL.{locale}.md"


def source_path(folder: str) -> Path:
    return FRONTEND / folder / "SKILL.md"


def frontmatter(text: str) -> str:
    return text.split("---", 2)[1]


def body(text: str) -> str:
    return text.split("---", 2)[2]


def frontmatter_keys(text: str) -> list[str]:
    return [
        match.group(1)
        for match in (
            re.match(r"^([A-Za-z0-9_-]+):", line) for line in frontmatter(text).splitlines()
        )
        if match
    ]


def frontmatter_field(text: str, key: str) -> str:
    match = re.search(
        rf"^{key}:[ \t]*(?:[>|]-?)?(.*(?:\n[ \t]+.*)*)", frontmatter(text), re.MULTILINE
    )
    assert match is not None, f"no `{key}:` in frontmatter"
    return " ".join(match.group(1).split()).strip("\"'")


def fenced_blocks(text: str) -> list[str]:
    blocks: list[str] = []
    current: list[str] = []
    in_fence = False
    for line in body(text).splitlines():
        if line.lstrip().startswith("```"):
            current.append(line)
            if in_fence:
                blocks.append("\n".join(current))
                current = []
            in_fence = not in_fence
        elif in_fence:
            current.append(line)
    return blocks


def lines_outside_fences(text: str) -> list[str]:
    lines: list[str] = []
    in_fence = False
    for line in body(text).splitlines():
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if not in_fence:
            lines.append(line)
    return lines


@pytest.mark.parametrize("folder", FOLDERS)
@pytest.mark.parametrize("locale", LOCALES)
def test_translation_exists(folder: str, locale: str) -> None:
    assert translation_path(folder, locale).is_file(), (
        f"{translation_path(folder, locale).relative_to(REPO_ROOT)} is missing"
    )


@pytest.mark.parametrize("folder", FOLDERS)
@pytest.mark.parametrize("locale", LOCALES)
def test_frontmatter_keeps_keys_and_name(folder: str, locale: str) -> None:
    source = source_path(folder).read_text(encoding="utf-8")
    translated = translation_path(folder, locale).read_text(encoding="utf-8")
    assert frontmatter_keys(translated) == frontmatter_keys(source)
    assert frontmatter_field(translated, "name") == frontmatter_field(source, "name")


@pytest.mark.parametrize("folder", FOLDERS)
@pytest.mark.parametrize("locale", LOCALES)
def test_description_is_translated_within_limits(folder: str, locale: str) -> None:
    source = source_path(folder).read_text(encoding="utf-8")
    translated = translation_path(folder, locale).read_text(encoding="utf-8")
    description = frontmatter_field(translated, "description")
    assert description != frontmatter_field(source, "description"), "description not translated"
    assert len(description) <= 1024, f"description is {len(description)} chars"
    assert not XML_TAG.search(description), "XML tag in description"


@pytest.mark.parametrize("folder", FOLDERS)
@pytest.mark.parametrize("locale", LOCALES)
def test_structure_matches_source(folder: str, locale: str) -> None:
    source = source_path(folder).read_text(encoding="utf-8")
    translated = translation_path(folder, locale).read_text(encoding="utf-8")
    source_lines = lines_outside_fences(source)
    translated_lines = lines_outside_fences(translated)

    def heading_levels(lines: list[str]) -> list[int]:
        return [len(match.group(1)) for line in lines if (match := re.match(r"^(#{1,6})\s", line))]

    assert heading_levels(translated_lines) == heading_levels(source_lines)
    assert fenced_blocks(translated) == fenced_blocks(source)

    def inline_code(lines: list[str]) -> list[str]:
        # Join first: a span may wrap across lines (`HttpOnly; Secure;` /
        # `SameSite`), and per-line pairing would fabricate different spans.
        return CODE_SPAN.findall("\n".join(lines))

    assert inline_code(translated_lines) == inline_code(source_lines)

    def link_targets(lines: list[str]) -> list[str]:
        return [target for line in lines for target in LINK.findall(CODE_SPAN.sub("", line))]

    assert link_targets(translated_lines) == link_targets(source_lines)

    def table_lines(lines: list[str]) -> list[str]:
        return [line for line in lines if line.startswith("|")]

    assert len(table_lines(translated_lines)) == len(table_lines(source_lines))


def test_vendored_local_only_registers_translations() -> None:
    registry = json.loads((REPO_ROOT / "vendored.json").read_text(encoding="utf-8"))["vendored"]
    by_path = {entry["path"]: entry for entry in registry}
    for folder in DIR_MODE_FOLDERS:
        entry = by_path[f"src/claude_all/skills/frontend/{folder}"]
        assert entry.get("vendor_mode") == "dir"
        for locale in LOCALES:
            filename = f"SKILL.{locale}.md"
            assert filename in entry.get("local_only", []), (
                f"{entry['id']}: {filename} not in local_only; the next vendor sync would delete it"
            )


def test_typos_hook_excludes_translations() -> None:
    # prek.toml cannot be parsed with tomllib: its hooks arrays hold multi-line
    # inline tables. Extract the typos hook's exclude glob textually instead.
    text = (REPO_ROOT / "prek.toml").read_text(encoding="utf-8")
    typos_at = text.index('id = "typos"')
    match = re.search(r"exclude\s*=\s*\{\s*glob\s*=\s*\[([^\]]*)\]", text[typos_at:])
    assert match is not None, "typos hook has no exclude glob"
    globs = re.findall(r'"([^"]+)"', match.group(1))
    assert globs, "typos hook has no exclude glob"
    for folder in FOLDERS:
        english = f"src/claude_all/skills/frontend/{folder}/SKILL.md"
        assert not any(fnmatch.fnmatch(english, pattern) for pattern in globs), (
            f"English source unexpectedly excluded: {english}"
        )
        for locale in LOCALES:
            path = f"src/claude_all/skills/frontend/{folder}/SKILL.{locale}.md"
            assert any(fnmatch.fnmatch(path, pattern) for pattern in globs), (
                f"typos exclude glob does not match {path}"
            )
