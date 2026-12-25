"""frontend-style-skill-loader speaks once per session, and only in frontend repos."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

HOOK = (
    Path(__file__).resolve().parent.parent / "src/claude_all/hooks/frontend-style-skill-loader.py"
)


def run_hook(cwd: Path, flags: Path) -> str:
    flags.mkdir(exist_ok=True)
    result = subprocess.run(
        [sys.executable, str(HOOK)],
        input=json.dumps({"cwd": str(cwd), "session_id": "s1"}),
        env={"TMPDIR": str(flags)},
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout


@pytest.mark.parametrize("folder", [".", "frontend", "apps/web"])
def test_reminds_once_in_a_frontend_repo(tmp_path: Path, folder: str) -> None:
    repo = tmp_path / "repo"
    (repo / folder).mkdir(parents=True)
    (repo / folder / "package.json").write_text('{"dependencies": {"react": "^19"}}')
    assert "brunofaust-frontend-style" in run_hook(repo, tmp_path / "flags")
    assert run_hook(repo, tmp_path / "flags") == ""


@pytest.mark.parametrize("manifest", ['{"dependencies": {"express": "^5"}}', "not json", "[]"])
def test_silent_elsewhere(tmp_path: Path, manifest: str) -> None:
    (tmp_path / "package.json").write_text(manifest)
    assert run_hook(tmp_path, tmp_path / "flags") == ""
