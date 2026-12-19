#!/usr/bin/env python3
"""Gate: relative markdown links resolve and every resource is linked from the README.

Vendored files are exempt; their `local_only` sidecars stay checked. README links are
the proxy for "documented".

--json emits JSON to stdout:
{"pass": bool, "counts": {"markdown_files_scanned": int, "links_resolved": int,
"resources_checked": int, "files_skipped_as_vendored": int},
"broken_links": [{"file": str, "target": str, "resolved": str}],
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


def _root_rel(path: Path) -> str:
    """Root-relative path, falling back to as_posix() when outside ROOT (tests)."""
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def _scan_links(
    registry: list[dict],
) -> tuple[list[str], dict[str, int], list[dict[str, str]]]:
    findings = []
    broken_links: list[dict[str, str]] = []
    markdown_files_scanned = 0
    files_skipped_as_vendored = 0
    links_resolved = 0
    for md in tracked_markdown():
        if is_vendored(md, registry):
            files_skipped_as_vendored += 1
            continue
        if not md.exists():
            # `git ls-files` reflects the INDEX: a tracked file deleted from the
            # working tree but not yet re-staged (`git rm`/`git add`) still shows up
            # here. Nothing left to check its links against.
            continue
        markdown_files_scanned += 1
        for line_no, line in strip_code_blocks(md.read_text()):
            for target in LINK.findall(CODE_SPAN.sub("", line)):
                if target.startswith(SKIP_PREFIX):
                    continue
                bare = target.split("#", 1)[0]
                if not bare:
                    continue  # pure anchor
                links_resolved += 1
                resolved = (md.parent / bare).resolve()
                if not resolved.exists():
                    rel_file = _root_rel(md)
                    rel_resolved = _root_rel(resolved)
                    findings.append(f"{rel_file}:{line_no}: broken-link -> {target}")
                    broken_links.append(
                        {"file": rel_file, "target": target, "resolved": rel_resolved}
                    )
    counts = {
        "markdown_files_scanned": markdown_files_scanned,
        "links_resolved": links_resolved,
        "files_skipped_as_vendored": files_skipped_as_vendored,
    }
    return findings, counts, broken_links


def check_links(registry: list[dict]) -> list[str]:
    findings, _, _ = _scan_links(registry)
    return findings


def _scan_readme() -> tuple[list[str], int, list[dict[str, str]]]:
    sys.path.insert(0, str(ROOT / "src"))
    from claude_all.cli import discover

    readme = (ROOT / "README.md").read_text()
    items = list(discover([]))
    resources_checked = len(items)
    findings: list[str] = []
    unlinked_resources: list[dict[str, str]] = []
    for item in items:
        src_rel = _root_rel(item.src)
        if f"]({src_rel})" not in readme:
            findings.append(
                f"README.md: undocumented -> {item.kind}/{item.name} (add a row linking {src_rel})"
            )
            unlinked_resources.append({"path": src_rel, "kind": item.kind, "name": item.name})
    return findings, resources_checked, unlinked_resources


def check_readme_coverage() -> list[str]:
    findings, _, _ = _scan_readme()
    return findings


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    registry = json.loads((ROOT / "vendored.json").read_text()).get("vendored", [])
    link_findings, link_counts, broken_links = _scan_links(registry)
    readme_findings, resources_checked, unlinked_resources = _scan_readme()

    findings = link_findings + readme_findings
    counts = {
        **link_counts,
        "resources_checked": resources_checked,
    }

    if args.json:
        result = {
            "pass": not findings,
            "counts": counts,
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
