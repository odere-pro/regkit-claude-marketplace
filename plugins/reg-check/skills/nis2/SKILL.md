---
name: nis2
description: "Check this repo for violations of NIS2 / Swedish Cybersecurity Act. Use automatically before finishing any change to fallbacks and outages, secrets and keys, suppliers (models, endpoints, packages), incident alerts, or the hand-off from an alert to the incident process; also when asked whether a change is allowed under NIS2 / Swedish Cybersecurity Act. Reports PASS, FAIL or REVIEW per rule with file and line, and never claims compliance."
allowed-tools: Read, Grep, Glob, Bash(make regcheck*), Bash(uv run python -m regkit_regcheck*)
---

# nis2: NIS2 / Swedish Cybersecurity Act

**Applies when** an app lists `nis2` in its regulations file (`[regcheck] regulations` in `regkit.toml`, default `<app>/spec/regulations.yaml`). If no app lists it, say so and stop.

## Run

Use `make regcheck REG=nis2 APP=<app>` if the Makefile has it. Else:

```bash
uv run python -m regkit_regcheck --reg nis2 --app <app>    # or --app all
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
| NIS2-01 | Fallback when the model is down | code |
| NIS2-02 | No secrets in code | code |
| NIS2-03 | Suppliers controlled (models, endpoints) | code |
| NIS2-04 | Incident hand-off is human-confirmed | review |

Code-checked: NIS2-01, NIS2-02, NIS2-03. Review-only: NIS2-04.

## Report shape

```text
nis2 on <app>: FAIL n, REVIEW n, ANSWERED n, PASS n, SKIP n
FAIL   <ID> <what> (<file:line>)  -> fix: <one line>
REVIEW <ID> <question> -> <answer with file:line, or unknown>
```

## Sample

```text
== <app>
PASS     NIS2-01  Fallback when the model is down
regcheck: PASS n, REVIEW n. No violations found by these checks is not a compliance statement.
```

Not legal advice. Confirm with QA/RA and the DPO before any real-data pilot.
