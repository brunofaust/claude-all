#!/usr/bin/env python3
"""Gate: relative markdown links resolve and every resource is linked from the README.

Vendored files are exempt from the link check (kept byte-identical to upstream);
their `local_only` sidecars stay checked. README links are the proxy for "documented".

Usage:
    python3 scripts/check_md_links.py        # human-readable report (default)
    python3 scripts/check_md_links.py --json  # single machine-readable JSON object

Exit code is 1 when any finding exists, 0 otherwise — identical in both modes.
Without --json, stdout and exit code are byte-identical to today's behaviour.

JSON output shape (emitted to stdout, nothing else):
{
    "passed": bool,                    # overall pass/fail
    "markdown_files_scanned": int,     # markdown files actually inspected
    "links_resolved": int,             # link targets existence-checked
    "resources_checked": int,          # resources checked against the README
    "files_skipped_vendored": int,     # markdown files skipped as vendored
    "broken_links": [                  # one entry per unresolvable relative link
        {"file": str, "line": int, "target": str, "resolved": str}
    ],
    "unlinked_resources": [            # one entry per resource missing from README
        {"kind": str, "name": str, "src": str}
    ],
}
Diagnostics, if any, go to stderr; stdout carries only the JSON object.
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


def check_links(registry: list[dict], stats: dict[str, int] | None = None) -> list[dict]:
    findings: list[dict] = []
    files_scanned = 0
    files_skipped = 0
    links_resolved = 0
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
                links_resolved += 1
                if not (md.parent / bare).resolve().exists():
                    rel = md.relative_to(ROOT)
                    findings.append(
                        {
                            "file": rel.as_posix(),
                            "line": line_no,
                            "target": target,
                            "resolved": str((md.parent / bare).resolve()),
                        }
                    )
    if stats is not None:
        stats["markdown_files_scanned"] = files_scanned
        stats["links_resolved"] = links_resolved
        stats["files_skipped_vendored"] = files_skipped
    return findings


def check_readme_coverage(
    stats: dict[str, int] | None = None,
) -> list[dict]:
    sys.path.insert(0, str(ROOT / "src"))
    from claude_all.cli import discover

    readme = (ROOT / "README.md").read_text()
    resources_checked = 0
    findings: list[dict] = []
    for item in discover([]):
        resources_checked += 1
        if f"]({item.src.relative_to(ROOT).as_posix()})" not in readme:
            findings.append(
                {
                    "kind": item.kind,
                    "name": item.name,
                    "src": item.src.relative_to(ROOT).as_posix(),
                }
            )
    if stats is not None:
        stats["resources_checked"] = resources_checked
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check markdown links resolve and every resource is linked from the README."
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="emit a single machine-readable JSON object to stdout instead of the human report",
    )
    args = parser.parse_args(argv)

    registry = json.loads((ROOT / "vendored.json").read_text()).get("vendored", [])
    stats: dict[str, int] = {
        "markdown_files_scanned": 0,
        "links_resolved": 0,
        "resources_checked": 0,
        "files_skipped_vendored": 0,
    }
    link_findings = check_links(registry, stats)
    resource_findings = check_readme_coverage(stats)
    findings = link_findings + resource_findings

    if args.json:
        report = {
            "passed": not findings,
            "markdown_files_scanned": stats["markdown_files_scanned"],
            "links_resolved": stats["links_resolved"],
            "resources_checked": stats["resources_checked"],
            "files_skipped_vendored": stats["files_skipped_vendored"],
            "broken_links": link_findings,
            "unlinked_resources": resource_findings,
        }
        print(json.dumps(report))
        return 0

    for finding in link_findings:
        print(f"{finding['file']}:{finding['line']}: broken-link -> {finding['target']}")
    for finding in resource_findings:
        print(
            f"README.md: undocumented -> {finding['kind']}/{finding['name']} "
            f"(add a row linking {finding['src']})"
        )
    if findings:
        print(f"\n{len(findings)} finding(s).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
