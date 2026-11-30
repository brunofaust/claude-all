#!/usr/bin/env python3
"""Gate: relative markdown links resolve and every resource is linked from the README.

Vendored files are exempt from the link check (kept byte-identical to upstream);
their `local_only` sidecars stay checked. README links are the proxy for "documented".

--json mode emits a single machine-readable JSON object to stdout instead of the
human-formatted report. Human output stays the default and stays byte-identical --
this is additive.

The JSON shape is:
{
    "passed": bool,
    "markdown_files_scanned": int,
    "links_checked": int,
    "resources_checked": int,
    "files_skipped_vendored": int,
    "broken_links": [
        {"file": "...", "target": "...", "resolved_path": "..."}
    ],
    "unlinked_resources": ["..."]
}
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


def check_links(registry: list[dict]) -> list[str]:
    findings = []
    for md in tracked_markdown():
        if is_vendored(md, registry):
            continue
        if not md.exists():
            # `git ls-files` reflects the INDEX: a tracked file deleted from the
            # working tree but not yet re-staged (`git rm`/`git add`) still shows up
            # here. Nothing left to check its links against.
            continue
        for line_no, line in strip_code_blocks(md.read_text()):
            for target in LINK.findall(CODE_SPAN.sub("", line)):
                if target.startswith(SKIP_PREFIX):
                    continue
                bare = target.split("#", 1)[0]
                if not bare:
                    continue  # pure anchor
                if not (md.parent / bare).resolve().exists():
                    rel = md.relative_to(ROOT)
                    findings.append(f"{rel}:{line_no}: broken-link -> {target}")
    return findings


def _get_link_data(registry: list[dict]) -> dict:
    """Collect structured data from the link check.

    Returns a dict with:
    - broken_links: list of {file, target, resolved_path}
    - markdown_files_scanned: int
    - links_checked: int
    - files_skipped_vendored: int
    """
    broken_links = []
    markdown_files_scanned = 0
    links_checked = 0
    files_skipped_vendored = 0

    for md in tracked_markdown():
        if is_vendored(md, registry):
            files_skipped_vendored += 1
            continue
        if not md.exists():
            continue
        markdown_files_scanned += 1
        for _line_no, line in strip_code_blocks(md.read_text()):
            for target in LINK.findall(CODE_SPAN.sub("", line)):
                links_checked += 1
                if target.startswith(SKIP_PREFIX):
                    continue
                bare = target.split("#", 1)[0]
                if not bare:
                    continue  # pure anchor
                resolved = (md.parent / bare).resolve()
                if not resolved.exists():
                    broken_links.append(
                        {
                            "file": str(md.relative_to(ROOT)),
                            "target": target,
                            "resolved_path": str(resolved),
                        }
                    )

    return {
        "broken_links": broken_links,
        "markdown_files_scanned": markdown_files_scanned,
        "links_checked": links_checked,
        "files_skipped_vendored": files_skipped_vendored,
    }


def check_readme_coverage() -> list[str]:
    sys.path.insert(0, str(ROOT / "src"))
    from claude_all.cli import discover

    readme = (ROOT / "README.md").read_text()
    return [
        f"README.md: undocumented -> {item.kind}/{item.name} "
        f"(add a row linking {item.src.relative_to(ROOT).as_posix()})"
        for item in discover([])
        if f"]({item.src.relative_to(ROOT).as_posix()})" not in readme
    ]


def _get_readme_data() -> dict:
    """Collect structured data from the README coverage check.

    Returns a dict with:
    - resources_checked: int (number of discovered resources)
    - unlinked_resources: list of paths (strings) not linked from README
    """
    sys.path.insert(0, str(ROOT / "src"))
    from claude_all.cli import discover

    readme = (ROOT / "README.md").read_text()
    resources = list(discover([]))
    resources_checked = len(resources)
    unlinked_resources = [
        item.src.relative_to(ROOT).as_posix()
        for item in resources
        if f"]({item.src.relative_to(ROOT).as_posix()})" not in readme
    ]
    return {
        "resources_checked": resources_checked,
        "unlinked_resources": unlinked_resources,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Gate: relative markdown links resolve and every resource"
        " is linked from the README."
    )
    parser.add_argument(
        "--json",
        action="store_true",
        default=False,
        help="Emit machine-readable JSON to stdout instead of human-formatted report",
    )
    args = parser.parse_args()

    registry = json.loads((ROOT / "vendored.json").read_text()).get("vendored", [])

    if args.json:
        link_data = _get_link_data(registry)
        readme_data = _get_readme_data()
        result = {
            "passed": not link_data["broken_links"] and not readme_data["unlinked_resources"],
            "markdown_files_scanned": link_data["markdown_files_scanned"],
            "links_checked": link_data["links_checked"],
            "resources_checked": readme_data["resources_checked"],
            "files_skipped_vendored": link_data["files_skipped_vendored"],
            "broken_links": link_data["broken_links"],
            "unlinked_resources": readme_data["unlinked_resources"],
        }
        print(json.dumps(result, indent=2))
        # Exit code is 0 if passed, 1 if not - same as human mode
        if result["passed"]:
            return 0
        return 1
    else:
        findings = check_links(registry) + check_readme_coverage()
        for finding in findings:
            print(finding)
        if findings:
            print(f"\n{len(findings)} finding(s).", file=sys.stderr)
            return 1
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
