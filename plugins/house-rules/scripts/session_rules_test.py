"""The house rules reach the session as context, under the size limit. pii-scan: synthetic"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.req("HOUSE-RULES")
HERE = Path(__file__).resolve().parent


def test_session_start_adds_both_rule_files_as_context() -> None:
    p = subprocess.run([sys.executable, str(HERE / "session_rules.py")], capture_output=True, text=True, check=True)
    out = json.loads(p.stdout)["hookSpecificOutput"]
    assert out["hookEventName"] == "SessionStart"
    text = out["additionalContext"]
    assert "Code before model" in text and "Simplified Technical English" in text
    assert len(text) <= 10_000


def test_hook_wiring_runs_this_script() -> None:
    hooks = json.loads((HERE.parent / "hooks/hooks.json").read_text())["hooks"]
    command = hooks["SessionStart"][0]["hooks"][0]["command"]
    assert command.endswith('/scripts/session_rules.py"') and "${CLAUDE_PLUGIN_ROOT}" in command
