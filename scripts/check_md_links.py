#!/usr/bin/env python3
"""Gate: relative markdown links resolve and every resource is linked from the README.

Vendored files are exempt; local_only sidecars stay checked. README links proxy for
"documented".

--json emits one JSON object on stdout instead of the human report; human output is
byte-identical to before.

JSON: {"pass": bool, "counts": {...}, "findings": [{"kind": "broken_link" |
"unlinked_resource", ...}]}

links_resolved = attempted resolutions, so vacuous pass shows zero.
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

__all__ = [
    "check_links",
    "check_readme_coverage",
    "is_vendored",
    "main",
    "render_human",
    "strip_code_blocks",
    "tracked_markdown",
]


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


def check_links(registry: list[dict]) -> tuple[list[dict], dict[str, int]]:
    findings = []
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
                if not (md.parent / bare).resolve().exists():
                    rel = md.relative_to(ROOT)
                    resolved = (md.parent / bare).resolve()
                    try:
                        resolved_str = resolved.relative_to(ROOT).as_posix()
                    except ValueError:
                        resolved_str = str(resolved)
                    findings.append(
                        {
                            "kind": "broken_link",
                            "file": rel.as_posix(),
                            "line": line_no,
                            "target": target,
                            "resolved": resolved_str,
                        }
                    )
    return findings, counts


def check_readme_coverage() -> tuple[list[dict], dict[str, int]]:
    sys.path.insert(0, str(ROOT / "src"))
    from claude_all.cli import discover

    readme = (ROOT / "README.md").read_text()
    items = discover([])
    counts = {"resources_checked": len(items)}
    findings = []
    for item in items:
        src_rel = item.src.relative_to(ROOT).as_posix()
        if f"]({src_rel})" not in readme:
            findings.append(
                {
                    "kind": "unlinked_resource",
                    "path": src_rel,
                    "resource_kind": item.kind,
                    "resource_name": item.name,
                }
            )
    return findings, counts


def render_human(finding: dict) -> str:
    if finding["kind"] == "broken_link":
        return f"{finding['file']}:{finding['line']}: broken-link -> {finding['target']}"
    return (
        f"README.md: undocumented -> {finding['resource_kind']}/{finding['resource_name']} "
        f"(add a row linking {finding['path']})"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    registry = json.loads((ROOT / "vendored.json").read_text()).get("vendored", [])
    link_findings, link_counts = check_links(registry)
    coverage_findings, coverage_counts = check_readme_coverage()

    all_findings = link_findings + coverage_findings
    all_counts = {
        "markdown_files_scanned": link_counts["markdown_files_scanned"],
        "links_resolved": link_counts["links_resolved"],
        "resources_checked": coverage_counts["resources_checked"],
        "files_skipped_vendored": link_counts["files_skipped_vendored"],
    }

    if args.json:
        result = {
            "pass": len(all_findings) == 0,
            "counts": all_counts,
            "findings": all_findings,
        }
        print(json.dumps(result))
        return 1 if all_findings else 0

    for finding in all_findings:
        print(render_human(finding))
    if all_findings:
        print(f"\n{len(all_findings)} finding(s).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
