"""PII never reaches the model: prompt, read, shell and output guards. pii-scan: synthetic"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import read_pii_guard  # noqa: E402

pytestmark = pytest.mark.req("SH-HOOKS")
EMAIL_BUILT_AT_RUNTIME = "a.person" + "@example.se"
EMAIL = EMAIL_BUILT_AT_RUNTIME
PHONE = "070-123 " + "45 67"


def _hook(name: str, event: object) -> dict[str, object] | None:
    p = subprocess.run(
        [sys.executable, str(HERE / name)], input=json.dumps(event), capture_output=True, text=True, check=True
    )
    return json.loads(p.stdout) if p.stdout.strip() else None


def _deny_reason(out: dict[str, object] | None) -> str:
    assert out is not None
    hso = out["hookSpecificOutput"]
    assert isinstance(hso, dict) and hso["permissionDecision"] == "deny"
    return str(hso["permissionDecisionReason"])


def test_prompt_with_pii_is_blocked_before_the_model() -> None:
    out = _hook("prompt_pii_guard.py", {"prompt": f"check this note, mail {EMAIL}"})
    assert out and out["decision"] == "block" and "email" in str(out["reason"])
    assert "a.person" not in json.dumps(out)


def test_prompt_without_pii_passes() -> None:
    assert _hook("prompt_pii_guard.py", {"prompt": "implement R-M6, see extract@v1.md"}) is None


def test_prompt_guard_fails_closed() -> None:
    p = subprocess.run(
        [sys.executable, str(HERE / "prompt_pii_guard.py")],
        input="not json",
        capture_output=True,
        text=True,
        check=True,
    )
    assert json.loads(p.stdout)["decision"] == "block"


def test_read_of_file_with_pii_is_denied(tmp_path: Path) -> None:
    f = tmp_path / "notes.md"
    f.write_text(f"call {PHONE}\n")
    assert "phone" in _deny_reason(
        _hook("read_pii_guard.py", {"tool_name": "Read", "tool_input": {"file_path": str(f)}})
    )


def test_read_of_synthetic_data_is_allowed(tmp_path: Path) -> None:
    f = tmp_path / "app/data/synthetic/t.jsonl"
    f.parent.mkdir(parents=True)
    f.write_text(EMAIL)
    assert _hook("read_pii_guard.py", {"tool_name": "Read", "tool_input": {"file_path": str(f)}}) is None


def test_shell_cat_of_file_with_pii_is_denied(tmp_path: Path) -> None:
    f = tmp_path / "dump.txt"
    f.write_text(EMAIL)
    event = {"tool_name": "Bash", "cwd": str(tmp_path), "tool_input": {"command": "cat dump.txt | head -5"}}
    assert "email" in _deny_reason(_hook("read_pii_guard.py", event))


def test_shell_command_naming_no_file_passes(tmp_path: Path) -> None:
    event = {"tool_name": "Bash", "cwd": str(tmp_path), "tool_input": {"command": "make test-fast"}}
    assert _hook("read_pii_guard.py", event) is None


def test_files_in_command_parses_pipes_and_flags(tmp_path: Path) -> None:
    (tmp_path / "a.txt").write_text("x")
    (tmp_path / "b.txt").write_text("y")
    found = read_pii_guard.files_in_command("grep -n x a.txt && wc -l b.txt", tmp_path)
    assert [p.name for p in found] == ["a.txt"]


def test_long_heredoc_command_is_not_mistaken_for_a_file(tmp_path: Path) -> None:
    command = "cat > out.py <<'E'\n" + "x = 1\n" * 2000 + "E\nsed -n 1p " + "y" * 5000
    event = {"tool_name": "Bash", "cwd": str(tmp_path), "tool_input": {"command": command}}
    assert _hook("read_pii_guard.py", event) is None


def test_read_guard_fails_closed() -> None:
    p = subprocess.run(
        [sys.executable, str(HERE / "read_pii_guard.py")], input="[]", capture_output=True, text=True, check=True
    )
    assert json.loads(p.stdout)["hookSpecificOutput"]["permissionDecision"] == "deny"


def test_tool_output_with_pii_alerts_user_and_model() -> None:
    event = {"tool_name": "Bash", "tool_input": {"command": "python demo.py"}, "tool_response": {"stdout": EMAIL}}
    out = _hook("output_pii_alert.py", event)
    assert out and out["decision"] == "block" and "email" in str(out["systemMessage"])
    assert "a.person" not in json.dumps(out)


def test_output_from_synthetic_paths_is_quiet() -> None:
    event = {"tool_name": "Read", "tool_input": {"file_path": "/r/app/data/synthetic/t.jsonl"}, "tool_response": EMAIL}
    assert _hook("output_pii_alert.py", event) is None


def test_clean_output_is_quiet() -> None:
    event = {"tool_name": "Bash", "tool_input": {"command": "ls"}, "tool_response": {"stdout": "a.py b.py"}}
    assert _hook("output_pii_alert.py", event) is None


def _write_event(path: str, content: str) -> dict[str, object]:
    return {"tool_name": "Write", "tool_input": {"file_path": path, "content": content}}


def test_write_of_pii_outside_synthetic_is_denied_with_kinds_only() -> None:
    reason = _deny_reason(_hook("pii_guard.py", _write_event("/r/app/src/a.py", f"x = '{EMAIL}'")))
    assert "email" in reason and "a.person" not in reason


def test_write_into_synthetic_data_is_allowed() -> None:
    assert _hook("pii_guard.py", _write_event("/r/app/data/synthetic/t.jsonl", EMAIL)) is None


def test_edit_payload_is_checked() -> None:
    event = {"tool_name": "Edit", "tool_input": {"file_path": "/r/a.md", "new_string": f"ring {PHONE}"}}
    assert "phone" in _deny_reason(_hook("pii_guard.py", event))


def test_write_guard_fails_closed() -> None:
    p = subprocess.run(
        [sys.executable, str(HERE / "pii_guard.py")], input="[1, 2]", capture_output=True, text=True, check=True
    )
    assert json.loads(p.stdout)["hookSpecificOutput"]["permissionDecision"] == "deny"


def test_project_allowlist_and_folders_come_from_regkit_toml(tmp_path: Path) -> None:
    (tmp_path / "regkit.toml").write_text('[privacy]\nallowed_dirs = [["seed", "fake"]]\nallowlist = "ok.txt"\n')
    (tmp_path / "ok.txt").write_text(EMAIL + "\n")
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(tmp_path)}

    def run(event: dict[str, object]) -> str:
        p = subprocess.run(
            [sys.executable, str(HERE / "pii_guard.py")],
            input=json.dumps(event),
            capture_output=True,
            text=True,
            check=True,
            env=env,
        )
        return p.stdout

    assert run(_write_event(f"{tmp_path}/docs/a.md", f"contact {EMAIL}")) == ""
    assert run(_write_event(f"{tmp_path}/seed/fake/x.txt", PHONE)) == ""
    assert "phone" in run(_write_event(f"{tmp_path}/data/synthetic/x.txt", PHONE))


def test_redirect_target_is_a_write_not_a_read(tmp_path: Path) -> None:
    (tmp_path / "notes.md").write_text(f"call {PHONE}\n")
    (tmp_path / "in.md").write_text("clean")
    found = read_pii_guard.files_in_command("cat > notes.md && cat in.md >> notes.md", tmp_path)
    assert [p.name for p in found] == ["in.md"]
    event = {"tool_name": "Bash", "cwd": str(tmp_path), "tool_input": {"command": "cat notes.md"}}
    assert "phone" in _deny_reason(_hook("read_pii_guard.py", event))
