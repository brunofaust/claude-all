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
MANIFEST_GLOB = "claude-all.json"
COMPANION_GLOB = "*.claude-all.json"
SNIPPET_GLOB = "*/claude_md.md"


def load_resource_keys() -> set[str]:
    """Return every installable resource key (``kind/name``) via the installer."""
    sys.path.insert(0, str(SRC))
    from claude_all.cli import discover, state_key

    return {state_key(it.kind, it.name) for it in discover([])}


def discover_manifests(src: Path = SRC) -> list[Path]:
    return sorted((src / "claude_all").rglob(MANIFEST_GLOB))


def discover_companions(src: Path = SRC) -> list[Path]:
    return sorted((src / "claude_all").rglob(COMPANION_GLOB))


def discover_snippets(instructions_dir: Path = INSTRUCTIONS_DIR) -> list[Path]:
    return sorted(instructions_dir.glob(SNIPPET_GLOB))


def discovery_errors(
    resource_keys: set[str],
    manifests: list[Path],
    snippets: list[Path],
    src: Path = SRC,
    instructions_dir: Path = INSTRUCTIONS_DIR,
) -> list[str]:
    """Name every discovery stage that matched zero units; such a gate examined nothing."""
    errors: list[str] = []
    if not resource_keys:
        errors.append(
            f"discovery matched zero resources: pattern 'discover([])' of the installer "
            f"under {SRC / 'claude_all'} matched nothing"
        )
    if not manifests:
        errors.append(
            f"discovery matched zero manifests: pattern '{MANIFEST_GLOB}' under "
            f"{src / 'claude_all'} matched nothing"
        )
    if not snippets:
        errors.append(
            f"discovery matched zero instruction snippets: pattern '{SNIPPET_GLOB}' under "
            f"{instructions_dir} matched nothing"
        )
    return errors


def find_violations(known: set[str], src: Path = SRC) -> list[str]:
    findings: list[str] = []
    for manifest in discover_manifests(src) + discover_companions(src):
        rel = manifest.relative_to(src.parent)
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
    for snippet in discover_snippets(instructions_dir):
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


def run(known: set[str], src: Path = SRC, instructions_dir: Path = INSTRUCTIONS_DIR) -> int:
    """Check every discovered unit; fail on findings or on any stage that found nothing."""
    manifests = discover_manifests(src)
    companions = discover_companions(src)
    snippets = discover_snippets(instructions_dir)
    errors = discovery_errors(known, manifests, snippets, src, instructions_dir)
    findings = find_violations(known, src) + find_undeclared_instruction_refs(
        known, instructions_dir
    )
    for finding in findings:
        print(finding)
    for error in errors:
        print(error, file=sys.stderr)
    if findings:
        print(
            f"\n{len(findings)} requires finding(s) — a dependency manifest points at a "
            "resource the installer cannot discover, or an instruction names one it "
            "does not require.",
            file=sys.stderr,
        )
    if errors:
        return 2
    if findings:
        return 1
    scanned = len(manifests) + len(companions) + len(snippets)
    print(
        f"scanned={scanned} manifests={len(manifests)} companions={len(companions)} "
        f"snippets={len(snippets)} resource_keys={len(known)}",
        file=sys.stderr,
    )
    return 0


def main() -> int:
    """CLI entry point — print findings to stdout, exit 1 on any."""
    return run(load_resource_keys())


if __name__ == "__main__":
    sys.exit(main())
