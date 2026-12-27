# Development record

SCRIPTORIUM 0.1.0 was built in seven milestones. Each one ended with a technical report that
records what was delivered, the decisions taken, the problems found and fixed, the limitations
still open, and the evidence: test logs, screenshots of the running application, persistence
checks after restarts, benchmarks and security scans.

These reports are a historical record of how the platform was built and verified. For current
usage, see the [documentation index](../README.md).

| Milestone | Scope | Report | Evidence |
|---|---|---|---|
| 1. Foundation | Architecture, PostgreSQL schema, authentication, roles, institutions, projects, collections, audit, storage, interface, Docker | [phase-1.md](phase-1.md) | [phase1/](../evidence/phase1/) |
| 2. Kraken engine | Ingestion, preprocessing, segmentation, recognition, job queue, crash recovery | [phase-2.md](phase-2.md) | [phase2/](../evidence/phase2/) |
| 3. Model registry | Zenodo integration, TraPrInq and CATMuS, checksums, versions, recommendation | [phase-3.md](phase-3.md) | [phase3/](../evidence/phase3/) |
| 4. Document workspace | Synchronised editor, editorial markup, policies, revisions, conflicts, layout editing | [phase-4.md](phase-4.md) | [phase4/](../evidence/phase4/) |
| 5. Research tools | Ground truth, CER/WER, model comparison, eight export formats with validation, provenance, reports | [phase-5.md](phase-5.md) | [phase5/](../evidence/phase5/) |
| 6. Advanced features | Fine-tuning, institutional models, publication packages, annotations, analytics, IIIF and W3C interoperability | [phase-6.md](phase-6.md) | [phase6/](../evidence/phase6/) |
| 7. Production readiness | Security review, malware scanning, retention, invitations, backup and restore, performance, acceptance tests | [phase-7.md](phase-7.md) | [phase7/](../evidence/phase7/) |

The final report ([phase-7.md](phase-7.md)) contains the acceptance checklist with the evidence for
each criterion.

Notes on reading the reports:

* They describe the build environment as it was at the time, including network restrictions that
  affected what could be verified there (for example, building container images). The current
  limitations are listed in the [README](../../README.md#project-status).
* The screenshots were taken with test accounts and sample data. The test accounts' names, e-mail
  addresses and institution were later replaced in the images with fictitious ones (Joana Exemplo,
  `example.org`, Arquivo Histórico Exemplo), matching the current test suites; nothing else in the
  screenshots was changed. Archival references point to
  publicly available digitised documents.
