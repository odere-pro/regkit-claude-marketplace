# MDR scope and device-software standards: rules

**Law:** EU Medical Device Regulation 2017/745 (Rule 11, Art 87 vigilance), IEC 62304, ISO 14971, IEC 62366-1.

**Sources:** [MDR 2017/745, EUR-Lex](https://eur-lex.europa.eu/eli/reg/2017/745/oj) · [MDCG 2019-11 software qualification](https://health.ec.europa.eu/medical-devices-sector/new-regulations/guidance-mdcg-endorsed-documents-and-other-guidance_en)

Article numbers are a working baseline (checked 2026-12-02); confirm with QA/RA.

| ID | Rule | Source | A violation looks like |
|---|---|---|---|
| MDR-01 | Intended purpose declared, medical_purpose false | MDR Art 2(12), Annex VIII Rule 11 | `medical_purpose: true`, or no intended purpose |
| MDR-02 | No diagnosis, test or treatment advice in prompts or code | MDCG 2019-11 | a prompt or UI text that asks for or shows a diagnosis, test suggestion, urgency or treatment |
| MDR-03 | Prompts versioned (SOUP under configuration control) | IEC 62304 §8 | a prompt file without `@vN`, or an unpinned model |
| MDR-04 | Vigilance hand-off described where faults in a device may show | MDR Art 87 | an alert about a clinical-data fault that never reaches QA/RA |
| MDR-05 | Hazard -> control -> test | ISO 14971 | a hazard with no test or eval case |
