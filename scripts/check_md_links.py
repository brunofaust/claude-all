#!/usr/bin/env python3
"""Gate: relative markdown links resolve; every resource is linked from the README.

Vendored files are exempt; `local_only` sidecars stay checked.

--json emits: {"pass": bool, "counts": {"markdown_files_scanned": int,
"links_resolved": int, "resources_checked": int, "files_skipped_as_vendored": int},
"broken_links": [{"file": str, "line": int, "target": str, "resolved": str}],
"unlinked_resources": [{"path": str, "kind": str, "name": str}]}

Human output unchanged byte for byte.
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
    markdown_files_scanned = 0
    links_resolved = 0
    files_skipped_as_vendored = 0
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
                    rel = md.relative_to(ROOT)
                    broken_links.append(
                        {
                            "file": rel.as_posix(),
                            "line": line_no,
                            "target": target,
                            "resolved": resolved.as_posix(),
                        }
                    )
    return {
        "counts": {
            "markdown_files_scanned": markdown_files_scanned,
            "links_resolved": links_resolved,
            "files_skipped_as_vendored": files_skipped_as_vendored,
        },
        "broken_links": broken_links,
    }


def check_readme_coverage() -> dict:
    sys.path.insert(0, str(ROOT / "src"))
    from claude_all.cli import discover

    readme = (ROOT / "README.md").read_text()
    unlinked_resources = []
    resources_checked = 0
    for item in discover([]):
        resources_checked += 1
        if f"]({item.src.relative_to(ROOT).as_posix()})" not in readme:
            unlinked_resources.append(
                {
                    "path": item.src.relative_to(ROOT).as_posix(),
                    "kind": item.kind,
                    "name": item.name,
                }
            )
    return {
        "counts": {"resources_checked": resources_checked},
        "unlinked_resources": unlinked_resources,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Check relative markdown links resolve and every resource is linked from the README."
        ),
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit a single machine-readable JSON object to stdout instead of the human report.",
    )
    args = parser.parse_args(argv)

    registry = json.loads((ROOT / "vendored.json").read_text()).get("vendored", [])
    links = check_links(registry)
    coverage = check_readme_coverage()

    counts = {
        "markdown_files_scanned": links["counts"]["markdown_files_scanned"],
        "links_resolved": links["counts"]["links_resolved"],
        "resources_checked": coverage["counts"]["resources_checked"],
        "files_skipped_as_vendored": links["counts"]["files_skipped_as_vendored"],
    }
    broken_links = links["broken_links"]
    unlinked_resources = coverage["unlinked_resources"]
    findings = broken_links + unlinked_resources
    passed = not findings

    if args.json:
        result = {
            "pass": passed,
            "counts": counts,
            "broken_links": broken_links,
            "unlinked_resources": unlinked_resources,
        }
        print(json.dumps(result))
        return 0 if passed else 1

    # Human-readable output — byte-identical to the previous behaviour.
    for broken in broken_links:
        rel = broken["file"]
        line_no = broken["line"]
        target = broken["target"]
        print(f"{rel}:{line_no}: broken-link -> {target}")
    for unlinked in unlinked_resources:
        print(
            f"README.md: undocumented -> {unlinked['kind']}/{unlinked['name']} "
            f"(add a row linking {unlinked['path']})"
        )
    if findings:
        print(f"\n{len(findings)} finding(s).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
