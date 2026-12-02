# GDPR: rules

**Law:** EU General Data Protection Regulation 2016/679.

**Sources:** [GDPR, EUR-Lex](https://eur-lex.europa.eu/eli/reg/2016/679/oj) · [EDPB guidelines](https://www.edpb.europa.eu/our-work-tools/general-guidance/guidelines-recommendations-best-practices_en)

Article numbers are a working baseline (checked 2026-12-02); confirm with QA/RA.

| ID | Rule | Source | A violation looks like |
|---|---|---|---|
| GDPR-01 | Regulations declared, each with a skill and requirements | Art 5(2) accountability | `regulations.yaml` missing, an unknown regulation id, `met_by` naming a requirement that does not exist |
| GDPR-02 | No PII outside synthetic data | Art 5(1)(c), Art 9 | a real-looking personnummer, email or phone in code, docs or output |
| GDPR-03 | Gateway refuses unmasked PII | Art 25, 32 | a call path that sends text to a model without `mask()` or around the gateway |
| GDPR-04 | Traces hold no content | Art 5(1)(c), 32 | `include_content=True`, or spans exported with prompt text |
| GDPR-05 | Audit lines are content-free | Art 5(1)(c) | a new audit field typed as free `str`, or `extra` allowed |
| GDPR-06 | Endpoints on the allowlist; OpenRouter zdr + no data collection | Art 28, 44 | a host not on the allowlist; OpenRouter without `zdr: true` and `data_collection: deny` |
| GDPR-07 | No free text in log calls | Art 5(1)(f) | `logger.info(f"...{text}")` or printing patient or ticket text |
| GDPR-08 | Human decides | Art 22 | an output that sends, rejects or pages without a person |
| GDPR-09 | DPIA before real data | Art 35 | real data planned without a DPIA gate |
| GDPR-10 | Every model call goes through the gateway | Art 25, 28, 32 | a model provider imported outside the configured gateway file |
