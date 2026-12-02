# Writing style: Simplified Technical English

Applies to every Markdown file, docstring, commit message and answer to the user.

Based on **ASD-STE100 Simplified Technical English** (the aerospace and defence standard for manuals) and the **bottom line up front** rule of US Army writing (AR 25-50). Rules are paraphrased here. The `lint_style` lint checks the mechanical ones (`python -m regkit_lints.lint_style`).

## Structure

1. **Bottom line up front.** The first sentence of a file or section says the point, the decision or the action.
2. **One topic per paragraph.** A paragraph has at most 6 sentences. Prefer bullets and small tables.
3. **Procedures are numbered steps.** One action per step, in the order the reader does them. Put the condition first: "If X, do Y."
4. **Headings say what the section holds**, not a pun or a question.

## Sentences

5. **Instructions:** at most 20 words. **Descriptions:** at most 25 words.
6. **Imperative for instructions.** "Run `make check`." Not "You should run" or "It is recommended to run".
7. **Active voice.** Name who does it. "The gateway refuses the call." Not "The call is refused by the gateway."
8. **One idea per sentence.** Split at "and", "which" or "so that" when a sentence carries two.
9. **Keep articles** ("the", "a"). Do not write telegraph style.
10. **Noun clusters:** at most 3 nouns in a row. "Audit line field", not "patient audit line field check rule".

## Words

11. **One word, one meaning.** Use the same term for the same thing in every file (see the project's glossary or labels file).
12. **Simple verbs.** "Use", not "utilize". "Start", not "initiate". "Help", not "facilitate".
13. **No vague words:** just, simply, very, really, basically, actually, obviously, robust, seamless, leverage, cutting-edge.
14. **Numbers and units exact.** "1.5 s", "≥ 0.90", "20 cases". Never "fast", "high", "many" without the number.
15. **Explain each abbreviation once**, at first use.

## Safety notes

16. A warning starts with the command: "Do not read `.env`." Then one sentence why.

## Exceptions

- Quotes from a source document keep their words. Mark them with `>` or a source tag such as **[Brief]**.
- Tables, code blocks and command lines are not checked for sentence length.
- A file may turn the lint off for a reason: `<!-- lint-style: off <reason> -->`.
