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


def load_resource_keys() -> tuple[set[str], int]:
    """Return every installable resource key (``kind/name``) via the installer, plus the count."""
    sys.path.insert(0, str(SRC))
    from claude_all.cli import discover, state_key

    items = list(discover([]))
    return {state_key(it.kind, it.name) for it in items}, len(items)


def find_violations(known: set[str]) -> tuple[list[str], int, int]:
    findings: list[str] = []
    manifests = list((SRC / "claude_all").rglob("claude-all.json"))
    manifests_scanned = len(manifests)
    requires_checked = 0
    for manifest in sorted(manifests):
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
        requires_checked += len(requires)
        for dep in requires:
            if not isinstance(dep, str):
                findings.append(f"{rel}: non-string dependency {dep!r}")
            elif dep not in known:
                findings.append(
                    f"{rel}: requires '{dep}' — no such resource (renamed/deleted? "
                    "a built-in like /code-review does not belong in requires)"
                )
    return findings, manifests_scanned, requires_checked


def find_undeclared_instruction_refs(
    known: set[str], instructions_dir: Path = INSTRUCTIONS_DIR
) -> tuple[list[str], int]:
    keys_by_name: dict[str, set[str]] = {}
    for key in known:
        keys_by_name.setdefault(key.split("/", 1)[1], set()).add(key)
    findings: list[str] = []
    snippets = sorted(instructions_dir.glob("*/claude_md.md"))
    snippets_scanned = len(snippets)
    for snippet in snippets:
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
    return findings, snippets_scanned


def main() -> int:
    """CLI entry point — print findings to stdout, exit 1 on any, exit 2 on zero discovery."""
    known, resources = load_resource_keys()
    violations, manifests_scanned, requires_checked = find_violations(known)
    instruction_findings, snippets_scanned = find_undeclared_instruction_refs(
        known, INSTRUCTIONS_DIR
    )

    print(
        f"scanned=manifests={manifests_scanned}, requires={requires_checked}, "
        f"snippets={snippets_scanned}, resources={resources}"
    )

    # Zero-discovery: fail closed (exit 2) takes precedence over findings (exit 1).
    if manifests_scanned == 0:
        print(
            "zero discovery: rglob of (SRC / 'claude_all')/claude-all.json matched nothing",
            file=sys.stderr,
        )
        return 2
    if snippets_scanned == 0:
        print(
            f"zero discovery: glob of {INSTRUCTIONS_DIR}/*/claude_md.md matched nothing",
            file=sys.stderr,
        )
        return 2
    if resources == 0:
        print("zero discovery: discover([]) returned no resources", file=sys.stderr)
        return 2

    findings = violations + instruction_findings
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
