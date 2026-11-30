#!/usr/bin/env python3
"""Gate: relative markdown links resolve and every resource is linked from the README.

Vendored files are exempt from the link check; their `local_only` sidecars stay checked.
Output: human text by default; `--json` emits one object on stdout (shape in gate_report).
Exit code is 0 when clean and 1 on findings, in both modes.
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


def repo_path(path: Path) -> str:
    # Repo-relative so the JSON is identical across checkouts; absolute only when
    # a link escapes the repository.
    try:
        return path.relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def scan_links(registry: list[dict]) -> tuple[list[dict], dict[str, int]]:
    broken: list[dict] = []
    stats = {"markdown_scanned": 0, "vendored_files_skipped": 0, "links_resolved": 0}
    for md in tracked_markdown():
        if is_vendored(md, registry):
            stats["vendored_files_skipped"] += 1
            continue
        if not md.exists():
            # `git ls-files` reflects the INDEX: a tracked file deleted from the
            # working tree but not yet re-staged (`git rm`/`git add`) still shows up
            # here. Nothing left to check its links against.
            continue
        stats["markdown_scanned"] += 1
        for line_no, line in strip_code_blocks(md.read_text()):
            for target in LINK.findall(CODE_SPAN.sub("", line)):
                if target.startswith(SKIP_PREFIX):
                    continue
                bare = target.split("#", 1)[0]
                if not bare:
                    continue  # pure anchor
                resolved = (md.parent / bare).resolve()
                if resolved.exists():
                    stats["links_resolved"] += 1
                else:
                    broken.append(
                        {
                            "file": md.relative_to(ROOT).as_posix(),
                            "line": line_no,
                            "target": target,
                            "resolved": repo_path(resolved),
                        }
                    )
    return broken, stats


def check_links(registry: list[dict]) -> list[str]:
    broken, _ = scan_links(registry)
    return [f"{b['file']}:{b['line']}: broken-link -> {b['target']}" for b in broken]


def readme_coverage() -> tuple[int, list[dict]]:
    sys.path.insert(0, str(ROOT / "src"))
    from claude_all.cli import discover

    readme = (ROOT / "README.md").read_text()
    items = discover([])
    unlinked = [
        {
            "kind": item.kind,
            "name": item.name,
            "path": item.src.relative_to(ROOT).as_posix(),
        }
        for item in items
        if f"]({item.src.relative_to(ROOT).as_posix()})" not in readme
    ]
    return len(items), unlinked


def check_readme_coverage() -> list[str]:
    _, unlinked = readme_coverage()
    return [
        f"README.md: undocumented -> {item['kind']}/{item['name']} "
        f"(add a row linking {item['path']})"
        for item in unlinked
    ]


def gate_report(registry: list[dict]) -> dict:
    # JSON shape:
    #   passed: bool (no broken links and no unlinked resources)
    #   counts: markdown_scanned, vendored_files_skipped, links_checked
    #     (= links_resolved + links_broken), links_resolved, links_broken,
    #     resources_checked, resources_unlinked
    #   broken_links: [{file, line, target, resolved}] (repo-relative POSIX paths)
    #   unlinked_resources: [{kind, name, path}]
    broken, stats = scan_links(registry)
    resources_checked, unlinked = readme_coverage()
    resolved = stats["links_resolved"]
    return {
        "passed": not broken and not unlinked,
        "counts": {
            "markdown_scanned": stats["markdown_scanned"],
            "vendored_files_skipped": stats["vendored_files_skipped"],
            "links_checked": resolved + len(broken),
            "links_resolved": resolved,
            "links_broken": len(broken),
            "resources_checked": resources_checked,
            "resources_unlinked": len(unlinked),
        },
        "broken_links": broken,
        "unlinked_resources": unlinked,
    }


def main() -> int:
    registry = json.loads((ROOT / "vendored.json").read_text()).get("vendored", [])
    if "--json" in sys.argv[1:]:
        report = gate_report(registry)
        print(json.dumps(report, indent=2))
        return 0 if report["passed"] else 1
    findings = check_links(registry) + check_readme_coverage()
    for finding in findings:
        print(finding)
    if findings:
        print(f"\n{len(findings)} finding(s).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
