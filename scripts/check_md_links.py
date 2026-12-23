#!/usr/bin/env python3
"""Gate: relative markdown links resolve and every resource is linked from the README.

Vendored files are exempt from the link check (kept byte-identical to upstream);
their `local_only` sidecars stay checked. README links are the proxy for "documented".

--json emits {pass, counts{markdown_files_scanned,links_resolved,resources_checked,
files_skipped_vendored}, broken_links[{file,line,target,resolved}],
unlinked_resources[{path}]}. Default human output is unchanged.
"""

import argparse
import json
import re
import subprocess
import sys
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


def check_links(registry: list[dict]) -> dict:
    """Return link-check stats and structured broken-link findings."""
    files_scanned = 0
    files_skipped_vendored = 0
    links_resolved = 0
    broken_links = []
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
                    broken_links.append(
                        {
                            "file": md.relative_to(ROOT).as_posix(),
                            "line": line_no,
                            "target": target,
                            "resolved": str((md.parent / bare).resolve()),
                        }
                    )
    return {
        "files_scanned": files_scanned,
        "files_skipped_vendored": files_skipped_vendored,
        "links_resolved": links_resolved,
        "broken_links": broken_links,
    }


def check_readme_coverage() -> dict:
    """Return README-coverage stats and structured unlinked-resource findings."""
    sys.path.insert(0, str(ROOT / "src"))
    from claude_all.cli import discover

    readme = (ROOT / "README.md").read_text()
    resources_checked = 0
    unlinked_resources = []
    for item in discover([]):
        resources_checked += 1
        if f"]({item.src.relative_to(ROOT).as_posix()})" not in readme:
            unlinked_resources.append(
                {
                    "kind": item.kind,
                    "name": item.name,
                    "path": item.src.relative_to(ROOT).as_posix(),
                }
            )
    return {
        "resources_checked": resources_checked,
        "unlinked_resources": unlinked_resources,
    }


def main(argv: list[str] | None = None) -> int:
    """Parse args, run both checks, emit JSON or human report, return exit code."""
    parser = argparse.ArgumentParser(
        description="Check markdown links resolve and resources are linked from the README."
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="emit a single machine-readable JSON object to stdout",
    )
    args = parser.parse_args(argv)

    registry = json.loads((ROOT / "vendored.json").read_text()).get("vendored", [])
    link_report = check_links(registry)
    coverage_report = check_readme_coverage()

    broken_links = link_report["broken_links"]
    unlinked_resources = coverage_report["unlinked_resources"]
    has_findings = bool(broken_links or unlinked_resources)

    if args.json:
        report = {
            "pass": not has_findings,
            "counts": {
                "markdown_files_scanned": link_report["files_scanned"],
                "links_resolved": link_report["links_resolved"],
                "resources_checked": coverage_report["resources_checked"],
                "files_skipped_vendored": link_report["files_skipped_vendored"],
            },
            "broken_links": broken_links,
            "unlinked_resources": unlinked_resources,
        }
        print(json.dumps(report))
        return 1 if has_findings else 0

    # Default path: byte-identical human-readable report.
    for bl in broken_links:
        print(f"{bl['file']}:{bl['line']}: broken-link -> {bl['target']}")
    for ur in unlinked_resources:
        print(
            f"README.md: undocumented -> {ur['kind']}/{ur['name']} (add a row linking {ur['path']})"
        )
    if has_findings:
        print(
            f"\n{len(broken_links) + len(unlinked_resources)} finding(s).",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
