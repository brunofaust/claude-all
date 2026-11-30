#!/usr/bin/env python3
"""Gate: relative markdown links resolve and every resource is linked from the README.

Vendored files are exempt from the link check (kept byte-identical to upstream);
their `local_only` sidecars stay checked. README links are the proxy for "documented".

Default mode prints one human-readable line per finding to stdout and a
"N finding(s)." summary to stderr. `--json` instead prints a single JSON object to
stdout (diagnostics stay on stderr). Exit code is 1 when there are findings, 0
otherwise, in both modes. All paths in the JSON are repo-relative POSIX strings.

JSON shape:

    {
      "passed": bool,              # true exactly when there are no findings (exit 0)
      "counts": {
        "markdown_files_scanned": int,   # non-vendored tracked .md files that exist on disk
        "links_resolved": int,           # relative links whose target exists
        "resources_checked": int,        # every resource discovered by the catalog
        "vendored_files_skipped": int    # tracked .md files exempt as vendored
      },
      "broken_links": [
        {"file": str, "line": int, "target": str, "resolved": str}
        # file: containing markdown file; target: raw link target as written;
        # resolved: the path the target points at, which does not exist
      ],
      "unlinked_resources": [
        {"path": str, "kind": str, "name": str}
        # path: resource source file that has no `](path)` link in README.md
      ]
    }

A run that scanned zero files still exits 0 in both modes; callers detect a vacuous
pass by checking `counts.markdown_files_scanned`. Markdown files come from
`git ls-files`, so a run outside a git index scans zero files.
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


@dataclass(frozen=True)
class BrokenLink:
    file: Path  # repo-relative
    line: int
    target: str
    resolved: str  # repo-relative POSIX when inside ROOT, else absolute POSIX

    def finding(self) -> str:
        return f"{self.file}:{self.line}: broken-link -> {self.target}"


@dataclass(frozen=True)
class UnlinkedResource:
    kind: str
    name: str
    src: Path  # repo-relative

    def finding(self) -> str:
        return (
            f"README.md: undocumented -> {self.kind}/{self.name} "
            f"(add a row linking {self.src.as_posix()})"
        )


@dataclass
class MarkdownScan:
    scanned: int = 0
    resolved: int = 0
    vendored_skipped: int = 0
    broken: list[BrokenLink] = field(default_factory=list)


@dataclass
class ReadmeScan:
    checked: int = 0
    unlinked: list[UnlinkedResource] = field(default_factory=list)


def _repo_path(path: Path) -> str:
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def scan_markdown(registry: list[dict]) -> MarkdownScan:
    result = MarkdownScan()
    for md in tracked_markdown():
        if is_vendored(md, registry):
            result.vendored_skipped += 1
            continue
        if not md.exists():
            # `git ls-files` reflects the INDEX: a tracked file deleted from the
            # working tree but not yet re-staged (`git rm`/`git add`) still shows up
            # here. Nothing left to check its links against.
            continue
        result.scanned += 1
        for line_no, line in strip_code_blocks(md.read_text()):
            for target in LINK.findall(CODE_SPAN.sub("", line)):
                if target.startswith(SKIP_PREFIX):
                    continue
                bare = target.split("#", 1)[0]
                if not bare:
                    continue  # pure anchor
                resolved = (md.parent / bare).resolve()
                if resolved.exists():
                    result.resolved += 1
                else:
                    result.broken.append(
                        BrokenLink(
                            file=md.relative_to(ROOT),
                            line=line_no,
                            target=target,
                            resolved=_repo_path(resolved),
                        )
                    )
    return result


def scan_readme_coverage() -> ReadmeScan:
    sys.path.insert(0, str(ROOT / "src"))
    from claude_all.cli import discover

    readme = (ROOT / "README.md").read_text()
    result = ReadmeScan()
    for item in discover([]):
        result.checked += 1
        src = item.src.relative_to(ROOT)
        if f"]({src.as_posix()})" not in readme:
            result.unlinked.append(UnlinkedResource(kind=item.kind, name=item.name, src=src))
    return result


def check_links(registry: list[dict]) -> list[str]:
    return [broken.finding() for broken in scan_markdown(registry).broken]


def build_report(markdown: MarkdownScan, readme: ReadmeScan) -> dict:
    return {
        "passed": not markdown.broken and not readme.unlinked,
        "counts": {
            "markdown_files_scanned": markdown.scanned,
            "links_resolved": markdown.resolved,
            "resources_checked": readme.checked,
            "vendored_files_skipped": markdown.vendored_skipped,
        },
        "broken_links": [
            {
                "file": broken.file.as_posix(),
                "line": broken.line,
                "target": broken.target,
                "resolved": broken.resolved,
            }
            for broken in markdown.broken
        ],
        "unlinked_resources": [
            {"path": unlinked.src.as_posix(), "kind": unlinked.kind, "name": unlinked.name}
            for unlinked in readme.unlinked
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--json",
        action="store_true",
        help="print one machine-readable JSON object to stdout instead of the report",
    )
    args = parser.parse_args(argv)

    registry = json.loads((ROOT / "vendored.json").read_text()).get("vendored", [])
    markdown = scan_markdown(registry)
    readme = scan_readme_coverage()
    findings = [broken.finding() for broken in markdown.broken] + [
        unlinked.finding() for unlinked in readme.unlinked
    ]
    if args.json:
        print(json.dumps(build_report(markdown, readme), indent=2))
    else:
        for finding in findings:
            print(finding)
    if findings:
        print(f"\n{len(findings)} finding(s).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
