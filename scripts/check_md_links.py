#!/usr/bin/env python3
"""Gate: relative markdown links resolve; every resource linked from README.

Vendored files are exempt; `local_only` sidecars stay checked.

--json emits a JSON object to stdout (diagnostics to stderr); unchanged without
it. Exit codes: 0 pass, 1 findings.

JSON:
    {"pass": bool, "files_scanned": int, "links_checked": int,
     "resources_checked": int, "vendored_skipped": int,
     "broken_links": [{"file": str, "target": str, "resolved": str}],
     "unlinked_resources": [str]}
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
    broken_links = []
    files_scanned = 0
    links_checked = 0
    vendored_skipped = 0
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
                links_checked += 1
                resolved = (md.parent / bare).resolve()
                if not resolved.exists():
                    try:
                        resolved_rel = resolved.relative_to(ROOT).as_posix()
                    except ValueError:
                        resolved_rel = str(resolved)
                    broken_links.append(
                        {
                            "file": md.relative_to(ROOT).as_posix(),
                            "target": target,
                            "resolved": resolved_rel,
                            "line_no": line_no,
                        }
                    )
    return {
        "broken_links": broken_links,
        "files_scanned": files_scanned,
        "links_checked": links_checked,
        "vendored_skipped": vendored_skipped,
    }


def check_readme_coverage() -> dict:
    sys.path.insert(0, str(ROOT / "src"))
    from claude_all.cli import discover

    readme = (ROOT / "README.md").read_text()
    items = discover([])
    unlinked = []
    for item in items:
        src_rel = item.src.relative_to(ROOT).as_posix()
        if f"]({src_rel})" not in readme:
            unlinked.append(
                {
                    "kind": item.kind,
                    "name": item.name,
                    "src": src_rel,
                }
            )
    return {
        "unlinked_resources": unlinked,
        "resources_checked": len(items),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    registry = json.loads((ROOT / "vendored.json").read_text()).get("vendored", [])
    link_result = check_links(registry)
    coverage_result = check_readme_coverage()

    broken_links = link_result["broken_links"]
    unlinked_resources = coverage_result["unlinked_resources"]
    finding_count = len(broken_links) + len(unlinked_resources)
    has_findings = finding_count > 0

    if args.json:
        report = {
            "pass": not has_findings,
            "files_scanned": link_result["files_scanned"],
            "links_checked": link_result["links_checked"],
            "resources_checked": coverage_result["resources_checked"],
            "vendored_skipped": link_result["vendored_skipped"],
            "broken_links": [
                {"file": b["file"], "target": b["target"], "resolved": b["resolved"]}
                for b in broken_links
            ],
            "unlinked_resources": [r["src"] for r in unlinked_resources],
        }
        print(json.dumps(report))
    else:
        for link in broken_links:
            print(f"{link['file']}:{link['line_no']}: broken-link -> {link['target']}")
        for resource in unlinked_resources:
            print(
                f"README.md: undocumented -> {resource['kind']}/{resource['name']} "
                f"(add a row linking {resource['src']})"
            )
    if has_findings:
        print(f"\n{finding_count} finding(s).", file=sys.stderr)
    return 1 if has_findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
