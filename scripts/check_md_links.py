#!/usr/bin/env python3
"""Gate: relative markdown links resolve and every resource is linked from the README.

Vendored files are exempt (kept byte-identical to upstream); `local_only`
sidecars stay checked. README links are the proxy for "documented". `--json`
emits {ok, counts{markdown_files_scanned,links_resolved,resources_checked,
vendored_skipped}, broken_links[{file,line,target,resolved_path}],
unlinked_resources[]}; exit codes match the human mode.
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
    "LINK",
    "ROOT",
    "check_links",
    "check_readme_coverage",
    "collect_link_findings",
    "collect_readme_findings",
    "is_vendored",
    "main",
    "posix_path",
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


def posix_path(path: Path) -> str:
    # ROOT-relative (relpath keeps "../") so JSON never leaks absolute paths.
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return Path(os.path.relpath(path, ROOT)).as_posix()


def collect_link_findings(
    registry: list[dict],
) -> tuple[list[dict], dict[str, int]]:
    broken: list[dict] = []
    counts = {"markdown_files_scanned": 0, "links_resolved": 0, "vendored_skipped": 0}
    for md in tracked_markdown():
        if is_vendored(md, registry):
            counts["vendored_skipped"] += 1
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
                resolved = (md.parent / bare).resolve()
                if not resolved.exists():
                    broken.append(
                        {
                            "file": posix_path(md),
                            "line": line_no,
                            "target": target,
                            "resolved_path": posix_path(resolved),
                        }
                    )
                else:
                    counts["links_resolved"] += 1
    return broken, counts


def check_links(registry: list[dict]) -> list[str]:
    broken, _counts = collect_link_findings(registry)
    return [f"{b['file']}:{b['line']}: broken-link -> {b['target']}" for b in broken]


def collect_readme_findings() -> tuple[list[str], list[str], int]:
    sys.path.insert(0, str(ROOT / "src"))
    from claude_all.cli import discover

    readme = (ROOT / "README.md").read_text()
    findings: list[str] = []
    unlinked: list[str] = []
    items = discover([])
    for item in items:
        rel = item.src.relative_to(ROOT).as_posix()
        if f"]({rel})" not in readme:
            unlinked.append(rel)
            findings.append(
                f"README.md: undocumented -> {item.kind}/{item.name} (add a row linking {rel})"
            )
    return findings, unlinked, len(items)


def check_readme_coverage() -> list[str]:
    findings, _unlinked, _checked = collect_readme_findings()
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--json",
        action="store_true",
        help="emit a single machine-readable JSON object instead of the human report",
    )
    args = parser.parse_args(argv)
    registry = json.loads((ROOT / "vendored.json").read_text()).get("vendored", [])
    if args.json:
        broken, link_counts = collect_link_findings(registry)
        _readme_findings, unlinked, resources_checked = collect_readme_findings()
        has_findings = bool(broken or unlinked)
        payload = {
            "ok": not has_findings,
            "counts": {
                "markdown_files_scanned": link_counts["markdown_files_scanned"],
                "links_resolved": link_counts["links_resolved"],
                "resources_checked": resources_checked,
                "vendored_skipped": link_counts["vendored_skipped"],
            },
            "broken_links": broken,
            "unlinked_resources": unlinked,
        }
        print(json.dumps(payload))
        return 1 if has_findings else 0
    findings = check_links(registry) + check_readme_coverage()
    for finding in findings:
        print(finding)
    if findings:
        print(f"\n{len(findings)} finding(s).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
