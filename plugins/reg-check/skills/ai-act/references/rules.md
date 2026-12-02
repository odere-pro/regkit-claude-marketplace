# EU AI Act: rules

**Law:** Regulation (EU) 2024/1689, dates as amended by the Digital Omnibus (Reg. 2026/1744).

**Sources:** [AI Act 2024/1689, EUR-Lex](https://eur-lex.europa.eu/eli/reg/2024/1689/oj) · [Omnibus dates (secondary)](https://www.gibsondunn.com/eu-ai-act-omnibus-agreement-postponed-high-risk-deadlines-and-other-key-changes/)

Article numbers are a working baseline (checked 2026-12-02); confirm with QA/RA.

| ID | Rule | Source | A violation looks like |
|---|---|---|---|
| AIA-01 | AI output is labelled as AI | Art 50 | a finding from the model without `source: ai` |
| AIA-02 | Human oversight: no automatic action | Art 14 (if high-risk), Art 26 | an action taken on model output without a person |
| AIA-03 | Eval set and thresholds exist | Art 15 accuracy | app code without `eval/cases.yaml` and `eval/thresholds.yaml` |
| AIA-04 | Use is logged | Art 12, 19 | AI use that writes no audit line |
| AIA-05 | Model heritage documented | Art 53 (GPAI info), Art 13 | a model in `models.yaml` without heritage fields |
| AIA-06 | Limits stated for users (AI literacy) | Art 4 | no statement of what the tool does not do |
