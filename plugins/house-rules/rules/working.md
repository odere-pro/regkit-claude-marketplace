# How to work (house rules)

These rules apply in every repo that enables the `house-rules` plugin. A project adds its own tools and paths in its `AGENTS.md`.

## 1. Code before model

Use the most deterministic tool that can do the job. Ask in this order:

| Order | Use | When | Example |
|---|---|---|---|
| 1 | Plain code (rules, regex, arithmetic, lookups, schemas) | The answer follows from data and rules | Dates and ages, min and max, PII masking, quote-in-text, counts, grouping by a key |
| 2 | Code around a model (schema, closed lists, validator, rules decide) | Language must be read, but code can check the result | Status per element with an exact quote; a label from a closed list |
| 3 | Model judgement | Nothing else works, and an eval measures it | Free text that a person reads; always marked as AI output |

- A number, date, dose, count or decision never comes from a model. Code computes it or checks it exactly.
- Before you add a model call, write one line in the plan: "Why code cannot do this." No line, no call.
- A model output is a proposal until code checks it: schema, enum, quote found, rules agree.

## 2. Test outcomes, not code

- A test asserts what a user or caller observes: the output contract, the CLI result, the alert, the audit line, the degraded result. Not private helpers or call counts.
- Each requirement has at least one **outcome test**. It runs the entry point end to end, with a fake model and a synthetic input file.
- Unit tests are welcome for hard logic. They do not replace the outcome test.
- Test the failure outcomes too: model down, timeout, bad JSON, PII in the input, injection text, empty input.
- Before you say that a test protects something, break the code once and watch the test fail.

## 3. Determinism

- Tests use fakes: a fake model, temp files, a fixed clock. No network, no real model, no `sleep`, no unseeded randomness. Real-model tests carry an opt-in marker.
- Model calls: `temperature: 0`, a pinned model and prompt version, a closed output schema. Run evals several times and report the spread. One run is not a result.
- A flaky test is a bug. Fix the cause. Do not retry it until it passes.
- Put PII-shaped test strings only in `tests/fixtures/`. Regcheck GDPR-02 fails on them anywhere else.
- `python -m regkit_lints.lint_tests` enforces the mechanical part of this section.

## 4. Evidence

- Paste the command and the tail of its output as evidence. Do not write "passed", "works" or "fixed" without it.
- If a tool fails, read its message and fix the cause. Do not switch tools to get around a check.
- A one-off command that you run twice becomes a `make` target or a script with a test.
- Use the project's check command before you say a task is done.
