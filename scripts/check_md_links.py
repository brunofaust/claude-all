#!/usr/bin/env python3
"""Gate: relative markdown links resolve and every resource is linked from the README.

Vendored files are exempt from the link check (kept byte-identical to upstream);
their `local_only` sidecars stay checked. README links are the proxy for "documented".

--json mode:
  When invoked with --json, emits a single machine-readable JSON object to stdout
  instead of the human-formatted report. Diagnostics (if any) go to stderr.
  The JSON carries:

  pass:                 overall pass/fail (true if no findings)
  counts:               dict with keys
    markdown_files_scanned
    links_resolved
    resources_checked
    files_skipped_as_vendored
  broken_links:         list of dicts, each with
    file:               relative path of the markdown file containing the link
    raw_link_target:    the un-resolved link target as it appeared in the file
    resolved_path:      the path that was resolved but did not exist
  unlinked_resources:   list of relative paths of resources not linked from README
  exit_code:            0 if pass, 1 if findings (emitted as part of JSON;
    the process exit code mirrors this: 0 for pass, 1 for findings)

Without --json, output and exit codes are unchanged from today.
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


def check_links(registry: list[dict]) -> list[str]:
    findings = []
    for md in tracked_markdown():
        if is_vendored(md, registry):
            continue
        if not md.exists():
            # `git ls-files` reflects the INDEX: a tracked file deleted from the
            # working tree but not yet re-staged (`git rm`/`git add`) still shows up
            # here. Nothing left to check its links against.
            continue
        for line_no, line in strip_code_blocks(md.read_text()):
            for target in LINK.findall(CODE_SPAN.sub("", line)):
                if target.startswith(SKIP_PREFIX):
                    continue
                bare = target.split("#", 1)[0]
                if not bare:
                    continue  # pure anchor
                if not (md.parent / bare).resolve().exists():
                    rel = md.relative_to(ROOT)
                    findings.append(f"{rel}:{line_no}: broken-link -> {target}")
    return findings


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


def _get_unlinked_resource_paths() -> list[str]:
    """Return relative paths of resources not linked from README (for JSON mode)."""
    sys.path.insert(0, str(ROOT / "src"))
    from claude_all.cli import discover

    readme = (ROOT / "README.md").read_text()
    return [
        item.src.relative_to(ROOT).as_posix()
        for item in discover([])
        if f"]({item.src.relative_to(ROOT).as_posix()})" not in readme
    ]


def _gather_json_data(registry: list[dict]) -> dict:
    """Gather structured data for --json output mode.

    Returns a dict with the JSON shape documented in the module docstring.
    Does not change the return types of check_links() or check_readme_coverage().
    """
    md_files = tracked_markdown()
    markdown_files_scanned = len(md_files)

    broken_links = []
    links_resolved = 0
    files_skipped_as_vendored = 0

    for md in md_files:
        if is_vendored(md, registry):
            files_skipped_as_vendored += 1
            continue
        if not md.exists():
            continue

        for _line_no, line in strip_code_blocks(md.read_text()):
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
                    broken_links.append(
                        {
                            "file": str(rel),
                            "raw_link_target": target,
                            "resolved_path": str(resolved_path),
                        }
                    )

    unlinked_resources = _get_unlinked_resource_paths()

    from claude_all.cli import discover

    discover_items = discover([])
    resources_checked = len(discover_items)

    total_findings = len(broken_links) + len(unlinked_resources)
    pass_flag = total_findings == 0

    return {
        "pass": pass_flag,
        "counts": {
            "markdown_files_scanned": markdown_files_scanned,
            "links_resolved": links_resolved,
            "resources_checked": resources_checked,
            "files_skipped_as_vendored": files_skipped_as_vendored,
        },
        "broken_links": broken_links,
        "unlinked_resources": unlinked_resources,
        "exit_code": 0 if pass_flag else 1,
    }


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(
        description="Gate: relative markdown links resolve; every resource linked from the README"
    )
    parser.add_argument(
        "--json",
        action="store_true",
        default=False,
        help="Emit machine-readable JSON output instead of human-formatted report",
    )
    args = parser.parse_args()

    registry = json.loads((ROOT / "vendored.json").read_text()).get("vendored", [])

    if args.json:
        data = _gather_json_data(registry)
        print(json.dumps(data, indent=2))
        return data["exit_code"]

    # Original human-readable mode (unchanged)
    findings = check_links(registry) + check_readme_coverage()
    for finding in findings:
        print(finding)
    if findings:
        print(f"\n{len(findings)} finding(s).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
