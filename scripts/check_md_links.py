#!/usr/bin/env python3
"""Gate: relative markdown links resolve; every resource is linked from README.

Vendored files are exempt; `local_only` sidecars stay checked. README links are
the proxy for "documented".

--json emits one JSON object on stdout instead of the human-readable report.
Human output stays default and byte-identical; exit codes identical in both
modes; diagnostics go to stderr.

{"pass": bool, "counts": {...}, "broken_links": [{file, line, target, resolved}],
 "unlinked_resources": [str, ...]}
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

__all__ = [
    "check_links",
    "check_readme_coverage",
    "is_vendored",
    "main",
    "scan_links",
    "scan_readme_coverage",
    "strip_code_blocks",
    "tracked_markdown",
]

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


def scan_links(registry: list[dict]) -> dict:
    """Structured link scan: counts and per-target detail for links checked."""
    files_scanned = 0
    links_checked = 0
    files_skipped_vendored = 0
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
                links_checked += 1
                resolved = (md.parent / bare).resolve()
                if not resolved.exists():
                    broken_links.append(
                        {
                            "file": md.relative_to(ROOT).as_posix(),
                            "line": line_no,
                            "target": target,
                            "resolved": str(resolved),
                        }
                    )

    return {
        "files_scanned": files_scanned,
        "links_checked": links_checked,
        "links_broken": len(broken_links),
        "broken_links": broken_links,
        "files_skipped_vendored": files_skipped_vendored,
    }


def check_links(registry: list[dict]) -> list[str]:
    """Backward-compatible human-readable findings (unchanged output)."""
    result = scan_links(registry)
    return [
        f"{b['file']}:{b['line']}: broken-link -> {b['target']}" for b in result["broken_links"]
    ]


def scan_readme_coverage() -> dict:
    """Structured README-coverage scan: counts and per-resource detail."""
    sys.path.insert(0, str(ROOT / "src"))
    from claude_all.cli import discover

    readme = (ROOT / "README.md").read_text()
    unlinked_resources = []
    resources_checked = 0
    for item in discover([]):
        resources_checked += 1
        rel = item.src.relative_to(ROOT).as_posix()
        if f"]({rel})" not in readme:
            unlinked_resources.append(
                {
                    "kind": item.kind,
                    "name": item.name,
                    "path": rel,
                }
            )

    return {
        "resources_checked": resources_checked,
        "resources_unlinked": len(unlinked_resources),
        "unlinked_resources": unlinked_resources,
    }


def check_readme_coverage() -> list[str]:
    """Backward-compatible human-readable findings (unchanged output)."""
    result = scan_readme_coverage()
    return [
        f"README.md: undocumented -> {r['kind']}/{r['name']} (add a row linking {r['path']})"
        for r in result["unlinked_resources"]
    ]


def main(argv: list[str] | None = None) -> int:
    registry = json.loads((ROOT / "vendored.json").read_text()).get("vendored", [])

    parser = argparse.ArgumentParser(
        description=(
            "Gate: relative markdown links resolve and every resource is linked from the README."
        )
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="emit a machine-readable JSON report on stdout instead of the human-readable report",
    )
    args = parser.parse_args(argv)

    link_result = scan_links(registry)
    readme_result = scan_readme_coverage()

    link_findings = [
        f"{b['file']}:{b['line']}: broken-link -> {b['target']}"
        for b in link_result["broken_links"]
    ]
    readme_findings = [
        f"README.md: undocumented -> {r['kind']}/{r['name']} (add a row linking {r['path']})"
        for r in readme_result["unlinked_resources"]
    ]
    findings = link_findings + readme_findings

    if args.json:
        report = {
            "pass": not findings,
            "counts": {
                "markdown_files_scanned": link_result["files_scanned"],
                "links_checked": link_result["links_checked"],
                "links_broken": link_result["links_broken"],
                "resources_checked": readme_result["resources_checked"],
                "resources_unlinked": readme_result["resources_unlinked"],
                "files_skipped_vendored": link_result["files_skipped_vendored"],
            },
            "broken_links": link_result["broken_links"],
            "unlinked_resources": [r["path"] for r in readme_result["unlinked_resources"]],
        }
        print(json.dumps(report, indent=2))
    else:
        for finding in findings:
            print(finding)

    if findings:
        print(f"\n{len(findings)} finding(s).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
