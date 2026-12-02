"""Shared edge for the pii-guard hooks: read the event, answer in Claude Code's JSON shapes.

Gate hooks fail closed: an internal error denies or blocks with one reason. Package imports happen
inside `policy()`, so a missing module or an old Python is an error inside `main`, not a crash.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from regkit_privacy.policy import Policy

PLUGIN_SRC = Path(__file__).resolve().parents[1] / "src"
MIN_PYTHON = (3, 11)
if str(PLUGIN_SRC) not in sys.path:
    sys.path.insert(0, str(PLUGIN_SRC))


def project_root() -> Path:
    if sys.version_info < MIN_PYTHON:
        raise RuntimeError(f"pii-guard needs Python {MIN_PYTHON[0]}.{MIN_PYTHON[1]} or newer as python3")
    import regkit_config

    return regkit_config.project_root()


def policy() -> Policy:
    from regkit_privacy.policy import Policy

    return Policy.for_root(project_root())


def say(kinds: list[str]) -> str:
    return ", ".join(kinds)


def read_event(stream: Any = None) -> dict[str, Any]:
    raw = (stream or sys.stdin).read()
    data = json.loads(raw) if raw.strip() else {}
    if not isinstance(data, dict):
        raise ValueError("event is not a JSON object")
    return data


def deny(reason: str) -> str:
    return json.dumps(
        {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": reason,
            }
        }
    )


def block(reason: str) -> str:
    return json.dumps({"decision": "block", "reason": reason})
