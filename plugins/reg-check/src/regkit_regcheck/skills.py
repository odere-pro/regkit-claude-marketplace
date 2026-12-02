"""Render each regulation skill from the rule registry, so the skill table and the code never drift.

`python -m regkit_regcheck.skills --write` rewrites `skills/<id>/SKILL.md`. A test fails when a file on
disk differs from the rendered text. `references/rules.md` stays hand-written; the linter checks its ids.
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path
from string import Template

from regkit_regcheck.rules import REGISTRY

SKILLS = Path(__file__).resolve().parents[2] / "skills"
TEMPLATE = Path(__file__).with_name("skill.md.tmpl")


@dataclass(frozen=True)
class Meta:
    title: str
    triggers: str


META = {
    "gdpr": Meta(
        "GDPR",
        "code, data, prompts, logs, traces, config or specs that touch personal or health data, a model call, "
        "an endpoint, a log line, synthetic data, or a release with real data",
    ),
    "pdl": Meta(
        "Swedish patient data rules",
        "code or specs that read patient records, write audit or access logs, define who can see what, "
        "or store prompts and traces of patient text",
    ),
    "mdr": Meta(
        "MDR scope and device-software standards",
        "the intended purpose, prompts, output wording, UI text, any feature that could suggest a diagnosis, "
        "test, urgency or treatment, prompt or model versions, hazard lists, or alerts about faults in clinical data",
    ),
    "ai-act": Meta(
        "EU AI Act",
        "AI output shown to people, labels on AI findings, human oversight, logging of AI use, eval sets and "
        "thresholds, model choice and heritage, or user-facing limits",
    ),
    "ehds": Meta(
        "European Health Data Space",
        "FHIR reading or writing, EHR integration, EHR logging, or who can access record data through the feature",
    ),
    "nis2": Meta(
        "NIS2 / Swedish Cybersecurity Act",
        "fallbacks and outages, secrets and keys, suppliers (models, endpoints, packages), incident alerts, "
        "or the hand-off from an alert to the incident process",
    ),
}


def render(reg: str) -> str:
    meta, rules = META[reg], REGISTRY[reg]
    desc = (
        f"Check this repo for violations of {meta.title}. Use automatically before finishing any change to "
        f"{meta.triggers}; also when asked whether a change is allowed under {meta.title}. Reports PASS, FAIL or "
        "REVIEW per rule with file and line, and never claims compliance."
    )
    table = "\n".join(f"| {r.id} | {r.title} | {'code' if r.check else 'review'} |" for r in rules)
    code = ", ".join(r.id for r in rules if r.check) or "none"
    review = ", ".join(r.id for r in rules if not r.check) or "none"
    first = rules[0].id
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(
        reg=reg,
        title=meta.title,
        desc=desc,
        table=table,
        code=code,
        review=review,
        first=first,
        first_title=rules[0].title,
    )


def stale() -> list[str]:
    return [reg for reg in REGISTRY if (SKILLS / reg / "SKILL.md").read_text(encoding="utf-8") != render(reg)]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--write", action="store_true", help="rewrite the SKILL.md files")
    args = ap.parse_args(argv)
    if args.write:
        for reg in REGISTRY:
            (SKILLS / reg / "SKILL.md").write_text(render(reg), encoding="utf-8")
    drift = stale()
    print(f"reg skills: {len(drift)} out of date{': ' + ', '.join(drift) if drift else ''}")
    return 1 if drift else 0


if __name__ == "__main__":
    sys.exit(main())
