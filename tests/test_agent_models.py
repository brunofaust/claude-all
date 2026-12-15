"""Every shipped agent pins a current-generation Claude model ID.

A model bump touches every agent by hand; this keeps a stale or bare-alias
``model:`` from slipping through the next one.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
AGENTS_DIR = REPO_ROOT / "src" / "claude_all" / "agents"
CURRENT_MODELS = {"claude-haiku-5-5", "claude-sonnet-5-5", "claude-opus-5-5", "claude-fable-5-2"}
MODEL_LINE = re.compile(r"^model:\s*(\S+)\s*$", re.MULTILINE)
# Covers the full ID, the bare slug, and prose forms ("Haiku 4.5" / "haiku-4-5").
STALE_HAIKU_PATTERN = re.compile(
    r"claude-haiku-4-5|(?<![\w-])haiku[- ]4[.\-]?5(?![\w-])", re.IGNORECASE
)
# Dated design record: its whole Claude-to-Codex mapping table is superseded
# (the current rendering omits model configuration entirely), so the old
# identifier there is an intentional historical reference.
HISTORICAL_EXCEPTIONS = {
    REPO_ROOT
    / "docs"
    / "superpowers"
    / "specs"
    / "2026-08-26-codex-artifact-installation-design.md",
}


def agent_files() -> list[Path]:
    """Return every agent definition file shipped by the installer."""
    return sorted(AGENTS_DIR.glob("*/*/agent.md"))


def test_every_agent_is_a_folder() -> None:
    """Agents live at ``<category>/<name>/agent.md``; a flat ``<category>/<name>.md`` is ignored."""
    flat = sorted(str(path.relative_to(AGENTS_DIR)) for path in AGENTS_DIR.glob("*/*.md"))
    assert not flat, f"Move these into <name>/agent.md folders: {flat}"


@pytest.mark.parametrize(
    "agent", agent_files(), ids=lambda path: path.parent.name + "/" + path.name
)
def test_agent_model_is_current_generation(agent: Path) -> None:
    """The frontmatter ``model:`` is one of the current full model IDs.

    Args:
        agent: Agent definition file.
    """
    front_matter = agent.read_text(encoding="utf-8").split("---", 2)[1]
    match = MODEL_LINE.search(front_matter)

    assert match is not None, f"{agent} has no model: line"
    assert match.group(1) in CURRENT_MODELS


def test_no_stale_haiku_model_identifier_in_repo() -> None:
    """No file names the old Haiku identifier outside dated historical records."""
    listed = subprocess.run(
        ["git", "ls-files", "-z"],
        cwd=REPO_ROOT,
        check=True,
        capture_output=True,
    ).stdout
    tracked = [REPO_ROOT / name for name in listed.decode("utf-8").split("\0") if name]
    # Include this file so the guard cannot be weakened by editing it; its own
    # pattern definitions (which necessarily name the stale forms) are exempt.
    tracked.append(Path(__file__).resolve())
    hits: list[str] = []
    unreadable: list[str] = []
    for path in tracked:
        if path in HISTORICAL_EXCEPTIONS or path == Path(__file__).resolve():
            continue
        if not path.is_file():
            if path.is_dir():  # tracked symlink to a directory holds no text
                continue
            unreadable.append(str(path.relative_to(REPO_ROOT)))
            continue
        try:
            data = path.read_bytes()
        except OSError:
            unreadable.append(str(path.relative_to(REPO_ROOT)))
            continue
        if STALE_HAIKU_PATTERN.search(data.decode("utf-8", errors="ignore")):
            hits.append(str(path.relative_to(REPO_ROOT)))

    assert not unreadable, f"Tracked files could not be read: {unreadable}"
    assert not hits, f"Replace stale Haiku 4.5 identifiers with claude-haiku-5-5 in: {hits}"
