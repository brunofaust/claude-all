#!/usr/bin/env python3
"""Gate: relative markdown links resolve and every resource is linked from the README.

--json: emit one JSON object to stdout instead of the human report. Diagnostics go to
stderr; exit codes match non-JSON mode.

JSON shape: {"pass": bool, "counts": {"markdown_files_scanned": int,
"links_resolved": int, "resources_checked": int, "files_skipped_vendored": int},
"broken_links": [{"file": str, "line": int, "target": str, "resolved_path": str}],
"unlinked_resources": [str]}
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


def scan_links(registry: list[dict]) -> dict:
    """Structured scan of markdown links.

    Returns findings, broken_links, and counts dicts.
    """
    findings = []
    broken_links = []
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
        rel = md.relative_to(ROOT)
        for line_no, line in strip_code_blocks(md.read_text()):
            for target in LINK.findall(CODE_SPAN.sub("", line)):
                if target.startswith(SKIP_PREFIX):
                    continue
                bare = target.split("#", 1)[0]
                if not bare:
                    continue  # pure anchor
                counts["links_resolved"] += 1
                resolved = (md.parent / bare).resolve()
                if not resolved.exists():
                    findings.append(f"{rel}:{line_no}: broken-link -> {target}")
                    broken_links.append(
                        {
                            "file": rel.as_posix(),
                            "line": line_no,
                            "target": target,
                            "resolved_path": str(resolved),
                        }
                    )
    return {"findings": findings, "broken_links": broken_links, "counts": counts}


def check_links(registry: list[dict]) -> list[str]:
    return scan_links(registry)["findings"]


def scan_readme_coverage() -> dict:
    """Structured scan of README coverage.

    Returns findings, unlinked_resources, and counts dicts.
    """
    sys.path.insert(0, str(ROOT / "src"))
    from claude_all.cli import discover

    readme = (ROOT / "README.md").read_text()
    findings = []
    unlinked_resources = []
    resources_checked = 0
    for item in discover([]):
        resources_checked += 1
        src_posix = item.src.relative_to(ROOT).as_posix()
        if f"]({src_posix})" not in readme:
            findings.append(
                f"README.md: undocumented -> {item.kind}/{item.name} "
                f"(add a row linking {src_posix})"
            )
            unlinked_resources.append(src_posix)
    return {
        "findings": findings,
        "unlinked_resources": unlinked_resources,
        "counts": {"resources_checked": resources_checked},
    }


def check_readme_coverage() -> list[str]:
    return scan_readme_coverage()["findings"]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Gate: relative links resolve; resources linked from README."
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit a single machine-readable JSON object to stdout instead of the human report.",
    )
    args = parser.parse_args(argv)

    registry = json.loads((ROOT / "vendored.json").read_text()).get("vendored", [])
    link_data = scan_links(registry)

    if args.json:
        coverage_data = scan_readme_coverage()
        findings = link_data["findings"] + coverage_data["findings"]
        result = {
            "pass": not findings,
            "counts": {
                "markdown_files_scanned": link_data["counts"]["markdown_files_scanned"],
                "links_resolved": link_data["counts"]["links_resolved"],
                "resources_checked": coverage_data["counts"]["resources_checked"],
                "files_skipped_vendored": link_data["counts"]["files_skipped_vendored"],
            },
            "broken_links": link_data["broken_links"],
            "unlinked_resources": coverage_data["unlinked_resources"],
        }
        print(json.dumps(result))
    else:
        coverage_findings = check_readme_coverage()
        findings = link_data["findings"] + coverage_findings
        for finding in findings:
            print(finding)

    if findings:
        print(f"\n{len(findings)} finding(s).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
