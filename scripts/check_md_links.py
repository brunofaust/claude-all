#!/usr/bin/env python3
"""Gate: relative markdown links resolve; every resource is linked from the README.

Vendored files are exempt; `local_only` sidecars stay checked.

--json emits a machine-readable object to stdout:
{"passed": bool, "counts": {"markdown_files_scanned": int, "links_resolved": int,
"resources_checked": int, "files_skipped_as_vendored": int},
"broken_links": [{"file": str, "target": str, "resolved": str}],
"unlinked_resources": [str]}

Human output/exit codes unchanged. Exit code 1 on finding.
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


def collect_link_findings(
    registry: list[dict],
) -> tuple[list[dict], dict[str, int]]:
    findings: list[dict] = []
    counts = {
        "markdown_files_scanned": 0,
        "links_resolved": 0,
        "files_skipped_as_vendored": 0,
    }
    for md in tracked_markdown():
        if is_vendored(md, registry):
            counts["files_skipped_as_vendored"] += 1
            continue
        if not md.exists():
            # `git ls-files` reflects the INDEX: a tracked file deleted from the
            # working tree but not yet re-staged (`git rm`/`git add`) still shows up
            # here. Nothing left to check its links against.
            continue
        counts["markdown_files_scanned"] += 1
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
                    findings.append(
                        {
                            "file": str(md.relative_to(ROOT)),
                            "line_no": line_no,
                            "target": target,
                            "resolved": str(resolved),
                        }
                    )
    return findings, counts


def check_links(registry: list[dict]) -> list[str]:
    findings, _ = collect_link_findings(registry)
    return [f"{f['file']}:{f['line_no']}: broken-link -> {f['target']}" for f in findings]


def collect_coverage_findings() -> tuple[list[dict], dict[str, int]]:
    sys.path.insert(0, str(ROOT / "src"))
    from claude_all.cli import discover

    readme = (ROOT / "README.md").read_text()
    findings: list[dict] = []
    counts = {"resources_checked": 0}
    for item in discover([]):
        counts["resources_checked"] += 1
        path_str = item.src.relative_to(ROOT).as_posix()
        if f"]({path_str})" not in readme:
            findings.append(
                {
                    "kind": item.kind,
                    "name": item.name,
                    "path": path_str,
                }
            )
    return findings, counts


def check_readme_coverage() -> list[str]:
    findings, _ = collect_coverage_findings()
    return [
        f"README.md: undocumented -> {f['kind']}/{f['name']} (add a row linking {f['path']})"
        for f in findings
    ]


def main(argv: list[str] | None = None) -> int:
    if argv is None:
        argv = sys.argv[1:]
    json_mode = "--json" in argv

    registry = json.loads((ROOT / "vendored.json").read_text()).get("vendored", [])

    if json_mode:
        link_findings, link_counts = collect_link_findings(registry)
        coverage_findings, coverage_counts = collect_coverage_findings()

        all_findings = link_findings + coverage_findings
        passed = not all_findings

        result = {
            "passed": passed,
            "counts": {
                **link_counts,
                **coverage_counts,
            },
            "broken_links": [
                {"file": f["file"], "target": f["target"], "resolved": f["resolved"]}
                for f in link_findings
            ],
            "unlinked_resources": [f["path"] for f in coverage_findings],
        }
        print(json.dumps(result))
        return 0 if passed else 1

    human_findings = check_links(registry) + check_readme_coverage()
    for finding in human_findings:
        print(finding)
    if human_findings:
        print(f"\n{len(human_findings)} finding(s).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
