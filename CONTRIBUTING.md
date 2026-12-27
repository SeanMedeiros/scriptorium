# Contributing to SCRIPTORIUM

Thank you for your interest in SCRIPTORIUM. Contributions from historians, archivists, librarians,
digital humanists and developers are all welcome: bug reports, documentation, translations,
model suggestions, evaluation data and code.

By participating you agree to follow the [Code of Conduct](CODE_OF_CONDUCT.md).

## Ways to contribute

* **Report a bug.** Open an [issue](https://github.com/SeanMedeiros/scriptorium/issues/new/choose)
  with the steps to reproduce it, what you expected, what happened, and the `request_id` shown in
  the error message if there is one. Never attach documents you are not allowed to share.
* **Suggest a feature.** Describe the research task you are trying to accomplish, not only the
  feature. That helps find the right design.
* **Suggest a model.** Open an issue with the Zenodo DOI of a Kraken-compatible model and the
  material it was trained on. Models are installed at run time, so no code change is usually
  needed, but documented models can be added to the recommended catalogue.
* **Improve the documentation or translations.** The interface is available in English, Portuguese
  and French; corrections and new languages are welcome.
* **Contribute code.** See below.

For security vulnerabilities, do **not** open a public issue. Follow [SECURITY.md](SECURITY.md).

## Contributing code

1. For anything beyond a small fix, open an issue first to agree on the approach.
2. Fork the repository and create a branch from `main` (`fix/…`, `feat/…`, `docs/…`).
3. Set up the development environment and run the tests as described in the
   [development guide](docs/development.md).
4. Make your change, with tests and documentation in the same pull request.
5. Run `scripts/test-all.sh`, or at least the suites your change touches.
6. Open a pull request and fill in the template.

### What reviewers look for

The platform is used to produce research records, so a few rules are stricter than in most
projects:

* **No simulated functionality.** Do not add buttons, figures or results that are not backed by
  real processing and stored data.
* **No overwriting.** Originals, recognition outputs, revisions, ground truth and evaluation results
  are immutable. Record change by adding rows.
* **No invented metadata or metrics.** Model information comes from its source record or is
  labelled as curated. CER and WER are computed only against ground truth.
* **Provenance.** Anything that produces or changes text must record who, when, with which model
  and with which configuration.
* **Privacy.** Do not add calls to external services that would receive documents or
  transcriptions.
* **Tests that tell the truth.** Recognition tests use real Kraken and real models. Fixture-based
  tests are marked `fixture_only` and are not described as HTR tests.
* **Permissions and audit.** New endpoints check permissions through `app/core/permissions.py` and
  write an audit record for research- or security-relevant actions.
* **Translations.** New interface strings exist in all three languages.
* **Migrations.** Schema changes come with an Alembic migration.

### Commit messages

Use the imperative mood and explain why in the body when it is not obvious:

```
Add hOCR word boxes to the export

Kraken provides character cuts, so word boundaries can be derived without a
second pass. Readers such as hocrjs need word-level boxes.
```

## Licence of contributions

SCRIPTORIUM is licensed under the [Apache License 2.0](LICENSE). By submitting a contribution you
agree that it is licensed under the same terms (section 5 of the licence), and you confirm that you
have the right to submit it. Third-party material must keep its own licence and be listed in
[NOTICE](NOTICE).

If you use an AI coding assistant, you remain responsible for the contribution: review and test
it as you would your own code.

## Questions

Open a [discussion or issue](https://github.com/SeanMedeiros/scriptorium/issues), or write to the
maintainer, Sean Carlos Medeiros Souza (scmedeirossouza@gmail.com).
