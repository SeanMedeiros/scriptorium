# Configuration reference

SCRIPTORIUM follows the twelve-factor approach: everything is configured through environment
variables. The backend (API, workers, scheduler, command line) reads variables prefixed
`SCRIPTORIUM_`, or the same keys from `backend/.env`. They are defined and validated in
[`backend/app/config.py`](../backend/app/config.py).

* **Native installation:** copy `backend/.env.example` to `backend/.env` and adjust it.
* **Docker Compose:** copy `deploy/.env.example` to `deploy/.env`. The Compose file passes the
  values to every service and sets internal addresses (database, Redis, MinIO, ClamAV) itself.

Durations are in seconds unless the name says otherwise. Sizes are in bytes.

## Production guards

With `SCRIPTORIUM_ENVIRONMENT=production` the services **refuse to start** if:

* `SECRET_KEY` is the development value or shorter than 32 characters;
* `COOKIE_SECURE` is false;
* `MAIL_BACKEND` is `file`;
* `CORS_ORIGINS` contains `*`.

Generate secrets with `python3 -c "import secrets; print(secrets.token_urlsafe(48))"`. Run
`python -m app.cli security-check` after any change to review the security-relevant settings.

## General

| Variable | Default | Description |
|---|---|---|
| `SCRIPTORIUM_ENVIRONMENT` | `development` | `development`, `test`, `production` (enables the guards above) or `desktop` (set by [SCRIPTORIUM Desktop](desktop.md)) |
| `SCRIPTORIUM_PUBLIC_BASE_URL` | `http://localhost:3000` | Public address of the web application, used in e-mailed links |
| `SCRIPTORIUM_LOG_LEVEL` | `INFO` | Log level of the JSON logs written to standard output |
| `SCRIPTORIUM_CORS_ORIGINS` | `["http://localhost:3000"]` | Origins allowed to call the API with credentials (JSON list) |
| `SCRIPTORIUM_TRUST_FORWARDED_FOR` | `false` | Use `X-Forwarded-For` as the client address. Enable **only** behind a trusted reverse proxy, otherwise clients can forge the addresses recorded in the audit log |

## Database and queue

| Variable | Default | Description |
|---|---|---|
| `SCRIPTORIUM_DATABASE_URL` | `postgresql+psycopg://scriptorium:scriptorium_dev@localhost:5432/scriptorium` | SQLAlchemy URL of the PostgreSQL 16 database |
| `SCRIPTORIUM_REDIS_URL` | `redis://localhost:6379/0` | Redis used as Celery broker and result backend and for login throttling |
| `SCRIPTORIUM_CELERY_BROKER_URL` | Redis URL | Task broker. `sqla+postgresql+psycopg://…` uses PostgreSQL instead of Redis (no remote control: cancellation relies on job status) |
| `SCRIPTORIUM_CELERY_RESULT_BACKEND` | Redis URL | Result backend, for example `db+postgresql+psycopg://…` |
| `SCRIPTORIUM_THROTTLE_BACKEND` | `redis` | Login throttling store: `redis` (shared by API replicas) or `memory` (one API process only) |

## Authentication and accounts

| Variable | Default | Description |
|---|---|---|
| `SCRIPTORIUM_SECRET_KEY` | development value | Key that signs access tokens and image URLs. At least 32 characters in production |
| `SCRIPTORIUM_ACCESS_TOKEN_TTL_SECONDS` | `900` | Lifetime of access tokens (15 minutes) |
| `SCRIPTORIUM_REFRESH_TOKEN_TTL_SECONDS` | `1209600` | Lifetime of refresh tokens (14 days) |
| `SCRIPTORIUM_PASSWORD_RESET_TTL_SECONDS` | `3600` | Validity of password-reset links |
| `SCRIPTORIUM_COOKIE_SECURE` | `false` | Mark the refresh cookie `Secure`. Must be `true` behind HTTPS and in production |
| `SCRIPTORIUM_ALLOW_SELF_REGISTRATION` | `true` | Allow anyone to register. The Docker deployment sets `false`; administrators then invite users |
| `SCRIPTORIUM_LOGIN_MAX_FAILURES` | `10` | Failed sign-ins before an account is temporarily locked |
| `SCRIPTORIUM_LOGIN_LOCKOUT_SECONDS` | `900` | Duration of the lock |

## Storage

| Variable | Default | Description |
|---|---|---|
| `SCRIPTORIUM_STORAGE_BACKEND` | `local` | `local` (filesystem) or `s3` (S3-compatible, such as MinIO) |
| `SCRIPTORIUM_STORAGE_LOCAL_ROOT` | `./var/storage` | Root directory of the local object store |
| `SCRIPTORIUM_S3_ENDPOINT_URL` | — | Endpoint of the S3-compatible service |
| `SCRIPTORIUM_S3_BUCKET` | `scriptorium` | Bucket name |
| `SCRIPTORIUM_S3_ACCESS_KEY` · `SCRIPTORIUM_S3_SECRET_KEY` | — | Credentials |
| `SCRIPTORIUM_S3_REGION` | `us-east-1` | Region |

Objects are content-addressed by SHA-256 and written once. See [Architecture](architecture.md#10-storage).

## Uploads and ingestion

| Variable | Default | Description |
|---|---|---|
| `SCRIPTORIUM_MAX_UPLOAD_BYTES` | `536870912` | Maximum size of one uploaded file (512 MB). Institutions can set a lower limit in their storage policy |
| `SCRIPTORIUM_MAX_FILES_PER_UPLOAD` | `200` | Files per upload request |
| `SCRIPTORIUM_MAX_IMAGE_PIXELS` | `250000000` | Largest accepted image, a guard against decompression bombs |
| `SCRIPTORIUM_MAX_PAGES_PER_DOCUMENT` | `2000` | Pages per document |
| `SCRIPTORIUM_PDF_RENDER_DPI` | `300` | Resolution at which PDF pages are rasterised |

## Malware scanning

| Variable | Default | Description |
|---|---|---|
| `SCRIPTORIUM_MALWARE_SCANNER` | `none` | `clamd` scans every upload with ClamAV before storage (the Docker default). Uploads are refused while the scanner is unavailable |
| `SCRIPTORIUM_CLAMD_ADDRESS` | `tcp://127.0.0.1:3310` | Address of the ClamAV daemon, `tcp://host:port` or `unix:///path` |
| `SCRIPTORIUM_MALWARE_SCAN_TIMEOUT_SECONDS` | `120` | Timeout of one scan |

## Recognition and jobs

| Variable | Default | Description |
|---|---|---|
| `SCRIPTORIUM_RECOGNITION_DEVICE` | `cpu` | `cpu`, `gpu` or `auto` |
| `SCRIPTORIUM_MAX_ACTIVE_JOBS_PER_USER` | `2000` | Queued or running jobs allowed per user |
| `SCRIPTORIUM_MAX_PAGES_PER_REQUEST` | `500` | Pages in one recognition request |
| `SCRIPTORIUM_JOB_SOFT_TIME_LIMIT_SECONDS` | `3600` | Time limit of one page job |
| `SCRIPTORIUM_JOB_HEARTBEAT_SECONDS` | `15` | Interval at which a running job reports that its worker is alive |
| `SCRIPTORIUM_JOB_STALE_AFTER_SECONDS` | `120` | A running job without heartbeat for this long is considered lost and re-queued |
| `SCRIPTORIUM_JOB_MAX_ATTEMPTS` | `3` | Attempts before a job is marked failed |
| `SCRIPTORIUM_ASSET_URL_TTL_SECONDS` | `3600` | Validity of signed image URLs |
| `SCRIPTORIUM_CELERY_EAGER` | `false` | Run tasks in-process. For tests only |

## Models and Zenodo

| Variable | Default | Description |
|---|---|---|
| `SCRIPTORIUM_MODEL_DIR` | `./var/models` | Directory of installed model files (`<sha256>/<file>`, read-only) |
| `SCRIPTORIUM_ZENODO_API_URL` | `https://zenodo.org/api` | Zenodo API, or an institutional mirror |
| `SCRIPTORIUM_ZENODO_TOKEN` | — | Optional personal token that raises Zenodo's rate limits |

## Training

| Variable | Default | Description |
|---|---|---|
| `SCRIPTORIUM_TRAINING_DIR` | `./var/training` | Working directory for training data and checkpoints |
| `SCRIPTORIUM_TRAINING_THREADS` | `2` | CPU threads per training job |
| `SCRIPTORIUM_TRAINING_MAX_EPOCHS` | `200` | Upper limit on epochs a user can request |
| `SCRIPTORIUM_TRAINING_MAX_ACTIVE_PER_PROJECT` | `1` | Concurrent training jobs per project |

## E-mail

| Variable | Default | Description |
|---|---|---|
| `SCRIPTORIUM_MAIL_BACKEND` | `file` | `file` writes `.eml` files (development) · `smtp` sends mail (required in production) |
| `SCRIPTORIUM_MAIL_OUTBOX_DIR` | `./var/outbox` | Directory used by the `file` backend |
| `SCRIPTORIUM_MAIL_FROM` | `SCRIPTORIUM <no-reply@localhost>` | Sender address |
| `SCRIPTORIUM_SMTP_HOST` · `SCRIPTORIUM_SMTP_PORT` | `localhost` · `587` | SMTP server |
| `SCRIPTORIUM_SMTP_USERNAME` · `SCRIPTORIUM_SMTP_PASSWORD` | — | SMTP credentials |
| `SCRIPTORIUM_SMTP_STARTTLS` | `true` | Use STARTTLS |

## Retention

| Variable | Default | Description |
|---|---|---|
| `SCRIPTORIUM_EXPORT_RETENTION_DAYS` | `30` | Batch-export archives are deleted after this many days (`0` keeps them). Institutions may set their own value |
| `SCRIPTORIUM_ORPHAN_GRACE_DAYS` | `7` | Unreferenced files are removed only after this period, which leaves time to recover accidental deletions |
| `SCRIPTORIUM_RETENTION_INTERVAL_SECONDS` | `86400` | Interval of the scheduled retention run |

## HTTP

| Variable | Default | Description |
|---|---|---|
| `SCRIPTORIUM_HSTS_SECONDS` | `0` | When greater than zero, send `Strict-Transport-Security`. Enable only when served over HTTPS |

## Web application

| Variable | Default | Description |
|---|---|---|
| `SCRIPTORIUM_API_ORIGIN` | `http://127.0.0.1:8000` | Address at which the Next.js server reaches the API. Read at request time, so it can change without a rebuild |

## Docker Compose only

These variables are read by `deploy/docker-compose.yml`, not by the application.

| Variable | Description |
|---|---|
| `POSTGRES_PASSWORD` | Password of the PostgreSQL user |
| `REDIS_PASSWORD` | Password of Redis |
| `MINIO_ROOT_USER` · `MINIO_ROOT_PASSWORD` | MinIO credentials (password at least 8 characters) |
| `SCRIPTORIUM_HTTP_PORT` | Host port of the web application (default `3000`) |
| `SCRIPTORIUM_DOMAIN` | Domain for which the optional Caddy proxy (`--profile tls`) obtains certificates |

---

[← Documentation index](README.md)
