# Architecture

This document describes how SCRIPTORIUM is built and why. It is written for developers and for
technical staff who evaluate the platform before deploying it.

## 1. Goals that shape the design

1. **Reproducibility.** Any transcription can be traced to the image, segmentation, model file and
   software versions that produced it, and to every human change made afterwards.
2. **Nothing is overwritten.** Originals, recognition outputs, revisions, ground truth and
   evaluation results are immutable. Change is recorded by adding rows.
3. **Data sovereignty.** All processing runs on infrastructure the institution controls. No
   document is sent to an external AI service.
4. **Separation of workloads.** Long CPU or GPU work (recognition, model downloads, training)
   never blocks the web interface or each other.
5. **Open standards.** Exchange through ALTO, PAGE, TEI, hOCR, IIIF and W3C annotations, validated
   against their official schemas.

## 2. Components

```mermaid
flowchart TB
  subgraph Client
    B[Browser]
  end
  subgraph Web tier
    W[Next.js web app<br/>React · TypeScript]
    A[FastAPI API<br/>auth · RBAC · REST]
  end
  subgraph Workers [Celery workers]
    R[recognition<br/>Kraken]
    M[models<br/>Zenodo install · validation]
    T[training<br/>Kraken fine-tuning]
    D[default<br/>ingestion · exports · maintenance]
    S[scheduler<br/>Celery beat]
  end
  subgraph Data
    P[(PostgreSQL 16)]
    Q[(Redis 7)]
    O[(Object storage<br/>filesystem or S3/MinIO)]
    F[(Model store<br/>read-only files)]
  end
  C[ClamAV daemon]
  Z[(Zenodo)]

  B --> W -->|/api/* same origin| A
  A --> P & O & C
  A -->|enqueue| Q
  Q --> R & M & T & D
  S --> Q
  R & T & D --> P & O
  R & T --> F
  M --> F & Z
```

| Component | Code | Responsibility |
|---|---|---|
| Web application | `frontend/` | Interface in English, Portuguese and French. Talks only to the documented REST API, proxied under the same origin |
| API | `backend/app/api`, `app/main.py` | Authentication, authorization, validation, persistence, job submission, exports on demand, OpenAPI |
| Recognition worker | `app/worker`, `app/recognition` | Preprocessing, segmentation and recognition with Kraken; the only process that imports Kraken for inference |
| Models worker | `app/registry` | Zenodo metadata, downloads, checksum verification, Kraken load test |
| Training worker | `app/training` | Kraken fine-tuning in a separate process, with checkpoints and evaluation |
| Default worker | `app/worker/tasks.py` | Document ingestion (PDF rasterisation), batch exports, retention, stale-job recovery |
| Scheduler | Celery beat | Stale-job recovery every 60 s, daily model update checks, daily retention |
| PostgreSQL | `backend/alembic` | All research data and metadata; integrity rules enforced by triggers |
| Redis | — | Task broker, results, login throttling |
| Object storage | `app/storage` | Originals, page images, derivatives, export archives |
| ClamAV | `app/services/malware.py` | Scans every upload before it is stored |

**Desktop edition.** SCRIPTORIUM Desktop runs the same components on one computer: an embedded
PostgreSQL replaces the database service and also serves as the task broker (instead of Redis),
ClamAV is not included, and an Electron window shows the interface. See [desktop.md](desktop.md).

**Layer rules.** `app.recognition` is imported only by workers, so the API image does not carry
PyTorch. `app.registry` talks to Zenodo and the model directory but never imports the web layer.
`app.storage` is an interface with interchangeable backends. The frontend never reaches the
database or the workers directly.

## 3. Recognition pipeline

```mermaid
sequenceDiagram
  participant U as Researcher
  participant API
  participant DB as PostgreSQL
  participant Q as Redis
  participant W as Recognition worker
  U->>API: POST /projects/{id}/recognition-jobs (pages, models, preprocessing)
  API->>DB: one job per page (queued), audit record
  API->>Q: enqueue recognition.run_job
  W->>DB: claim job atomically (processing)
  W->>W: load original image → optional preprocessing (derived asset)
  W->>W: Kraken segmentation → regions, baselines, polygons, reading order
  W->>W: Kraken recognition → text and confidences per line
  W->>DB: segmentation, regions, lines, recognition, line recognitions<br/>in one transaction (completed)
  U->>API: poll job · open the page
```

* **Engine.** `app/recognition/engine.py` wraps the supported Kraken 7 Python API
  (`SegmentationTaskModel`, `RecognitionTaskModel`). Errors carry a stable code and the stage at
  which they occurred (`no_lines_detected`, `model_load_failed`, …) and are shown to the user.
* **Preprocessing.** Grayscale, contrast enhancement, deskew, rotation, median denoising and Kraken
  `nlbin` binarisation produce a *derived* image asset that records its recipe and parent.
  Geometry-changing operations are recorded so that coordinates can be related to the original.
* **Reproducibility.** Each recognition stores the model version (and its SHA-256), the Kraken and
  PyTorch versions, the device, decoder settings and preprocessing configuration.
* **Model files** are re-verified against their SHA-256 before every load.

### Job lifecycle

`queued → processing → completed | failed | cancelled`

* Jobs are claimed atomically; a worker processes one page at a time
  (`worker_prefetch_multiplier=1`, `acks_late`).
* A running job sends a heartbeat every 15 s. A job without heartbeat for 120 s is considered lost
  (crashed worker, restarted host) and is re-queued by the scheduler or by the next worker to start,
  up to three attempts.
* All outputs of a job are written in a single transaction: a page is either fully recognised or
  not at all.
* Cancellation is cooperative between stages. Failed jobs keep their log and error and can be
  retried.

## 4. Data model and provenance

```
Institution ── Project ── Collection ── Document ── Page
                                            │         ├── Segmentation ── TextRegion ── TextLine
                                            │         ├── Recognition ── LineRecognition
                                            │         └── Transcription ── TranscriptionRevision ── LineVersion
                                            └── ImageAsset (original → page image → derivatives)
RecognitionModel ── ModelVersion ── ModelLicense            AuditLog (append-only)
```

The full entity diagram, integrity rules and table catalogue are in [database.md](database.md).

**Immutability is enforced by the database**, not only by the application. Triggers reject
`UPDATE` on image assets, segmentations, regions, lines, recognitions, line recognitions,
transcription revisions, line versions, ground-truth snapshots and evaluation results, and reject
both `UPDATE` and `DELETE` on the audit log.

**Provenance chain.** A line version points to its revision (author, time, policy snapshot) and to
the line recognition it started from. That leads to the recognition (model version, software
versions, configuration), then to the segmentation (segmenter version, parameters), then to the
image asset (SHA-256, derivation recipe), and finally to the uploaded original.

## 5. Transcription and revisions

* **Layers.** `line_recognitions.text` holds the original HTR output. `line_versions.text` holds
  the researcher's correction with editorial markup, and `line_versions.normalized_text` the
  optional normalisation. Expanded abbreviations are a *rendering* of `{abbr|expansion}` markup,
  never stored and never applied automatically. Notes live in `line_versions.note` and
  `annotations`.
* **Revisions.** A transcription belongs to one recognition and copies the project's policy when it
  is created. Each save creates a numbered `transcription_revision` (kind `initial`, `edit`,
  `restore` or `review`) containing only the changed `line_versions`. The current text of a line
  is its newest version. Any past state can be reconstructed. Undo and restore add revisions.
* **Concurrency.** Every edit carries `expected_version_id` per line. The transcription row is locked
  during the write, and a stale version returns HTTP 409 `edit_conflict` with the current text, which
  the editor presents as an explicit choice.
* **Markup.** The editorial markup grammar is implemented twice with the same test cases: in Python
  (`app/editorial/markup.py`, authoritative) and TypeScript (`frontend/src/lib/markup.ts`, for
  immediate feedback). The server rejects invalid markup or markup the policy forbids.
* **Layout correction.** Deleting, adding or redrawing lines creates a new *manual* segmentation
  with its parent recorded. Kraken computes the polygons, and the page is recognised again as a
  normal job. The previous segmentation and its outputs remain.

## 6. Model registry

* **Identity.** A model is a Zenodo *concept* record; each installed file is a `model_version`
  with its record DOI, file checksum, licence and status.
* **Installation** runs on the `models` queue: resolve the DOI or record, read the metadata and the
  model card (validated against the htrmopo schemas), require licence acceptance, download, compare
  size and checksum with the record, store the file read-only under `MODEL_DIR/<sha256>/`, and set
  `validated` only after Kraken has loaded it and it declared the expected task.
* **Versions** are never changed silently. Update checks only report newer records. Records that
  republish an identical binary are identified as metadata-only revisions. The active version
  changes only by an administrator's action, which is how pinning and rollback work.
* **Facts versus curation.** Metadata from the source and attributes entered by administrators
  (languages, period, script, convention, with a basis) are stored in separate fields and labelled
  separately in the interface. Recommendations use both, and say which is which.
* **Institutional models** (uploaded or fine-tuned) carry an owner project and are invisible and
  unusable outside it.

## 7. Evaluation and comparison

* `app/evaluation/metrics.py` implements methodology `scriptorium-metrics/1`: diplomatic rendering
  of the reference, configurable Unicode and character normalisation, Levenshtein distance over
  code points (CER) and whitespace tokens (WER), micro-averaged aggregates. A reference
  implementation in the tests cross-checks the results.
* Evaluation runs and comparisons are ordinary recognition jobs on a **fixed input segmentation**,
  so the image, the segmentation and the scoring are identical for every model.
* Leakage is checked by page and by image SHA-256 across all datasets of a project.
* A combined transcription records, for each line, the recognition it was taken from.

Methodology: [evaluation.md](evaluation.md).

## 8. Exports

`app/exports` assembles a page context (layers, provenance, quality figures) and renders it with
one builder per format: TEI P5, ALTO 4.4, PAGE 2019, hOCR, TXT, JSON, DOCX and PDF. XML outputs
are validated **offline** against vendored official schemas (ALTO and PAGE XSD, TEI `tei_all`
RELAX NG, IIIF Presentation 3.0 JSON Schema), whose checksums are recorded in `SHA256SUMS`. Batch
exports run on the default queue and produce a write-once ZIP with a manifest of checksums,
validation results and the text source of each page.

## 9. Training

`app/training` prepares PAGE training data from the train and validation splits, then runs a
separate process (`runner`) that reproduces `ketos train` through Kraken's API and reports events
(epochs, metrics, checkpoints) every two seconds. Training jobs have their own queue and worker. A
lost worker marks the job failed; it is never restarted silently. The resulting model is registered
as an institutional model version with its derivation and evaluated on the test split.
Publication packages for Zenodo are produced only after a principal investigator approves them, and
the platform never uploads them itself.

## 10. Storage

* Keys are content-addressed (`namespace/ab/<sha256>`). Objects are written once, atomically
  (temporary file, then link) and read-only on disk. Path traversal is rejected.
* Two backends implement the same interface: local filesystem and S3-compatible (boto3, used with
  MinIO in the Docker deployment).
* Images are served through HMAC-signed URLs that expire, issued only to users allowed to view the
  page.
* Retention removes only expired export archives and objects that no database row references, after
  a grace period. Referenced research data is never removed.

## 11. Security model

Authentication uses Argon2id password hashes, short-lived JWT access tokens kept in memory, and
rotating refresh tokens stored hashed in an HttpOnly cookie, with reuse detection. Authorization
is computed centrally (`app/core/permissions.py`) from platform, institution and project roles, and
every listing query is filtered by membership, which isolates institutions from each other.
Resources a user may not see return 404. Uploads are size-limited while streaming,
signature-sniffed, pixel- and page-limited, and scanned by ClamAV, failing closed. The full
description is in [security.md](security.md).

## 12. Observability and operations

* JSON logs on standard output with request id, user id and latency. Every response carries
  `X-Request-ID`, which also appears in error bodies.
* `/api/health/live` and `/api/health/ready` (database, Redis, storage, malware scanner).
* Command line: `python -m app.cli` with `security-check`, `retention`, `backup`, `restore`,
  `verify-backup`, `register-model`, `list-models`, `recover-jobs`.
* Schema changes are made only through Alembic migrations. A test checks that the migrations and the
  ORM models describe the same schema.

## 13. Repository layout

```
backend/
  app/
    api/            REST endpoints, one module per area
    core/           security, permissions, errors
    models/         SQLAlchemy models
    services/       ingestion, jobs, audit, mail, malware scanning, retention, signed URLs
    recognition/    Kraken engine and preprocessing (workers only)
    registry/       Zenodo client and model manager
    editorial/      markup, transcription policies, revision service
    evaluation/     metrics, ground-truth import, evaluation service
    exports/        export builders, schema validation, batch exports, vendored schemas
    training/       training service and runner
    worker/         Celery application, tasks and recognition pipeline
    storage/        storage backends
    ops/            backup and restore
    cli.py          administrative command line
  alembic/          schema migrations
  tests/            pytest suites
frontend/
  src/app/          Next.js routes
  src/components/   interface components (workspace, research tools, registry…)
  src/lib/          API client, authentication, markup, diff
  src/i18n/         English, Portuguese and French messages
  tests/            Vitest unit tests
  e2e/              Playwright end-to-end tests
deploy/             Dockerfiles, docker-compose.yml, Caddyfile, ClamAV test signature
scripts/            development, test, backup and performance scripts
docs/               this documentation
```

## 14. Design decisions

| Decision | Choice | Reason |
|---|---|---|
| Recognition engine | Kraken 7 through its Python API | Open source, designed for historical scripts, baseline segmentation, used by TraPrInq and CATMuS; the CLI is not parsed |
| Backend | Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2 | Same language as Kraken; typed request validation; OpenAPI generated from code |
| Database | PostgreSQL 16 | Transactions, triggers for immutability, `DISTINCT ON` for current line versions |
| Jobs | Celery and Redis, separate queues | Recognition, model installation and training scale and fail independently |
| Identifiers | UUIDv4 | Safe to expose, mergeable across instances |
| Timestamps | `timestamptz`, UTC | Unambiguous across institutions |
| Storage keys | SHA-256 content addressing | Deduplication, integrity checks, write-once semantics |
| Access tokens | 15-minute JWT in memory plus rotating refresh cookie | Limits exposure to XSS and token theft; immediate revocation through session families |
| Configuration | Environment variables validated at start | Twelve-factor deployment; unsafe production settings are refused |
| Frontend | Next.js, React, TypeScript, Tailwind, Radix | Typed, accessible components; server-side proxy keeps the API on the same origin |
| Privacy | Local inference only | Archives often hold restricted or personal records; data stays in the institution |

Each decision and the alternatives considered are discussed in the
[development record](reports/README.md).

---

[← Documentation index](README.md)
