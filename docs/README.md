# SCRIPTORIUM documentation

Documentation for SCRIPTORIUM 0.1.0. Start with the section for your role; the reference pages
apply to everyone.

## Researchers and editors

| Page | What it covers |
|---|---|
| [Screenshots](screenshots.md) | A visual tour of the interface |
| [SCRIPTORIUM Desktop](desktop.md) | Installing and using the desktop edition on Windows, macOS or Linux |
| [Getting started](getting-started.md) | From an empty installation to a corrected, exported page in ten steps |
| [Concepts](concepts.md) | Projects and collections, text layers, revisions, provenance, model statuses; glossary |
| [Researcher guide](researcher-guide.md) | The transcription workspace, editorial markup, policies, history, layout editing, evaluation, comparison, exports, training |
| [Evaluation methodology](evaluation.md) | Ground truth, splits, normalisation before scoring, how CER and WER are computed |
| [TEI mapping](tei-mapping.md) | How the transcription and its markup are encoded in TEI P5, and the export options |
| [Model training](training.md) | Fine-tuning Kraken models, institutional models, publication packages |
| [Interoperability](interoperability.md) | IIIF manifests, W3C Web Annotations, training-data export |

## Administrators

| Page | What it covers |
|---|---|
| [Production deployment](deployment.md) | Docker Compose topology, sizing, TLS, first start, pre-production checklist, operations |
| [Configuration reference](configuration.md) | Every `SCRIPTORIUM_*` setting with its default and purpose |
| [Administrator guide](admin-guide.md) | Accounts and invitations, roles and permissions, storage policies, retention, audit, reports |
| [Recognition models](models.md) | Installing, validating, pinning and rolling back models from Zenodo; manual registration |
| [Backup and recovery](backup-recovery.md) | Backup sets, verification, restore, recovery scenarios |
| [Security](security.md) | Authentication, authorization, audit, upload protection, HTTP hardening, dependency review |
| [Performance](performance.md) | Recognition throughput, API load tests, database tuning, limits |
| [Troubleshooting](troubleshooting.md) | Error codes and how to resolve them |

## Developers

| Page | What it covers |
|---|---|
| [Architecture](architecture.md) | Components, recognition pipeline, data flow, design decisions |
| [Development guide](development.md) | Local setup, repository layout, tests, migrations, conventions, extending the platform |
| [Installation (native)](installation.md) | Native installation of every service for development |
| [REST API](api.md) | Conventions, authentication, errors, an end-to-end example, operations by area ([OpenAPI](api/openapi.json)) |
| [Database](database.md) | Entity hierarchy, provenance chain, integrity rules, table catalogue |
| [Contributing](../CONTRIBUTING.md) | How to report issues and submit changes |

## Project records

* [Changelog](../CHANGELOG.md)
* [Development record](reports/README.md): milestone reports with test evidence
* [Citation metadata](../CITATION.cff) · [Licence](../LICENSE) · [Notice](../NOTICE)

## Conventions used in these pages

* Interface paths are written in italics with arrows: *Models → Install from Zenodo*.
* Commands assume the repository root as the working directory unless stated otherwise.
* `$API` stands for the API base URL (for example `https://scriptorium.example.org/api/v1`) and
  `$TOKEN` for an access token obtained from `POST /auth/login`.
