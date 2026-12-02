#!/usr/bin/env python3
"""Gate: relative markdown links resolve and every resource is linked from the README.

Vendored files are exempt from the link check; their local_only sidecars stay checked.

Two checks:
  1. every relative markdown link in tracked non-vendored markdown files resolves;
  2. every resource from claude_all.cli.discover is linked from README.md.

Default: human-readable report to stdout; exit 1 on findings, 0 clean.
--json: emit one machine-readable JSON object to stdout (nothing else), same exit code.
JSON shape:
  pass: bool
  counts: {markdown_files_scanned, links_resolved, resources_checked,
           files_skipped_as_vendored}
  broken_links: [{file, line, target, resolved}]
  unlinked_resources: [{path}]
Diagnostics go to stderr.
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


def check_links(registry: list[dict]) -> tuple[list[dict], dict]:
    broken_links: list[dict] = []
    counts = {
        "markdown_files_scanned": 0,
        "links_resolved": 0,
        "files_skipped_as_vendored": 0,
    }
    for md in tracked_markdown():
        if is_vendored(md, registry):
            counts["files_skipped_as_vendored"] += 1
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
                counts["links_resolved"] += 1
                if not (md.parent / bare).resolve().exists():
                    broken_links.append(
                        {
                            "file": md.relative_to(ROOT).as_posix(),
                            "line": line_no,
                            "target": target,
                            "resolved": str((md.parent / bare).resolve()),
                        }
                    )
    return broken_links, counts


def check_readme_coverage() -> tuple[list[dict], int]:
    sys.path.insert(0, str(ROOT / "src"))
    from claude_all.cli import discover

    readme = (ROOT / "README.md").read_text()
    unlinked: list[dict] = []
    resources_checked = 0
    for item in discover([]):
        resources_checked += 1
        rel = item.src.relative_to(ROOT).as_posix()
        if f"]({rel})" not in readme:
            unlinked.append({"path": rel, "kind": item.kind, "name": item.name})
    return unlinked, resources_checked


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check markdown links resolve and resources are linked from the README."
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="emit a single machine-readable JSON object to stdout instead of the human report",
    )
    args = parser.parse_args(argv)

    registry = json.loads((ROOT / "vendored.json").read_text()).get("vendored", [])
    broken_links, link_counts = check_links(registry)
    unlinked_resources, resources_checked = check_readme_coverage()

    result = {
        "pass": not broken_links and not unlinked_resources,
        "counts": {
            "markdown_files_scanned": link_counts["markdown_files_scanned"],
            "links_resolved": link_counts["links_resolved"],
            "resources_checked": resources_checked,
            "files_skipped_as_vendored": link_counts["files_skipped_as_vendored"],
        },
        "broken_links": broken_links,
        "unlinked_resources": unlinked_resources,
    }

    if args.json:
        print(json.dumps(result))
        return 1 if (broken_links or unlinked_resources) else 0

    findings = [f"{b['file']}:{b['line']}: broken-link -> {b['target']}" for b in broken_links]
    findings += [
        f"README.md: undocumented -> {u['kind']}/{u['name']} (add a row linking {u['path']})"
        for u in unlinked_resources
    ]
    for finding in findings:
        print(finding)
    if findings:
        print(f"\n{len(findings)} finding(s).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
