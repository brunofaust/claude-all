#!/usr/bin/env python3
"""Gate: relative markdown links resolve and every resource linked from README.

Vendored files exempt (byte-identical); `local_only` checked. README links = documented.

JSON (--json): pass, counts (markdown_files_scanned, links_examined, resources_checked,
files_skipped_vendored), broken_links (file, line, raw_target, resolved_path),
unlinked_resources (kind, name, path)."""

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
    """Check markdown links for resolution.

    Returns dict with markdown_files_scanned, links_examined, files_skipped_vendored,
    broken_links."""
    all_md = tracked_markdown()
    markdown_files_scanned = len(all_md)
    links_examined = 0
    files_skipped_vendored = 0
    broken_links = []

    for md in all_md:
        if is_vendored(md, registry):
            files_skipped_vendored += 1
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
                links_examined += 1
                resolved = (md.parent / bare).resolve()
                if not resolved.exists():
                    rel = md.relative_to(ROOT)
                    broken_links.append(
                        {
                            "file": str(rel),
                            "line": line_no,
                            "raw_target": target,
                            "resolved_path": str(resolved),
                        }
                    )

    return {
        "markdown_files_scanned": markdown_files_scanned,
        "links_examined": links_examined,
        "files_skipped_vendored": files_skipped_vendored,
        "broken_links": broken_links,
    }


def check_readme_coverage() -> dict:
    """Check that every discovered resource is linked from README.md.

    Returns dict with resources_checked, unlinked_resources."""
    sys.path.insert(0, str(ROOT / "src"))
    from claude_all.cli import discover

    readme = (ROOT / "README.md").read_text()
    items = discover([])
    unlinked_resources = []
    for item in items:
        rel_path = item.src.relative_to(ROOT).as_posix()
        if f"]({rel_path})" not in readme:
            unlinked_resources.append(
                {
                    "kind": item.kind,
                    "name": item.name,
                    "path": rel_path,
                }
            )

    return {
        "resources_checked": len(items),
        "unlinked_resources": unlinked_resources,
    }


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Check markdown links and README coverage")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON to stdout")
    args = parser.parse_args()

    registry = json.loads((ROOT / "vendored.json").read_text()).get("vendored", [])
    link_result = check_links(registry)
    readme_result = check_readme_coverage()

    broken_links = link_result["broken_links"]
    unlinked_resources = readme_result["unlinked_resources"]

    has_findings = bool(broken_links or unlinked_resources)

    if args.json:
        output = {
            "pass": not has_findings,
            "counts": {
                "markdown_files_scanned": link_result["markdown_files_scanned"],
                "links_examined": link_result["links_examined"],
                "resources_checked": readme_result["resources_checked"],
                "files_skipped_vendored": link_result["files_skipped_vendored"],
            },
            "broken_links": broken_links,
            "unlinked_resources": unlinked_resources,
        }
        print(json.dumps(output))
        return 1 if has_findings else 0

    # Human-readable output (default, unchanged behavior)
    for bl in broken_links:
        print(f"{bl['file']}:{bl['line']}: broken-link -> {bl['raw_target']}")
    for ur in unlinked_resources:
        print(
            f"README.md: undocumented -> {ur['kind']}/{ur['name']} (add a row linking {ur['path']})"
        )

    if has_findings:
        print(f"\n{len(broken_links) + len(unlinked_resources)} finding(s).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
