# European Health Data Space: rules

**Law:** Regulation (EU) 2025/327 (EHR system duties from 2029/2031).

**Sources:** [EHDS 2025/327, EUR-Lex](https://eur-lex.europa.eu/eli/reg/2025/327/oj/eng) · [European Commission EHDS page](https://health.ec.europa.eu/ehealth-digital-health-and-care/european-health-data-space-regulation-ehds_en)

Article numbers are a working baseline (checked 2026-12-02); confirm with QA/RA.

| ID | Rule | Source | A violation looks like |
|---|---|---|---|
| EHDS-01 | FHIR in via standard models | Reg. 2025/327 Art 25-26, Annex II | hand-parsed FHIR JSON instead of standard models |
| EHDS-02 | Does not bypass the EHR logging component | Annex II logging | audit only in a private file, no plan for the EHR log |
| EHDS-03 | Does not widen access | Art 3, 5 | the feature showing record data the user cannot see |
