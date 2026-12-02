# Swedish patient data rules: rules

**Law:** Patientdatalagen (2008:355), HSLF-FS 2016:40, Offentlighets- och sekretesslagen (2009:400).

**Sources:** [PDL 2008:355, Riksdagen](https://www.riksdagen.se/sv/dokument-och-lagar/dokument/svensk-forfattningssamling/patientdatalag-2008355_sfs-2008-355/) · [HSLF-FS 2016:40, Socialstyrelsen](https://www.socialstyrelsen.se/kunskapsstod-och-regler/regler-och-riktlinjer/foreskrifter-och-allmanna-rad/) · [OSL 2009:400, Riksdagen](https://www.riksdagen.se/sv/dokument-och-lagar/dokument/svensk-forfattningssamling/offentlighets-och-sekretesslag-2009400_sfs-2009-400/)

Article numbers are a working baseline (checked 2026-12-02); confirm with QA/RA.

| ID | Rule | Source | A violation looks like |
|---|---|---|---|
| PDL-01 | Audit line per check that reads patient data | PDL 4 kap 3 §, HSLF-FS 2016:40 4 kap | a function that reads a bundle or record and writes no `AuditEvent` |
| PDL-02 | Audit fields allow log follow-up (user, subject_ref) | HSLF-FS 2016:40 4 kap 9 § | audit lines without `user` or `subject_ref`, so the region cannot follow up access |
| PDL-03 | Prompts and traces stay confidential | OSL 25 kap | prompts or completions kept in traces, logs or files |
| PDL-04 | Access follows the user's care relationship | PDL 4 kap 1 § | a service account read, or showing data the user could not open in the EHR |
