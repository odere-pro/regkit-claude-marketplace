"""Rule registry, findings and the runner. A rule is code-checked or review-only.

Statuses: PASS, FAIL (a violation found by code), REVIEW (a person or Claude must answer from the
cited files), ANSWERED (a review rule with a written answer), SKIP (nothing to check yet). Never "compliant".
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

import yaml

from regkit_regcheck.config import Config

Status = Literal["PASS", "FAIL", "REVIEW", "ANSWERED", "SKIP"]
REG_IDS = ("gdpr", "pdl", "mdr", "ai-act", "ehds", "nis2")
ANSWER_ROW = re.compile(r"^\|\s*([A-Z0-9]+-\d+)\s*\|\s*(.+?)\s*\|", re.M)
MIN_ANSWER = 20


@dataclass(frozen=True)
class Finding:
    rule: str
    status: Status
    detail: str
    where: str = ""


@dataclass(frozen=True)
class Ctx:
    cfg: Config
    app: str
    declared: dict[str, object] = field(default_factory=dict)

    @property
    def root(self) -> Path:
        return self.cfg.root

    @property
    def app_dir(self) -> Path:
        return self.root / self.app

    @property
    def src(self) -> Path:
        return self.cfg.path("app_src", self.app) or self.app_dir / "src"

    @property
    def stage(self) -> str:
        return str(self.declared.get("stage", "build"))

    def has_code(self) -> bool:
        return self.src.is_dir() and any(self.src.rglob("*.py"))

    def building(self) -> bool:
        """True when app code exists and the app is past `stage: scaffold` in its regulations file."""
        return self.has_code() and self.stage != "scaffold"

    def rel(self, p: Path) -> str:
        return str(p.relative_to(self.root)) if p.is_relative_to(self.root) else str(p)


Check = Callable[[Ctx], list[Finding]]


@dataclass(frozen=True)
class Rule:
    """A rule with no `check` is review-only: a person or Claude answers `question` from the cited files."""

    id: str
    title: str
    source: str
    check: Check | None = None
    question: str = ""


def load_declared(cfg: Config, app: str) -> dict[str, object] | None:
    path = cfg.path("regulations", app)
    if path is None or not path.is_file():
        return None
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return data if isinstance(data, dict) else None


def declared_ids(declared: dict[str, object] | None) -> list[str]:
    if not declared:
        return []
    regs = declared.get("regulations", [])
    return [str(r["id"]) for r in regs if isinstance(r, dict) and "id" in r] if isinstance(regs, list) else []


def answers(ctx: Ctx) -> dict[str, str]:
    """Rule id -> written answer, from the answers table (`| RULE-ID | answer | ... |`)."""
    path = ctx.cfg.path("answers", ctx.app)
    if path is None or not path.is_file():
        return {}
    return {rid: text for rid, text in ANSWER_ROW.findall(path.read_text(encoding="utf-8"))}


def _review(rule: Rule, ctx: Ctx, written: dict[str, str]) -> Finding:
    answer = written.get(rule.id, "")
    if len(answer) >= MIN_ANSWER:
        where = ctx.cfg.path("answers", ctx.app)
        return Finding(rule.id, "ANSWERED", rule.question or rule.title, ctx.rel(where) if where else "")
    return Finding(rule.id, "REVIEW", rule.question or rule.title)


def run_rules(rules: list[Rule], ctx: Ctx) -> list[Finding]:
    written = answers(ctx)
    out: list[Finding] = []
    for rule in rules:
        if rule.check is None:
            out.append(_review(rule, ctx, written))
            continue
        found = rule.check(ctx)
        out.extend(found or [Finding(rule.id, "PASS", rule.title)])
    return out
