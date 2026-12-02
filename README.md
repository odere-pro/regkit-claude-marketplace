# regkit marketplace

Four Claude Code plugins for regulated health-software work with AI. They stop personal data before it reaches a model. They check code against six regulations. They load working rules into every session and keep an AI work log with hours.

## Plugins

| Plugin | What it does |
|---|---|
| `pii-guard` | Blocks a prompt, write or read that holds a personnummer, email or phone outside synthetic data. Warns when tool output holds one. The `check-privacy` skill reports counts only. |
| `reg-check` | One skill per regulation: GDPR, Swedish patient data rules (PDL), MDR, EU AI Act, EHDS, NIS2. A checker reports PASS, FAIL, REVIEW or ANSWERED per rule, with file and line. It never claims compliance. |
| `house-rules` | Adds the working rules (code before model, outcome tests, determinism) and the writing rules (Simplified Technical English) at session start. Lints check them. |
| `work-log` | Records activity on every stop. Keeps the AI work log, a reflection, and prep, build and total hours. Traces requirements to tests. |

`reg-check` and `work-log` need `pii-guard`.

## Use it in a project

1. Register the marketplace from GitHub:

   ```bash
   claude plugin marketplace add odere-pro/regkit-claude-marketplace
   ```

2. Install each plugin for the project: `claude plugin install pii-guard@regkit-claude-marketplace --scope project`. Do the same for `reg-check`, `house-rules` and `work-log`.
3. To share the setup with the team, add the marketplace and the plugins to the project's `.claude/settings.json`:

   ```json
   {
     "extraKnownMarketplaces": {
       "regkit-claude-marketplace": { "source": { "source": "github", "repo": "odere-pro/regkit-claude-marketplace" } }
     },
     "enabledPlugins": {
       "pii-guard@regkit-claude-marketplace": true, "reg-check@regkit-claude-marketplace": true, "house-rules@regkit-claude-marketplace": true, "work-log@regkit-claude-marketplace": true
     }
   }
   ```

4. Add the Python package for the Makefile: `uv add --dev "regkit @ git+https://github.com/odere-pro/regkit-claude-marketplace"`. For local work on the plugins, use a clone: `uv add --dev --editable <path to the clone>`.
5. Write `regkit.toml` in the project root. The minimum is the list of apps:

   ```toml
   [project]
   apps = ["my-app"]
   ```

6. Add `<app>/spec/regulations.yaml` for each app that `reg-check` must check. Then run `uv run python -m regkit_regcheck`.

## Settings in `regkit.toml`

| Table | Keys | Default |
|---|---|---|
| `[project]` | `apps` | none |
| `[privacy]` | `allowed_dirs`, `allowlist` | `data/synthetic`, `tests/fixtures`; `.pii-allowlist` |
| `[regcheck]` | `regulations`, `requirements`, `readme`, `answers`, `app_src`, `eval_dir`, `code_dirs`, `secret_dirs`, `gateway_factory`, `gateway_client`, `tracing`, `audit`, `models`, `models_loader`, `allowed_hosts` | see `plugins/reg-check/src/regkit_regcheck/config.py` |
| `[worklog]` | `log`, `activity`, `out`, `requirements`, `thresholds`, `trace_out`, `ref_pattern`, `blocks`, `extra_apps`, `budget_min`, `idle_gap_min`, `sessions_dir` | see `plugins/work-log/src/regkit_worklog/config.py` |
| `[lints]` | `skip` | none |

An unknown key stops the tool with its name, so a typo cannot hide a check.

## Limits

- For a local clone, use `"source": "directory"` with an absolute path. Register it with `claude plugin marketplace add <path>` first: Claude Code registers a directory marketplace from project settings only after a person trusts the folder.
- A Makefile cannot find an installed plugin. That is why the Python package is the door for `make`.
- `reg-check` finds violations that code can see. A REVIEW row needs a person. No result is legal advice.

## Develop

Run `make setup`, then `make check`. Decisions are in [docs/adr](docs/adr/).
