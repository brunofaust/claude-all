#!/usr/bin/env python3
"""Gate: markdown links resolve; every resource is in the README.

Vendored files skip links; `local_only` sidecars stay checked.
`--json` prints one object: {"ok", "counts",
"broken_links":[{"file","target","resolved"}],
"unlinked_resources":[{"path"}]}; `ok` iff both lists empty. Counts:
markdown_files_scanned, links_checked/resolved, resources_checked,
vendored_files_skipped, broken_links, unlinked_resources (last two match
the lists). Paths repo-relative POSIX. Exits match human mode.
"""

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

__all__ = [
    "CODE_SPAN",
    "FENCE",
    "LINK",
    "ROOT",
    "SKIP_PREFIX",
    "check_links",
    "check_readme_coverage",
    "collect_link_results",
    "collect_results",
    "collect_unlinked_resources",
    "is_vendored",
    "main",
    "repo_rel",
    "strip_code_blocks",
    "tracked_markdown",
]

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


def repo_rel(path: Path) -> str:
    """Path relative to ROOT in POSIX form, via relpath so it never raises."""
    return Path(os.path.relpath(path, ROOT)).as_posix()


def collect_link_results(registry: list[dict]) -> dict:
    """Structured link-check results plus the counts scripts cannot invent."""
    broken: list[dict] = []
    lines: list[str] = []
    scanned = checked = resolved_ok = skipped_vendored = 0
    for md in tracked_markdown():
        if is_vendored(md, registry):
            skipped_vendored += 1
            continue
        if not md.exists():
            # `git ls-files` reflects the INDEX: a tracked file deleted from the
            # working tree but not yet re-staged (`git rm`/`git add`) still shows up
            # here. Nothing left to check its links against.
            continue
        scanned += 1
        for line_no, line in strip_code_blocks(md.read_text()):
            for target in LINK.findall(CODE_SPAN.sub("", line)):
                if target.startswith(SKIP_PREFIX):
                    continue
                bare = target.split("#", 1)[0]
                if not bare:
                    continue  # pure anchor
                checked += 1
                resolved = (md.parent / bare).resolve()
                if resolved.exists():
                    resolved_ok += 1
                    continue
                rel = md.relative_to(ROOT)
                broken.append(
                    {
                        "file": repo_rel(md),
                        "target": target,
                        "resolved": repo_rel(resolved),
                    }
                )
                lines.append(f"{rel}:{line_no}: broken-link -> {target}")
    return {
        "broken_links": broken,
        "lines": lines,
        "counts": {
            "markdown_files_scanned": scanned,
            "links_checked": checked,
            "links_resolved": resolved_ok,
            "vendored_files_skipped": skipped_vendored,
        },
    }


def check_links(registry: list[dict]) -> list[str]:
    return collect_link_results(registry)["lines"]


def collect_unlinked_resources() -> dict:
    """Structured README-coverage results: one entry per unlinked resource."""
    sys.path.insert(0, str(ROOT / "src"))
    from claude_all.cli import discover

    readme = (ROOT / "README.md").read_text()
    items = discover([])
    unlinked = [item for item in items if f"]({repo_rel(item.src)})" not in readme]
    return {
        "unlinked_resources": [{"path": repo_rel(item.src)} for item in unlinked],
        "lines": [
            f"README.md: undocumented -> {item.kind}/{item.name} "
            f"(add a row linking {repo_rel(item.src)})"
            for item in unlinked
        ],
        "counts": {"resources_checked": len(items)},
    }


def check_readme_coverage() -> list[str]:
    return collect_unlinked_resources()["lines"]


def collect_results(registry: list[dict]) -> dict:
    link_results = collect_link_results(registry)
    coverage_results = collect_unlinked_resources()
    counts = {
        **link_results["counts"],
        **coverage_results["counts"],
        "broken_links": len(link_results["broken_links"]),
        "unlinked_resources": len(coverage_results["unlinked_resources"]),
    }
    return {
        "counts": counts,
        "broken_links": link_results["broken_links"],
        "unlinked_resources": coverage_results["unlinked_resources"],
        "lines": link_results["lines"] + coverage_results["lines"],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--json",
        action="store_true",
        help="emit one machine-readable JSON object to stdout instead of the report",
    )
    args = parser.parse_args(argv)
    registry = json.loads((ROOT / "vendored.json").read_text()).get("vendored", [])
    results = collect_results(registry)
    findings = results["lines"]
    if args.json:
        payload = {
            "ok": not findings,
            "counts": results["counts"],
            "broken_links": results["broken_links"],
            "unlinked_resources": results["unlinked_resources"],
        }
        print(json.dumps(payload))
    else:
        for finding in findings:
            print(finding)
    if findings:
        print(f"\n{len(findings)} finding(s).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
