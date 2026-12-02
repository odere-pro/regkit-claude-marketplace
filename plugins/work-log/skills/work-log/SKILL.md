---
name: work-log
description: "Keep the AI work log and hours up to date and report progress against the requirements. Use automatically after finishing a requirement, an eval run, a design decision or any step where AI output was kept, changed or rejected; also when asked about progress, hours, time left, the reflection or the work log."
allowed-tools: Read, Grep, Glob, Bash(make worklog*), Bash(make verify*), Bash(uv run regkit-worklog*), Bash(uv run python -m regkit_worklog*)
---

# work-log

The log holds the main steps, where AI was wrong, what you did not give to AI, a reflection and the hours. Code records the time. You record the judgement.

Commands below use `uv run regkit-worklog`. Use the project's `make worklog-*` targets instead if the Makefile has it.

## Steps

1. Read the state: `uv run regkit-worklog status --app <app>`. Read prep, build and total time, the traced requirements and the gaps.
2. Add one row for each main step that this task finished. Use facts from this conversation only:

   ```bash
   uv run regkit-worklog add --app <app> --ref <R-M4|PREP|EVAL|...> --task "..." --tool "..." \
     --asked "..." --got "..." --decision kept|changed|rejected --why "..." --minutes <n> \
     [--ai-wrong "..."] [--not-delegated "..."]
   ```

3. Fill `--ai-wrong` when AI output was wrong. Say how you caught it.
4. Fill `--not-delegated` when you kept a task from AI on purpose, for example labels or thresholds.
5. Write the page: `uv run regkit-worklog render --app <app>`.
6. Report the status lines and the rows you added.

## Time

- The owner starts the build clock once: `uv run regkit-worklog start`. Build time counts from the last start.
- Prep time before the clock: `uv run regkit-worklog sessions` measures it from the Claude session logs (timestamps only). Add `--record` only after the owner agrees with the number.
- The owner writes the reflection: `uv run regkit-worklog reflect --helped "..." --misled "..." --next "..."`. Do not write it for them.

## Rules

- Do not invent a row, a time, a mistake or a reflection. If the minutes are unknown, ask the owner.
- Write one row per main step, not per prompt. Keep each field under 300 characters.
- Do not put personal data in a field. The CLI refuses it.

## Sample

```text
$ uv run regkit-worklog status --app my-app
work-log my-app
prep      410 min (measured from claude-sessions until 2026-12-03T08:00:00+00:00)
build     95 min of 180 (from the last start)
total     505 min; logged in rows 80 min
musts     traced 6 of 12
rows      7; AI wrong 2; not delegated 3
gap       none
```
