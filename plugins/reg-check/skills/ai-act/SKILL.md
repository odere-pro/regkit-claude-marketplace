---
name: ai-act
description: "Check this repo for violations of EU AI Act. Use automatically before finishing any change to AI output shown to people, labels on AI findings, human oversight, logging of AI use, eval sets and thresholds, model choice and heritage, or user-facing limits; also when asked whether a change is allowed under EU AI Act. Reports PASS, FAIL or REVIEW per rule with file and line, and never claims compliance."
allowed-tools: Read, Grep, Glob, Bash(make regcheck*), Bash(uv run python -m regkit_regcheck*)
---

# ai-act: EU AI Act

**Applies when** an app lists `ai-act` in its regulations file (`[regcheck] regulations` in `regkit.toml`, default `<app>/spec/regulations.yaml`). If no app lists it, say so and stop.

## Run

Use `make regcheck REG=ai-act APP=<app>` if the Makefile has it. Else:

```bash
uv run python -m regkit_regcheck --reg ai-act --app <app>    # or --app all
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
| AIA-01 | AI output is labelled as AI | code |
| AIA-02 | Human oversight: no automatic action | review |
| AIA-03 | Eval set and thresholds exist | code |
| AIA-04 | Use is logged | code |
| AIA-05 | Model heritage documented | code |
| AIA-06 | Limits stated for users (AI literacy) | code |

Code-checked: AIA-01, AIA-03, AIA-04, AIA-05, AIA-06. Review-only: AIA-02.

## Report shape

```text
ai-act on <app>: FAIL n, REVIEW n, ANSWERED n, PASS n, SKIP n
FAIL   <ID> <what> (<file:line>)  -> fix: <one line>
REVIEW <ID> <question> -> <answer with file:line, or unknown>
```

## Sample

```text
== <app>
PASS     AIA-01  AI output is labelled as AI
regcheck: PASS n, REVIEW n. No violations found by these checks is not a compliance statement.
```

Not legal advice. Confirm with QA/RA and the DPO before any real-data pilot.
