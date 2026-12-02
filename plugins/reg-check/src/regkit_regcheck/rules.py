"""Rules per regulation. IDs are stable; skills cite them. Sources are in each skill's references."""

from __future__ import annotations

import re

from regkit_privacy import scan as pii_scan
from regkit_regcheck import checks as c
from regkit_regcheck.core import Check, Ctx, Finding, Rule


def _pii_outside_synthetic(ctx: Ctx) -> list[Finding]:
    return [
        Finding("GDPR-02", "FAIL", f"{kind} outside synthetic data", f"{f}:{n}")
        for f, n, kind in pii_scan.scan(ctx.root)
    ]


def _purpose_is_negative(ctx: Ctx) -> list[Finding]:
    purpose = str(ctx.declared.get("intended_purpose", ""))
    if not purpose or ctx.declared.get("medical_purpose") is not False:
        return [
            Finding(
                "MDR-01",
                "FAIL",
                "intended_purpose missing or medical_purpose not false",
                ctx.cfg.text("regulations").format(app=ctx.app),
            )
        ]
    return []


def _no_clinical_advice(ctx: Ctx) -> list[Finding]:
    files = [p for p in ctx.app_dir.rglob("*.md") if "prompts" in p.relative_to(ctx.app_dir).parts or "@v" in p.name]
    files += list(c.py_files(ctx.src))
    out = []
    for p in files:
        for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if c.CLINICAL_ADVICE.search(line) and not any(
                w in line.lower() for w in ("not ", "never", "does not", "no ")
            ):
                out.append(
                    Finding(
                        "MDR-02",
                        "FAIL",
                        "clinical advice wording in a prompt or code",
                        f"{ctx.rel(p)}:{n}",
                    )
                )
    return out


def _prompts_versioned(rule: str) -> Check:
    def check(ctx: Ctx) -> list[Finding]:
        prompts = [p for p in ctx.app_dir.rglob("*.md") if "prompts" in p.parent.relative_to(ctx.app_dir).parts]
        return [
            Finding(rule, "FAIL", "prompt file without @vN in its name", ctx.rel(p))
            for p in prompts
            if "@v" not in p.name
        ]

    return check


def _limits_stated(ctx: Ctx) -> list[Finding]:
    readme = ctx.cfg.path("readme", ctx.app)
    text = readme.read_text(encoding="utf-8").lower() if readme and readme.is_file() else ""
    return (
        []
        if ("does not" in text or "not a medical device" in text)
        else [
            Finding(
                "AIA-06",
                "FAIL",
                "README must say what the tool does not do",
                ctx.cfg.text("readme").format(app=ctx.app),
            )
        ]
    )


def _eval_exists(ctx: Ctx) -> list[Finding]:
    if not ctx.building():
        return [Finding("AIA-03", "SKIP", "not building yet: eval thresholds required once the build starts")]
    evals = ctx.cfg.path("eval_dir", ctx.app) or ctx.app_dir / "eval"
    ok = (evals / "thresholds.yaml").is_file() and (evals / "cases.yaml").is_file()
    return (
        [] if ok else [Finding("AIA-03", "FAIL", "eval/cases.yaml and eval/thresholds.yaml required", ctx.rel(evals))]
    )


def _no_secrets(ctx: Ctx) -> list[Finding]:
    key = re.compile(r"\b(sk-or-v1-[0-9a-f]{20,}|sk-ant-[A-Za-z0-9-]{20,}|sk-[A-Za-z0-9]{32,})\b")
    files = (p for base in (*c.code_bases(ctx), *ctx.cfg.paths("secret_dirs")) for p in c.py_files(base, tests=True))
    return c.grep(ctx, "NIS2-02", files, key, "API key in code")


GDPR = [
    Rule(
        "GDPR-01",
        "Regulations declared, each with a skill and requirements",
        "Art 5(2) accountability",
        c.declared("GDPR-01"),
    ),
    Rule("GDPR-02", "No PII outside synthetic data", "Art 5(1)(c), Art 9", _pii_outside_synthetic),
    Rule("GDPR-03", "Gateway refuses unmasked PII", "Art 25, 32", c.gateway_refuses_pii("GDPR-03")),
    Rule("GDPR-04", "Traces hold no content", "Art 5(1)(c), 32", c.no_content_in_traces("GDPR-04")),
    Rule("GDPR-05", "Audit lines are content-free", "Art 5(1)(c)", c.audit_is_content_free("GDPR-05")),
    Rule(
        "GDPR-06",
        "Endpoints on the allowlist; OpenRouter zdr + no data collection",
        "Art 28, 44",
        c.endpoints_policy("GDPR-06"),
    ),
    Rule("GDPR-07", "No free text in log calls", "Art 5(1)(f)", c.no_free_text_logging("GDPR-07")),
    Rule(
        "GDPR-08",
        "Human decides",
        "Art 22",
        question="Can any output act without a person (send, reject, page)? Cite the code path.",
    ),
    Rule(
        "GDPR-09",
        "DPIA before real data",
        "Art 35",
        question="Is real data planned? If yes, is a DPIA named as a release gate in the product spec?",
    ),
    Rule(
        "GDPR-10",
        "Every model call goes through the gateway",
        "Art 25, 28, 32",
        c.model_calls_outside_gateway("GDPR-10"),
    ),
]
PDL = [
    Rule(
        "PDL-01",
        "Audit line per check that reads patient data",
        "PDL 4 kap 3 §, HSLF-FS 2016:40 4 kap",
        c.needs_code("PDL-01", "AuditWriter", "every patient read writes an AuditEvent"),
    ),
    Rule(
        "PDL-02",
        "Audit fields allow log follow-up (user, subject_ref)",
        "HSLF-FS 2016:40 4 kap 9 §",
        c.audit_is_content_free("PDL-02"),
    ),
    Rule("PDL-03", "Prompts and traces stay confidential", "OSL 25 kap", c.no_content_in_traces("PDL-03")),
    Rule(
        "PDL-04",
        "Access follows the user's care relationship",
        "PDL 4 kap 1 §",
        question="Does any read use a service account or widen what the user can see?",
    ),
]
MDR = [
    Rule(
        "MDR-01",
        "Intended purpose declared, medical_purpose false",
        "MDR Art 2(12), Annex VIII Rule 11",
        _purpose_is_negative,
    ),
    Rule("MDR-02", "No diagnosis, test or treatment advice in prompts or code", "MDCG 2019-11", _no_clinical_advice),
    Rule(
        "MDR-03", "Prompts versioned (SOUP under configuration control)", "IEC 62304 §8", _prompts_versioned("MDR-03")
    ),
    Rule(
        "MDR-04",
        "Vigilance hand-off described where faults in a device may show",
        "MDR Art 87",
        question="If a finding may show a device fault, does the spec route it to QA/RA?",
    ),
    Rule(
        "MDR-05",
        "Hazard -> control -> test",
        "ISO 14971",
        question="Is every hazard in the project's hazard list backed by a test or eval case in this app?",
    ),
]
AI_ACT = [
    Rule(
        "AIA-01", "AI output is labelled as AI", "Art 50", c.needs_code("AIA-01", '"ai"', "findings carry source='ai'")
    ),
    Rule(
        "AIA-02",
        "Human oversight: no automatic action",
        "Art 14 (if high-risk), Art 26",
        question="Is every action (send, page, notify) behind a person's confirm?",
    ),
    Rule("AIA-03", "Eval set and thresholds exist", "Art 15 accuracy", _eval_exists),
    Rule(
        "AIA-04",
        "Use is logged",
        "Art 12, 19",
        c.needs_code("AIA-04", "AuditWriter", "each AI use writes an AuditEvent"),
    ),
    Rule("AIA-05", "Model heritage documented", "Art 53 (GPAI info), Art 13", c.endpoints_policy("AIA-05")),
    Rule("AIA-06", "Limits stated for users (AI literacy)", "Art 4", _limits_stated),
]
EHDS = [
    Rule(
        "EHDS-01",
        "FHIR in via standard models",
        "Reg. 2025/327 Art 25-26, Annex II",
        c.needs_code("EHDS-01", "fhir.resources", "read FHIR with fhir.resources"),
    ),
    Rule(
        "EHDS-02",
        "Does not bypass the EHR logging component",
        "Annex II logging",
        question="Would the product write AuditEvent to the EHR log, not only its own file?",
    ),
    Rule(
        "EHDS-03",
        "Does not widen access",
        "Art 3, 5",
        question="Does the feature only show data the user can already see?",
    ),
]
NIS2 = [
    Rule(
        "NIS2-01",
        "Fallback when the model is down",
        "Cybersäkerhetslagen 2025:1506, risk measures",
        c.needs_code("NIS2-01", "degraded", "a degraded path exists"),
    ),
    Rule("NIS2-02", "No secrets in code", "risk measures: access control", _no_secrets),
    Rule("NIS2-03", "Suppliers controlled (models, endpoints)", "supply chain security", c.endpoints_policy("NIS2-03")),
    Rule(
        "NIS2-04",
        "Incident hand-off is human-confirmed",
        "incident reporting",
        question="Is there a confirmed path from an alert to the incident process, or an outage runbook?",
    ),
]
REGISTRY: dict[str, list[Rule]] = {"gdpr": GDPR, "pdl": PDL, "mdr": MDR, "ai-act": AI_ACT, "ehds": EHDS, "nis2": NIS2}
