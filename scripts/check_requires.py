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

__all__ = [
    "find_undeclared_instruction_refs",
    "find_undeclared_instruction_refs_with_count",
    "find_violations",
    "find_violations_with_count",
    "load_resource_keys",
    "main",
]


def load_resource_keys() -> set[str]:
    """Return every installable resource key (``kind/name``) via the installer."""
    sys.path.insert(0, str(SRC))
    from claude_all.cli import discover, state_key

    return {state_key(it.kind, it.name) for it in discover([])}


def find_violations_with_count(known: set[str]) -> tuple[list[str], int]:
    """Return findings and the number of manifests scanned."""
    findings: list[str] = []
    manifest_count = 0
    for manifest in sorted((SRC / "claude_all").rglob("claude-all.json")):
        manifest_count += 1
        rel = manifest.relative_to(REPO_ROOT)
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
    return findings, manifest_count


def find_violations(known: set[str]) -> list[str]:
    """Return findings from manifest validation (public API, unchanged signature)."""
    findings, _ = find_violations_with_count(known)
    return findings


def find_undeclared_instruction_refs_with_count(
    known: set[str], instructions_dir: Path | None = None
) -> tuple[list[str], int]:
    """Return findings and the number of instruction snippets scanned."""
    if instructions_dir is None:
        instructions_dir = INSTRUCTIONS_DIR
    keys_by_name: dict[str, set[str]] = {}
    for key in known:
        keys_by_name.setdefault(key.split("/", 1)[1], set()).add(key)
    findings: list[str] = []
    snippet_count = 0
    for snippet in sorted(instructions_dir.glob("*/claude_md.md")):
        snippet_count += 1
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
    return findings, snippet_count


def find_undeclared_instruction_refs(
    known: set[str], instructions_dir: Path | None = None
) -> list[str]:
    """Return findings from instruction validation (public API, unchanged signature)."""
    if instructions_dir is None:
        instructions_dir = INSTRUCTIONS_DIR
    findings, _ = find_undeclared_instruction_refs_with_count(known, instructions_dir)
    return findings


def main() -> int:
    """CLI entry point — print findings to stdout, exit 1 on any, 2 on zero discovery."""
    # Discovery 1: installer resource discovery
    known = load_resource_keys()
    if not known:
        print("Zero discovery: installer resource discovery matched nothing", file=sys.stderr)
        return 2

    # Discovery 2: manifest discovery
    findings, manifest_count = find_violations_with_count(known)
    if manifest_count == 0:
        print("Zero discovery: manifest discovery matched nothing", file=sys.stderr)
        return 2

    # Discovery 3: instruction discovery
    instr_findings, snippet_count = find_undeclared_instruction_refs_with_count(known)
    if snippet_count == 0:
        print("Zero discovery: instruction discovery matched nothing", file=sys.stderr)
        return 2

    all_findings = findings + instr_findings
    for finding in all_findings:
        print(finding)
    if all_findings:
        print(
            f"\n{len(all_findings)} requires finding(s) — a dependency manifest points at a "
            "resource the installer cannot discover, or an instruction names one it "
            "does not require.",
            file=sys.stderr,
        )
        return 1

    # Clean success: print scanned summary to stderr
    print(f"scanned={manifest_count} manifests, {snippet_count} instructions", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
