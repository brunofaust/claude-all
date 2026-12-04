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
