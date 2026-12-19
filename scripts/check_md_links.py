#!/usr/bin/env python3
"""Gate: markdown links resolve; every resource linked from README.

Vendored files exempt; local_only sidecars stay checked.

--json: one JSON object on stdout (diagnostics to stderr). Exit 1 on findings,
0 clean; non-JSON output byte-identical.

Shape: {"pass":bool,"markdown_files_scanned":int,"links_resolved":int,
"resources_checked":int,"files_skipped_vendored":int,
"broken_links":[{"file":str,"target":str,"resolved":str}],
"unlinked_resources":[{"path":str}]}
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
    files_skipped_vendored = 0
    links_resolved = 0

    for md in tracked_markdown():
        if is_vendored(md, registry):
            files_skipped_vendored += 1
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
                links_resolved += 1
                resolved = (md.parent / bare).resolve()
                if not resolved.exists():
                    broken_links.append(
                        {
                            "file": md.relative_to(ROOT).as_posix(),
                            "line_no": line_no,
                            "target": target,
                            "resolved": str(resolved),
                        }
                    )

    return {
        "broken_links": broken_links,
        "files_scanned": files_scanned,
        "files_skipped_vendored": files_skipped_vendored,
        "links_resolved": links_resolved,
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
                    "path": src_rel,
                }
            )

    return {
        "unlinked_resources": unlinked,
        "resources_checked": len(items),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check markdown links resolve and resources are linked from README."
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="emit machine-readable JSON instead of the human-readable report",
    )
    args = parser.parse_args(argv)

    registry = json.loads((ROOT / "vendored.json").read_text()).get("vendored", [])
    link_results = check_links(registry)
    coverage_results = check_readme_coverage()

    findings_count = len(link_results["broken_links"]) + len(coverage_results["unlinked_resources"])

    if args.json:
        report = {
            "pass": findings_count == 0,
            "markdown_files_scanned": link_results["files_scanned"],
            "links_resolved": link_results["links_resolved"],
            "resources_checked": coverage_results["resources_checked"],
            "files_skipped_vendored": link_results["files_skipped_vendored"],
            "broken_links": [
                {"file": bl["file"], "target": bl["target"], "resolved": bl["resolved"]}
                for bl in link_results["broken_links"]
            ],
            "unlinked_resources": [
                {"path": item["path"]} for item in coverage_results["unlinked_resources"]
            ],
        }
        print(json.dumps(report))
        return 1 if findings_count else 0

    # Human-readable mode — byte-identical to previous behaviour.
    findings: list[str] = []
    for bl in link_results["broken_links"]:
        findings.append(f"{bl['file']}:{bl['line_no']}: broken-link -> {bl['target']}")
    for item in coverage_results["unlinked_resources"]:
        findings.append(
            f"README.md: undocumented -> {item['kind']}/{item['name']} "
            f"(add a row linking {item['path']})"
        )
    for finding in findings:
        print(finding)
    if findings:
        print(f"\n{len(findings)} finding(s).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
