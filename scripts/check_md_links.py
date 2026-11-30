#!/usr/bin/env python3
"""Gate: relative markdown links resolve and every resource is linked from the README.

Vendored files are exempt from the link check (kept byte-identical to upstream);
their `local_only` sidecars stay checked. README links are the proxy for "documented".

## JSON output (`--json`)

When `--json` is passed, the script emits a single JSON object to stdout instead of
the human-readable report. Human output is unchanged (the default) and stays
byte-identical. Diagnostics, if any, go to stderr. Exit codes are identical in both
modes for the same input.

The JSON object shape (stable field names):

```json
{
    "pass": bool,
    "markdown_files_scanned": int,
    "links_resolved": int,
    "files_skipped_vendored": int,
    "resources_checked": int,
    "broken_links": [
        {"file": str, "line": int, "target": str, "resolved_path": str}
    ],
    "unlinked_resources": [
        {"kind": str, "name": str, "path": str}
    ]
}
```

- `pass` is overall pass/fail (false when any finding exists).
- `markdown_files_scanned` = non-vendored markdown files on disk that were inspected.
- `links_resolved` = relative markdown link targets examined for resolution (after
  skipping http(s)://, mailto:, tel:, absolute `/` and pure anchors). Both resolved
  and broken links are counted — a run that inspected zero links yet exited 0 is a
  detectable vacuous pass.
- `files_skipped_vendored` = vendored markdown files skipped from link checking.
- `resources_checked` = resources from `discover()` checked for README coverage.
- `broken_links` = each entry: containing file (relative to repo root), line number,
  raw link target, and the resolved absolute path that did not exist.
- `unlinked_resources` = each entry: kind, name and source path (relative to repo
  root) of a resource not linked from the README.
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
    markdown_files_scanned = 0
    links_resolved = 0
    files_skipped_vendored = 0
    broken_links = []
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
                resolved = (md.parent / bare).resolve()
                if not resolved.exists():
                    rel = md.relative_to(ROOT)
                    broken_links.append(
                        {
                            "file": rel.as_posix(),
                            "line": line_no,
                            "target": target,
                            "resolved_path": str(resolved),
                        }
                    )
    return {
        "markdown_files_scanned": markdown_files_scanned,
        "links_resolved": links_resolved,
        "files_skipped_vendored": files_skipped_vendored,
        "broken_links": broken_links,
    }


def check_readme_coverage() -> dict:
    sys.path.insert(0, str(ROOT / "src"))
    from claude_all.cli import discover

    readme = (ROOT / "README.md").read_text()
    resources_checked = 0
    unlinked_resources = []
    for item in discover([]):
        resources_checked += 1
        if f"]({item.src.relative_to(ROOT).as_posix()})" not in readme:
            unlinked_resources.append(
                {
                    "kind": item.kind,
                    "name": item.name,
                    "path": item.src.relative_to(ROOT).as_posix(),
                }
            )
    return {
        "resources_checked": resources_checked,
        "unlinked_resources": unlinked_resources,
    }


def main(argv: list[str] | None = None) -> int:
    if argv is None:
        argv = sys.argv[1:]
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--json", action="store_true")
    args, _ = parser.parse_known_args(argv)
    json_mode = args.json

    registry = json.loads((ROOT / "vendored.json").read_text()).get("vendored", [])
    link_result = check_links(registry)
    coverage_result = check_readme_coverage()

    broken_links = link_result["broken_links"]
    unlinked = coverage_result["unlinked_resources"]
    findings = bool(broken_links) or bool(unlinked)

    if json_mode:
        result = {
            "pass": not findings,
            "markdown_files_scanned": link_result["markdown_files_scanned"],
            "links_resolved": link_result["links_resolved"],
            "files_skipped_vendored": link_result["files_skipped_vendored"],
            "resources_checked": coverage_result["resources_checked"],
            "broken_links": broken_links,
            "unlinked_resources": unlinked,
        }
        print(json.dumps(result))
        return 1 if findings else 0

    # Human-readable output — byte-identical to previous behaviour.
    human_findings: list[str] = []
    for bl in broken_links:
        human_findings.append(f"{bl['file']}:{bl['line']}: broken-link -> {bl['target']}")
    for ur in unlinked:
        human_findings.append(
            f"README.md: undocumented -> {ur['kind']}/{ur['name']} (add a row linking {ur['path']})"
        )
    for finding in human_findings:
        print(finding)
    if human_findings:
        print(f"\n{len(human_findings)} finding(s).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
