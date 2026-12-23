#!/usr/bin/env python3
"""Gate: every `claude-all.json` `requires` entry resolves to a real resource.

Also checks that resources named by an instruction snippet are in its `requires`.
Targets are resolved via the installer's own `discover()`, never re-derived here.
Exit 0 = all resolve, 1 = dangling/malformed entry, 2 = cannot check (zero discovery).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


def resolve_paths(root: Path) -> tuple[Path, Path, Path]:
    """Return (REPO_ROOT, SRC, INSTRUCTIONS_DIR) for the given root."""
    repo_root = root.resolve()
    src = repo_root / "src"
    instructions_dir = src / "claude_all" / "instructions"
    return repo_root, src, instructions_dir


CODE_SPAN = re.compile(r"`([^`\s]+)`")


def load_resource_keys(src: Path) -> set[str]:
    """Return every installable resource key (``kind/name``) via the installer."""
    sys.path.insert(0, str(src))
    from claude_all.cli import discover, state_key

    return {state_key(it.kind, it.name) for it in discover([])}


def find_violations(known: set[str], repo_root: Path, src: Path) -> list[str]:
    findings: list[str] = []
    for manifest in sorted((src / "claude_all").rglob("claude-all.json")):
        rel = manifest.relative_to(repo_root)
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
    known: set[str], instructions_dir: Path, repo_root: Path
) -> list[str]:
    keys_by_name: dict[str, set[str]] = {}
    for key in known:
        keys_by_name.setdefault(key.split("/", 1)[1], set()).add(key)
    findings: list[str] = []
    for snippet in sorted(instructions_dir.glob("*/claude_md.md")):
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


def main(argv: list[str] | None = None) -> int:
    """CLI entry point — print findings to stdout, exit 1 on any, exit 2 on zero discovery."""
    parser = argparse.ArgumentParser(description="Validate claude-all.json requires.")
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="Repository root (default: auto)",
    )
    args = parser.parse_args(argv)

    repo_root, src, instructions_dir = resolve_paths(args.root)

    manifests = sorted((src / "claude_all").rglob("claude-all.json"))
    manifest_count = len(manifests)
    if manifest_count == 0:
        print(
            "CANNOT CHECK: dependency scan matched zero claude-all.json files — "
            "directory renamed or glob pattern broken?",
            file=sys.stderr,
        )
        return 2

    known = load_resource_keys(src)
    if not known:
        print(
            "CANNOT CHECK: discover() returned zero resources — "
            "the installer catalog is empty or broken?",
            file=sys.stderr,
        )
        return 2

    findings = find_violations(known, repo_root, src) + find_undeclared_instruction_refs(
        known, instructions_dir, repo_root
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
    print(f"scanned={manifest_count}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
