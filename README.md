<div align="center">

<img src="docs/images/logo.svg" alt="SCRIPTORIUM logo" width="112">

# SCRIPTORIUM

**Historical Document Intelligence Platform**

Transcribe historical manuscripts and printed documents with Kraken HTR/OCR, correct them in a
synchronised editor, measure accuracy against ground truth and publish standard, traceable editions.

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24371825.svg)](https://doi.org/10.5281/zenodo.24371825)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)
[![Release](https://img.shields.io/github/v/release/SeanMedeiros/scriptorium)](https://github.com/SeanMedeiros/scriptorium/releases)
![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Kraken 7.1.1](https://img.shields.io/badge/Kraken-7.1.1-4b3f72)
![Next.js 16](https://img.shields.io/badge/Next.js-16-000000?logo=nextdotjs)

[Documentation](docs/README.md) ·
[Getting started](docs/getting-started.md) ·
[Desktop](docs/desktop.md) ·
[Demo](#demo) ·
[Screenshots](docs/screenshots.md) ·
[Researcher guide](docs/researcher-guide.md) ·
[Deployment](docs/deployment.md) ·
[REST API](docs/api.md) ·
[Cite](#citation)

</div>

---

## Demo

[![Watch the one-minute demo: recognising and correcting a 1592 Inquisition trial](docs/media/scriptorium-demo-poster.jpg)](https://cdn.jsdelivr.net/gh/SeanMedeiros/scriptorium@main/docs/media/scriptorium-demo.mp4)

<sub>**Click the image to watch in your browser** (1 minute, 1080p, with soundtrack) ·
[download the MP4](https://github.com/SeanMedeiros/scriptorium/raw/main/docs/media/scriptorium-demo.mp4). A four-page Inquisition
trial of 1592 (Águeda Moniz, PT/TT/TSO-IL/28/6750) is recognised with the TraPrInq model, corrected
in the editor and exported as schema-validated TEI. The text shown is the model output before
review.</sub>

## Why SCRIPTORIUM

Automatic transcription is only useful to historians if its output can be checked, corrected and
cited. SCRIPTORIUM treats every machine reading as a research record:

* **The original recognition is never overwritten.** Corrections, editorial normalisation and notes
  are stored as separate layers with a complete, immutable revision history.
* **Every line is linked to the image.** Select a line and its polygon is highlighted on the page,
  and the reverse.
* **Models are cited sources.** Recognition models are installed from their Zenodo records with
  authors, licence and checksum verified, and every transcription records which model, version and
  Kraken release produced it.
* **Accuracy is measured, not claimed.** CER and WER are computed only against ground truth that the
  researcher provides, with a documented methodology.
* **Your documents stay with you.** Recognition runs on your own Kraken workers. Nothing is sent to
  third-party AI services.

## Features

![The transcription workspace: page image with line polygons on the left, recognised lines with editorial markup on the right](docs/images/workspace.jpg)

| Area | What you get |
|---|---|
| **Ingestion** | PNG, JPEG, TIFF and multi-page PDF; originals kept byte for byte (SHA-256); Dublin Core metadata, archival references, provenance; malware scanning before storage |
| **Recognition** | Kraken 7.1.1 baseline segmentation and line recognition; reproducible preprocessing; background job queue with progress, cancel, retry and crash recovery; GPU optional |
| **Model registry** | install any Kraken model from a Zenodo DOI without code changes; licence review, checksum verification, load test; version pinning and rollback; recommendations from verified metadata |
| **Transcription workspace** | two-panel synchronised editor; editorial markup for uncertain, illegible, added, deleted, abbreviated and superscript text; configurable transcription policies and Unicode normalisation; autosave, undo/redo, conflict detection; layout editing |
| **Quality control** | ground-truth datasets with train / validation / test splits and leakage checks; CER, WER and accuracies by model, document, period, language and more; error analysis |
| **Model comparison** | run several models on the same page and segmentation; line-by-line differences; build a combined transcription that remembers where each line came from |
| **Exports** | TEI P5, ALTO 4.4, PAGE 2019, hOCR, TXT, JSON, DOCX, PDF; XML validated against official schemas; batch ZIPs with checksummed manifests; IIIF Presentation 3.0; W3C Web Annotations |
| **Fine-tuning** | Kraken training on your ground truth, checkpoints and learning curves, institutional models, Zenodo-ready publication packages after PI approval |
| **Governance** | institutions, projects and seven roles; institution-level data isolation; append-only audit log; storage policies and retention; backup and verified restore |
| **Interface** | English, Portuguese and French; keyboard navigation; self-hosted OpenAPI documentation |

<table>
<tr>
<td width="50%"><img src="docs/images/model-comparison.jpg" alt="Model comparison: TraPrInq and CATMuS outputs against ground truth, line by line"><br><sub><b>Model comparison.</b> Same image and segmentation for every model; CER against ground truth.</sub></td>
<td width="50%"><img src="docs/images/model-installation.jpg" alt="Installation log of the TraPrInq model from Zenodo"><br><sub><b>Model registry.</b> Download, checksum match and Kraken load test, logged.</sub></td>
</tr>
<tr>
<td><img src="docs/images/evaluation.jpg" alt="Evaluation datasets, runs and results grouped by model"><br><sub><b>Evaluation.</b> Ground-truth datasets, runs and aggregated CER/WER.</sub></td>
<td><img src="docs/images/exports.jpg" alt="Batch export dialog with TEI, ALTO, PAGE, hOCR, DOCX and PDF"><br><sub><b>Exports.</b> Eight formats, configurable TEI mapping, validated XML.</sub></td>
</tr>
</table>

More in the [screenshot tour](docs/screenshots.md).

## Supported models

Any Kraken-compatible model published on Zenodo can be installed from its DOI. The registry
suggests two to start with:

| Model | Scope | Record |
|---|---|---|
| **TraPrInq** | Portuguese handwriting, 16th–19th centuries | [10.5281/zenodo.14543904](https://doi.org/10.5281/zenodo.14543904) |
| **CATMuS Medieval** | medieval Latin, Old and Middle French, Spanish, Italian; graphematic, NFD | [10.5281/zenodo.10066218](https://doi.org/10.5281/zenodo.10066218) (all versions) |

Models are not distributed with SCRIPTORIUM; each stays under the licence of its source record.
See [Recognition models](docs/models.md).

## Quick start

### SCRIPTORIUM Desktop (one researcher, one computer)

Download the installer for **Windows** or **Linux** from the
[releases page](https://github.com/SeanMedeiros/scriptorium/releases), install it and start
SCRIPTORIUM. Everything runs on your computer, offline once a model is installed: no server, Docker
or configuration. See [SCRIPTORIUM Desktop](docs/desktop.md).

### Docker Compose (recommended for institutions)

```bash
git clone https://github.com/SeanMedeiros/scriptorium.git && cd scriptorium
cp deploy/.env.example deploy/.env        # replace every secret
docker compose -f deploy/docker-compose.yml --env-file deploy/.env up -d --build
```

This starts PostgreSQL, Redis, MinIO, ClamAV, the API, the recognition, model and training
workers, the scheduler and the web application. Add `--profile tls` for automatic HTTPS with
Caddy. Full procedure and checklist: [Production deployment](docs/deployment.md).

### Native development setup

Requires Python 3.12, Node.js 22, PostgreSQL 16 and Redis 7.

```bash
uv venv -p 3.12 .venv && uv pip install -p .venv/bin/python -e "backend[worker,test]"
(cd frontend && npm ci)
sudo -u postgres psql -c "CREATE ROLE scriptorium LOGIN PASSWORD 'scriptorium_dev' CREATEDB" \
                      -c "CREATE DATABASE scriptorium OWNER scriptorium"
cp backend/.env.example backend/.env
scripts/dev-up.sh                         # API :8000 · workers · web :3000
```

Open <http://localhost:3000> and register. **The first account becomes the platform
administrator.** Then install a model (*Models → Install from Zenodo*) and follow
[Getting started](docs/getting-started.md) to transcribe your first page.

## Documentation

| For | Start with |
|---|---|
| Researchers and editors | [Getting started](docs/getting-started.md) · [Concepts](docs/concepts.md) · [Researcher guide](docs/researcher-guide.md) · [Evaluation methodology](docs/evaluation.md) · [TEI mapping](docs/tei-mapping.md) |
| Administrators | [Desktop edition](docs/desktop.md) · [Deployment](docs/deployment.md) · [Configuration](docs/configuration.md) · [Administrator guide](docs/admin-guide.md) · [Models](docs/models.md) · [Backup and recovery](docs/backup-recovery.md) · [Troubleshooting](docs/troubleshooting.md) |
| Developers | [Architecture](docs/architecture.md) · [Development guide](docs/development.md) · [REST API](docs/api.md) · [Database](docs/database.md) · [Contributing](CONTRIBUTING.md) |

The full index is in [docs/README.md](docs/README.md).

## Architecture at a glance

```mermaid
flowchart LR
  B[Browser] --> W[Next.js web app]
  W -->|REST / OpenAPI| A[FastAPI API]
  A --> P[(PostgreSQL)]
  A --> S[(Object storage<br/>local or S3/MinIO)]
  A --> Q[(Redis)]
  A --> C[ClamAV]
  Q --> R[Recognition worker<br/>Kraken]
  Q --> M[Models worker<br/>Zenodo]
  Q --> T[Training worker<br/>Kraken]
  R --> P & S
  M --> Z[(Zenodo)]
```

Details and design decisions: [Architecture](docs/architecture.md).

## Project status

SCRIPTORIUM **0.2.0** adds the desktop edition for Windows and Linux to the server platform
released in 0.1.0. The full workflow (upload → segmentation and recognition → correction →
evaluation → export) is covered by automated backend, frontend and browser end-to-end tests run
against real PostgreSQL, Redis, Celery, ClamAV and Kraken with the TraPrInq and CATMuS models. The
desktop installers are built on each operating system by continuous integration, which runs real
recognition with the bundled runtime and starts the installed application before publishing them.

Known limitations:

* The server container images are defined and the Compose file is validated, but they are not yet
  built by continuous integration. Build and smoke-test them in your infrastructure before production
  (see the [pre-production checklist](docs/deployment.md#6-pre-production-checklist)).
* GPU execution is supported by configuration but has not been tested.
* Single sign-on (SAML/OIDC) is not yet available.
* The desktop edition is not available for macOS. The desktop installers are not code-signed yet;
  Windows asks for confirmation at the first start ([details](docs/desktop.md#download-and-install)).

Changes between versions are listed in the [changelog](CHANGELOG.md). The development record, with
the test evidence for every milestone, is in [docs/reports](docs/reports/README.md).

## Contributing and support

Bug reports, model suggestions and pull requests are welcome. Please read
[CONTRIBUTING.md](CONTRIBUTING.md) and the [Code of Conduct](CODE_OF_CONDUCT.md). Report security
vulnerabilities privately as described in [SECURITY.md](SECURITY.md).

## Citation

If you use SCRIPTORIUM in your research, please cite it:

> Medeiros Souza, S. C. (2026). *SCRIPTORIUM — Historical Document Intelligence Platform*
> (Version 0.2.0) [Computer software]. Zenodo. https://doi.org/10.5281/zenodo.24371825

The concept DOI above always resolves to the latest version. APA and BibTeX are available from the
**Cite this repository** button on GitHub ([`CITATION.cff`](CITATION.cff)). Please also cite the
recognition models you use; their DOIs are recorded in every transcription's provenance.

## Licence and acknowledgements

SCRIPTORIUM is released under the [Apache License 2.0](LICENSE). Redistributions must keep the
notices in [`NOTICE`](NOTICE), which also lists bundled third-party schemas and assets with their own
licences.

SCRIPTORIUM builds on [Kraken](https://kraken.re) and on the models published by the TraPrInq and
CATMuS teams. It was conceived, specified and validated by Sean Carlos Medeiros Souza
([ORCID 0009-0001-2853-1140](https://orcid.org/0009-0001-2853-1140)); its source code was
implemented with the assistance of an AI coding assistant (Claude, by Anthropic).
