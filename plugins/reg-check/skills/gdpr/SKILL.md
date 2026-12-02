---
name: gdpr
description: "Check this repo for violations of GDPR. Use automatically before finishing any change to code, data, prompts, logs, traces, config or specs that touch personal or health data, a model call, an endpoint, a log line, synthetic data, or a release with real data; also when asked whether a change is allowed under GDPR. Reports PASS, FAIL or REVIEW per rule with file and line, and never claims compliance."
allowed-tools: Read, Grep, Glob, Bash(make regcheck*), Bash(uv run python -m regkit_regcheck*)
---

# gdpr: GDPR

**Applies when** an app lists `gdpr` in its regulations file (`[regcheck] regulations` in `regkit.toml`, default `<app>/spec/regulations.yaml`). If no app lists it, say so and stop.

## Run

Use `make regcheck REG=gdpr APP=<app>` if the Makefile has it. Else:

```bash
uv run python -m regkit_regcheck --reg gdpr --app <app>    # or --app all
```

## Steps

1. Run the command. Every `FAIL` is a violation that code found. Fix it, or say why it is a false positive.
2. Answer every `REVIEW` row from the files it names. Quote `file:line`. Write "unknown" when the files do not say.
3. To close a `REVIEW` row, write the answer in the answers file (`[regcheck] answers`, default `<app>/docs/reg-review.md`) as `| ID | answer with file:line |`. The row then shows `ANSWERED`.
4. For a change in this task, read [references/rules.md](references/rules.md). It shows what a violation looks like. Check the diff against each rule.
5. Report in the shape below. Never write "compliant" or "approved". Write "no violations found by these N checks".

## Rules

| ID | Rule | Kind |
|---|---|---|
| GDPR-01 | Regulations declared, each with a skill and requirements | code |
| GDPR-02 | No PII outside synthetic data | code |
| GDPR-03 | Gateway refuses unmasked PII | code |
| GDPR-04 | Traces hold no content | code |
| GDPR-05 | Audit lines are content-free | code |
| GDPR-06 | Endpoints on the allowlist; OpenRouter zdr + no data collection | code |
| GDPR-07 | No free text in log calls | code |
| GDPR-08 | Human decides | review |
| GDPR-09 | DPIA before real data | review |
| GDPR-10 | Every model call goes through the gateway | code |

Code-checked: GDPR-01, GDPR-02, GDPR-03, GDPR-04, GDPR-05, GDPR-06, GDPR-07, GDPR-10. Review-only: GDPR-08, GDPR-09.

## Report shape

```text
gdpr on <app>: FAIL n, REVIEW n, ANSWERED n, PASS n, SKIP n
FAIL   <ID> <what> (<file:line>)  -> fix: <one line>
REVIEW <ID> <question> -> <answer with file:line, or unknown>
```

## Sample

```text
== <app>
PASS     GDPR-01  Regulations declared, each with a skill and requirements
regcheck: PASS n, REVIEW n. No violations found by these checks is not a compliance statement.
```

Not legal advice. Confirm with QA/RA and the DPO before any real-data pilot.
