# Development guide

How to set up a development environment, run the tests and extend SCRIPTORIUM. Read
[Architecture](architecture.md) first for the overall design.

## Environment

| Tool | Version |
|---|---|
| Python | 3.12 (Kraken 7.1.1 supports 3.10–3.13) |
| Node.js | 22 LTS |
| PostgreSQL | 16 |
| Redis | 7 |
| Google Chrome or Playwright Chromium | for end-to-end tests |
| uv | optional, faster Python installs |

The Python environment with PyTorch takes about 6 GB of disk. A GPU is not needed.

```bash
uv venv -p 3.12 .venv
uv pip install -p .venv/bin/python -e "backend[worker,test]"
uv pip install -p .venv/bin/python --no-deps "lightning==2.6.6"   # security fix, see security.md
(cd frontend && npm ci)

sudo -u postgres psql \
  -c "CREATE ROLE scriptorium LOGIN PASSWORD 'scriptorium_dev' CREATEDB" \
  -c "CREATE DATABASE scriptorium OWNER scriptorium" \
  -c "CREATE DATABASE scriptorium_test OWNER scriptorium"
cp backend/.env.example backend/.env

scripts/dev-up.sh --dev     # migrations, API :8000, workers, hot-reloading web app :3000
```

`scripts/dev-up.sh` starts:

| Process | Command | Log |
|---|---|---|
| API | `uvicorn app.main:app` on port 8000 | `var/logs/api.log` |
| Worker for `default` and `recognition`, with the scheduler | `celery -A app.worker.celery_app worker -B -Q default,recognition` | `var/logs/worker.log` |
| Models worker | `celery … -Q models` | `var/logs/worker-models.log` |
| Training worker | `celery … -Q training` | `var/logs/worker-training.log` |
| Web application | `next dev` (with `--dev`) or `next start` | `var/logs/web.log` |

Run it again to restart everything. Local data (storage, models, outbox, logs) lives under `var/`,
which is ignored by Git. Development e-mails are written as `.eml` files to `var/outbox/`.

## Tests

```bash
scripts/test-all.sh                       # everything: backend, frontend, end-to-end
cd backend && ../.venv/bin/pytest -q      # backend only
cd frontend && npx tsc --noEmit && npx vitest run
scripts/e2e.sh                            # end-to-end only
```

**Backend (pytest).** Tests run against a real PostgreSQL database (`scriptorium_test`, dropped and
recreated by the suite) and Redis database 15 (flushed). The schema is always built from the
Alembic migrations, never from `create_all`. Markers:

| Marker | Meaning |
|---|---|
| `integration` | needs PostgreSQL and Redis |
| `kraken` | needs a working Kraken installation |
| `zenodo` | downloads real models from zenodo.org; skipped when Zenodo is unreachable |
| `fixture_only` | isolated unit test with labelled fixtures, **not** a real HTR test |

Select with `-m`, for example `pytest -m "not zenodo"` when offline.

**Frontend.** `tsc --noEmit` type-checks the application. Vitest covers the API client, markup
parser and translations (`frontend/tests`).

**End-to-end.** `scripts/e2e.sh` creates an isolated `scriptorium_e2e` database, starts the API on
port 8001 and the web application on port 3001, starts ClamAV when it is installed, and drives
Chrome with Playwright (`frontend/e2e`). Set `E2E_BROWSER_CHANNEL=chromium` to use Playwright's
Chromium. The suites fail if the page makes any request to a third-party host.

**Rule for recognition tests.** Tests that claim to exercise HTR must use real model files and real
Kraken inference. Fixtures may be used only in tests marked `fixture_only`, and such tests must
never be presented as recognition tests.

## Database migrations

The schema is changed only through Alembic:

```bash
cd backend
../.venv/bin/alembic revision --autogenerate -m "short description"
# review the generated file: triggers, data migrations and server defaults need manual code
../.venv/bin/alembic upgrade head
```

`tests/test_migrations.py` fails if the migrations and the SQLAlchemy models diverge. Immutable
tables need their trigger added in the migration; see existing migrations in
`backend/alembic/versions`. Index every new foreign-key column used in joins or cascades.

## Conventions

**Backend**

* Endpoints live in `app/api/<area>.py`. Check permissions with the helpers in
  `app/core/permissions.py`; never filter visibility ad hoc.
* Raise errors with stable machine-readable codes (`app/core/errors.py`). Clients and the
  troubleshooting guide rely on them.
* Write an audit record (`app/services/audit.py`) in the same transaction as any security- or
  research-relevant change.
* Never update a row of an immutable table. Add a new row that references the previous one.
* Long work goes to Celery (`app/worker/tasks.py`) on the right queue: `recognition`, `models`,
  `training` or `default`. The API must not import `app.recognition`.
* Blocking I/O does not run inside `async` handlers.
* Configuration is read through `get_settings()`; add new settings to `app/config.py` and to
  [configuration.md](configuration.md).

**Frontend**

* Call the API only through `src/lib/api.ts`.
* Every user-visible string goes through the translation function and must exist in English,
  Portuguese and French (`src/i18n`). The i18n test fails on missing keys.
* Keep the interface keyboard-accessible; prefer the Radix-based components in
  `src/components/ui`.
* Never show a figure that is not computed from stored data, and label figures reported by model
  authors as such.

**Documentation**

* Update the relevant page in `docs/` in the same pull request as the change.
* Regenerate the OpenAPI snapshot when endpoints change:
  `cd backend && ../.venv/bin/python -c "import json; from app.main import app; print(json.dumps(app.openapi(), indent=2))" > ../docs/api/openapi.json`.

## Extending the platform

### Add a recognition model

No code change is needed: install it from its Zenodo DOI (*Models → Install from Zenodo*) or
register a local file with `python -m app.cli register-model`. See [models.md](models.md).

### Add an export format

1. Add a builder in `backend/app/exports/formats.py` that takes the page context from
   `app/exports/context.py` (layers, provenance, quality) and returns bytes and a media type.
2. If the format has an official schema, vendor it in `backend/app/exports/schemas`, record its
   checksum in `SHA256SUMS` and its licence in the schemas `README.md` and in `NOTICE`, and add
   validation in `app/exports/validate.py`.
3. Register the format in the export endpoint and in the batch exporter, add the label to the
   three message files, and add tests that validate real output.
4. Document the mapping (see [tei-mapping.md](tei-mapping.md) as a model).

### Add an interface language

Add the locale to `LOCALES` and `MESSAGES` in `frontend/src/i18n/messages.ts` and to the
`messages.phase*.ts` files, translate every key (the i18n test lists missing keys and mismatched placeholders),
and check the locale switcher.

### Add an editorial markup type

The grammar is implemented in `backend/app/editorial/markup.py` (authoritative) and mirrored in
`frontend/src/lib/markup.ts`. Change both, keep their test cases identical
(`backend/tests/test_editorial_markup.py`, `frontend/tests/markup.test.ts`), extend the policy
checks in `app/editorial/policy.py`, and update the TEI mapping and the researcher guide.

## Releasing

1. Update `CHANGELOG.md`, the version in `backend/pyproject.toml`, `frontend/package.json` and
   `CITATION.cff` (`version`, `date-released`).
2. Run `scripts/test-all.sh`.
3. Tag `vX.Y.Z` and publish a GitHub release. The Zenodo integration archives the release and mints
   a version DOI under the concept DOI `10.5281/zenodo.24371825`.
4. Add the new version DOI to `CITATION.cff` and the README citation.

---

[← Documentation index](README.md)
