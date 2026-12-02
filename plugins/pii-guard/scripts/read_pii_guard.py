"""PreToolUse (Read|Bash): stop Claude from reading a file with PII outside synthetic data.

Read: scans the target file. Bash: scans existing files named in commands that print files
(cat, head, tail, less, more, grep, rg, sed, awk, jq, sort, uniq, wc excluded). Reports kinds only.
Fails closed.
"""

from __future__ import annotations

import shlex
import sys
from pathlib import Path
from typing import Any

from hooklib import deny, policy, project_root, read_event, say

PRINTERS = {
    "cat",
    "head",
    "tail",
    "less",
    "more",
    "grep",
    "rg",
    "sed",
    "awk",
    "jq",
    "sort",
    "uniq",
    "strings",
    "xxd",
    "od",
}
REASON = (
    "{what} holds PII-shaped text ({kinds}) outside synthetic data, so it is not shown to the model. "
    "Ask the owner, or use `python -m regkit_privacy.scan` for counts only."
)


MAX_FILE_NAME_WORD = 1024
REDIRECTS = {">", ">>", "1>", "2>", "&>", "<<"}


def _resolve(raw: str, cwd: Path) -> Path:
    p = Path(raw).expanduser()
    return p if p.is_absolute() else cwd / p


def _is_file(raw: str, cwd: Path) -> bool:
    if "\n" in raw or len(raw) > MAX_FILE_NAME_WORD:
        return False
    try:
        return _resolve(raw, cwd).is_file()
    except OSError:
        return False


def files_in_command(command: str, cwd: Path) -> list[Path]:
    try:
        words = shlex.split(command, comments=True)
    except ValueError:
        return []
    out, printing, redirect = [], False, False
    for w in words:
        if redirect:
            redirect = False
            continue
        if w in REDIRECTS:
            redirect = True
            continue
        if w in {"|", "&&", ";", "||"}:
            printing = False
            continue
        if Path(w).name in PRINTERS:
            printing = True
            continue
        if printing and not w.startswith("-") and _is_file(w, cwd):
            out.append(_resolve(w, cwd))
    return out


def decide(event: dict[str, Any]) -> str:
    tool, data = event.get("tool_name"), event.get("tool_input") or {}
    cwd = Path(str(event.get("cwd") or project_root()))
    pol = policy()
    if tool == "Read":
        path = _resolve(str(data.get("file_path", "")), cwd)
        kinds = pol.kinds_in_file(path)
        return deny(REASON.format(what=path.name, kinds=say(kinds))) if kinds else ""
    if tool == "Bash":
        for path in files_in_command(str(data.get("command", "")), cwd):
            kinds = pol.kinds_in_file(path)
            if kinds:
                return deny(REASON.format(what=path.name, kinds=say(kinds)))
    return ""


def main() -> int:
    try:
        out = decide(read_event())
    except Exception as exc:  # noqa: BLE001 - fail closed
        out = deny(f"read_pii_guard could not check this read ({type(exc).__name__}); blocked to be safe")
    if out:
        print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
