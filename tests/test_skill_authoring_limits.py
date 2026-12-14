"""Shipped skills and agents stay inside Anthropic's skill-authoring limits.

Source: platform.claude.com agent-skills best practices and code.claude.com skills docs —
`name` ≤ 64 chars without "anthropic"/"claude", `description` non-empty, ≤ 1,024 chars and
free of XML tags, and a SKILL.md body under 500 lines. Vendored files are byte-identical to
upstream, so only their frontmatter (fixable via `frontmatter_override`) is checked for length.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from claude_all import cli

REPO_ROOT = Path(__file__).resolve().parent.parent
VENDORED = {
    (REPO_ROOT / entry["path"]).resolve()
    for entry in json.loads((REPO_ROOT / "vendored.json").read_text(encoding="utf-8"))["vendored"]
}
XML_TAG = re.compile(r"<[A-Za-z/][^>]*>")
MAX_SKILL_LINES = 500


def frontmatter_field(text: str, key: str) -> str:
    """Return a top-level frontmatter value, folding block scalars onto one line."""
    front_matter = text.split("---", 2)[1]
    match = re.search(rf"^{key}:[ \t]*(?:[>|]-?)?(.*(?:\n[ \t]+.*)*)", front_matter, re.MULTILINE)
    assert match is not None, f"no `{key}:` in frontmatter"
    return " ".join(match.group(1).split()).strip("\"'")


RESOURCES = [item for item in cli.discover([]) if item.kind in ("skills", "agents")]


@pytest.mark.parametrize("item", RESOURCES, ids=lambda item: f"{item.kind}/{item.name}")
def test_frontmatter_within_published_limits(item: cli.Item) -> None:
    text = item.src.read_text(encoding="utf-8")
    name = frontmatter_field(text, "name")
    description = frontmatter_field(text, "description")

    assert len(name) <= 64
    assert not re.search("anthropic|claude", name), f"reserved word in name {name!r}"
    assert description, "empty description"
    assert len(description) <= 1024, f"description is {len(description)} chars"
    assert not XML_TAG.search(description), "XML tag in description"


@pytest.mark.parametrize(
    "item",
    [
        item
        for item in RESOURCES
        if item.kind == "skills" and item.src.parent.resolve() not in VENDORED
    ],
    ids=lambda item: item.name,
)
def test_skill_body_under_500_lines(item: cli.Item) -> None:
    lines = item.src.read_text(encoding="utf-8").count("\n")
    assert lines < MAX_SKILL_LINES, f"{item.src} has {lines} lines; move depth to references/"


SHOUTED = re.compile(r"\b(MUST|NEVER|ALWAYS|IMPORTANT|MANDATORY|REQUIRED)\b")
CODE_SPAN = re.compile(r"`[^`]*`")


def shouted_lines(path: Path) -> list[str]:
    """Return prose lines that shout an imperative, ignoring fenced blocks and code spans."""
    found: list[str] = []
    in_fence = False
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if not in_fence and SHOUTED.search(CODE_SPAN.sub("", line)):
            found.append(f"{path.relative_to(REPO_ROOT)}:{number}: {line.strip()[:100]}")
    return found


def test_prompts_use_calm_imperatives() -> None:
    """Current models over-trigger on shouted imperatives; Anthropic says to dial them back."""
    shipped = REPO_ROOT / "src" / "claude_all"
    offenders = [
        line
        for path in sorted(shipped.rglob("*.md"))
        if not any(path.resolve().is_relative_to(vendored) for vendored in VENDORED)
        for line in shouted_lines(path)
    ]
    assert not offenders, "Write these in plain case:\n" + "\n".join(offenders)


# --- Locale translations (SKILL.pt-br.md / SKILL.es.md) ---------------------------
# cli.discover() matches only exact SKILL.md, so locale files are inert beside it:
# no installer wiring, but they must mirror the English structure one to one and
# survive vendor sync (dir-vendored skills must list them in local_only).

FRONTEND_SKILLS = [
    "brunofaust-frontend-style",
    "composition-patterns",
    "react-best-practices",
    "react-view-transitions",
    "web-design-guidelines",
]
LOCALES = ["pt-br", "es"]
FRONTEND_DIR = REPO_ROOT / "src" / "claude_all" / "skills" / "frontend"
LOCALE_PAIRS = [
    (FRONTEND_DIR / skill / "SKILL.md", FRONTEND_DIR / skill / f"SKILL.{locale}.md")
    for skill in FRONTEND_SKILLS
    for locale in LOCALES
]
# Dir-vendored skills whose locale files must be registered in vendored.json.
DIR_VENDORED_FRONTEND = ["composition-patterns", "react-best-practices", "react-view-transitions"]

FENCE = re.compile(r"```.*?```", re.DOTALL)
CODE_SPAN_LOCALE = re.compile(r"`[^`]*`", re.DOTALL)


def _code_spans(body: str) -> list[str]:
    """Inline code spans with line wrapping collapsed (a span may wrap across lines)."""
    return [" ".join(span.split()) for span in CODE_SPAN_LOCALE.findall(FENCE.sub("", body))]


LINK_TARGET = re.compile(r"\]\(([^)]+)\)")
HEADING = re.compile(r"^(#{1,6}) ", re.MULTILINE)
LIST_ITEM = re.compile(r"^(\s*)([-*+]|\d+[.)])\s+(.*)$")
CHECKBOX = re.compile(r"^\[( |x|X)\]\s+")


def _body(text: str) -> str:
    return text.split("---", 2)[2]


def _frontmatter_keys(text: str) -> list[str]:
    front_matter = text.split("---", 2)[1]
    return re.findall(r"^([A-Za-z0-9_-]+):", front_matter, re.MULTILINE)


def _table_shapes(body: str) -> list[int]:
    """Pipe (cell-boundary) count of every table line, separator rows included.

    A dropped `|` cell changes the count for that row, so comparing these
    sequences catches both missing rows and missing columns.
    """
    shapes: list[int] = []
    for line in FENCE.sub("", body).splitlines():
        if line.lstrip().startswith("|"):
            shapes.append(line.count("|"))
    return shapes


def _list_signatures(body: str) -> list[tuple[int, str, bool, tuple[str, ...], tuple[str, ...]]]:
    """Per-item list structure: indent, marker, checkbox, code spans, links.

    Comparing these sequences catches a deleted item (a signature disappears),
    a reordered item whose code spans or links differ, and a marker change
    (bullet vs ordered, renumbering, checkbox state) without comparing the
    translated prose itself.
    """
    signatures: list[tuple[int, str, bool, tuple[str, ...], tuple[str, ...]]] = []
    for line in FENCE.sub("", body).splitlines():
        match = LIST_ITEM.match(line)
        if match is None:
            continue
        indent, marker, rest = match.groups()
        kind = marker if marker[0].isdigit() else "bullet"
        signatures.append(
            (
                len(indent),
                kind,
                bool(CHECKBOX.match(rest)),
                tuple(_code_spans(line)),
                tuple(LINK_TARGET.findall(line)),
            )
        )
    return signatures


@pytest.mark.parametrize(
    ("english", "locale_file"),
    LOCALE_PAIRS,
    ids=lambda p: f"{p.parent.name}/{p.name}",
)
def test_locale_skill_mirrors_english_structure(english: Path, locale_file: Path) -> None:
    en_text = english.read_text(encoding="utf-8")
    loc_text = locale_file.read_text(encoding="utf-8")
    en_body, loc_body = _body(en_text), _body(loc_text)

    # Frontmatter: same keys in the same order; only `description` may differ,
    # and it must stay inside the published authoring limits.
    en_keys = _frontmatter_keys(en_text)
    assert _frontmatter_keys(loc_text) == en_keys, "frontmatter keys/order drifted from English"
    for key in en_keys:
        if key == "description":
            continue
        assert frontmatter_field(loc_text, key) == frontmatter_field(en_text, key), (
            f"frontmatter `{key}` must be copied unchanged from SKILL.md"
        )
    description = frontmatter_field(loc_text, "description")
    assert description, "empty description"
    assert len(description) <= 1024, f"description is {len(description)} chars"
    assert not XML_TAG.search(description), "XML tag in description"

    # Structure and code copied one to one; only prose is translated.
    assert HEADING.findall(loc_body) == HEADING.findall(en_body), "heading sequence drifted"
    assert _table_shapes(loc_body) == _table_shapes(en_body), (
        "table shape drifted (row or cell count differs from English)"
    )
    assert _list_signatures(loc_body) == _list_signatures(en_body), (
        "list structure drifted (item count, marker, code spans or links differ from English)"
    )
    assert FENCE.findall(loc_body) == FENCE.findall(en_body), "fenced code blocks must be unchanged"
    en_spans = _code_spans(en_body)
    loc_spans = _code_spans(loc_body)
    assert loc_spans == en_spans, "inline code spans must be unchanged"
    assert LINK_TARGET.findall(loc_body) == LINK_TARGET.findall(en_body), (
        "link targets must be unchanged (references/ stays in English)"
    )


def test_dir_vendored_locale_files_registered_in_local_only() -> None:
    """Unregistered files are deleted by the next vendor sync (vendor_sync dir mode)."""
    entries = {
        entry["path"]: entry
        for entry in json.loads((REPO_ROOT / "vendored.json").read_text(encoding="utf-8"))[
            "vendored"
        ]
        if entry.get("vendor_mode") == "dir"
    }
    for skill in DIR_VENDORED_FRONTEND:
        rel = f"src/claude_all/skills/frontend/{skill}"
        assert rel in entries, f"no dir-vendored entry for {skill}"
        local_only = entries[rel].get("local_only", [])
        for locale in LOCALES:
            assert f"SKILL.{locale}.md" in local_only, (
                f"{skill}: SKILL.{locale}.md missing from local_only in vendored.json"
            )
