#!/usr/bin/env python3
"""Gate: relative markdown links resolve; every resource is linked from the README.

Vendored files are exempt; `local_only` sidecars stay checked. README links proxy
"documented".

--json: stdout JSON {"pass": bool, "counts": {"markdown_files_scanned": int,
"links_resolved": int, "resources_checked": int, "files_skipped_as_vendored": int},
"broken_links": [{"file": str, "target": str, "resolved": str}, ...],
"unlinked_resources": [str, ...]}; diagnostics -> stderr; exit codes match default.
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
    findings = []
    markdown_files_scanned = 0
    links_resolved = 0
    files_skipped_as_vendored = 0
    for md in tracked_markdown():
        if is_vendored(md, registry):
            files_skipped_as_vendored += 1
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
                resolved = (md.parent / bare).resolve()
                if resolved.exists():
                    links_resolved += 1
                else:
                    rel = md.relative_to(ROOT)
                    findings.append(
                        {
                            "file": str(rel),
                            "line_no": line_no,
                            "target": target,
                            "resolved": str(resolved),
                        }
                    )
    return {
        "findings": findings,
        "counts": {
            "markdown_files_scanned": markdown_files_scanned,
            "links_resolved": links_resolved,
            "files_skipped_as_vendored": files_skipped_as_vendored,
        },
    }


def check_readme_coverage() -> dict:
    sys.path.insert(0, str(ROOT / "src"))
    from claude_all.cli import discover

    readme = (ROOT / "README.md").read_text()
    items = discover([])
    resources_checked = len(items)
    unlinked = []
    for item in items:
        if f"]({item.src.relative_to(ROOT).as_posix()})" not in readme:
            unlinked.append(
                {
                    "kind": item.kind,
                    "name": item.name,
                    "path": item.src.relative_to(ROOT).as_posix(),
                }
            )
    return {
        "unlinked": unlinked,
        "counts": {"resources_checked": resources_checked},
    }


def main() -> int:
    registry = json.loads((ROOT / "vendored.json").read_text()).get("vendored", [])
    link_result = check_links(registry)
    coverage_result = check_readme_coverage()

    findings = link_result["findings"]
    unlinked = coverage_result["unlinked"]
    counts = {**link_result["counts"], **coverage_result["counts"]}

    parser = argparse.ArgumentParser(
        description="Check markdown links resolve and resources are linked from the README."
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit a single machine-readable JSON object to stdout instead of the human report.",
    )
    args = parser.parse_args()

    has_findings = bool(findings or unlinked)
    if args.json:
        result = {
            "pass": not has_findings,
            "counts": counts,
            "broken_links": [
                {"file": f["file"], "target": f["target"], "resolved": f["resolved"]}
                for f in findings
            ],
            "unlinked_resources": [u["path"] for u in unlinked],
        }
        print(json.dumps(result))
        return 1 if has_findings else 0
    else:
        for f in findings:
            print(f"{f['file']}:{f['line_no']}: broken-link -> {f['target']}")
        for u in unlinked:
            print(
                f"README.md: undocumented -> {u['kind']}/{u['name']} "
                f"(add a row linking {u['path']})"
            )
        if has_findings:
            print(f"\n{len(findings) + len(unlinked)} finding(s).", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
