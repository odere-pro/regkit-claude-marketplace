"""CLI: regkit-worklog add|status|render|reflect|start|stop|sessions|trace [--root DIR].

Settings come from `[worklog]` in `regkit.toml`. Exit 2 when a row or a reflection is refused.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from pydantic import ValidationError

import regkit_config
from regkit_worklog import sessions, trace
from regkit_worklog.config import Config
from regkit_worklog.report import active_minutes, last_start, render, status
from regkit_worklog.store import Activity, Measured, Reflection, Row, append, check_row, read

ROW_TEXT = ("task", "tool", "asked", "got", "why")


def _parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=None)
    sub = ap.add_subparsers(dest="cmd", required=True)
    add = sub.add_parser("add", help="add one row of the AI work log")
    for name in ("app", "ref", *ROW_TEXT):
        add.add_argument(f"--{name}", required=True)
    add.add_argument("--decision", required=True, choices=["kept", "changed", "rejected"])
    add.add_argument("--minutes", type=int, default=None, help="leave out when unknown; never guess")
    add.add_argument("--ai-wrong", default="")
    add.add_argument("--not-delegated", default="")
    ref = sub.add_parser("reflect", help="write the three closing answers")
    for name in ("helped", "misled", "next"):
        ref.add_argument(f"--{name}", required=True)
    for name in ("status", "render", "trace"):
        p = sub.add_parser(name)
        p.add_argument("--app", required=True)
        if name == "trace":
            p.add_argument("--strict", action="store_true", help="exit 1 while a Must is not built")
    ses = sub.add_parser("sessions", help="measure prep minutes from the Claude session logs")
    ses.add_argument("--record", action="store_true", help="store the result as the prep time")
    ses.add_argument("--home", type=Path, default=Path.home())
    for name in ("start", "stop"):
        sub.add_parser(name)
    return ap


def _add(cfg: Config, args: argparse.Namespace) -> int:
    fields = {k: getattr(args, k) for k in ("app", "ref", *ROW_TEXT, "decision", "minutes")}
    try:
        row = check_row(cfg, Row(**fields, ai_wrong=args.ai_wrong, not_delegated=args.not_delegated))
    except (ValidationError, ValueError) as exc:
        msg = exc.errors()[0]["msg"] if isinstance(exc, ValidationError) else str(exc)
        print(f"worklog: refused: {msg}")
        return 2
    append(cfg, row)
    print(f"worklog: row added for {row.app} {row.ref}")
    return 0


def _reflect(cfg: Config, args: argparse.Namespace) -> int:
    try:
        event = Reflection(helped=args.helped, misled=args.misled, next=args.next)
    except ValidationError as exc:
        print(f"worklog: refused: {exc.errors()[0]['msg']}")
        return 2
    append(cfg, event)
    print("worklog: reflection recorded")
    return 0


def _sessions(cfg: Config, args: argparse.Namespace) -> int:
    folder = sessions.sessions_dir(cfg, args.home)
    until = last_start(read(cfg))
    stamps = list(sessions.timestamps(folder, until))
    minutes = active_minutes(stamps, cfg.number("idle_gap_min"))
    print(f"sessions  {minutes} min active in {folder.name} ({len(stamps)} timestamps, until {until or 'now'})")
    if args.record:
        append(cfg, Measured(source="claude-sessions", minutes=minutes, until=until or (stamps[-1] if stamps else "")))
        print("worklog: prep time recorded; check it and correct it with a PREP row note if it is wrong")
    return 0


def _app_ok(cfg: Config, app: str) -> bool:
    if app in cfg.apps:
        return True
    print(f"worklog: unknown app {app}; [project] apps in regkit.toml lists: {', '.join(cfg.apps) or 'none'}")
    return False


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    cfg = Config.for_root((args.root or regkit_config.project_root()).resolve())
    if args.cmd in ("start", "stop"):
        append(cfg, Activity(kind=args.cmd))
        print(f"worklog: {args.cmd} recorded")
        return 0
    handlers = {"add": _add, "reflect": _reflect, "sessions": _sessions}
    if args.cmd in handlers:
        return handlers[args.cmd](cfg, args)
    if not _app_ok(cfg, args.app):
        return 2
    if args.cmd == "status":
        print(status(cfg, args.app, read(cfg)))
        return 0
    if args.cmd == "trace":
        tr = trace.report(cfg, args.app)
        out = cfg.path("trace_out", args.app)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(tr.text, encoding="utf-8")
        print(tr.text)
        return 1 if args.strict and tr.open_musts else 0
    out = cfg.path("out", args.app)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render(cfg, args.app, read(cfg)), encoding="utf-8")
    print(f"worklog: wrote {out.relative_to(cfg.root)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
