"""Translations of the frontend skills stay in sync with the English SKILL.md files.

Each frontend skill ships SKILL.pt-br.md and SKILL.es.md sidecars next to SKILL.md.
Only prose (including the frontmatter description) is translated: every other
frontmatter line, heading structure, table/list structure, fenced code blocks,
inline code spans and link targets must match the English source exactly,
otherwise the translation has drifted.
"""

from __future__ import annotations

import fnmatch
import json
import re
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
FRONTEND = REPO_ROOT / "src" / "claude_all" / "skills" / "frontend"

SKILLS = [
    "brunofaust-frontend-style",
    "composition-patterns",
    "react-best-practices",
    "react-view-transitions",
    "web-design-guidelines",
]
LOCALES = ["pt-br", "es"]
DIR_MODE_IDS = [
    "vercel-react-best-practices",
    "vercel-composition-patterns",
    "vercel-react-view-transitions",
]

XML_TAG = re.compile(r"<[A-Za-z/][^>]*>")
LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
CODE_SPAN = re.compile(r"`[^`]*`")
FENCE = re.compile(r"^\s*(```|~~~)")
HEADING = re.compile(r"^(#{1,6})\s")
KEY = re.compile(r"^([A-Za-z0-9_-]+):")
LIST_ITEM = re.compile(r"^(\s*)([-*+]|\d+[.)])\s+(.*)")
HORIZONTAL_RULE = re.compile(r"^\s*([-*_])(?:\s*\1){2,}\s*$")


def frontmatter_field(text: str, key: str) -> str:
    """Return a top-level frontmatter value, folding block scalars onto one line."""
    front_matter = text.split("---", 2)[1]
    match = re.search(rf"^{key}:[ \t]*(?:[>|]-?)?(.*(?:\n[ \t]+.*)*)", front_matter, re.MULTILINE)
    assert match is not None, f"no `{key}:` in frontmatter"
    return " ".join(match.group(1).split()).strip("\"'")


def frontmatter_keys(text: str) -> list[str]:
    front_matter = text.split("---", 2)[1]
    return [m.group(1) for line in front_matter.splitlines() if (m := KEY.match(line))]


def frontmatter_without_description(text: str) -> list[str]:
    """Frontmatter lines other than the (translated) description, normalized."""
    front_matter = text.split("---", 2)[1]
    kept: list[str] = []
    skipping = False
    for line in front_matter.splitlines():
        if KEY.match(line):
            skipping = line.startswith("description:")
            if skipping:
                continue
        elif skipping and line[:1] in (" ", "\t"):
            continue  # folded continuation of the description value
        else:
            skipping = False
        kept.append(" ".join(line.split()))
    return kept


def fenced_blocks(text: str) -> list[str]:
    blocks: list[str] = []
    current: list[str] | None = None
    for line in text.splitlines():
        if FENCE.match(line):
            if current is None:
                current = []
            else:
                blocks.append("\n".join(current))
                current = None
            continue
        if current is not None:
            current.append(line)
    return blocks


def outside_fences(text: str) -> list[str]:
    lines: list[str] = []
    inside = False
    for line in text.splitlines():
        if FENCE.match(line):
            inside = not inside
            continue
        if not inside:
            lines.append(line)
    return lines


def heading_levels(text: str) -> list[int]:
    return [len(m.group(1)) for line in outside_fences(text) if (m := HEADING.match(line))]


def structural_skeleton(text: str) -> list[str]:
    """One token per structural line; prose lines are omitted."""
    tokens: list[str] = []
    for line in outside_fences(text):
        stripped = line.strip()
        if not stripped:
            continue
        if m := HEADING.match(line):
            tokens.append(f"H{len(m.group(1))}")
        elif HORIZONTAL_RULE.match(line):
            tokens.append("HR")
        elif stripped.startswith("|"):
            tokens.append(f"T{stripped.count('|')}")
        elif m := LIST_ITEM.match(line):
            marker = "O" if m.group(2)[0].isdigit() else "U"
            task = "[]" if "[ ] " in m.group(3) or m.group(3).startswith("[ ]") else ""
            done = "[x]" if "[x] " in m.group(3) or m.group(3).startswith("[x]") else ""
            tokens.append(f"L{len(m.group(1))}{marker}{task}{done}")
        elif stripped.startswith(">"):
            tokens.append(f"Q{len(stripped) - len(stripped.lstrip('>'))}")
    return tokens


def inline_code_spans(text: str) -> list[str]:
    # Join before extracting: a span may wrap across a line break (Markdown
    # renders the newline as a space), so normalize newlines inside spans.
    joined = " ".join(outside_fences(text))
    return [" ".join(span.split()) for span in CODE_SPAN.findall(joined)]


def link_targets(text: str) -> list[str]:
    targets: list[str] = []
    for line in outside_fences(text):
        targets.extend(LINK.findall(CODE_SPAN.sub("", line)))
    return targets


def read(skill: str, filename: str) -> str:
    return (FRONTEND / skill / filename).read_text(encoding="utf-8")


@pytest.mark.parametrize("skill", SKILLS)
@pytest.mark.parametrize("locale", LOCALES)
def test_translation_matches_english_structure(skill: str, locale: str) -> None:
    english = read(skill, "SKILL.md")
    translated_path = FRONTEND / skill / f"SKILL.{locale}.md"
    assert translated_path.exists(), f"missing {translated_path.relative_to(REPO_ROOT)}"
    translated = translated_path.read_text(encoding="utf-8")

    assert frontmatter_keys(translated) == frontmatter_keys(english)
    assert frontmatter_without_description(translated) == frontmatter_without_description(
        english
    ), "non-description frontmatter differs (name, license, metadata, flags, argument-hint, ...)"
    assert frontmatter_field(translated, "name") == frontmatter_field(english, "name")

    description = frontmatter_field(translated, "description")
    assert description, "empty description"
    assert description != frontmatter_field(english, "description"), "description not translated"
    assert len(description) <= 1024, f"description is {len(description)} chars"
    assert not XML_TAG.search(description), "XML tag in description"

    assert heading_levels(translated) == heading_levels(english)
    assert structural_skeleton(translated) == structural_skeleton(english), (
        "table/list/heading structure differs (a row or item was dropped or added)"
    )
    assert fenced_blocks(translated) == fenced_blocks(english), "fenced code blocks differ"
    assert inline_code_spans(translated) == inline_code_spans(english), "inline code differs"
    assert link_targets(translated) == link_targets(english), "link targets differ"


def test_vendored_translations_are_local_only() -> None:
    registry = json.loads((REPO_ROOT / "vendored.json").read_text(encoding="utf-8"))["vendored"]
    entries = {entry["id"]: entry for entry in registry}
    for entry_id in DIR_MODE_IDS:
        local_only = entries[entry_id].get("local_only", [])
        for locale in LOCALES:
            assert f"SKILL.{locale}.md" in local_only, (
                f"{entry_id} local_only missing SKILL.{locale}.md; vendor sync would delete it"
            )


def test_translations_excluded_from_typos() -> None:
    # prek.toml writes hook tables as multi-line inline tables, which a strict
    # TOML parser rejects, so extract the quoted globs of the typos hook's
    # exclude by regex instead.
    text = (REPO_ROOT / "prek.toml").read_text(encoding="utf-8")
    hook = re.search(r'id\s*=\s*"typos".*?exclude\s*=\s*\{\s*glob\s*=\s*\[(.*?)\]\s*\}', text, re.S)
    assert hook is not None, "no typos exclude globs found"
    globs = re.findall(r'"([^"]+)"', hook.group(1))
    assert globs, "no typos exclude globs found"
    for skill in SKILLS:
        for locale in LOCALES:
            rel = f"src/claude_all/skills/frontend/{skill}/SKILL.{locale}.md"
            assert any(fnmatch.fnmatch(rel, glob) for glob in globs), (
                f"{rel} is not covered by a typos exclude glob"
            )
