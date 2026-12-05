#!/usr/bin/env python3
"""Gate: relative markdown links resolve and every resource is linked from the README.

Vendored files are exempt; their `local_only` sidecars stay checked.

JSON output (--json): {"pass": bool, "markdown_files_scanned": int,
"links_checked": int, "resources_checked": int, "files_skipped_vendored": int,
"broken_links": [{"file": str, "link": str, "resolved": str}],
"unlinked_resources": [{"path": str}]}
Paths are repo-relative; "resolved" may be absolute if it escapes ROOT.
"""

__all__ = ["check_links", "check_readme_coverage", "scan_links", "scan_readme_coverage"]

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
    file: str  # repo-relative path
    link: str  # raw link target
    resolved: str  # path that did not exist
    line_no: int  # human output only


@dataclass
class UnlinkedResource:
    path: str  # path relative to repo root
    kind: str  # resource kind (human output only, not in JSON)
    name: str  # resource name (human output only, not in JSON)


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


def scan_links(
    registry: list[dict],
) -> tuple[list[BrokenLink], int, int, int]:
    """Scan markdown files for broken links.

    Returns (broken_links, markdown_files_scanned, links_checked, files_skipped_vendored).
    """
    broken: list[BrokenLink] = []
    files_scanned = 0
    links_checked = 0
    files_skipped = 0
    for md in tracked_markdown():
        if is_vendored(md, registry):
            files_skipped += 1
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
                links_checked += 1
                resolved = (md.parent / bare).resolve()
                if not resolved.exists():
                    try:
                        rel_resolved = resolved.relative_to(ROOT)
                    except ValueError:
                        rel_resolved = resolved
                    broken.append(
                        BrokenLink(
                            file=md.relative_to(ROOT).as_posix(),
                            link=target,
                            resolved=str(rel_resolved),
                            line_no=line_no,
                        )
                    )
    return broken, files_scanned, links_checked, files_skipped


def check_links(registry: list[dict]) -> list[str]:
    broken, _, _, _ = scan_links(registry)
    return [f"{bl.file}:{bl.line_no}: broken-link -> {bl.link}" for bl in broken]


def scan_readme_coverage() -> tuple[list[UnlinkedResource], int]:
    """Scan discovered resources for README coverage.

    Returns (unlinked_resources, resources_checked).
    """
    sys.path.insert(0, str(ROOT / "src"))
    from claude_all.cli import discover

    readme = (ROOT / "README.md").read_text()
    unlinked: list[UnlinkedResource] = []
    resources_checked = 0
    for item in discover([]):
        resources_checked += 1
        src_rel = item.src.relative_to(ROOT).as_posix()
        if f"]({src_rel})" not in readme:
            unlinked.append(
                UnlinkedResource(
                    path=src_rel,
                    kind=item.kind,
                    name=item.name,
                )
            )
    return unlinked, resources_checked


def check_readme_coverage() -> list[str]:
    unlinked, _ = scan_readme_coverage()
    return [
        f"README.md: undocumented -> {ur.kind}/{ur.name} (add a row linking {ur.path})"
        for ur in unlinked
    ]


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Check that markdown links resolve and resources are README-linked."
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="emit machine-readable JSON instead of the human-readable report",
    )
    args = parser.parse_args()

    registry = json.loads((ROOT / "vendored.json").read_text()).get("vendored", [])

    if args.json:
        broken, files_scanned, links_checked, files_skipped = scan_links(registry)
        unlinked, resources_checked = scan_readme_coverage()
        findings_count = len(broken) + len(unlinked)

        report = {
            "pass": findings_count == 0,
            "markdown_files_scanned": files_scanned,
            "links_checked": links_checked,
            "resources_checked": resources_checked,
            "files_skipped_vendored": files_skipped,
            "broken_links": [
                {"file": bl.file, "link": bl.link, "resolved": bl.resolved} for bl in broken
            ],
            "unlinked_resources": [{"path": ur.path} for ur in unlinked],
        }
        print(json.dumps(report))
        if findings_count:
            print(f"\n{findings_count} finding(s).", file=sys.stderr)
        return 1 if findings_count else 0

    findings = check_links(registry) + check_readme_coverage()
    for finding in findings:
        print(finding)
    if findings:
        print(f"\n{len(findings)} finding(s).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
