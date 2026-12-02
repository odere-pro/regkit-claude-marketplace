---
name: check-privacy
description: "Run the counts-only privacy checks and report numbers, never content. Use before a commit, before an export, after adding data, fixtures, docs or prompts, or when asked if the repo holds personal data."
allowed-tools: Bash(make pii-scan), Bash(make secrets), Bash(make regcheck*), Bash(uv run python -m regkit_privacy.scan*), Bash(uv run python -m regkit_regcheck*), Bash(gitleaks dir*), Bash(git ls-files*)
---

# check-privacy

Report counts and places. Never report a value.

## Steps

1. PII scan. Use `make pii-scan` if the Makefile has it. Else use `uv run python -m regkit_privacy.scan`. The count must be 0.
2. Secret scan. Use `make secrets` if the Makefile has it. Else use `gitleaks dir . --no-banner --redact`. No leak must show.
3. Hidden tracked files: `git ls-files -ci --exclude-standard | grep -vc '\.gitkeep$'`. The count must be 0. Exit code 1 with count 0 is a pass.
4. GDPR rules, if the project has `regulations.yaml` files. Use `make regcheck REG=gdpr APP=all` if the Makefile has it. Else use `uv run python -m regkit_regcheck --reg gdpr --app all`. No FAIL must show.

## Rules

- Never print a value from a match. Report the step, the count and the `file:line` only.
- Do not open a file that a count names, unless the owner asks.
- Allowed places come from `[privacy]` in `regkit.toml`. Default: `data/synthetic/` and `tests/fixtures/`.

## Sample

```
check-privacy
1 pii-scan   0
2 secrets    0 leaks
3 hidden     0
4 gdpr       PASS 7, REVIEW 2, FAIL 0
Result: no personal data found by these checks. This is not a compliance statement.
```
