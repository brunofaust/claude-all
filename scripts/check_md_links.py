#!/usr/bin/env python3
"""Gate: relative markdown links resolve and every resource is linked from the README.

--json prints one object to stdout:
{"pass": bool, "counts": {markdown_files_scanned,
 links_examined, resources_checked, files_skipped_vendored},
 "broken_links": [{file, target, resolved}],
 "unlinked_resources": [{path}]}

Paths are repo-relative. Diagnostics go to stderr; --json stdout is pure JSON.
Exit 0 clean, 1 findings.
"""

import argparse
import json
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# [label](target) — skip images, absolute URLs, anchors and mailto. A leading `/` is
# a site-absolute URL (the SEO skill's llms.txt examples), never a repo path.
LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
SKIP_PREFIX = ("http://", "https://", "mailto:", "#", "tel:", "/")
FENCE = re.compile(r"^\s*(```|~~~)")
# Inline code spans are not links: `def first[T](...)` reads as [T](...).
CODE_SPAN = re.compile(r"`[^`]*`")


@dataclass
class BrokenLink:
    """A relative markdown link whose target does not resolve on disk."""

    file: str  # containing file, repo-relative
    line_no: int  # line number
    target: str  # raw link target
    resolved: str  # resolved path that does not exist


@dataclass
class UnlinkedResource:
    """A discovered resource with no row linking it from the README."""

    path: str  # resource path, relative to repository root
    kind: str  # resource kind (e.g. "skill", "agent", "hook")
    name: str  # resource name


def is_vendored(path: Path, registry: list[dict]) -> bool:
    for entry in registry:
        base = ROOT / entry["path"]
        if base not in path.parents:
            continue
        if path.name in entry.get("local_only", []):
            return False
        # vendor_mode "dir" copies the whole tree and lists no individual files.
        if entry.get("vendor_mode") == "dir" or path.name in entry.get("files", []):
            return True
    return False


def strip_code_blocks(text: str) -> list[tuple[int, str]]:
    lines, inside = [], False
    for line_no, line in enumerate(text.splitlines(), 1):
        if FENCE.match(line):
            inside = not inside
            continue
        if not inside:
            lines.append((line_no, line))
    return lines


def tracked_markdown() -> list[Path]:
    out = subprocess.run(
        ["git", "ls-files", "-z", "*.md"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return [ROOT / p for p in out.split("\0") if p]


def check_links(registry: list[dict]) -> tuple[list[BrokenLink], dict[str, int]]:
    findings: list[BrokenLink] = []
    counts = {
        "markdown_files_scanned": 0,
        "links_examined": 0,
        "files_skipped_vendored": 0,
    }
    for md in tracked_markdown():
        if is_vendored(md, registry):
            counts["files_skipped_vendored"] += 1
            continue
        if not md.exists():
            # `git ls-files` reflects the INDEX: a tracked file deleted from the
            # working tree but not yet re-staged (`git rm`/`git add`) still shows up
            # here. Nothing left to check its links against.
            continue
        counts["markdown_files_scanned"] += 1
        for line_no, line in strip_code_blocks(md.read_text()):
            for target in LINK.findall(CODE_SPAN.sub("", line)):
                if target.startswith(SKIP_PREFIX):
                    continue
                bare = target.split("#", 1)[0]
                if not bare:
                    continue  # pure anchor
                counts["links_examined"] += 1
                if not (md.parent / bare).resolve().exists():
                    resolved = (md.parent / bare).resolve()
                    try:
                        resolved_rel = resolved.relative_to(ROOT).as_posix()
                    except ValueError:
                        resolved_rel = resolved.as_posix()
                    findings.append(
                        BrokenLink(
                            file=md.relative_to(ROOT).as_posix(),
                            line_no=line_no,
                            target=target,
                            resolved=resolved_rel,
                        )
                    )
    return findings, counts


def check_readme_coverage() -> tuple[list[UnlinkedResource], int]:
    sys.path.insert(0, str(ROOT / "src"))
    from claude_all.cli import discover

    readme = (ROOT / "README.md").read_text()
    items = list(discover([]))
    resources_checked = len(items)
    return [
        UnlinkedResource(
            path=item.src.relative_to(ROOT).as_posix(),
            kind=item.kind,
            name=item.name,
        )
        for item in items
        if f"]({item.src.relative_to(ROOT).as_posix()})" not in readme
    ], resources_checked


def render_human(
    broken_links: list[BrokenLink], unlinked_resources: list[UnlinkedResource]
) -> list[str]:
    """Render the byte-identical human-readable report lines."""
    lines: list[str] = []
    for bl in broken_links:
        lines.append(f"{bl.file}:{bl.line_no}: broken-link -> {bl.target}")
    for ur in unlinked_resources:
        lines.append(
            f"README.md: undocumented -> {ur.kind}/{ur.name} (add a row linking {ur.path})"
        )
    return lines


def build_report(
    broken_links: list[BrokenLink],
    unlinked_resources: list[UnlinkedResource],
    counts: dict[str, int],
) -> dict:
    """Build the machine-readable JSON report object."""
    return {
        "pass": not broken_links and not unlinked_resources,
        "counts": {
            "markdown_files_scanned": counts["markdown_files_scanned"],
            "links_examined": counts["links_examined"],
            "resources_checked": counts["resources_checked"],
            "files_skipped_vendored": counts["files_skipped_vendored"],
        },
        "broken_links": [
            {"file": bl.file, "target": bl.target, "resolved": bl.resolved} for bl in broken_links
        ],
        "unlinked_resources": [{"path": ur.path} for ur in unlinked_resources],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--json",
        action="store_true",
        help="emit a machine-readable JSON report to stdout instead of the human report",
    )
    args = parser.parse_args()

    registry = json.loads((ROOT / "vendored.json").read_text()).get("vendored", [])
    broken_links, link_counts = check_links(registry)
    unlinked_resources, resources_checked = check_readme_coverage()

    counts = {
        **link_counts,
        "resources_checked": resources_checked,
    }

    if args.json:
        report = build_report(broken_links, unlinked_resources, counts)
        print(json.dumps(report))
    else:
        for line in render_human(broken_links, unlinked_resources):
            print(line)

    findings_count = len(broken_links) + len(unlinked_resources)
    if findings_count:
        print(f"\n{findings_count} finding(s).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
