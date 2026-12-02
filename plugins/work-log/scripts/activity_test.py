"""The Stop hook records counts only, in the ignored activity file, and never blocks. pii-scan: synthetic"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.req("WORK-LOG")
HOOK = Path(__file__).resolve().parent / "activity.py"


def _run(project: Path, stdin: str = "{}") -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(project)}
    return subprocess.run(
        [sys.executable, str(HOOK)], input=stdin, capture_output=True, text=True, env=env, check=False
    )


def test_records_apps_and_counts_only(tmp_path: Path) -> None:
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / "regkit.toml").write_text('[project]\napps = ["app"]\n')
    (tmp_path / "app").mkdir()
    (tmp_path / "app/secret_note.md").write_text("patient text")
    p = _run(tmp_path)
    assert p.returncode == 0 and p.stdout == ""
    line = json.loads((tmp_path / "out/worklog-activity.jsonl").read_text())
    assert line["kind"] == "activity" and line["apps"] == ["app"] and line["files_changed"] == 2
    assert "patient" not in json.dumps(line) and "secret" not in json.dumps(line)


def test_without_regkit_toml_it_writes_nothing(tmp_path: Path) -> None:
    assert _run(tmp_path).returncode == 0
    assert not (tmp_path / "out").exists()


def test_never_blocks_on_bad_input_or_a_second_stop(tmp_path: Path) -> None:
    (tmp_path / "regkit.toml").write_text('[project]\napps = ["app"]\n')
    assert _run(tmp_path, "not json").returncode == 0
    assert _run(tmp_path, '{"stop_hook_active": true}').returncode == 0
    assert not (tmp_path / "out").exists()
