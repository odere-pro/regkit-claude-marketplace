# AGENTS.md: regkit marketplace

## Goal

Keep four reusable Claude Code plugins for regulated health-software work with AI. A project installs them and adds one `regkit.toml`.

| Plugin | Gives Claude | Gives the Makefile |
|---|---|---|
| `pii-guard` | Hooks that stop personal data in prompts, writes, reads and tool output; skill `check-privacy` | `python -m regkit_privacy.scan` |
| `reg-check` | One skill per regulation: GDPR, PDL, MDR, AI Act, EHDS, NIS2 | `python -m regkit_regcheck` |
| `house-rules` | Working and writing rules at session start | `python -m regkit_lints.<lint>` |
| `work-log` | Skill `work-log`; Stop hook that records activity | `regkit-worklog` |

## Hard rules

1. **Hooks use the standard library only** and run as `python3` (3.11 or newer). Gate hooks fail closed.
2. **A hook imports only from its own plugin.** Plugins install apart from each other.
3. **No project paths in code.** Every path comes from `regkit.toml`, with a default.
4. **Regulation skills are generated** from `rules.py`. Run `make skills-render` after a rule change. Do not edit the files by hand.
5. **Tests assert outcomes and are deterministic.** Each test carries `@pytest.mark.req(...)`. No network, sleep or unseeded randomness.
6. **No comments in code.** Docstrings are allowed.
7. **Docs follow `plugins/house-rules/rules/writing.md`:** Simplified Technical English, bottom line first. `make lint-style` checks it.
8. **Synthetic data only.** PII-shaped test text is built at runtime or lives in `tests/fixtures/`.
9. **Git:** local only. Commit only when the owner asks, after `make check` is green.

## Commands

- `make check`: the gate. It runs lint, types, tests, the house lints, skill lint, PII scan, secrets and `claude plugin validate`.
- `make test`: offline tests with a coverage gate.
- `make skills-render`: rewrite the regulation skills from the rule registry.
- `make eval-plugin PLUGIN=reg-check`: behaviour evals. They use tokens and need a signed-in `claude` CLI.
- `make tag`: tag each plugin at its manifest version.

## Map

```
.claude-plugin/marketplace.json   the four plugin entries
plugins/<name>/
  .claude-plugin/plugin.json      name, version, dependencies
  skills/  hooks/hooks.json  scripts/ (hooks)  src/<package>/ (code and tests)  evals/
plugins/reg-check/tests/fixtures/demo/   a small project for the regcheck tests
docs/adr/                         decisions
```
