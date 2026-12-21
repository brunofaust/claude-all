#!/usr/bin/env python3
"""Gate: relative markdown links resolve and every resource is linked from the README.

Vendored files are exempt from the link check (kept byte-identical to upstream);
their `local_only` sidecars stay checked. README links are the proxy for "documented".

Usage:
    python scripts/check_md_links.py          # human-readable report (default)
    python scripts/check_md_links.py --json   # single machine-readable JSON object

With --json, stdout contains exactly one JSON object and nothing else:

{
  "pass": bool,                          # overall pass/fail
  "counts": {
    "markdown_files_scanned": int,       # markdown files actually scanned
    "links_examined": int,               # non-skipped, non-anchor links examined
                                         # (denominator; broken links reported separately)
    "resources_checked": int,            # resources discovered via cli.discover
    "files_skipped_as_vendored": int,    # vendored markdown files skipped
  },
  "broken_links": [                      # one entry per link whose target does not exist
    {"file": str, "line": int, "target": str, "resolved_path": str},
    ...
  ],
  "unlinked_resources": [                # one entry per resource not linked from README
    {"kind": str, "name": str, "src": str, "path": str},
    ...
  ],
}

Without --json, stdout and exit codes are unchanged. Exit codes are identical in
both modes for the same input.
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
    """Scan tracked markdown files for broken relative links.

    Returns a dict with counts (files_scanned, links_examined, vendored_skipped)
    and a list of broken_link records: {file, line, target, resolved_path}.
    """
    files_scanned = 0
    links_examined = 0
    vendored_skipped = 0
    broken_links = []
    for md in tracked_markdown():
        if is_vendored(md, registry):
            vendored_skipped += 1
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
                links_examined += 1
                resolved = (md.parent / bare).resolve()
                if not resolved.exists():
                    rel = md.relative_to(ROOT)
                    broken_links.append(
                        {
                            "file": rel.as_posix(),
                            "line": line_no,
                            "target": target,
                            "resolved_path": resolved.as_posix(),
                        }
                    )
    return {
        "files_scanned": files_scanned,
        "links_examined": links_examined,
        "vendored_skipped": vendored_skipped,
        "broken_links": broken_links,
    }


def check_readme_coverage() -> dict:
    """Return resources not linked from the README.

    Returns a dict with resources_checked and a list of unlinked_resource records:
    {kind, name, src, path}.
    """
    sys.path.insert(0, str(ROOT / "src"))
    from claude_all.cli import discover

    readme = (ROOT / "README.md").read_text()
    unlinked_resources = []
    resources_checked = 0
    for item in discover([]):
        resources_checked += 1
        src_rel = item.src.relative_to(ROOT).as_posix()
        if f"]({src_rel})" not in readme:
            unlinked_resources.append(
                {
                    "kind": item.kind,
                    "name": item.name,
                    "src": src_rel,
                    "path": src_rel,
                }
            )
    return {
        "resources_checked": resources_checked,
        "unlinked_resources": unlinked_resources,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Check that relative markdown links resolve and every resource "
        "is linked from the README.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="emit a single machine-readable JSON object to stdout instead of the "
        "human-readable report",
    )
    args = parser.parse_args()

    registry = json.loads((ROOT / "vendored.json").read_text()).get("vendored", [])
    link_report = check_links(registry)
    coverage_report = check_readme_coverage()

    broken_links = link_report["broken_links"]
    unlinked_resources = coverage_report["unlinked_resources"]
    findings_count = len(broken_links) + len(unlinked_resources)

    if args.json:
        result = {
            "pass": findings_count == 0,
            "counts": {
                "markdown_files_scanned": link_report["files_scanned"],
                "links_examined": link_report["links_examined"],
                "resources_checked": coverage_report["resources_checked"],
                "files_skipped_as_vendored": link_report["vendored_skipped"],
            },
            "broken_links": broken_links,
            "unlinked_resources": unlinked_resources,
        }
        print(json.dumps(result))
        return 0 if findings_count == 0 else 1

    for item in broken_links:
        print(f"{item['file']}:{item['line']}: broken-link -> {item['target']}")
    for item in unlinked_resources:
        print(
            f"README.md: undocumented -> {item['kind']}/{item['name']} "
            f"(add a row linking {item['src']})"
        )
    if findings_count:
        print(f"\n{findings_count} finding(s).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
