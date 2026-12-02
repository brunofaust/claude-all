#!/usr/bin/env python3
"""Gate: every `claude-all.json` `requires` entry resolves to a real resource.

Also checks that resources named by an instruction snippet are in its `requires`.
Targets are resolved via the installer's own `discover()`, never re-derived here.
Exit 0 = all resolve, 1 = dangling/malformed entry, 2 = zero discovery.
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

MANIFEST_GLOBS = ("claude-all.json", "*.claude-all.json")
INSTRUCTION_SNIPPET_GLOB = "*/claude_md.md"


def load_resource_keys() -> set[str]:
    """Return every installable resource key (``kind/name``) via the installer."""
    sys.path.insert(0, str(SRC))
    from claude_all.cli import discover, state_key

    return {state_key(it.kind, it.name) for it in discover([])}


def find_violations(known: set[str], root: Path = SRC / "claude_all") -> tuple[list[str], int]:
    """Return (findings, inspected_count) for ``requires`` entries under ``root``."""
    findings: list[str] = []
    count = 0
    for pattern in MANIFEST_GLOBS:
        for manifest in sorted(root.rglob(pattern)):
            count += 1
            try:
                rel = manifest.relative_to(REPO_ROOT)
            except ValueError:
                rel = manifest.relative_to(root)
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
    """Return (findings, inspected_count) for instruction snippets under ``instructions_dir``."""
    keys_by_name: dict[str, set[str]] = {}
    for key in known:
        keys_by_name.setdefault(key.split("/", 1)[1], set()).add(key)
    findings: list[str] = []
    count = 0
    for snippet in sorted(instructions_dir.glob(INSTRUCTION_SNIPPET_GLOB)):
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


def main(
    known: set[str] | None = None,
    root: Path = SRC / "claude_all",
    instructions_dir: Path = INSTRUCTIONS_DIR,
) -> int:
    """CLI entry point — print findings to stdout, exit 1 on any, 2 on zero discovery."""
    if known is None:
        known = load_resource_keys()
    violations, manifest_count = find_violations(known, root)
    instruction_findings, instruction_count = find_undeclared_instruction_refs(
        known, instructions_dir
    )
    findings = violations + instruction_findings
    total = manifest_count + instruction_count

    if total == 0:
        patterns = ", ".join(f'"{p}"' for p in (*MANIFEST_GLOBS, INSTRUCTION_SNIPPET_GLOB))
        print(
            f"check_requires: zero discovery — no resources matched patterns {patterns}; "
            "nothing was inspected, refusing to pass",
            file=sys.stderr,
        )
        return 2

    print(f"scanned={total}", file=sys.stderr)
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
    return 0


if __name__ == "__main__":
    sys.exit(main())
