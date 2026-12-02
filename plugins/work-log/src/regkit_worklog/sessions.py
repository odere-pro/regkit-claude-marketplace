"""Measure active minutes from the Claude Code session logs of one project. Reads timestamps only.

Claude Code keeps one JSONL file per session in `~/.claude/projects/<slug>/`, where the slug is the
project path with each character outside `A-Z a-z 0-9` replaced by `-`. This module reads the
`timestamp` field of each line and nothing else. It never prints or stores message content.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path

from regkit_worklog.config import Config


def slug(project: Path) -> str:
    return re.sub(r"[^A-Za-z0-9]", "-", str(project.resolve()))


def sessions_dir(cfg: Config, home: Path) -> Path:
    raw = str(cfg.values["sessions_dir"])
    return Path(raw).expanduser() if raw else home / ".claude/projects" / slug(cfg.root)


def timestamps(folder: Path, until: str | None = None) -> Iterator[str]:
    """ISO timestamps (UTC offset form) of every session line before ``until``."""
    limit = datetime.fromisoformat(until) if until else None
    for path in sorted(folder.glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
            try:
                raw = json.loads(line).get("timestamp")
                ts = datetime.fromisoformat(str(raw).replace("Z", "+00:00")) if raw else None
            except (json.JSONDecodeError, AttributeError, ValueError):
                continue
            if ts is not None and (limit is None or ts < limit):
                yield ts.isoformat(timespec="seconds")
