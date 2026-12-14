#!/usr/bin/env python3
"""Gate: relative markdown links resolve and every resource is linked from the README.

Vendored files are exempt from the link check (kept byte-identical to upstream);
their `local_only` sidecars stay checked. README links are the proxy for "documented".

## --json mode

With ``--json``, the script emits a single JSON object to stdout instead of the
human-readable report, and nothing else on stdout (diagnostics go to stderr).
Exit codes are identical in both modes for the same input.

JSON shape::

    {
      "pass": bool,                    # overall pass/fail (true when no findings)
      "counts": {
        "markdown_files_scanned": int, # tracked .md files checked for links
                                       # (excludes vendored-skipped and deleted)
        "links_resolved": int,         # link candidates examined for resolution
                                       # (broken + OK)
        "resources_checked": int,      # discovered resources checked for README
                                       # linkage
        "files_skipped_vendored": int, # tracked .md files skipped as vendored
      },
      "broken_links": [
        {"file": str, "line": int, "target": str, "resolved": str}
      ],
      "unlinked_resources": [
        {"kind": str, "name": str, "path": str}
      ],
    }

Count semantics:

- ``links_resolved`` counts every link candidate examined for resolution,
  whether it resolved to an existing path or not. Broken links are listed
  separately so a caller can detect a vacuous pass (zero files inspected,
  exit 0).
- Vendored-skipped markdown files are counted only under ``files_skipped_vendored``
  and excluded from ``markdown_files_scanned``.
- Tracked-but-deleted files (in the git index but absent on disk) are excluded
  from all four counts.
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
    """A relative markdown link whose target does not resolve on disk."""

    file: str  # path of the markdown file containing the link, relative to ROOT
    line: int  # line number within that file
    target: str  # raw link target as written in the markdown
    resolved: str  # resolved path that was checked and does not exist


@dataclass
class LinkCheckResult:
    """Structured result of check_links."""

    broken: list[BrokenLink]
    markdown_files_scanned: int
    links_resolved: int
    files_skipped_vendored: int


def check_links(registry: list[dict]) -> LinkCheckResult:
    broken: list[BrokenLink] = []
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
            # here. Nothing left to check its links against. Excluded from all counts.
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
                resolved_path = (md.parent / bare).resolve()
                if not resolved_path.exists():
                    rel = md.relative_to(ROOT)
                    try:
                        resolved_str = resolved_path.relative_to(ROOT).as_posix()
                    except ValueError:
                        resolved_str = str(resolved_path)
                    broken.append(
                        BrokenLink(
                            file=str(rel),
                            line=line_no,
                            target=target,
                            resolved=resolved_str,
                        )
                    )
    return LinkCheckResult(
        broken=broken,
        markdown_files_scanned=markdown_files_scanned,
        links_resolved=links_resolved,
        files_skipped_vendored=files_skipped_vendored,
    )


def check_readme_coverage() -> list[str]:
    sys.path.insert(0, str(ROOT / "src"))
    from claude_all.cli import discover

    readme = (ROOT / "README.md").read_text()
    return [
        f"README.md: undocumented -> {item.kind}/{item.name} "
        f"(add a row linking {item.src.relative_to(ROOT).as_posix()})"
        for item in discover([])
        if f"]({item.src.relative_to(ROOT).as_posix()})" not in readme
    ]


def main() -> int:
    registry = json.loads((ROOT / "vendored.json").read_text()).get("vendored", [])
    findings = check_links(registry) + check_readme_coverage()
    for finding in findings:
        print(finding)
    if findings:
        print(f"\n{len(findings)} finding(s).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
