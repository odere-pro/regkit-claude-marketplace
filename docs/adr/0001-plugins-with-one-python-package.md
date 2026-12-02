# ADR 0001: Four plugins, one Python package, one project file

**Status:** accepted, 2026-12-02.

## Context

The regulation skills, PII hooks, house rules and work log were first built inside one project repo. The owner wants to reuse them in other repos and keep one copy.

Claude Code plugins can ship skills, agents and hooks. They cannot ship `.claude/rules`. A Makefile cannot find the folder of an installed plugin. Hook scripts run with `python3`, without a project environment.

## Options

1. One plugin with everything.
2. Four plugins. Each plugin keeps its code in `src/`. The marketplace root builds one Python package from the four folders.
3. Copy the files into each project.

## Decision

Option 2.

- A project turns on only the plugins it needs.
- A project installs the `regkit` package for its Makefile, as an editable path dependency.
- Hooks use the standard library only, and they import only from their own plugin.
- The house rules reach the session through a SessionStart hook, because a plugin cannot ship rules.
- One `regkit.toml` in the project names its paths. No tool has a project path in its code.

## Consequences

- One copy of each rule, skill and hook. A fix in the marketplace reaches every project at the next session.
- A project must keep `regkit.toml` correct. An unknown key stops the tool with its name.
- The house rules use up to 10,000 characters of context. The hook stops with a message above that size.
- The marketplace path is absolute and works on one machine. A shared setup needs a git remote.
