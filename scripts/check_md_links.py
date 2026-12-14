#!/usr/bin/env python3
"""Gate: relative markdown links resolve and every resource is linked from the README.

Vendored files are exempt; local_only sidecars stay checked.
--json emits one JSON object to stdout: pass, markdown_files_scanned,
links_examined, links_broken, resources_checked, resources_unlinked,
vendored_files_skipped, broken_links[{file,line,link,resolved}],
unlinked_resources[str]. Exit codes match human mode; stderr gets diagnostics.
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

__all__ = ["_link_results", "_readme_results", "check_links", "check_readme_coverage"]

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


def _link_results(registry: list[dict]) -> dict:
    """Structured result of the link-resolution check.

    Returns dict with files_scanned, links_examined, vendored_skipped,
    broken_links[{file,line,link,resolved}].
    """
    files_scanned = 0
    links_examined = 0
    vendored_skipped = 0
    broken_links: list[dict[str, object]] = []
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
                resolved = (md.parent / bare).resolve()
                if not resolved.exists():
                    broken_links.append(
                        {
                            "file": md.relative_to(ROOT).as_posix(),
                            "line": line_no,
                            "link": target,
                            "resolved": str(resolved),
                        }
                    )
    return {
        "files_scanned": files_scanned,
        "links_examined": links_examined,
        "vendored_skipped": vendored_skipped,
        "broken_links": broken_links,
    }


def check_links(registry: list[dict]) -> list[str]:
    """Human-readable findings for broken relative markdown links.

    Thin wrapper around :func:`_link_results`; output format is unchanged.
    """
    findings = []
    for bl in _link_results(registry)["broken_links"]:
        findings.append(f"{bl['file']}:{bl['line']}: broken-link -> {bl['link']}")
    return findings


def _readme_results() -> dict:
    """Structured result of the README-coverage check.

    Returns dict with resources_checked, unlinked_resources[str], resources.
    """
    sys.path.insert(0, str(ROOT / "src"))
    from claude_all.cli import discover

    readme = (ROOT / "README.md").read_text()
    resources = []
    for item in discover([]):
        rel = item.src.relative_to(ROOT).as_posix()
        resources.append(
            {
                "kind": item.kind,
                "name": item.name,
                "path": rel,
                "linked": f"]({rel})" in readme,
            }
        )
    unlinked = [r["path"] for r in resources if not r["linked"]]
    return {
        "resources_checked": len(resources),
        "unlinked_resources": unlinked,
        "resources": resources,
    }


def check_readme_coverage() -> list[str]:
    """Human-readable findings for resources not linked from the README.

    Thin wrapper around _readme_results; output format is unchanged.
    """
    findings = []
    for r in _readme_results()["resources"]:
        if not r["linked"]:
            findings.append(
                f"README.md: undocumented -> {r['kind']}/{r['name']} "
                f"(add a row linking {r['path']})"
            )
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check that relative markdown links resolve and every resource "
        "is linked from the README."
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="emit a single machine-readable JSON object to stdout instead of the "
        "human-readable report",
    )
    args = parser.parse_args(argv)

    registry = json.loads((ROOT / "vendored.json").read_text()).get("vendored", [])

    if args.json:
        link_results = _link_results(registry)
        readme_results = _readme_results()

        report = {
            "pass": not link_results["broken_links"] and not readme_results["unlinked_resources"],
            "markdown_files_scanned": link_results["files_scanned"],
            "links_examined": link_results["links_examined"],
            "links_broken": len(link_results["broken_links"]),
            "resources_checked": readme_results["resources_checked"],
            "resources_unlinked": len(readme_results["unlinked_resources"]),
            "vendored_files_skipped": link_results["vendored_skipped"],
            "broken_links": [
                {
                    "file": bl["file"],
                    "line": bl["line"],
                    "link": bl["link"],
                    "resolved": bl["resolved"],
                }
                for bl in link_results["broken_links"]
            ],
            "unlinked_resources": readme_results["unlinked_resources"],
        }
        print(json.dumps(report))
        findings_count = len(link_results["broken_links"]) + len(
            readme_results["unlinked_resources"]
        )
        if findings_count:
            print(f"\n{findings_count} finding(s).", file=sys.stderr)
            return 1
        return 0

    findings = check_links(registry) + check_readme_coverage()
    for finding in findings:
        print(finding)
    if findings:
        print(f"\n{len(findings)} finding(s).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
