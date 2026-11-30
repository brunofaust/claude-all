#!/usr/bin/env python3
"""Gate: relative markdown links resolve; every resource is linked from the README.

Vendored files are exempt; `local_only` sidecars stay checked.

--json emits JSON to stdout instead of the human report.

{"pass":bool,"counts":{"markdown_files_scanned":int,"links_examined":int,
"resources_checked":int,"vendored_files_skipped":int},
"broken_links":[{"file":str,"line":int,"link_target":str,"resolved_path":str}],
"unlinked_resources":[{"kind":str,"name":str,"path":str}]}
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


def check_links(
    registry: list[dict],
) -> tuple[list[dict], dict[str, int]]:
    findings: list[dict] = []
    counts = {
        "markdown_files_scanned": 0,
        "links_examined": 0,
        "vendored_files_skipped": 0,
    }
    for md in tracked_markdown():
        if is_vendored(md, registry):
            counts["vendored_files_skipped"] += 1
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
                counts["links_examined"] += 1
                resolved = (md.parent / bare).resolve()
                if not resolved.exists():
                    rel = md.relative_to(ROOT)
                    try:
                        resolved_rel = resolved.relative_to(ROOT).as_posix()
                    except ValueError:
                        resolved_rel = str(resolved)
                    findings.append(
                        {
                            "file": rel.as_posix(),
                            "line": line_no,
                            "link_target": target,
                            "resolved_path": resolved_rel,
                        }
                    )
    return findings, counts


def check_readme_coverage() -> tuple[list[dict], int]:
    sys.path.insert(0, str(ROOT / "src"))
    from claude_all.cli import discover

    readme = (ROOT / "README.md").read_text()
    findings: list[dict] = []
    resources_checked = 0
    for item in discover([]):
        resources_checked += 1
        src_posix = item.src.relative_to(ROOT).as_posix()
        if f"]({src_posix})" not in readme:
            findings.append(
                {
                    "kind": item.kind,
                    "name": item.name,
                    "path": src_posix,
                }
            )
    return findings, resources_checked


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Check that relative markdown links resolve and every resource "
        "is linked from the README.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit a machine-readable JSON report to stdout instead of the human-formatted report.",
    )
    args = parser.parse_args()

    registry = json.loads((ROOT / "vendored.json").read_text()).get("vendored", [])
    link_findings, link_counts = check_links(registry)
    coverage_findings, resources_checked = check_readme_coverage()

    findings = link_findings + coverage_findings
    counts = {
        **link_counts,
        "resources_checked": resources_checked,
    }
    passed = not findings

    if args.json:
        report = {
            "pass": passed,
            "counts": counts,
            "broken_links": link_findings,
            "unlinked_resources": coverage_findings,
        }
        print(json.dumps(report))
        return 0 if passed else 1

    for finding in link_findings:
        print(f"{finding['file']}:{finding['line']}: broken-link -> {finding['link_target']}")
    for finding in coverage_findings:
        print(
            f"README.md: undocumented -> {finding['kind']}/{finding['name']} "
            f"(add a row linking {finding['path']})"
        )
    if findings:
        print(f"\n{len(findings)} finding(s).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
