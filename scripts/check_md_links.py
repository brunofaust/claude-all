#!/usr/bin/env python3
"""Gate: relative markdown links resolve; every resource linked from README; vendored exempt
(except `local_only` sidecars).

--json: emit one JSON object to stdout instead of the human report; diagnostics to
stderr; exit codes identical.

{"passed": bool, "markdown_files_scanned": int, "links_resolved": int,
"resources_checked": int, "files_skipped_vendored": int,
"broken_links": [{"file": str, "line_no": int, "target": str, "resolved": str}],
"unlinked_resources": [{"path": str}]}
"""

import json
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# [label](target) — skip images, absolute URLs, anchors and mailto. A leading `/` is
# a site-absolute URL (the SEO skill's llms.txt examples), never a repo path.
LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
SKIP_PREFIX = ("http://", "https://", "mailto:", "#", "tel:", "/")
FENCE = re.compile(r"^\s*(```|~~~)")
# Inline code spans are not links: `def first[T](...)` reads as [T](...).
CODE_SPAN = re.compile(r"`[^`]*`")


@dataclass
class BrokenLink:
    """A relative markdown link whose target does not resolve on disk."""

    file: str  # markdown file containing the link, relative to ROOT
    line_no: int  # line number within that file
    target: str  # raw link target as written
    resolved: str  # resolved path that does not exist


@dataclass
class LinkScanResult:
    """Result of scanning markdown files for broken relative links."""

    markdown_files_scanned: int
    links_resolved: int
    files_skipped_vendored: int
    broken_links: list[BrokenLink]


@dataclass
class UnlinkedResource:
    """A resource missing a README row."""

    kind: str  # resource kind (skill, agent, hook, ...)
    name: str  # resource name
    path: str  # path to the resource file, relative to ROOT


@dataclass
class CoverageScanResult:
    """Result of checking README coverage for discovered resources."""

    resources_checked: int
    unlinked_resources: list[UnlinkedResource]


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


def check_links(registry: list[dict]) -> LinkScanResult:
    scanned = 0
    resolved = 0
    skipped_vendored = 0
    broken_links: list[BrokenLink] = []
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
                resolved += 1
                resolved_path = (md.parent / bare).resolve()
                if not resolved_path.exists():
                    rel = md.relative_to(ROOT)
                    broken_links.append(
                        BrokenLink(
                            file=str(rel),
                            line_no=line_no,
                            target=target,
                            resolved=str(resolved_path),
                        )
                    )
    return LinkScanResult(scanned, resolved, skipped_vendored, broken_links)


def check_readme_coverage() -> CoverageScanResult:
    sys.path.insert(0, str(ROOT / "src"))
    from claude_all.cli import discover

    readme = (ROOT / "README.md").read_text()
    checked = 0
    unlinked: list[UnlinkedResource] = []
    for item in discover([]):
        checked += 1
        rel = item.src.relative_to(ROOT).as_posix()
        if f"]({rel})" not in readme:
            unlinked.append(UnlinkedResource(kind=item.kind, name=item.name, path=rel))
    return CoverageScanResult(checked, unlinked)


def main() -> int:
    registry = json.loads((ROOT / "vendored.json").read_text()).get("vendored", [])
    link_result = check_links(registry)
    coverage_result = check_readme_coverage()

    broken_links = link_result.broken_links
    unlinked_resources = coverage_result.unlinked_resources

    json_mode = "--json" in sys.argv

    if json_mode:
        passed = not broken_links and not unlinked_resources
        output = {
            "passed": passed,
            "markdown_files_scanned": link_result.markdown_files_scanned,
            "links_resolved": link_result.links_resolved,
            "resources_checked": coverage_result.resources_checked,
            "files_skipped_vendored": link_result.files_skipped_vendored,
            "broken_links": [
                {
                    "file": bl.file,
                    "line_no": bl.line_no,
                    "target": bl.target,
                    "resolved": bl.resolved,
                }
                for bl in broken_links
            ],
            "unlinked_resources": [{"path": ur.path} for ur in unlinked_resources],
        }
        print(json.dumps(output))
        return 1 if not passed else 0

    findings = [f"{bl.file}:{bl.line_no}: broken-link -> {bl.target}" for bl in broken_links]
    findings.extend(
        f"README.md: undocumented -> {ur.kind}/{ur.name} (add a row linking {ur.path})"
        for ur in unlinked_resources
    )
    for finding in findings:
        print(finding)
    if findings:
        print(f"\n{len(findings)} finding(s).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
