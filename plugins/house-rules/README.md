# house-rules

Standing rules for work with AI: code before model, outcome tests, determinism, Simplified Technical English. Injected at session start and enforced by lints.

## What it does

A SessionStart hook adds two rule files to the context. One says how to work: code before model, outcome tests, determinism. One says how to write: Simplified Technical English. Four lints check the mechanical part.

## Needs

None for the hook. The lints need the `regkit` Python package.

## Install

Add the marketplace to the project, then install the plugin:

```bash
claude plugin install house-rules@regkit-claude-marketplace --scope project
```

The [marketplace README](../../README.md) shows the settings and the `regkit.toml` file.
