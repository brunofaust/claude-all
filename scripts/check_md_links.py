#!/usr/bin/env python3
"""Gate: relative markdown links resolve; every resource is linked from README.
Vendored files exempt; `local_only` sidecars stay checked.
--json: {"pass": bool, "counts": {"markdown_files_scanned": int,
"links_resolved": int, "files_skipped_vendored": int, "resources_checked": int},
"broken_links": [{"file": str, "line_no": int, "target": str, "resolved": str}],
"unlinked_resources": [{"kind": str, "name": str, "path": str}]}
Default output unchanged.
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
    findings = []
    markdown_files_scanned = 0
    links_resolved = 0
    files_skipped_vendored = 0
    for md in tracked_markdown():
        if is_vendored(md, registry):
            files_skipped_vendored += 1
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
                if not (md.parent / bare).resolve().exists():
                    resolved_path = (md.parent / bare).resolve()
                    try:
                        resolved = resolved_path.relative_to(ROOT).as_posix()
                    except ValueError:
                        resolved = str(resolved_path)
                    findings.append(
                        {
                            "file": str(md.relative_to(ROOT)),
                            "line_no": line_no,
                            "target": target,
                            "resolved": resolved,
                        }
                    )
    counts = {
        "markdown_files_scanned": markdown_files_scanned,
        "links_resolved": links_resolved,
        "files_skipped_vendored": files_skipped_vendored,
    }
    return findings, counts


def format_human_link_finding(finding: dict) -> str:
    return f"{finding['file']}:{finding['line_no']}: broken-link -> {finding['target']}"


def check_readme_coverage() -> tuple[list[dict], dict]:
    sys.path.insert(0, str(ROOT / "src"))
    from claude_all.cli import discover

    readme = (ROOT / "README.md").read_text()
    items = list(discover([]))
    findings = []
    for item in items:
        src_rel = item.src.relative_to(ROOT).as_posix()
        if f"]({src_rel})" not in readme:
            findings.append(
                {
                    "kind": item.kind,
                    "name": item.name,
                    "path": src_rel,
                }
            )
    counts = {"resources_checked": len(items)}
    return findings, counts


def format_human_coverage_finding(finding: dict) -> str:
    return (
        f"README.md: undocumented -> {finding['kind']}/{finding['name']} "
        f"(add a row linking {finding['path']})"
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    registry = json.loads((ROOT / "vendored.json").read_text()).get("vendored", [])
    link_findings, link_counts = check_links(registry)
    coverage_findings, coverage_counts = check_readme_coverage()

    all_findings = link_findings + coverage_findings
    all_counts = {**link_counts, **coverage_counts}

    if args.json:
        result = {
            "pass": not all_findings,
            "counts": all_counts,
            "broken_links": link_findings,
            "unlinked_resources": coverage_findings,
        }
        print(json.dumps(result))
    else:
        for finding in link_findings:
            print(format_human_link_finding(finding))
        for finding in coverage_findings:
            print(format_human_coverage_finding(finding))

    if all_findings:
        print(f"\n{len(all_findings)} finding(s).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
