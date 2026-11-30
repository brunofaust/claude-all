#!/usr/bin/env python3
"""Gate: relative markdown links resolve and every resource is linked from the README.

Vendored files are exempt from the link check (kept byte-identical to upstream);
their `local_only` sidecars stay checked. README links are the proxy for "documented".

--json: emit a single machine-readable JSON object to stdout instead of the
human-formatted report. Human output stays the default and stays byte-identical —
this is additive.

The JSON carries enough for a caller to act without re-parsing prose:
- pass: overall pass/fail (true when exit code would be 0)
- markdown_files_scanned: total markdown files tracked by git
- links_resolved: total link targets examined (after filtering SKIP_PREFIX and pure anchors)
- resources_checked: total resources discovered by discover([])
- files_skipped_as_vendored: files skipped as vendored
- broken_links: list of {file, target, resolved_path} for each broken link
- unlinked_resources: list of paths for each resource not linked from README
"""

import json
import re
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent

# [label](target) — skip images, absolute URLs, anchors and mailto. A leading `/` is
# a site-absolute URL (the SEO skill's llms.txt examples), never a repo path.
LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
SKIP_PREFIX = ("http://", "https://", "mailto:", "#", "tel:", "/")
FENCE = re.compile(r"^\s*(```|~~~)")
# Inline code spans are not links: `def first[T](...)` reads as [T](...).
CODE_SPAN = re.compile(r"`[^`]*`")


@dataclass
class BrokenLink:
    file: str  # path relative to ROOT
    target: str  # raw link target as found in markdown
    resolved_path: str  # path relative to ROOT that did not exist


@dataclass
class CheckResults:
    human_findings: list[str]
    broken_links: list[BrokenLink]
    links_resolved: int
    markdown_files_scanned: int
    files_skipped_as_vendored: int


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


def check_links(registry: list[dict]) -> CheckResults:
    human_findings: list[str] = []
    broken_links: list[BrokenLink] = []
    links_resolved = 0
    markdown_files_scanned = 0
    files_skipped_as_vendored = 0

    for md in tracked_markdown():
        markdown_files_scanned += 1
        if is_vendored(md, registry):
            files_skipped_as_vendored += 1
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
                links_resolved += 1
                resolved = (md.parent / bare).resolve()
                if not resolved.exists():
                    rel = md.relative_to(ROOT)
                    finding = f"{rel}:{line_no}: broken-link -> {target}"
                    human_findings.append(finding)
                    broken_links.append(
                        BrokenLink(
                            file=str(rel),
                            target=target,
                            resolved_path=str(resolved.relative_to(ROOT)),
                        )
                    )

    return CheckResults(
        human_findings=human_findings,
        broken_links=broken_links,
        links_resolved=links_resolved,
        markdown_files_scanned=markdown_files_scanned,
        files_skipped_as_vendored=files_skipped_as_vendored,
    )


def check_readme_coverage() -> dict[str, Any]:
    sys.path.insert(0, str(ROOT / "src"))
    from claude_all.cli import discover

    readme = (ROOT / "README.md").read_text()
    items = list(discover([]))
    resources_checked = len(items)
    unlinked: list[str] = []
    for item in items:
        src_rel = item.src.relative_to(ROOT).as_posix()
        if f"]({src_rel})" not in readme:
            unlinked.append(src_rel)
    human_findings: list[str] = [
        f"README.md: undocumented -> {item.kind}/{item.name} "
        f"(add a row linking {item.src.relative_to(ROOT).as_posix()})"
        for item in items
        if f"]({item.src.relative_to(ROOT).as_posix()})" not in readme
    ]
    return {
        "human_findings": human_findings,
        "unlinked_resources": unlinked,
        "resources_checked": resources_checked,
    }


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Markdown link + README coverage gate")
    parser.add_argument(
        "--json",
        action="store_true",
        default=False,
        help="emit machine-readable JSON output instead of human-formatted report",
    )
    args = parser.parse_args()

    registry = json.loads((ROOT / "vendored.json").read_text()).get("vendored", [])

    link_results = check_links(registry)
    readme_results = check_readme_coverage()

    if args.json:
        pass_ = not (link_results.human_findings or readme_results["human_findings"])
        output = {
            "pass": pass_,
            "markdown_files_scanned": link_results.markdown_files_scanned,
            "links_resolved": link_results.links_resolved,
            "resources_checked": readme_results["resources_checked"],
            "files_skipped_as_vendored": link_results.files_skipped_as_vendored,
            "broken_links": [asdict(bl) for bl in link_results.broken_links],
            "unlinked_resources": readme_results["unlinked_resources"],
        }
        print(json.dumps(output, indent=2))
        # diagnostics to stderr if there are issues
        if not pass_:
            print(
                f"\n{len(link_results.human_findings)} broken link(s) and "
                f"{len(readme_results['human_findings'])} unlinked resource(s).",
                file=sys.stderr,
            )
        return 0 if pass_ else 1

    # human-readable mode (default): unchanged behaviour
    all_findings = link_results.human_findings + readme_results["human_findings"]
    for finding in all_findings:
        print(finding)
    if all_findings:
        print(f"\n{len(all_findings)} finding(s).", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
