## Summary

<!-- What does this change do, and why? Link the related issue: Closes #… -->

## Type of change

- [ ] Bug fix
- [ ] New feature
- [ ] Documentation
- [ ] Refactoring or maintenance

## Checklist

- [ ] Tests added or updated; `scripts/test-all.sh` (or the relevant suites) passes
- [ ] Recognition tests use real Kraken and models; fixture-only tests are marked `fixture_only`
- [ ] No research record is overwritten (immutable tables, original recognition output)
- [ ] Permissions checked through `app/core/permissions.py`; relevant actions audited
- [ ] Schema changes include an Alembic migration
- [ ] New interface strings translated into English, Portuguese and French
- [ ] Documentation updated (`docs/`, `CHANGELOG.md`)
- [ ] No documents or transcriptions are sent to external services
