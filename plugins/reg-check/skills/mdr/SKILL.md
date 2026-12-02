---
name: mdr
description: "Check this repo for violations of MDR scope and device-software standards. Use automatically before finishing any change to the intended purpose, prompts, output wording, UI text, any feature that could suggest a diagnosis, test, urgency or treatment, prompt or model versions, hazard lists, or alerts about faults in clinical data; also when asked whether a change is allowed under MDR scope and device-software standards. Reports PASS, FAIL or REVIEW per rule with file and line, and never claims compliance."
allowed-tools: Read, Grep, Glob, Bash(make regcheck*), Bash(uv run python -m regkit_regcheck*)
---

# mdr: MDR scope and device-software standards

**Applies when** an app lists `mdr` in its regulations file (`[regcheck] regulations` in `regkit.toml`, default `<app>/spec/regulations.yaml`). If no app lists it, say so and stop.

## Run

Use `make regcheck REG=mdr APP=<app>` if the Makefile has it. Else:

```bash
uv run python -m regkit_regcheck --reg mdr --app <app>    # or --app all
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
| MDR-01 | Intended purpose declared, medical_purpose false | code |
| MDR-02 | No diagnosis, test or treatment advice in prompts or code | code |
| MDR-03 | Prompts versioned (SOUP under configuration control) | code |
| MDR-04 | Vigilance hand-off described where faults in a device may show | review |
| MDR-05 | Hazard -> control -> test | review |

Code-checked: MDR-01, MDR-02, MDR-03. Review-only: MDR-04, MDR-05.

## Report shape

```text
mdr on <app>: FAIL n, REVIEW n, ANSWERED n, PASS n, SKIP n
FAIL   <ID> <what> (<file:line>)  -> fix: <one line>
REVIEW <ID> <question> -> <answer with file:line, or unknown>
```

## Sample

```text
== <app>
PASS     MDR-01  Intended purpose declared, medical_purpose false
regcheck: PASS n, REVIEW n. No violations found by these checks is not a compliance statement.
```

Not legal advice. Confirm with QA/RA and the DPO before any real-data pilot.
