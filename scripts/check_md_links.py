#!/usr/bin/env python3
"""Gate: relative markdown links resolve and every resource is linked from the README.

Vendored files exempt from link check (kept byte-identical); `local_only` sidecars checked.
README links = "documented" proxy. --json emits: pass (bool), counts (files_scanned,
links_examined, files_skipped_vendored, resources_checked), broken_links
({file, target, resolved_path}...), unlinked_resources ({path, kind, name}...).
Exit codes: 0=pass, 1=findings (both modes)."""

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
    broken_links = []
    files_scanned = 0
    links_examined = 0
    files_skipped_vendored = 0
    for md in tracked_markdown():
        if is_vendored(md, registry):
            files_skipped_vendored += 1
            continue
        if not md.exists():
            # `git ls-files` reflects the INDEX: a tracked file deleted from the
            # working tree but not yet re-staged (`git rm`/`git add`) still shows up
            # here. Nothing left to check its links against.
            continue
        files_scanned += 1
        for line_no, line in strip_code_blocks(md.read_text()):
            for target in LINK.findall(CODE_SPAN.sub("", line)):
                if target.startswith(SKIP_PREFIX):
                    continue
                bare = target.split("#", 1)[0]
                if not bare:
                    continue  # pure anchor
                links_examined += 1
                if not (md.parent / bare).resolve().exists():
                    rel = md.relative_to(ROOT)
                    resolved_path = str((md.parent / bare).resolve())
                    findings.append(f"{rel}:{line_no}: broken-link -> {target}")
                    broken_links.append(
                        {
                            "file": str(rel),
                            "target": target,
                            "resolved_path": resolved_path,
                        }
                    )
    return {
        "findings": findings,
        "counts": {
            "files_scanned": files_scanned,
            "links_examined": links_examined,
            "files_skipped_vendored": files_skipped_vendored,
        },
        "broken_links": broken_links,
    }


def check_readme_coverage() -> dict:
    sys.path.insert(0, str(ROOT / "src"))
    from claude_all.cli import discover

    readme = (ROOT / "README.md").read_text()
    findings = []
    unlinked_resources = []
    resources_checked = 0
    for item in discover([]):
        resources_checked += 1
        if f"]({item.src.relative_to(ROOT).as_posix()})" not in readme:
            findings.append(
                f"README.md: undocumented -> {item.kind}/{item.name} "
                f"(add a row linking {item.src.relative_to(ROOT).as_posix()})"
            )
            unlinked_resources.append(
                {
                    "path": item.src.relative_to(ROOT).as_posix(),
                    "kind": item.kind,
                    "name": item.name,
                }
            )
    return {
        "findings": findings,
        "counts": {
            "resources_checked": resources_checked,
        },
        "unlinked_resources": unlinked_resources,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Check markdown links and README coverage.",
        allow_abbrev=False,
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable JSON to stdout instead of human-readable output.",
    )
    args = parser.parse_args()

    registry = json.loads((ROOT / "vendored.json").read_text()).get("vendored", [])
    links_result = check_links(registry)
    readme_result = check_readme_coverage()

    all_findings = links_result["findings"] + readme_result["findings"]
    has_findings = bool(all_findings)

    if args.json:
        output = {
            "pass": not has_findings,
            "counts": {
                "files_scanned": links_result["counts"]["files_scanned"],
                "links_examined": links_result["counts"]["links_examined"],
                "files_skipped_vendored": links_result["counts"]["files_skipped_vendored"],
                "resources_checked": readme_result["counts"]["resources_checked"],
            },
            "broken_links": links_result["broken_links"],
            "unlinked_resources": readme_result["unlinked_resources"],
        }
        json.dump(output, sys.stdout, separators=(",", ":"))
        sys.stdout.write("\n")
        # In JSON mode, suppress the human-readable count line on stderr.
        # Only actual error diagnostics would go to stderr.
        return 1 if has_findings else 0

    # Human-readable mode (default)
    for finding in all_findings:
        print(finding)
    if has_findings:
        print(f"\n{len(all_findings)} finding(s).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
