#!/usr/bin/env python3
"""Gate: every `claude-all.json` `requires` entry resolves to a real resource.

Also checks that resources named by an instruction snippet are in its `requires`.
Targets are resolved via the installer's own `discover()`, never re-derived here.
Exit 0 = all resolve, 1 = dangling/malformed entry.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC = REPO_ROOT / "src"
INSTRUCTIONS_DIR = SRC / "claude_all" / "instructions"
CODE_SPAN = re.compile(r"`([^`\s]+)`")


def load_resource_keys() -> set[str]:
    """Return every installable resource key (``kind/name``) via the installer."""
    sys.path.insert(0, str(SRC))
    from claude_all.cli import discover, state_key

    return {state_key(it.kind, it.name) for it in discover([])}


def find_violations(known: set[str], manifest_root: Path | None = None) -> tuple[list[str], int]:
    findings: list[str] = []
    root = manifest_root or (SRC / "claude_all")
    count = 0
    for manifest in sorted(root.rglob("claude-all.json")):
        count += 1
        try:
            rel = manifest.relative_to(REPO_ROOT)
        except ValueError:
            rel = manifest
        try:
            config = json.loads(manifest.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError) as exc:
            findings.append(f"{rel}: not valid JSON — {exc}")
            continue
        requires = config.get("requires", [])
        if not isinstance(requires, list):
            findings.append(f"{rel}: `requires` must be a list of 'kind/name' strings")
            continue
        for dep in requires:
            if not isinstance(dep, str):
                findings.append(f"{rel}: non-string dependency {dep!r}")
            elif dep not in known:
                findings.append(
                    f"{rel}: requires '{dep}' — no such resource (renamed/deleted? "
                    "a built-in like /code-review does not belong in requires)"
                )
    return findings, count


def find_undeclared_instruction_refs(
    known: set[str], instructions_dir: Path = INSTRUCTIONS_DIR
) -> tuple[list[str], int]:
    keys_by_name: dict[str, set[str]] = {}
    for key in known:
        keys_by_name.setdefault(key.split("/", 1)[1], set()).add(key)
    findings: list[str] = []
    count = 0
    for snippet in sorted(instructions_dir.glob("*/claude_md.md")):
        count += 1
        manifest = snippet.parent / "claude-all.json"
        declared: set[str] = set()
        if manifest.exists():
            try:
                declared = set(json.loads(manifest.read_text(encoding="utf-8")).get("requires", []))
            except (json.JSONDecodeError, OSError, TypeError):
                declared = set()
        own = f"instructions/{snippet.parent.name}"
        rel = snippet.relative_to(instructions_dir.parent)
        for token in sorted(set(CODE_SPAN.findall(snippet.read_text(encoding="utf-8")))):
            candidates = keys_by_name.get(token, set()) - {own}
            if candidates and not candidates & declared:
                findings.append(
                    f"{rel}: names `{token}` but its claude-all.json does not require "
                    + " or ".join(sorted(candidates))
                )
    return findings, count


def main(*, manifest_root: Path | None = None, instructions_dir: Path | None = None) -> int:
    """CLI entry point — print findings to stdout, exit 1 on any.

    Fails closed (exit 2) when discovery matches zero units total.
    """
    known = load_resource_keys()
    findings_m, manifest_count = find_violations(known, manifest_root)
    findings_i, snippet_count = find_undeclared_instruction_refs(
        known, instructions_dir or INSTRUCTIONS_DIR
    )
    total = manifest_count + snippet_count
    zero_patterns: list[str] = []
    if manifest_count == 0:
        zero_patterns.append(f"{manifest_root or (SRC / 'claude_all')}/**/claude-all.json")
    if snippet_count == 0:
        zero_patterns.append(f"{(instructions_dir or INSTRUCTIONS_DIR)}/<name>/claude_md.md")
    if total == 0:
        print(
            f"check_requires: zero units inspected — no matches for: {' and '.join(zero_patterns)}",
            file=sys.stderr,
        )
        return 2
    findings = findings_m + findings_i
    for finding in findings:
        print(finding)
    if findings:
        print(
            f"\n{len(findings)} requires finding(s) — a dependency manifest points at a "
            "resource the installer cannot discover, or an instruction names one it "
            "does not require.",
            file=sys.stderr,
        )
        return 1
    print(
        f"check_requires: inspected {total} units "
        f"({manifest_count} manifest(s) + {snippet_count} instruction snippet(s))"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
