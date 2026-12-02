# NIS2 / Swedish Cybersecurity Act: rules

**Law:** Directive (EU) 2022/2555 and Cybersäkerhetslagen (2025:1506), in force 15 Jan 2026.

**Sources:** [NIS2 2022/2555, EUR-Lex](https://eur-lex.europa.eu/eli/dir/2022/2555/oj) · [Energimyndigheten: Cybersecurity Act in force](https://www.energimyndigheten.se/en/news/2026/new-cybersecurity-act-enters-into-force-in-sweden/)

Article numbers are a working baseline (checked 2026-12-02); confirm with QA/RA.

| ID | Rule | Source | A violation looks like |
|---|---|---|---|
| NIS2-01 | Fallback when the model is down | Cybersäkerhetslagen 2025:1506, risk measures | app code with no degraded path when the model is down |
| NIS2-02 | No secrets in code | risk measures: access control | an API key in code or config |
| NIS2-03 | Suppliers controlled (models, endpoints) | supply chain security | a new model endpoint or provider outside `models.yaml` |
| NIS2-04 | Incident hand-off is human-confirmed | incident reporting | an alert that pages or notifies without a person's confirm |
