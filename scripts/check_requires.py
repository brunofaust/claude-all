#!/usr/bin/env python3
"""Gate: every `claude-all.json` `requires` entry resolves to a real resource.

Also checks that resources named by an instruction snippet are in its `requires`.
Targets are resolved via the installer's own `discover()`, never re-derived here.
Exit 0 = all resolve, 1 = dangling/malformed entry, 2 = zero units discovered.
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
    "discovery_count",
    "find_undeclared_instruction_refs",
    "find_violations",
    "load_resource_keys",
    "main",
]

# Discovery patterns used to locate the units this gate validates.
MANIFEST_PATTERNS = ("claude-all.json", "*.claude-all.json")
INSTRUCTION_SNIPPET_GLOB = "*/claude_md.md"


def discovery_count() -> tuple[int, str]:
    """Return (number of discovered units, description of the discovery patterns)."""
    manifests: set[Path] = set()
    for pat in MANIFEST_PATTERNS:
        manifests.update((SRC / "claude_all").rglob(pat))
    manifest_count = len(manifests)
    snippet_count = len(list(INSTRUCTIONS_DIR.glob(INSTRUCTION_SNIPPET_GLOB)))
    patterns = (
        f"manifest rglobs {MANIFEST_PATTERNS!r} under {SRC / 'claude_all'} "
        f"and instruction snippet glob {INSTRUCTION_SNIPPET_GLOB!r} under {INSTRUCTIONS_DIR}"
    )
    return manifest_count + snippet_count, patterns


def load_resource_keys() -> set[str]:
    """Return every installable resource key (``kind/name``) via the installer."""
    sys.path.insert(0, str(SRC))
    from claude_all.cli import discover, state_key

    return {state_key(it.kind, it.name) for it in discover([])}


def find_violations(known: set[str]) -> list[str]:
    findings: list[str] = []
    manifests: set[Path] = set()
    for pat in MANIFEST_PATTERNS:
        manifests.update((SRC / "claude_all").rglob(pat))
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
        for dep in requires:
            if not isinstance(dep, str):
                findings.append(f"{rel}: non-string dependency {dep!r}")
            elif dep not in known:
                findings.append(
                    f"{rel}: requires '{dep}' — no such resource (renamed/deleted? "
                    "a built-in like /code-review does not belong in requires)"
                )
    return findings


def find_undeclared_instruction_refs(
    known: set[str], instructions_dir: Path = INSTRUCTIONS_DIR
) -> list[str]:
    keys_by_name: dict[str, set[str]] = {}
    for key in known:
        keys_by_name.setdefault(key.split("/", 1)[1], set()).add(key)
    findings: list[str] = []
    for snippet in sorted(instructions_dir.glob(INSTRUCTION_SNIPPET_GLOB)):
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
    return findings


def main() -> int:
    """CLI entry point — print findings to stdout, exit 1 on any, 2 on zero discovery."""
    known = load_resource_keys()
    findings = find_violations(known) + find_undeclared_instruction_refs(known)

    inspected, pattern_desc = discovery_count()
    if inspected == 0:
        print(
            f"check-requires: zero units discovered — no files matched {pattern_desc}; "
            "nothing to validate.",
            file=sys.stderr,
        )
        return 2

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

    print(f"check-requires: inspected {inspected} unit(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
