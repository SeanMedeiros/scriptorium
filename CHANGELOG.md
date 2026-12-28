# Changelog

All notable changes to SCRIPTORIUM are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses
[Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.2.0] — 2026-12-28

### Added

* **SCRIPTORIUM Desktop** for Windows, macOS (Apple silicon) and Linux: a single-user installation
  that runs the whole platform on one computer, offline once models are installed, with an
  embedded PostgreSQL 16, Celery on PostgreSQL, Kraken and an Electron window. Installers are built
  and tested on each system by the `desktop` workflow and attached to releases
  ([docs/desktop.md](docs/desktop.md)).
* Settings `SCRIPTORIUM_CELERY_BROKER_URL`, `SCRIPTORIUM_CELERY_RESULT_BACKEND` and
  `SCRIPTORIUM_THROTTLE_BACKEND`, so the platform can run without Redis.

### Changed

* Test accounts and the test institution now use fictitious names and `example.org` addresses
  (`frontend/e2e`, `backend/tests`), replacing names and domains that resembled real people and
  institutions. The documentation screenshots were updated to match.

### Fixed

* Local storage works on Windows (read-only objects are no longer deleted through a hard link).
* Backups accept Unix-socket database URLs.
* Package metadata declared the wrong licence (`backend/pyproject.toml`); it now states Apache-2.0,
  consistent with `LICENSE`. The frontend `package.json` now declares its licence.

### Documentation

* New README with feature overview, screenshots, supported models and documentation map.
* New pages: documentation index, getting started, concepts and glossary, configuration reference,
  development guide.
* Architecture and security documents reorganised by topic.
* Added contributing guidelines, security policy, code of conduct and GitHub issue and pull request
  templates.
* Development reports gathered under a development record with an index.
* Screenshots of the application in the README, the guides and a new screenshot tour
  (`docs/screenshots.md`).

## [0.1.0] — 2026-11-19

First public release. Concept DOI [10.5281/zenodo.24371825](https://doi.org/10.5281/zenodo.24371825),
version DOI [10.5281/zenodo.24371826](https://doi.org/10.5281/zenodo.24371826).

### Added

* **Foundation:** FastAPI backend, PostgreSQL schema with Alembic migrations, Argon2id
  authentication with rotating refresh tokens, institutions, projects, collections, seven roles,
  institution-level isolation, append-only audit log, content-addressed storage (filesystem and
  S3/MinIO), Next.js interface in English, Portuguese and French, Docker Compose deployment.
* **Kraken engine:** ingestion of PNG, JPEG, TIFF and multi-page PDF; reproducible preprocessing;
  Kraken 7.1.1 segmentation and recognition; background jobs with progress, cancellation, retry,
  heartbeats and crash recovery.
* **Model registry:** installation from Zenodo by DOI with licence review, checksum verification
  and Kraken load test; TraPrInq and CATMuS Medieval; version pinning, rollback and update
  checks; curated attributes; recommendations; discovery.
* **Transcription workspace:** synchronised two-panel editor, editorial markup, transcription
  policies, immutable revisions, line history, conflict detection, comments, layout editing.
* **Research tools:** ground-truth datasets with splits and leakage control, CER/WER with a
  documented methodology, model comparison and combined transcriptions, exports in TEI, ALTO,
  PAGE, hOCR, TXT, JSON, DOCX and PDF with schema validation, batch exports, provenance records,
  project and institution reports.
* **Advanced features:** Kraken fine-tuning, institutional models, Zenodo publication packages
  with PI approval, annotation management, error analytics, IIIF Presentation 3.0 manifests, W3C
  Web Annotations, training-data export.
* **Production readiness:** ClamAV malware scanning (fail-closed), HTTP security headers,
  storage policies and retention, invitations, backup and verified restore, performance
  improvements, security review, deployment documentation, end-to-end acceptance tests.

[Unreleased]: https://github.com/SeanMedeiros/scriptorium/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/SeanMedeiros/scriptorium/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/SeanMedeiros/scriptorium/releases/tag/v0.1.0
