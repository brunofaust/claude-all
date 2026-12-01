#!/usr/bin/env python3
"""Gate: relative markdown links resolve; resources are README-linked. Vendored exempt;
local_only sidecars stay checked. --json: JSON object to stdout; diagnostics to stderr;
exit codes same. Shape: {"passed": bool, "counts": {"markdown_files_scanned":
int, "links_resolved": int, "resources_checked": int, "files_skipped_vendored": int},
"broken_links": [{"file": str, "line": int, "link_target": str, "resolved_path": str}],
"unlinked_resources": [{"path": str, "kind": str, "name": str}]}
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
    """Return (records, counts); record: file, line, link_target, resolved_path;
    counts: scanned, resolved, vendored_skipped."""
    broken: list[dict] = []
    counts = {
        "markdown_files_scanned": 0,
        "links_resolved": 0,
        "files_skipped_vendored": 0,
    }
    for md in tracked_markdown():
        if is_vendored(md, registry):
            counts["files_skipped_vendored"] += 1
            continue
        if not md.exists():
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
                    rel = md.relative_to(ROOT)
                    broken.append(
                        {
                            "file": str(rel),
                            "line": line_no,
                            "link_target": target,
                            "resolved_path": str((md.parent / bare).resolve()),
                        }
                    )
    return broken, counts


def check_readme_coverage() -> tuple[list[dict], int]:
    """Return (unlinked_resource_records, resources_checked).

    Record: {"path": str, "kind": str, "name": str}
    """
    sys.path.insert(0, str(ROOT / "src"))
    from claude_all.cli import discover

    readme = (ROOT / "README.md").read_text()
    records: list[dict] = []
    resources_checked = 0
    for item in discover([]):
        resources_checked += 1
        rel_posix = item.src.relative_to(ROOT).as_posix()
        if f"]({rel_posix})" not in readme:
            records.append(
                {
                    "path": rel_posix,
                    "kind": item.kind,
                    "name": item.name,
                }
            )
    return records, resources_checked


def format_broken_link(record: dict) -> str:
    return f"{record['file']}:{record['line']}: broken-link -> {record['link_target']}"


def format_unlinked_resource(record: dict) -> str:
    return (
        f"README.md: undocumented -> {record['kind']}/{record['name']} "
        f"(add a row linking {record['path']})"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check relative markdown links resolve and resources are README-linked."
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit a single machine-readable JSON object to stdout instead of the human report.",
    )
    args = parser.parse_args(argv)

    registry = json.loads((ROOT / "vendored.json").read_text()).get("vendored", [])
    broken_links, link_counts = check_links(registry)
    unlinked_resources, resources_checked = check_readme_coverage()

    all_counts = {
        "markdown_files_scanned": link_counts["markdown_files_scanned"],
        "links_resolved": link_counts["links_resolved"],
        "resources_checked": resources_checked,
        "files_skipped_vendored": link_counts["files_skipped_vendored"],
    }

    findings: list[str] = []
    findings.extend(format_broken_link(r) for r in broken_links)
    findings.extend(format_unlinked_resource(r) for r in unlinked_resources)

    passed = not findings

    if args.json:
        result = {
            "passed": passed,
            "counts": all_counts,
            "broken_links": broken_links,
            "unlinked_resources": unlinked_resources,
        }
        print(json.dumps(result))
        return 1 if findings else 0

    for finding in findings:
        print(finding)
    if findings:
        print(f"\n{len(findings)} finding(s).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
