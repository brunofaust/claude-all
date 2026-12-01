#!/usr/bin/env python3
"""Gate: relative markdown links resolve and every resource is linked from the README.

Vendored files are exempt from the link check; their `local_only` sidecars stay checked.
README links are the proxy for "documented".

--json emits one JSON object on stdout with: passed, files_scanned, links_resolved,
files_skipped_vendored, resources_checked, broken_links[{file,line,target,resolved}],
unlinked_resources[{kind,name,path}]. Diagnostics go to stderr; exit codes match default mode.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# [label](target) — skip images, absolute URLs, anchors and mailto. A leading `/` is
# a site-absolute URL (the SEO skill's llms.txt examples), never a repo path.
LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
SKIP_PREFIX = ("http://", "https://", "mailto:", "#", "tel:", "/")
FENCE = re.compile(r"^\s*(```|~~~)")
# Inline code spans are not links: `def first[T](...)` reads as [T](...).
CODE_SPAN = re.compile(r"`[^`]*`")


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


@dataclass
class BrokenLink:
    """A relative markdown link whose target does not exist on disk."""

    file: str  # file path
    line: int  # line number
    target: str  # link target
    resolved: str  # resolved path


@dataclass
class LinkCheckResult:
    """Result of checking relative links in all non-vendored markdown files."""

    broken_links: list[BrokenLink]
    files_scanned: int
    links_resolved: int
    files_skipped_vendored: int


@dataclass
class UnlinkedResource:
    """A resource not linked from the README."""

    kind: str  # agents | skills | plugins | ...
    name: str  # resource name
    path: str  # relative path of the resource file


@dataclass
class CoverageCheckResult:
    """Result of checking that every discovered resource is linked from the README."""

    unlinked_resources: list[UnlinkedResource]
    resources_checked: int


def check_links(registry: list[dict]) -> LinkCheckResult:
    broken_links: list[BrokenLink] = []
    files_scanned = 0
    links_resolved = 0
    files_skipped_vendored = 0

    for md in tracked_markdown():
        if is_vendored(md, registry):
            files_skipped_vendored += 1
            continue
        if not md.exists():
            # `git ls-files` reflects the INDEX: a tracked file deleted from the
            # working tree but not yet re-staged (`git rm`/`git add`) still shows up
            # here. Nothing left to check its links against.
            continue
        files_scanned += 1
        for line_no, line in strip_code_blocks(md.read_text()):
            for target in LINK.findall(CODE_SPAN.sub("", line)):
                if target.startswith(SKIP_PREFIX):
                    continue
                bare = target.split("#", 1)[0]
                if not bare:
                    continue  # pure anchor
                links_resolved += 1
                if not (md.parent / bare).resolve().exists():
                    rel = md.relative_to(ROOT)
                    resolved = (md.parent / bare).resolve()
                    broken_links.append(
                        BrokenLink(
                            file=rel.as_posix(),
                            line=line_no,
                            target=target,
                            resolved=str(resolved),
                        )
                    )

    return LinkCheckResult(
        broken_links=broken_links,
        files_scanned=files_scanned,
        links_resolved=links_resolved,
        files_skipped_vendored=files_skipped_vendored,
    )


def check_readme_coverage() -> CoverageCheckResult:
    sys.path.insert(0, str(ROOT / "src"))
    from claude_all.cli import discover

    readme = (ROOT / "README.md").read_text()
    unlinked: list[UnlinkedResource] = []
    resources_checked = 0
    for item in discover([]):
        resources_checked += 1
        if f"]({item.src.relative_to(ROOT).as_posix()})" not in readme:
            unlinked.append(
                UnlinkedResource(
                    kind=item.kind,
                    name=item.name,
                    path=item.src.relative_to(ROOT).as_posix(),
                )
            )

    return CoverageCheckResult(
        unlinked_resources=unlinked,
        resources_checked=resources_checked,
    )


def format_link_finding(broken: BrokenLink) -> str:
    """Format a broken-link finding in the human-readable style (byte-identical)."""
    return f"{broken.file}:{broken.line}: broken-link -> {broken.target}"


def format_coverage_finding(unlinked: UnlinkedResource) -> str:
    """Format an unlinked-resource finding in the human-readable style (byte-identical)."""
    return (
        f"README.md: undocumented -> {unlinked.kind}/{unlinked.name} "
        f"(add a row linking {unlinked.path})"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check markdown links resolve and resources are README-linked."
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="emit machine-readable JSON instead of human-readable report",
    )
    args = parser.parse_args(argv)

    registry = json.loads((ROOT / "vendored.json").read_text()).get("vendored", [])
    link_result = check_links(registry)
    coverage_result = check_readme_coverage()

    passed = not link_result.broken_links and not coverage_result.unlinked_resources

    if args.json:
        output = {
            "passed": passed,
            "files_scanned": link_result.files_scanned,
            "links_resolved": link_result.links_resolved,
            "files_skipped_vendored": link_result.files_skipped_vendored,
            "resources_checked": coverage_result.resources_checked,
            "broken_links": [asdict(b) for b in link_result.broken_links],
            "unlinked_resources": [asdict(u) for u in coverage_result.unlinked_resources],
        }
        print(json.dumps(output))
    else:
        for broken in link_result.broken_links:
            print(format_link_finding(broken))
        for unlinked in coverage_result.unlinked_resources:
            print(format_coverage_finding(unlinked))
        if not passed:
            total = len(link_result.broken_links) + len(coverage_result.unlinked_resources)
            print(f"\n{total} finding(s).", file=sys.stderr)

    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
