"""CLI: python -m regkit_regcheck --reg gdpr|all --app <app>|all [--root DIR].

Apps come from `[project] apps` in `regkit.toml`. Exit 1 when a rule fails. The last line always says
that no violation found is not a compliance statement.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import regkit_config
from regkit_regcheck.config import Config
from regkit_regcheck.core import Ctx, Finding, declared_ids, load_declared, run_rules
from regkit_regcheck.rules import REGISTRY


def check_app(cfg: Config, app: str, reg: str) -> list[Finding]:
    declared = load_declared(cfg, app)
    if declared is None:
        return [Finding("CASE-01", "FAIL", "regulations file missing", cfg.text("regulations").format(app=app))]
    ids = declared_ids(declared)
    targets = ids if reg == "all" else [reg]
    out: list[Finding] = []
    for rid in targets:
        if rid not in ids:
            out.append(Finding(f"{rid.upper()}-00", "SKIP", f"{rid} not declared for {app}"))
            continue
        out.extend(run_rules(REGISTRY[rid], Ctx(cfg=cfg, app=app, declared=declared)))
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--reg", default="all", choices=["all", *REGISTRY])
    ap.add_argument("--app", default="all")
    ap.add_argument("--root", type=Path, default=None)
    args = ap.parse_args(argv)
    root = (args.root or regkit_config.project_root()).resolve()
    known = regkit_config.apps(root)
    if args.app != "all" and args.app not in known:
        print(f"regcheck: unknown app {args.app}; [project] apps in regkit.toml lists: {', '.join(known) or 'none'}")
        return 2
    cfg = Config.for_root(root)
    total: dict[str, int] = {}
    for app in known if args.app == "all" else [args.app]:
        print(f"== {app}")
        for f in check_app(cfg, app, args.reg):
            total[f.status] = total.get(f.status, 0) + 1
            where = f"  ({f.where})" if f.where else ""
            print(f"{f.status:8} {f.rule:8} {f.detail}{where}")
    summary = ", ".join(f"{k} {v}" for k, v in sorted(total.items())) or "nothing checked"
    print(f"regcheck: {summary}. No violations found by these checks is not a compliance statement.")
    return 1 if total.get("FAIL") else 0


if __name__ == "__main__":
    sys.exit(main())
