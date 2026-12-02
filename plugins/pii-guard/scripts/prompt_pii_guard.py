"""UserPromptSubmit: stop a prompt that carries PII before it reaches the model.

The prompt is not sent; the user sees the reason (kinds only) and can rephrase with tokens or put
synthetic data in a file under `<app>/data/synthetic/`. Fails closed.
"""

from __future__ import annotations

import json
import sys

from hooklib import policy, read_event, say


def decide(event: dict[str, object]) -> str:
    kinds = policy().kinds_in(str(event.get("prompt", "")))
    if not kinds:
        return ""
    return json.dumps(
        {
            "decision": "block",
            "reason": (
                f"Blocked before the model: the prompt holds PII-shaped text ({say(kinds)}). "
                "Replace values with tokens like [PNR-1], or put synthetic data in "
                "<app>/data/synthetic/ and refer to the file."
            ),
        }
    )


def main() -> int:
    try:
        out = decide(read_event())
    except Exception as exc:  # noqa: BLE001 - fail closed
        out = json.dumps(
            {"decision": "block", "reason": f"prompt_pii_guard could not check the prompt ({type(exc).__name__})"}
        )
    if out:
        print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
