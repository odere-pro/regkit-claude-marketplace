---
name: pdl
description: "Check this repo for violations of Swedish patient data rules. Use automatically before finishing any change to code or specs that read patient records, write audit or access logs, define who can see what, or store prompts and traces of patient text; also when asked whether a change is allowed under Swedish patient data rules. Reports PASS, FAIL or REVIEW per rule with file and line, and never claims compliance."
allowed-tools: Read, Grep, Glob, Bash(make regcheck*), Bash(uv run python -m regkit_regcheck*)
---

# pdl: Swedish patient data rules

**Applies when** an app lists `pdl` in its regulations file (`[regcheck] regulations` in `regkit.toml`, default `<app>/spec/regulations.yaml`). If no app lists it, say so and stop.

## Run

Use `make regcheck REG=pdl APP=<app>` if the Makefile has it. Else:

```bash
uv run python -m regkit_regcheck --reg pdl --app <app>    # or --app all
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
| PDL-01 | Audit line per check that reads patient data | code |
| PDL-02 | Audit fields allow log follow-up (user, subject_ref) | code |
| PDL-03 | Prompts and traces stay confidential | code |
| PDL-04 | Access follows the user's care relationship | review |

Code-checked: PDL-01, PDL-02, PDL-03. Review-only: PDL-04.

## Report shape

```text
pdl on <app>: FAIL n, REVIEW n, ANSWERED n, PASS n, SKIP n
FAIL   <ID> <what> (<file:line>)  -> fix: <one line>
REVIEW <ID> <question> -> <answer with file:line, or unknown>
```

## Sample

```text
== <app>
PASS     PDL-01  Audit line per check that reads patient data
regcheck: PASS n, REVIEW n. No violations found by these checks is not a compliance statement.
```

Not legal advice. Confirm with QA/RA and the DPO before any real-data pilot.
