#!/usr/bin/env python3
"""Gate: relative markdown links resolve and every resource is linked from the README.

Vendored files are exempt from the link check; their `local_only` sidecars stay
checked. README links are the proxy for "documented".

--json mode: emit one JSON object to stdout (nothing else), same exit code as
human mode; diagnostics go to stderr. Shape:
{
  "pass": bool,
  "counts": {"markdown_files_scanned", "links_resolved", "resources_checked",
             "files_skipped_vendored"},
  "broken_links": [{"file", "line", "target", "resolved_path"}],
  "unlinked_resources": [{"kind", "name", "path"}]
}

Without --json, stdout output and exit codes are unchanged.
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
    """Return (broken_links, counts): {"file","line","target","resolved_path"}.
    counts: markdown_files_scanned/links_resolved/files_skipped_vendored."""
    broken_links = []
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
                resolved = (md.parent / bare).resolve()
                if not resolved.exists():
                    rel = md.relative_to(ROOT)
                    broken_links.append(
                        {
                            "file": str(rel),
                            "line": line_no,
                            "target": target,
                            "resolved_path": str(resolved),
                        }
                    )
    return broken_links, counts


def check_readme_coverage() -> tuple[list[dict], dict]:
    """Return (unlinked_resources, counts).

    Each unlinked resource is {"kind", "name", "path"}.
    counts: resources_checked.
    """
    sys.path.insert(0, str(ROOT / "src"))
    from claude_all.cli import discover

    readme = (ROOT / "README.md").read_text()
    unlinked = []
    resources_checked = 0
    for item in discover([]):
        resources_checked += 1
        path = item.src.relative_to(ROOT).as_posix()
        if f"]({path})" not in readme:
            unlinked.append(
                {
                    "kind": item.kind,
                    "name": item.name,
                    "path": path,
                }
            )
    return unlinked, {"resources_checked": resources_checked}


def format_human_findings(broken_links: list[dict], unlinked_resources: list[dict]) -> list[str]:
    """Format structured findings as the original human-readable strings."""
    findings = [
        f"{link['file']}:{link['line']}: broken-link -> {link['target']}" for link in broken_links
    ]
    findings.extend(
        f"README.md: undocumented -> {resource['kind']}/{resource['name']} "
        f"(add a row linking {resource['path']})"
        for resource in unlinked_resources
    )
    return findings


def build_report(
    broken_links: list[dict],
    unlinked_resources: list[dict],
    counts: dict,
) -> dict:
    """Assemble the --json report dict from structured findings and counts."""
    findings = bool(broken_links) or bool(unlinked_resources)
    return {
        "pass": not findings,
        "counts": counts,
        "broken_links": broken_links,
        "unlinked_resources": unlinked_resources,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Check relative markdown links resolve and every resource is linked from the README."
        )
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="emit a single machine-readable JSON object to stdout instead of the human report",
    )
    args = parser.parse_args()

    registry = json.loads((ROOT / "vendored.json").read_text()).get("vendored", [])
    broken_links, link_counts = check_links(registry)
    unlinked_resources, coverage_counts = check_readme_coverage()
    counts = {**link_counts, **coverage_counts}
    findings = bool(broken_links) or bool(unlinked_resources)

    if args.json:
        print(json.dumps(build_report(broken_links, unlinked_resources, counts)))
        return 1 if findings else 0

    for finding in format_human_findings(broken_links, unlinked_resources):
        print(finding)
    if findings:
        print(
            f"\n{len(broken_links) + len(unlinked_resources)} finding(s).",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
