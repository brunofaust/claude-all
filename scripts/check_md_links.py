#!/usr/bin/env python3
"""Gate: relative markdown links resolve and every resource is linked from the README.

Vendored files are exempt from the link check (kept byte-identical to upstream);
their `local_only` sidecars stay checked. README links are the proxy for "documented".

--json output shape (emitted to stdout when --json is passed):
{
  "pass": <bool>,  // True if no findings, False if findings exist
  "scanned": <int>,        // total markdown files scanned (non-vendored)
  "links_resolved": <int>, // total link targets found across non-vendored md files
  "links_broken": <int>,   // link targets that do not resolve
  "resources_checked": <int>, // resources checked from README coverage
  "resources_missing": <int>, // resources not linked from README
  "vendored_skipped": <int>, // markdown files skipped as vendored
  "broken_links": [
    {
      "file": <str>,       // markdown file path relative to ROOT
      "target": <str>,     // raw link target as found in the file
      "resolved_path": <str>  // absolute path that did not exist
    }
  ],
  "unlinked_resources": [
    <str>                // resource path relative to ROOT
  ]
}
Human-readable output (default, unchanged):
Each finding printed on its own line as "{rel_path}:{line_no}: {message}".
At the end: "\n{N} finding(s)." on stderr when findings exist, exit code 1.
Otherwise exit code 0.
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


def _collect_json_data(registry: list[dict]) -> dict:
    """Collect structured data for --json output without changing check logic.

    Returns the same validation results as check_links() + check_readme_coverage()
    but in a machine-readable dict format.
    """
    scanned = 0
    links_resolved = 0
    links_broken = 0
    broken_links: list[dict] = []
    vendored_skipped = 0
    resources_checked = 0
    resources_missing: list[str] = []

    # --- link checks (same logic as check_links) ---
    for md in tracked_markdown():
        if is_vendored(md, registry):
            vendored_skipped += 1
            continue
        if not md.exists():
            continue
        scanned += 1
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
                    links_broken += 1
                    rel = md.relative_to(ROOT)
                    broken_links.append(
                        {
                            "file": str(rel),
                            "target": target,
                            "resolved_path": str(resolved),
                        }
                    )

    # --- README coverage checks (same logic as check_readme_coverage) ---
    sys.path.insert(0, str(ROOT / "src"))
    from claude_all.cli import discover

    readme = (ROOT / "README.md").read_text()
    discovered = discover([])
    resources_checked = len(discovered)
    for item in discovered:
        src_rel = item.src.relative_to(ROOT).as_posix()
        if f"]({src_rel})" not in readme:
            resources_missing.append(str(item.src.relative_to(ROOT)))

    # --- assemble result ---
    pass_flag = len(broken_links) == 0 and len(resources_missing) == 0
    return {
        "pass": pass_flag,
        "scanned": scanned,
        "links_resolved": links_resolved,
        "links_broken": links_broken,
        "resources_checked": resources_checked,
        "resources_missing": resources_missing,
        "vendored_skipped": vendored_skipped,
        "broken_links": broken_links,
        "unlinked_resources": resources_missing,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Gate: relative markdown links resolve and every resource is linked from the README"
    )
    parser.add_argument(
        "--json",
        action="store_true",
        default=False,
        help="Emit machine-readable JSON output to stdout instead of human-readable report",
    )
    args = parser.parse_args()

    registry = json.loads((ROOT / "vendored.json").read_text()).get("vendored", [])

    if args.json:
        data = _collect_json_data(registry)
        print(json.dumps(data, indent=2))
        # Diagnostics to stderr when there are findings
        if not data["pass"]:
            print(
                f"\n{data['links_broken'] + len(data['resources_missing'])} finding(s).",
                file=sys.stderr,
            )
        exit_code = 0 if data["pass"] else 1
        raise SystemExit(exit_code)
    else:
        findings = check_links(registry) + check_readme_coverage()
        for finding in findings:
            print(finding)
        if findings:
            print(f"\n{len(findings)} finding(s).", file=sys.stderr)
            return 1
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
