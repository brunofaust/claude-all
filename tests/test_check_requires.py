"""Tests for the `check_requires` gate's instruction-reference rule.

A standalone instruction snippet has no agent or skill of its own to carry a
dependency, so every resource it names must be declared in its `claude-all.json`
or installing the instruction ships a rule pointing at nothing.
"""

from __future__ import annotations

import importlib.util
import io
import json
import re
import sys
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location(
    "check_requires", REPO_ROOT / "scripts" / "check_requires.py"
)
assert SPEC is not None and SPEC.loader is not None
check_requires = importlib.util.module_from_spec(SPEC)
sys.modules["check_requires"] = check_requires
SPEC.loader.exec_module(check_requires)

KNOWN = {"skills/foo-skill", "agents/bar-agent", "instructions/demo"}


def snippet(root: Path, body: str, requires: list[str] | None = None) -> Path:
    folder = root / "demo"
    folder.mkdir(parents=True)
    (folder / "claude_md.md").write_text(body, encoding="utf-8")
    if requires is not None:
        (folder / "claude-all.json").write_text(json.dumps({"requires": requires}))
    return root


def test_undeclared_reference_is_reported(tmp_path: Path) -> None:
    """A named resource missing from ``requires`` is a finding.

    Args:
        tmp_path: pytest's per-test temporary directory.
    """
    root = snippet(tmp_path, "Load `foo-skill`; delegate to `bar-agent`.\n", ["agents/bar-agent"])

    findings = check_requires.find_undeclared_instruction_refs(KNOWN, root)

    assert len(findings) == 1
    assert "`foo-skill`" in findings[0]
    assert "skills/foo-skill" in findings[0]


def test_declared_and_non_resource_tokens_pass(tmp_path: Path) -> None:
    """Declared resources, the snippet itself and plain code spans are fine.

    Args:
        tmp_path: pytest's per-test temporary directory.
    """
    root = snippet(
        tmp_path,
        "Load `foo-skill`; see `demo`; set `MY_FLAG=1`.\n",
        ["skills/foo-skill"],
    )

    assert check_requires.find_undeclared_instruction_refs(KNOWN, root) == []


def test_shipped_instructions_declare_every_reference() -> None:
    """Every shipped instruction requires each resource it names."""
    known = check_requires.load_resource_keys()

    assert check_requires.find_undeclared_instruction_refs(known) == []


def test_find_violations_default_manifests_branch_is_exercised() -> None:
    """find_violations() without ``manifests`` takes the ``None`` default branch."""
    findings = check_requires.find_violations(set())

    assert isinstance(findings, list)


def run_main(
    manifests: list[Path] | None = None,
    snippets: list[Path] | None = None,
) -> tuple[int, str, str]:
    """Run ``main()`` capturing stdout/stderr, returning (code, stdout, stderr)."""
    out = io.StringIO()
    err = io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = check_requires.main(manifests=manifests, snippets=snippets)
    return code, out.getvalue(), err.getvalue()


def test_normal_success_prints_scanned_count() -> None:
    """A clean run exits 0 and prints a single greppable scanned=N summary line."""
    code, out, err = run_main()

    assert code == 0
    assert out == ""
    match = re.search(r"scanned=(\d+) unit\(s\) inspected", err)
    assert match, f"expected scanned=N summary line on stderr, got: {err!r}"
    assert int(match.group(1)) > 0
    assert err.count("scanned=") == 1, f"expected exactly one summary line, got: {err!r}"


def test_zero_discovery_fails_naming_patterns() -> None:
    """A discovery path matching nothing is a hard failure naming the pattern."""
    code, out, err = run_main(manifests=[], snippets=[])

    assert code == 2
    assert out == ""
    assert "claude-all.json" in err
    assert "claude_md.md" in err


def test_dangling_requires_still_fails(tmp_path: Path) -> None:
    """A manifest with a dangling ``requires`` entry is still reported (exit 1)."""
    manifest = tmp_path / "claude-all.json"
    manifest.write_text(json.dumps({"requires": ["no/such-resource"]}))
    snippet = tmp_path / "demo" / "claude_md.md"
    snippet.parent.mkdir(parents=True)
    snippet.write_text("plain text, no refs\n")

    code, out, _err = run_main(manifests=[manifest], snippets=[snippet])

    assert code == 1
    assert "no/such-resource" in out
