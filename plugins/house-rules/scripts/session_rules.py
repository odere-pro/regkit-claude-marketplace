"""SessionStart: add the house rules to Claude's context, because a plugin cannot ship `.claude/rules`.

Reads `rules/*.md` beside this script, in name order, and prints them as `additionalContext`.
Claude Code keeps at most 10,000 characters of hook context, so the hook fails loudly above that.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

RULES = Path(__file__).resolve().parents[1] / "rules"
MAX_CHARS = 10_000


def context() -> str:
    parts = [p.read_text(encoding="utf-8").strip() for p in sorted(RULES.glob("*.md"))]
    text = "\n\n".join(["# House rules (house-rules plugin)", *parts])
    if len(text) > MAX_CHARS:
        raise ValueError(f"house rules are {len(text)} characters; the limit is {MAX_CHARS}")
    return text


def main() -> int:
    out: dict[str, object]
    try:
        out = {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": context()}}
    except (OSError, ValueError) as exc:
        out = {"systemMessage": f"house-rules: rules not loaded ({exc})"}
    print(json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
