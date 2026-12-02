"""The work log: one JSON line per event. Rows are tracked in git; activity pings live in an ignored file.

Events: `activity`, `start` and `stop` (time only), `row` (one line of the AI work log), `measured`
(minutes read from session logs), `reflection` (the three closing answers). Text fields refuse PII.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, cast

from pydantic import BaseModel, ConfigDict, Field, field_validator

from regkit_privacy.mask import find_pii
from regkit_worklog.config import Config

PII_KINDS = ("pnr", "email", "phone")
MAX_TEXT = 300
MAX_ROW_MINUTES = 600


def now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _clean(text: str) -> str:
    if len(text) > MAX_TEXT:
        raise ValueError(f"keep it under {MAX_TEXT} characters; the log holds the main steps only")
    kinds = [k for k in find_pii(text) if k in PII_KINDS]
    if kinds:
        raise ValueError(f"personal data in the log ({', '.join(kinds)}); describe it without values")
    return text


class Activity(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    kind: Literal["activity", "start", "stop"]
    ts: str = Field(default_factory=now)
    apps: list[str] = []
    files_changed: int = 0


class Row(BaseModel):
    """One row of the AI work log template, tied to a requirement id or a plan block."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    kind: Literal["row"] = "row"
    ts: str = Field(default_factory=now)
    app: str
    ref: str
    task: str
    tool: str
    asked: str
    got: str
    decision: Literal["kept", "changed", "rejected"]
    why: str
    minutes: int | None = Field(default=None, ge=0, le=MAX_ROW_MINUTES)
    ai_wrong: str = ""
    not_delegated: str = ""

    _text = field_validator("task", "tool", "asked", "got", "why", "ai_wrong", "not_delegated")(_clean)


class Measured(BaseModel):
    """Active minutes measured from a source, for example the Claude session logs before the clock started."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    kind: Literal["measured"] = "measured"
    ts: str = Field(default_factory=now)
    source: str
    minutes: int = Field(ge=0)
    until: str


class Reflection(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    kind: Literal["reflection"] = "reflection"
    ts: str = Field(default_factory=now)
    helped: str
    misled: str
    next: str

    _text = field_validator("helped", "misled", "next")(_clean)


Event = Activity | Row | Measured | Reflection
KINDS: dict[str, type[BaseModel]] = {"row": Row, "measured": Measured, "reflection": Reflection}


def check_row(cfg: Config, row: Row) -> Row:
    if row.app not in cfg.row_apps:
        raise ValueError(f"app must be one of: {', '.join(cfg.row_apps)}")
    if not cfg.is_ref(row.ref):
        raise ValueError(f"ref must be a requirement id like R-M4 or a block: {', '.join(cfg.words('blocks'))}")
    return row


def append(cfg: Config, event: Event) -> Path:
    path = cfg.path("activity") if isinstance(event, Activity) and event.kind == "activity" else cfg.path("log")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(event.model_dump_json() + "\n")
    return path


def _parse(line: str) -> Event:
    data = json.loads(line)
    model = KINDS.get(str(data.get("kind")), Activity)
    return cast(Event, model.model_validate(data))


def read(cfg: Config) -> list[Event]:
    events: list[Event] = []
    for path in (cfg.path("log"), cfg.path("activity")):
        if path.is_file():
            events += [_parse(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return sorted(events, key=lambda e: e.ts)
