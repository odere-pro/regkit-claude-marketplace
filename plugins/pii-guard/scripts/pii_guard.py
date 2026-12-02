"""PreToolUse (Write|Edit|MultiEdit): deny writing PII-shaped text outside synthetic data.

Allowed places match `regkit_privacy.policy`: `*/data/synthetic/**`, `*/tests/fixtures/**`, files whose
new text carries `pii-scan: synthetic` in its first 3 lines, and `.pii-allowlist` strings.
Only kinds are reported, never values. Fails closed.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

from hooklib import deny, policy, read_event, say


def new_text(tool_input: dict[str, Any]) -> str:
    parts = [str(tool_input.get(k, "")) for k in ("content", "new_string")]
    parts += [str(e.get("new_string", "")) for e in tool_input.get("edits", []) if isinstance(e, dict)]
    return "\n".join(parts)


def decide(event: dict[str, Any]) -> str:
    tool_input = event.get("tool_input") or {}
    path = Path(str(tool_input.get("file_path", "")))
    text = new_text(tool_input)
    if not text or policy().allowed_path(path):
        return ""
    kinds = policy().kinds_in(text)
    if kinds:
        return deny(
            f"PII-shaped text ({say(kinds)}) outside synthetic data. "
            "Put it in <app>/data/synthetic/ or use a token like [PNR-1]."
        )
    return ""


def main() -> int:
    try:
        out = decide(read_event())
    except Exception as exc:  # noqa: BLE001 - a gate fails closed
        out = deny(f"pii_guard could not check this write ({type(exc).__name__}); blocked to be safe")
    if out:
        print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
