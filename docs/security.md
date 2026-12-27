# Security

This page describes the security controls in SCRIPTORIUM and the results of the security review
of release 0.1.0. To report a vulnerability, follow the [security policy](../SECURITY.md).

## Summary

| Area | Controls |
|---|---|
| Accounts | Argon2id hashes, lockout after repeated failures, single-use reset links, session management |
| Sessions | 15-minute access tokens in memory, rotating hashed refresh tokens in HttpOnly cookies, reuse detection |
| Authorization | Central role-based rules, institution-level isolation, 404 for invisible resources |
| Research record | Immutable recognitions, revisions, ground truth and results; append-only audit log, enforced by PostgreSQL |
| Uploads | Streaming size limits, content-signature checks, pixel and page limits, ClamAV scanning before storage (fail-closed) |
| Files | Content-addressed write-once storage, signed expiring image URLs, model checksums re-verified before every load |
| Transport | TLS at the reverse proxy, HSTS, strict CSP and security headers, no third-party requests |
| Configuration | Production refuses to start with unsafe settings; `security-check` command |
| Privacy | Local inference only; no document leaves the institution's infrastructure |

## Authentication

* **Passwords** are hashed with Argon2id (`argon2-cffi`) and re-hashed on sign-in when parameters
  change. Policy: 10 to 256 characters, not trivially simple, without forced composition rules
  (NIST SP 800-63B).
* **Access tokens** are HS256 JWTs valid for 15 minutes and held only in browser memory. They are
  bound to their session family, so sign-out and revocation take effect immediately rather than at
  expiry.
* **Refresh tokens** are 384-bit random values, stored as SHA-256 hashes in `user_sessions` and
  delivered in an `HttpOnly; SameSite=Lax; Path=/api/v1/auth` cookie (`Secure` in production).
  They rotate on every refresh. Replaying a rotated token revokes the whole session family, which
  detects token theft.
* **Sign-in** is timing-equalised (a dummy hash is computed for unknown accounts) and returns the
  same error for an unknown e-mail and a wrong password. After 10 failures an account is locked for
  15 minutes (`429` with `Retry-After`; configurable).
* **Password reset** uses single-use tokens, hashed at rest and valid for 60 minutes. The response
  is identical for known and unknown addresses. A reset revokes all sessions.
* **Sessions.** Users can list and revoke their sessions. Changing the password revokes all other
  sessions. Deactivating an account revokes its sessions immediately.
* **Invitations.** Accounts created by administrators receive a single-use link, valid seven days,
  to set their own password. Administrators never handle users' passwords.

## Authorization

Rules are defined in one place, [`backend/app/core/permissions.py`](../backend/app/core/permissions.py),
and enforced by the API. The interface only hides what a role cannot do.

| Scope | Roles |
|---|---|
| Platform | platform administrator |
| Institution | institution administrator, member |
| Project | principal investigator, researcher, transcription editor, reviewer, read-only researcher |

| Permission | Required for |
|---|---|
| `view` | reading project data, reports, provenance |
| `edit_metadata` | editing project and document metadata |
| `manage_collections` | creating and editing collections |
| `upload` | uploading documents |
| `run_recognition` | recognition jobs, evaluation runs, comparisons |
| `transcribe` | editing lines, combined transcriptions |
| `review` | marking lines reviewed, curating ground truth |
| `export` | exports, downloads of originals, model weights and packages |
| `train_models` | training, model upload, publication drafts |
| `manage_members` | project membership, publication approval, DOI recording |
| `delete` | deleting documents and project content |

* Every listing query passes through `visible_projects_query`, which isolates institutions in one
  place. Resources of other institutions answer **404**, so their existence is not disclosed.
* Institutional projects can include only members of that institution, and an institution always
  keeps at least one administrator. Administrators cannot deactivate or demote themselves.
* Institutional models are confined to their project: they are not listed, accessible, usable in
  jobs or downloadable elsewhere.
* Institution reports are restricted to institution administrators.

## Integrity of the research record

* Image assets, segmentations, regions, lines, recognitions, line recognitions, transcription
  revisions, line versions, ground-truth snapshots and evaluation results are **immutable**:
  PostgreSQL triggers reject updates. A compromised client can append to history but cannot
  rewrite it.
* Editorial markup and transcription policies are validated on the server (HTTP 422
  `invalid_edit`). The client-side validator is a convenience only.

## Audit

* `audit_logs` is written in the same transaction as the change it records: actor, action, entity,
  institution, project, IP address, user agent, request id and details.
* The table is **append-only at database level**: a trigger rejects every `UPDATE` and `DELETE`.
  It has no foreign keys to mutable entities, so deleting a project never rewrites history.
* Audited actions include sign-ins, password and session changes, uploads and refusals,
  recognition jobs, edits, reviews, restores, policy changes, annotations, layout changes,
  ground-truth curation, evaluation runs, exports and downloads, model installations and
  activations, training and publication, invitations, storage-policy changes and retention runs.
* `X-Forwarded-For` is ignored unless `SCRIPTORIUM_TRUST_FORWARDED_FOR=true`, so clients cannot forge
  the addresses recorded in the trail.

## Uploads

Every upload path (documents, model files, ground-truth files) applies these checks before
anything is stored:

1. **Size** is enforced while streaming (`SCRIPTORIUM_MAX_UPLOAD_BYTES`, institution policy;
   2 GB for model files; 25 MB for ground-truth XML).
2. **Type** is detected from the content signature (PNG, JPEG, TIFF, PDF) and must agree with the
   extension. Institutions may restrict the accepted types.
3. **Malware scanning.** With `SCRIPTORIUM_MALWARE_SCANNER=clamd` (the Docker default) the file is
   streamed to the institution's ClamAV daemon (`INSTREAM`). A detection returns HTTP 422
   `malware_detected` with the signature name; nothing is stored and the refusal is audited. If the
   daemon is unreachable, times out or errors, the upload is **refused**, never accepted unscanned
   (HTTP 503 `malware_scanner_unavailable`), and `/api/health/ready` reports the outage.
4. **Parsing** happens only after the scan, with a decompression-bomb guard, an explicit pixel
   limit and a page limit. XML is parsed without entity resolution or network access.
5. **Model files** must be `.mlmodel` or `.safetensors`; pickle-based checkpoints are not accepted.
   They are loaded by Kraken on the isolated models worker before use.

## Files and storage

* Objects are content-addressed by SHA-256, written once and atomically, and read-only on disk.
  Path traversal is rejected.
* Originals are stored byte for byte; their SHA-256 is recorded and they can be downloaded for
  verification.
* Page images are served only through HMAC-signed URLs that expire (default one hour), issued to
  users with view permission. Forged or expired signatures return 403.
* Model files are verified against the source checksum at installation and against their SHA-256
  before every load. The platform offers no endpoint to download Zenodo model files.
* Training runs in a separate process with its own working directory. Cancellation is cooperative,
  with a forced stop after 120 seconds.
* The platform never publishes to Zenodo itself. Publication packages are produced only after
  recorded approval by a principal investigator.

## HTTP hardening

| Header | API (`/api/*`) | Web application |
|---|---|---|
| Content-Security-Policy | `default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'` (documentation pages: self-hosted assets only) | `default-src 'self'`; `script-src 'self' 'unsafe-inline'`; `img-src 'self' data: blob:`; `connect-src 'self'`; `object-src 'none'`; `frame-ancestors 'none'` |
| X-Frame-Options | DENY | DENY |
| X-Content-Type-Options | nosniff | nosniff |
| Referrer-Policy | same-origin | same-origin |
| Cross-Origin-Opener-Policy | same-origin | same-origin |
| Strict-Transport-Security | when `SCRIPTORIUM_HSTS_SECONDS > 0` | at the reverse proxy (the bundled Caddyfile sets one year) |
| Cache-Control: no-store | authentication and `/users/me` | — |

* TLS is terminated by the reverse proxy. Production refuses to start with insecure cookies.
* The interactive API documentation (`/api/docs`, `/api/redoc`) is served from vendored,
  checksummed assets. Fonts are self-hosted. The end-to-end tests fail on any request to a third
  party.
* **Known limitation:** the web CSP allows inline scripts, which the Next.js App Router requires
  without a nonce middleware. All other sources are restricted to the platform's own origin.

## Configuration guards

In production the services refuse to start with the development or a short secret key, insecure
cookies, the file mail backend or a wildcard CORS origin. `python -m app.cli security-check` and
`GET /api/v1/admin/security-status` report the security-relevant configuration without disclosing
secrets. See the [configuration reference](configuration.md#production-guards).

## Data sovereignty and privacy

No document, image or transcription is sent to a third-party AI service. Recognition and training
run exclusively on the institution's Kraken workers, and ClamAV runs inside the deployment. The
only outbound connections are to Zenodo, for model metadata and downloads, and to the configured
SMTP server.

## Retention and backups

Institution administrators set per-file limits, accepted types, a quota for originals and the
retention period of export archives. The retention run removes expired export archives and
unreferenced files after a grace period. It never removes referenced research data, the immutable
research record or the audit trail. See the [administrator guide](admin-guide.md#storage-policies-and-retention).

`scripts/backup.sh` produces a consistent, checksummed backup set (database, objects, models), and
`scripts/restore.sh` verifies it before restoring. Encrypted off-site copies are the institution's
responsibility. See [backup and recovery](backup-recovery.md).

## Security review of release 0.1.0

| Check | Result |
|---|---|
| `pip-audit` (176 Python packages) | One finding: lightning 2.6.1, CVE-2026-58659 / GHSA-qqmf-gpg7-g8gw (code execution when loading a crafted checkpoint). Fixed by installing lightning 2.6.6 over Kraken 7.1.1's exact pin (`deploy/Dockerfile.worker`, [installation](installation.md)); the recognition and fine-tuning suites pass with it. Exposure was already limited because uploads never accept Lightning checkpoints |
| `npm audit` (frontend) | No vulnerabilities |
| `bandit -r backend/app` (about 10,000 lines) | No open findings after review. Fixed: MD5 for Zenodo checksum comparison marked `usedforsecurity=False`; assertions used for control flow replaced by explicit errors; silent exception handlers now log. Accepted with justification: the development placeholder secret (refused in production) and the training-runner subprocess (fixed arguments, no shell) |
| `ruff --select S,ASYNC` | Blocking file I/O and socket scanning moved out of async handlers. Remaining: two false-positive "hardcoded password" reports and the reviewed subprocess call |
| Malware scanning | Tested with a real ClamAV 1.5.4 daemon, including detection and fail-closed behaviour |

The reports are kept in [`docs/evidence/phase7/`](evidence/phase7/).

**Testing note.** The ClamAV test daemon (`scripts/clamd-test.sh`) loads
`deploy/clamav/scriptorium-test.ndb`, a one-line signature for the EICAR test string, in addition
to any official signature databases present. This lets the test suite exercise detection without
downloading the official databases. Production deployments use the official signatures, kept
current by freshclam.

---

[← Documentation index](README.md)
