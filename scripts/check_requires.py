#!/usr/bin/env python3
"""Gate: every `claude-all.json` `requires` entry resolves to a real resource.

Also checks that resources named by an instruction snippet are in its `requires`.
Targets are resolved via the installer's own `discover()`, never re-derived here.
Exit 0 = all resolve, 1 = dangling/malformed entry, 2 = zero discovery (CANNOT CHECK:
a gate that examined nothing must never pass). Prints `scanned=N` — known resources
plus manifests plus instruction snippets inspected — to stderr on every run.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

__all__ = [
    "CODE_SPAN",
    "INSTRUCTIONS_DIR",
    "REPO_ROOT",
    "SRC",
    "discover_manifests",
    "discover_snippets",
    "find_undeclared_instruction_refs",
    "find_violations",
    "load_resource_keys",
    "main",
    "relative_path",
]

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC = REPO_ROOT / "src"
INSTRUCTIONS_DIR = SRC / "claude_all" / "instructions"
CODE_SPAN = re.compile(r"`([^`\s]+)`")


def load_resource_keys() -> set[str]:
    """Return every installable resource key (``kind/name``) via the installer."""
    sys.path.insert(0, str(SRC))
    from claude_all.cli import discover, state_key

    return {state_key(it.kind, it.name) for it in discover([])}


def discover_manifests() -> list[Path]:
    """Return every ``claude-all.json`` under the package tree."""
    return sorted((SRC / "claude_all").rglob("claude-all.json"))


def discover_snippets() -> list[Path]:
    """Return every instruction snippet (``instructions/*/claude_md.md``)."""
    return sorted(INSTRUCTIONS_DIR.glob("*/claude_md.md"))


def relative_path(path: Path, root: Path) -> Path:
    """Return ``path`` relative to ``root``, or ``path`` itself if outside it."""
    try:
        return path.relative_to(root)
    except ValueError:
        return path


def find_violations(known: set[str], manifests: list[Path] | None = None) -> list[str]:
    findings: list[str] = []
    for manifest in discover_manifests() if manifests is None else manifests:
        rel = relative_path(manifest, REPO_ROOT)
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
    known: set[str],
    instructions_dir: Path | None = None,
    snippets: list[Path] | None = None,
) -> list[str]:
    if instructions_dir is None:
        instructions_dir = INSTRUCTIONS_DIR
    keys_by_name: dict[str, set[str]] = {}
    for key in known:
        keys_by_name.setdefault(key.split("/", 1)[1], set()).add(key)
    findings: list[str] = []
    discovered = sorted(instructions_dir.glob("*/claude_md.md")) if snippets is None else snippets
    for snippet in discovered:
        manifest = snippet.parent / "claude-all.json"
        declared: set[str] = set()
        if manifest.exists():
            try:
                declared = set(json.loads(manifest.read_text(encoding="utf-8")).get("requires", []))
            except (json.JSONDecodeError, OSError, TypeError):
                declared = set()
        own = f"instructions/{snippet.parent.name}"
        rel = relative_path(snippet, instructions_dir.parent)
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
    manifests = discover_manifests()
    snippets = discover_snippets()
    print(f"scanned={len(known) + len(manifests) + len(snippets)}", file=sys.stderr)
    empty: list[str] = []
    if not manifests:
        empty.append(
            f"no claude-all.json manifests matched — pattern: "
            f"{SRC / 'claude_all' / '**' / 'claude-all.json'}"
        )
    if not snippets:
        empty.append(
            f"no instruction snippets matched — pattern: {INSTRUCTIONS_DIR / '*' / 'claude_md.md'}"
        )
    if not known:
        empty.append("no known resources — claude_all.cli.discover([]) returned nothing")
    if empty:
        for message in empty:
            print(f"CANNOT CHECK: {message}", file=sys.stderr)
        return 2
    findings = find_violations(known, manifests) + find_undeclared_instruction_refs(
        known, snippets=snippets
    )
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
