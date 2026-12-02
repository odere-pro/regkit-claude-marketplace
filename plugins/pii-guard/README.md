# pii-guard

Stops personal data before it reaches the model: prompt, write, read and output guards, and a counts-only repo scan.

## What it does

Four hooks run on every prompt, write, read and tool result. They stop a personnummer, an email address or a phone number outside synthetic data before the model sees it. The `check-privacy` skill reports counts and places, never values.

## Needs

None. The hooks use the Python standard library only.

## Install

Add the marketplace to the project, then install the plugin:

```bash
claude plugin install pii-guard@regkit-claude-marketplace --scope project
```

The [marketplace README](../../README.md) shows the settings and the `regkit.toml` file.
