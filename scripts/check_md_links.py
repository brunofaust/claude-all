#!/usr/bin/env python3
"""Gate: relative markdown links resolve and every resource is linked from the README.

Vendored exempt (byte-identical); local_only checked.
README links = "documented" proxy.

JSON (--json): pass, files_scanned, links_examined, resources_checked,
vendored_skipped, broken_links[{file,line_number,raw_target,resolved_path}],
unlinked_resources[{kind,name,path}]. pass iff no findings.
links_examined = all non-skipped, non-anchor links (inc broken).
files_scanned = non-vendored files processed.
"""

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
    links_examined = 0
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
                links_examined += 1
                if not (md.parent / bare).resolve().exists():
                    rel = md.relative_to(ROOT)
                    broken_links.append(
                        {
                            "file": str(rel),
                            "line_number": line_no,
                            "raw_target": target,
                            "resolved_path": str((md.parent / bare).resolve()),
                        }
                    )
    return {
        "files_scanned": files_scanned,
        "links_examined": links_examined,
        "vendored_skipped": vendored_skipped,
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
                    "kind": item.kind,
                    "name": item.name,
                    "path": str(item.src.relative_to(ROOT)),
                }
            )
    return {
        "resources_checked": resources_checked,
        "unlinked_resources": unlinked_resources,
    }


def main() -> int:
    json_mode = "--json" in sys.argv
    registry = json.loads((ROOT / "vendored.json").read_text()).get("vendored", [])

    link_result = check_links(registry)
    coverage_result = check_readme_coverage()

    broken_links = link_result["broken_links"]
    unlinked_resources = coverage_result["unlinked_resources"]
    pass_result = len(broken_links) == 0 and len(unlinked_resources) == 0

    if json_mode:
        output = {
            "pass": pass_result,
            "files_scanned": link_result["files_scanned"],
            "links_examined": link_result["links_examined"],
            "resources_checked": coverage_result["resources_checked"],
            "vendored_skipped": link_result["vendored_skipped"],
            "broken_links": broken_links,
            "unlinked_resources": unlinked_resources,
        }
        print(json.dumps(output, indent=2))
    else:
        # Human-readable output (unchanged from before)
        findings = []
        for bl in broken_links:
            findings.append(f"{bl['file']}:{bl['line_number']}: broken-link -> {bl['raw_target']}")
        for ur in unlinked_resources:
            findings.append(
                f"README.md: undocumented -> {ur['kind']}/{ur['name']} "
                f"(add a row linking {ur['path']})"
            )
        for finding in findings:
            print(finding)
        if findings:
            print(f"\n{len(findings)} finding(s).", file=sys.stderr)
            return 1
    return 0 if pass_result else 1


if __name__ == "__main__":
    raise SystemExit(main())
