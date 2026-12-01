#!/usr/bin/env python3
"""Gate: relative markdown links resolve and every resource is linked from the README.

Vendored files are exempt; their local_only sidecars stay checked.

--json emits a single JSON object: {pass, counts, broken_links, unlinked_resources}.
Counts: markdown_files_scanned, links_resolved (SKIP_PREFIX-filtered relative links
existence-checked), resources_checked, files_skipped_vendored. Exit codes match human mode.
"""

import json
import re
import subprocess
import sys
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parent.parent

# [label](target) — skip images, absolute URLs, anchors and mailto. A leading `/` is
# a site-absolute URL (the SEO skill's llms.txt examples), never a repo path.
LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
SKIP_PREFIX = ("http://", "https://", "mailto:", "#", "tel:", "/")
FENCE = re.compile(r"^\s*(```|~~~)")
# Inline code spans are not links: `def first[T](...)` reads as [T](...).
CODE_SPAN = re.compile(r"`[^`]*`")

__all__ = [
    "LinkFinding",
    "ResourceFinding",
    "check_links",
    "is_vendored",
    "main",
    "readme_scan",
    "scan_links",
    "strip_code_blocks",
]


class LinkFinding(NamedTuple):
    """A relative markdown link that did not resolve to an existing file."""

    file: str
    line: int
    target: str
    resolved: str

    def human(self) -> str:
        return f"{self.file}:{self.line}: broken-link -> {self.target}"


class ResourceFinding(NamedTuple):
    """A discovered resource with no README row linking it."""

    kind: str
    name: str
    path: str

    def human(self) -> str:
        return f"README.md: undocumented -> {self.kind}/{self.name} (add a row linking {self.path})"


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


def scan_links(
    registry: list[dict],
) -> tuple[list[LinkFinding], dict[str, int]]:
    findings: list[LinkFinding] = []
    markdown_files_scanned = 0
    links_resolved = 0
    files_skipped_vendored = 0

    for md in tracked_markdown():
        if is_vendored(md, registry):
            files_skipped_vendored += 1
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
                if not (md.parent / bare).resolve().exists():
                    findings.append(
                        LinkFinding(
                            file=md.relative_to(ROOT).as_posix(),
                            line=line_no,
                            target=target,
                            resolved=str((md.parent / bare).resolve()),
                        )
                    )

    return findings, {
        "markdown_files_scanned": markdown_files_scanned,
        "links_resolved": links_resolved,
        "files_skipped_vendored": files_skipped_vendored,
    }


def readme_scan() -> tuple[list[ResourceFinding], dict[str, int]]:
    sys.path.insert(0, str(ROOT / "src"))
    from claude_all.cli import discover

    readme = (ROOT / "README.md").read_text()
    items = list(discover([]))
    findings: list[ResourceFinding] = []
    for item in items:
        if f"]({item.src.relative_to(ROOT).as_posix()})" not in readme:
            findings.append(
                ResourceFinding(
                    kind=item.kind,
                    name=item.name,
                    path=item.src.relative_to(ROOT).as_posix(),
                )
            )
    return findings, {"resources_checked": len(items)}


def check_links(registry: list[dict]) -> list[str]:
    findings, _ = scan_links(registry)
    return [f.human() for f in findings]


def main(argv: list[str] | None = None) -> int:
    if argv is None:
        argv = sys.argv[1:]
    json_mode = "--json" in argv

    registry = json.loads((ROOT / "vendored.json").read_text()).get("vendored", [])
    link_findings, link_counts = scan_links(registry)
    resource_findings, resource_counts = readme_scan()

    all_findings = link_findings + resource_findings
    counts = {**link_counts, **resource_counts}

    if json_mode:
        output = {
            "pass": not all_findings,
            "counts": counts,
            "broken_links": [
                {
                    "file": f.file,
                    "line": f.line,
                    "target": f.target,
                    "resolved": f.resolved,
                }
                for f in link_findings
            ],
            "unlinked_resources": [
                {
                    "kind": f.kind,
                    "name": f.name,
                    "path": f.path,
                }
                for f in resource_findings
            ],
        }
        print(json.dumps(output))
        return 1 if all_findings else 0
    else:
        for finding in all_findings:
            print(finding.human())
        if all_findings:
            print(f"\n{len(all_findings)} finding(s).", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
