#!/usr/bin/env python3
"""Gate: relative markdown links resolve; every resource linked from README.

Vendored files exempt; local_only sidecars checked. README links proxy for documented.

--json: machine-readable JSON to stdout; human output default, byte-identical.
JSON: pass/counts/broken_links/unlinked_resources. Counts: markdown_files_scanned, links_resolved, resources_checked, files_skipped_vendored, files_skipped_missing. Broken: file, line, link, resolved.
Exit codes identical both modes: 0 clean, 1 findings. Diagnostics to stderr.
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


__all__ = ["format_link_findings", "format_readme_findings", "rel_root"]


def rel_root(path: Path) -> str:
    """Return `path` relative to ROOT, falling back to absolute if outside ROOT."""
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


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
    """Return structured link-check results: counts plus broken-link entries."""
    markdown_files_scanned = 0
    links_resolved = 0
    files_skipped_vendored = 0
    files_skipped_missing = 0
    broken_links = []

    for md in tracked_markdown():
        if is_vendored(md, registry):
            files_skipped_vendored += 1
            continue
        if not md.exists():
            # `git ls-files` reflects the INDEX: a tracked file deleted from the
            # working tree but not yet re-staged (`git rm`/`git add`) still shows up
            # here. Nothing left to check its links against.
            files_skipped_missing += 1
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
                    rel = md.relative_to(ROOT)
                    resolved = (md.parent / bare).resolve()
                    broken_links.append(
                        {
                            "file": str(rel),
                            "line": line_no,
                            "link": target,
                            "resolved": rel_root(resolved),
                        }
                    )

    return {
        "markdown_files_scanned": markdown_files_scanned,
        "links_resolved": links_resolved,
        "files_skipped_vendored": files_skipped_vendored,
        "files_skipped_missing": files_skipped_missing,
        "broken_links": broken_links,
    }


def check_readme_coverage() -> dict:
    """Return structured README-coverage results: counts plus unlinked resources."""
    sys.path.insert(0, str(ROOT / "src"))
    from claude_all.cli import discover

    readme = (ROOT / "README.md").read_text()
    items = list(discover([]))
    unlinked = []
    for item in items:
        src_rel = item.src.relative_to(ROOT).as_posix()
        if f"]({src_rel})" not in readme:
            unlinked.append(
                {
                    "path": src_rel,
                    "kind": item.kind,
                    "name": item.name,
                }
            )

    return {
        "resources_checked": len(items),
        "unlinked_resources": unlinked,
    }


def format_link_findings(result: dict) -> list[str]:
    findings = []
    for bl in result["broken_links"]:
        findings.append(f"{bl['file']}:{bl['line']}: broken-link -> {bl['link']}")
    return findings


def format_readme_findings(result: dict) -> list[str]:
    findings = []
    for ur in result["unlinked_resources"]:
        findings.append(
            f"README.md: undocumented -> {ur['kind']}/{ur['name']} (add a row linking {ur['path']})"
        )
    return findings


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Check markdown links resolve and resources are linked from README."
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="emit machine-readable JSON to stdout instead of the human report",
    )
    args = parser.parse_args()

    registry = json.loads((ROOT / "vendored.json").read_text()).get("vendored", [])
    link_result = check_links(registry)
    readme_result = check_readme_coverage()

    findings_count = len(link_result["broken_links"]) + len(readme_result["unlinked_resources"])
    passed = findings_count == 0

    if args.json:
        output = {
            "pass": passed,
            "counts": {
                "markdown_files_scanned": link_result["markdown_files_scanned"],
                "links_resolved": link_result["links_resolved"],
                "resources_checked": readme_result["resources_checked"],
                "files_skipped_vendored": link_result["files_skipped_vendored"],
                "files_skipped_missing": link_result["files_skipped_missing"],
            },
            "broken_links": link_result["broken_links"],
            "unlinked_resources": [
                {"path": ur["path"]} for ur in readme_result["unlinked_resources"]
            ],
        }
        print(json.dumps(output))
    else:
        for finding in format_link_findings(link_result):
            print(finding)
        for finding in format_readme_findings(readme_result):
            print(finding)
        if findings_count:
            print(f"\n{findings_count} finding(s).", file=sys.stderr)
    if findings_count:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
