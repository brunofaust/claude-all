#!/usr/bin/env python3
"""Gate: relative markdown links resolve; each resource is linked from the README.

Vendored files exempt; `local_only` sidecars stay checked. README links proxy
for "documented".

--json emits one JSON object to stdout:
{"pass": bool, "files_scanned": int, "links_resolved": int, "resources_checked": int,
 "vendored_skipped": int, "broken_links": [{file, target, resolved_path}],
 "unlinked_resources": [{path, kind, name}]}
Root-relative paths, verbatim target. Exit 0 pass / 1 findings.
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


def check_links(registry: list[dict]) -> tuple[list[dict], dict]:
    findings = []
    counts = {"files_scanned": 0, "links_resolved": 0, "vendored_skipped": 0}
    for md in tracked_markdown():
        if is_vendored(md, registry):
            counts["vendored_skipped"] += 1
            continue
        if not md.exists():
            # `git ls-files` reflects the INDEX: a tracked file deleted from the
            # working tree but not yet re-staged (`git rm`/`git add`) still shows up
            # here. Nothing left to check its links against.
            continue
        counts["files_scanned"] += 1
        rel_md = md.relative_to(ROOT)
        for line_no, line in strip_code_blocks(md.read_text()):
            for target in LINK.findall(CODE_SPAN.sub("", line)):
                if target.startswith(SKIP_PREFIX):
                    continue
                bare = target.split("#", 1)[0]
                if not bare:
                    continue  # pure anchor
                counts["links_resolved"] += 1
                resolved = (md.parent / bare).resolve()
                if not resolved.exists():
                    try:
                        resolved_rel = resolved.relative_to(ROOT).as_posix()
                    except ValueError:
                        resolved_rel = str(resolved)
                    findings.append(
                        {
                            "file": rel_md.as_posix(),
                            "line_no": line_no,
                            "target": target,
                            "resolved_path": resolved_rel,
                        }
                    )
    return findings, counts


def check_readme_coverage() -> tuple[list[dict], int]:
    sys.path.insert(0, str(ROOT / "src"))
    from claude_all.cli import discover

    readme = (ROOT / "README.md").read_text()
    items = list(discover([]))
    findings = []
    for item in items:
        src_rel = item.src.relative_to(ROOT).as_posix()
        if f"]({src_rel})" not in readme:
            findings.append({"path": src_rel, "kind": item.kind, "name": item.name})
    return findings, len(items)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check that relative markdown links resolve and resources are README-linked."
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="emit a single machine-readable JSON object to stdout",
    )
    args = parser.parse_args(argv)

    registry = json.loads((ROOT / "vendored.json").read_text()).get("vendored", [])
    link_findings, link_counts = check_links(registry)
    coverage_findings, resources_checked = check_readme_coverage()
    findings = link_findings + coverage_findings
    ok = not findings

    if args.json:
        report = {
            "pass": ok,
            "files_scanned": link_counts["files_scanned"],
            "links_resolved": link_counts["links_resolved"],
            "resources_checked": resources_checked,
            "vendored_skipped": link_counts["vendored_skipped"],
            "broken_links": [
                {"file": f["file"], "target": f["target"], "resolved_path": f["resolved_path"]}
                for f in link_findings
            ],
            "unlinked_resources": coverage_findings,
        }
        print(json.dumps(report))
        return 0 if ok else 1

    for f in link_findings:
        print(f"{f['file']}:{f['line_no']}: broken-link -> {f['target']}")
    for f in coverage_findings:
        print(f"README.md: undocumented -> {f['kind']}/{f['name']} (add a row linking {f['path']})")
    if findings:
        print(f"\n{len(findings)} finding(s).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
