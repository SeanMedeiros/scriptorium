# Security policy

SCRIPTORIUM is used by archives and research institutions to process documents that may be
restricted or contain personal data. Security reports are taken seriously and handled with
priority.

## Supported versions

| Version | Supported |
|---|---|
| 0.1.x | Yes |

Security fixes are released for the latest minor version.

## Reporting a vulnerability

**Do not open a public issue.** Report privately by e-mail to **scmedeirossouza@gmail.com** with
the subject `SCRIPTORIUM security`.

Please include:

* the affected version or commit;
* a description of the vulnerability and its impact;
* the steps to reproduce it, or a proof of concept;
* any suggested fix or mitigation.

Do not include real archival documents or personal data in the report.

## What to expect

* An acknowledgement within **5 working days**.
* An initial assessment, with severity and next steps, within **15 working days**.
* A fix or mitigation as soon as possible, coordinated with you before public disclosure. We aim
  for disclosure within 90 days of the report.
* Credit in the release notes if you wish.

## Scope

In scope: the code in this repository, its default configuration and the Docker deployment it
defines.

Out of scope: vulnerabilities in third-party dependencies that are already public (please report
them upstream, but tell us if SCRIPTORIUM is affected in a specific way), recognition models
downloaded from Zenodo, and issues that require a compromised administrator account or host.

## Security design

The controls implemented in the platform and the results of the latest security review are
described in [docs/security.md](docs/security.md). Deployment hardening is covered in
[docs/deployment.md](docs/deployment.md).
