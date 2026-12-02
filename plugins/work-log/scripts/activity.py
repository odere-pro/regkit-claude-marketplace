"""Stop: record one content-free activity event (time, apps touched, files changed).

The work log turns these timestamps into active minutes, so hours are tracked without effort. The
event goes to `[worklog] activity` (default `out/worklog-activity.jsonl`, an ignored file), so the
tracked log does not change on every turn. Standard library only. It never blocks Claude.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tomllib
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

DEFAULT_ACTIVITY = "out/worklog-activity.jsonl"


def settings(root: Path) -> dict[str, Any]:
    path = root / "regkit.toml"
    if not path.is_file():
        return {}
    with path.open("rb") as f:
        return tomllib.load(f)


def changed_files(root: Path) -> list[str]:
    out = subprocess.run(
        ["git", "status", "--porcelain"], cwd=root, capture_output=True, text=True, timeout=5, check=False
    ).stdout
    return [line[3:] for line in out.splitlines() if len(line) > 3]


def event(files: list[str], apps: list[str]) -> dict[str, Any]:
    touched = sorted({a for f in files for a in apps if f.startswith(a + "/")})
    ts = datetime.now(UTC).isoformat(timespec="seconds")
    return {"kind": "activity", "ts": ts, "apps": touched, "files_changed": len(files)}


def record(root: Path) -> Path | None:
    cfg = settings(root)
    if not cfg:
        return None
    worklog = cfg.get("worklog", {})
    apps = [*cfg.get("project", {}).get("apps", []), *worklog.get("extra_apps", ["shared"])]
    line = json.dumps(event(changed_files(root), apps))
    path = root / str(worklog.get("activity", DEFAULT_ACTIVITY))
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(line + "\n")
    return path


def main() -> int:
    try:
        data = json.loads(sys.stdin.read() or "{}")
        if not data.get("stop_hook_active"):
            record(Path(os.environ.get("CLAUDE_PROJECT_DIR") or Path.cwd()))
    except Exception:  # noqa: BLE001 - a logger never blocks Claude
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
