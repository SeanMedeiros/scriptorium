# Concepts

This page explains the ideas the rest of the documentation relies on. If you read only one page
before using SCRIPTORIUM, read this one.

## How work is organised

```
Institution (optional)
└── Project                  members, roles, transcription policy
    └── Collection           e.g. an archival fonds or series
        └── Document         an uploaded file: image(s) or PDF, with metadata
            └── Page         one image
                ├── Segmentation      regions and lines with coordinates
                ├── Recognition       a model's reading of the lines
                └── Transcription     the edited text, with its revisions
```

* **Institutions** group users and projects and keep their data isolated from other institutions.
  They are optional: an independent researcher can own projects without one.
* **Projects** are the unit of collaboration. Membership and roles are set per project.
* **Documents** keep the original upload byte for byte, together with descriptive metadata (Dublin
  Core compatible), the archival reference, languages, dates and provenance.
* **Pages** are images. A PDF yields one page per sheet, rendered at 300 dpi.

## From image to text

```mermaid
flowchart LR
  O[Original upload] --> I[Page image]
  I --> P[Preprocessed derivative<br/>optional]
  P --> S[Segmentation<br/>regions · baselines · polygons]
  S --> R[Recognition<br/>model output per line]
  R --> T[Transcription<br/>revisions by researchers]
  T --> E[Exports]
```

Every arrow creates a new record. Nothing to its left is modified:

* **Preprocessing** (grayscale, contrast, deskew, noise reduction, binarisation) produces a derived
  image that records its recipe and parent. The original is never altered.
* **Segmentation** finds text regions and lines (baselines and polygons) and their reading order.
  A researcher who corrects the layout creates a new segmentation; the previous one remains.
* **Recognition** is one model's reading of one segmentation. It records the model version, Kraken
  version, configuration and date. It is immutable.
* A **transcription** starts from one recognition and accumulates researchers' revisions.

## Text layers

For every line, SCRIPTORIUM keeps these layers apart:

| Layer | What it is | Can change? |
|---|---|---|
| Original HTR output | The model's text, exactly as recognised, with its confidence scores | Never |
| Corrected transcription | The researcher's reading of the source, with editorial markup | Yes, through revisions |
| Normalised text | An optional editorial normalisation (modernised spelling, for example) | Yes, through revisions |
| Expanded abbreviations | A rendering derived from `{abbr\|expansion}` markup | Derived, never stored |
| Notes and comments | Line notes, discussion threads, palaeographic remarks | Yes |

Exports let you choose which layer to publish.

## Revisions

Each save creates a numbered **revision** that stores only the lines it changed, with author, time
and message. Revisions cannot be edited or deleted. Undo and *Restore* create new revisions that
reinstate older text, so history only grows.

Two people editing the same line at once do not overwrite each other: the second save is refused
and both versions are shown so the editor can choose.

Each line has a review status: **unreviewed → corrected → reviewed**. Marking a line reviewed
requires the reviewer permission. Editing a reviewed line returns it to *corrected*.

## Transcription policies

A project's **transcription policy** states the editorial conventions: diplomatic,
semi-diplomatic, graphematic or normalised transcription; the Unicode normalisation of typed text
(kept as typed, NFC or NFD); and how abbreviations, superscripts, ligatures, deletions, additions,
illegible passages and uncertain readings are treated.

The default follows the conventions documented by the model. CATMuS, for example, is graphematic
and NFD, so expansions are not allowed in the corrected layer. Nothing is modernised, normalised or
expanded automatically. Each revision stores a snapshot of the policy in force when it was made.

## Provenance

Every line can be traced back through the chain:

> line version → original recognition → model version (DOI, checksum, licence) and Kraken version
> → segmentation → image (SHA-256, derivation) → uploaded original

The **Provenance** panel in the editor, the JSON export and the TEI header carry this
information, so a published transcription can be cited and reproduced.

![Provenance panel](images/provenance.jpg)
*The provenance panel of a transcription.*

## Models

A **model** corresponds to one Zenodo concept record (all its versions). Each installed file is a
**model version** with its own DOI, checksum, licence and status:

| Status | Meaning |
|---|---|
| available | known from Zenodo, not installed |
| downloading · installing | in progress |
| installed | stored; Kraken load test pending |
| **validated** | loaded by Kraken; usable for recognition |
| incompatible | Kraken cannot load it, or it is not the expected kind of model |
| failed | download, size or checksum error; can be retried |
| update available | Zenodo has a newer version with a different file (reported, never installed automatically) |

The **active version** is the default for new jobs. Administrators choose it explicitly, which is
how versions are pinned and rolled back.

Information about a model comes from two sources, shown separately: **declared by the source**
(the Zenodo record and model card) and **curated by an administrator** (for example the period or
script, with the basis for the claim). Accuracy figures from the source are labelled as reported by
the authors.

## Ground truth and metrics

**Ground truth** is a reference transcription the researcher trusts: imported ALTO/PAGE files or
pages whose lines are all reviewed. It is stored as an immutable snapshot in a dataset, in exactly
one split (train, validation or test).

**CER** (character error rate) and **WER** (word error rate) are the edit distance between a
model's output and the ground truth, divided by the length of the reference. They are computed
only against ground truth, never against another model's output or the model's own confidence.
Details: [Evaluation methodology](evaluation.md).

## Roles

| Role | Scope | Can |
|---|---|---|
| Platform administrator | installation | everything, including model registry and institutions |
| Institution administrator | institution | members, invitations, storage policy, institution report |
| Principal investigator | project | everything in the project, including members and publication approval |
| Researcher | project | upload, run recognition, transcribe, review, export, train models |
| Transcription editor | project | transcribe, export |
| Reviewer | project | review, export |
| Read-only researcher | project | view |

The full permission matrix is in the [administrator guide](admin-guide.md#project-roles).

## Glossary

| Term | Meaning |
|---|---|
| **ALTO** | XML standard for OCR layout and text, maintained by the Library of Congress |
| **Baseline** | The line on which the letters of a text line sit; Kraken segments by baselines |
| **CER / WER** | Character / word error rate against ground truth |
| **Concept DOI** | A Zenodo DOI that always resolves to the latest version of a record |
| **Diplomatic transcription** | Reproduces the source as written, including abbreviations and spelling |
| **Graphematic transcription** | Records distinct graphemes (letter forms) without expanding or normalising |
| **HTR / OCR** | Handwritten text recognition / optical character recognition |
| **hOCR** | HTML-based format for OCR results |
| **IIIF** | International Image Interoperability Framework, for sharing images and annotations |
| **Kraken** | Open-source OCR/HTR engine for historical scripts, used for all recognition |
| **NFC / NFD** | Unicode normalisation forms: composed (`ã` as one code point) or decomposed (`a` + combining tilde) |
| **PAGE** | XML format for page layout and text, from PRImA Research Lab |
| **Polygon** | The outline of a text line on the image, derived from its baseline |
| **TEI** | Text Encoding Initiative, the reference XML vocabulary for scholarly editions |
| **Zenodo** | CERN's open research repository, where models are published with DOIs |

---

[← Documentation index](README.md)
