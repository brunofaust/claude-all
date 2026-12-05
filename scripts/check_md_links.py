#!/usr/bin/env python3
"""Gate: markdown links resolve; every resource is linked from the README.

Vendored files are exempt; `local_only` sidecars stay checked.

## JSON output (--json)

One JSON object to stdout, nothing else. Exit codes same:

{"passed": bool, "files_scanned": int, "links_resolved": int,
 "resources_checked": int, "files_skipped_vendored": int,
 "broken_links": [{"file": str, "line_no": int, "target": str,
   "resolved": str}], "unlinked_resources": [{"kind": str,
   "name": str, "src": str}]}
"""

import argparse
import json
import re
import subprocess
import sys
from dataclasses import dataclass, field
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


@dataclass
class BrokenLink:
    file: str
    line_no: int
    target: str
    resolved: str


@dataclass
class LinkCheckResult:
    files_scanned: int = 0
    links_resolved: int = 0
    files_skipped_vendored: int = 0
    broken_links: list[BrokenLink] = field(default_factory=list)

    def findings(self) -> list[str]:
        return [f"{bl.file}:{bl.line_no}: broken-link -> {bl.target}" for bl in self.broken_links]


@dataclass
class UnlinkedResource:
    kind: str
    name: str
    src: str


@dataclass
class CoverageCheckResult:
    resources_checked: int = 0
    unlinked_resources: list[UnlinkedResource] = field(default_factory=list)

    def findings(self) -> list[str]:
        return [
            f"README.md: undocumented -> {r.kind}/{r.name} (add a row linking {r.src})"
            for r in self.unlinked_resources
        ]


@dataclass
class CheckResult:
    link_check: LinkCheckResult
    coverage_check: CoverageCheckResult

    @property
    def passed(self) -> bool:
        return not (self.link_check.broken_links or self.coverage_check.unlinked_resources)

    @property
    def files_scanned(self) -> int:
        return self.link_check.files_scanned

    @property
    def links_resolved(self) -> int:
        return self.link_check.links_resolved

    @property
    def resources_checked(self) -> int:
        return self.coverage_check.resources_checked

    @property
    def files_skipped_vendored(self) -> int:
        return self.link_check.files_skipped_vendored

    @property
    def findings(self) -> list[str]:
        return self.link_check.findings() + self.coverage_check.findings()

    def to_dict(self) -> dict:
        return {
            "passed": self.passed,
            "files_scanned": self.files_scanned,
            "links_resolved": self.links_resolved,
            "resources_checked": self.resources_checked,
            "files_skipped_vendored": self.files_skipped_vendored,
            "broken_links": [
                {
                    "file": bl.file,
                    "line_no": bl.line_no,
                    "target": bl.target,
                    "resolved": bl.resolved,
                }
                for bl in self.link_check.broken_links
            ],
            "unlinked_resources": [
                {
                    "kind": r.kind,
                    "name": r.name,
                    "src": r.src,
                }
                for r in self.coverage_check.unlinked_resources
            ],
        }


def check_links(registry: list[dict]) -> LinkCheckResult:
    result = LinkCheckResult()
    for md in tracked_markdown():
        if is_vendored(md, registry):
            result.files_skipped_vendored += 1
            continue
        if not md.exists():
            # `git ls-files` reflects the INDEX: a tracked file deleted from the
            # working tree but not yet re-staged (`git rm`/`git add`) still shows up
            # here. Nothing left to check its links against.
            continue
        result.files_scanned += 1
        rel = md.relative_to(ROOT)
        for line_no, line in strip_code_blocks(md.read_text()):
            for target in LINK.findall(CODE_SPAN.sub("", line)):
                if target.startswith(SKIP_PREFIX):
                    continue
                bare = target.split("#", 1)[0]
                if not bare:
                    continue  # pure anchor
                result.links_resolved += 1
                resolved_path = (md.parent / bare).resolve()
                if not resolved_path.exists():
                    result.broken_links.append(
                        BrokenLink(
                            file=rel.as_posix(),
                            line_no=line_no,
                            target=target,
                            resolved=str(resolved_path),
                        )
                    )
    return result


def check_readme_coverage() -> CoverageCheckResult:
    sys.path.insert(0, str(ROOT / "src"))
    from claude_all.cli import discover

    readme = (ROOT / "README.md").read_text()
    result = CoverageCheckResult()
    for item in discover([]):
        result.resources_checked += 1
        src_rel = item.src.relative_to(ROOT).as_posix()
        if f"]({src_rel})" not in readme:
            result.unlinked_resources.append(
                UnlinkedResource(
                    kind=item.kind,
                    name=item.name,
                    src=src_rel,
                )
            )
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check markdown links resolve and resources are linked from README."
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable JSON to stdout instead of human-readable report.",
    )
    args = parser.parse_args(argv)

    registry = json.loads((ROOT / "vendored.json").read_text()).get("vendored", [])
    link_result = check_links(registry)
    coverage_result = check_readme_coverage()
    result = CheckResult(link_check=link_result, coverage_check=coverage_result)

    if args.json:
        print(json.dumps(result.to_dict(), indent=2))
    else:
        for finding in result.findings:
            print(finding)
    if result.findings:
        print(f"\n{len(result.findings)} finding(s).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
