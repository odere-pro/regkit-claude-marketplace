# work-log

Keeps an AI work log and hours from session activity, traced to requirement ids.

## What it does

A Stop hook records the time of each turn, without content. The `work-log` skill adds rows, a reflection and hours. The CLI splits prep time from build time and traces requirements to tests.

## Needs

`pii-guard`, and the `regkit` Python package for the CLI.

## Install

Add the marketplace to the project, then install the plugin:

```bash
claude plugin install work-log@regkit-claude-marketplace --scope project
```

The [marketplace README](../../README.md) shows the settings and the `regkit.toml` file.
