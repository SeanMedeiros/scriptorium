# Getting started

This walkthrough takes you from an empty installation to a corrected page exported as TEI. It
takes about fifteen minutes, most of it spent waiting for the model download.

You need a running instance. To run one on your own computer, use either the
[Docker Compose deployment](deployment.md) or the [native installation](installation.md).

## 1. Create the administrator account

Open the web application (<http://localhost:3000> for a local installation) and choose
**Register**. **The first account becomes the platform administrator.** After that, depending on
the configuration, people either register themselves or are invited by an administrator
(*Administration → Users → Invite user*).

## 2. Install a recognition model

Recognition models are not bundled. You install them from Zenodo, where their authors publish them.

1. Go to *Models → Install from Zenodo*.
2. Pick **TraPrInq** from the recommended catalogue for Portuguese handwriting of the 16th–19th
   centuries, or **CATMuS Medieval** for medieval manuscripts. You can also paste any DOI.
3. Read the preview: authors, licence, files and checksums, the accuracy the authors report, and
   the transcription conventions.
4. Tick the licence confirmation and choose **Download and install**.

The model is downloaded, its checksum compared with the Zenodo record, and Kraken loads it as a
test. It becomes usable when its status reads **validated**. TraPrInq is about 150 MB.

![Installation log of a model](images/model-installation.jpg)

Kraken's default baseline segmenter is registered automatically when the worker starts.

## 3. Create a project and a collection

1. *Projects → New project.* Give it a title. If you belong to an institution, choose it;
   independent researchers can leave this empty.
2. Inside the project, *Collections → New collection*, for example one per archival fonds or
   series.

Projects carry the transcription policy (see [Concepts](concepts.md#transcription-policies)) and
their members' roles.

## 4. Upload documents

In the collection, choose **Upload documents** and add images (PNG, JPEG, TIFF) or PDFs. You can
record metadata now or later: title, archival reference, languages, dates, provenance and notes.

PDF pages are extracted as 300 dpi images. The original file is stored unchanged and can be
downloaded at any time. When the document shows **Ready**, its pages are available.

## 5. Run recognition

Open the document and choose **Run recognition**:

* **Processing:** segmentation and recognition, or segmentation only.
* **Models:** the segmentation model (Kraken default) and the recognition model you installed. A
  recommendation based on the document's language and period is shown; you can override it.
* **Preprocessing (optional):** grayscale, contrast enhancement, deskew, noise reduction,
  binarisation. They apply to a derived image; the original is never modified.
* **Pages:** all pages or a selection.

Each page becomes a job. The project's **Jobs** tab shows its progress; failed jobs show the error
and can be retried. On a CPU, expect roughly 30–40 seconds per page.

## 6. Open the transcription workspace

On a recognised page, choose **Open in editor**. The image with line polygons is on the left and the
recognised lines are on the right. Click a line on either side to select it on both.

![Transcription workspace](images/workspace.jpg)

Revision 1 is the model output exactly as recognised. It is kept permanently and remains visible
under each line as *Original HTR output*.

## 7. Correct the text

Type directly in a line. Changes are saved automatically after a short pause, and each save
becomes a numbered revision. Use the toolbar or the markup syntax to record editorial decisions:

| You type | Meaning |
|---|---|
| `{?text?}` | uncertain reading |
| `{illeg:5}` | illegible, about five characters |
| `{+text+}` | editorial addition |
| `{-text-}` | deleted in the source |
| `{q̃|que}` | abbreviation and its expansion |
| `{^text^}` | superscript or interlinear |

Mark each line **corrected** or, if you hold the reviewer role, **reviewed**. Keyboard:
`Enter`/`↓` next line, `Shift+Enter`/`↑` previous line, `Ctrl+Z` undo, `Ctrl+Shift+Z` redo.

## 8. Check the history and provenance

* **History** lists every revision. Open any of them read-only and compare it with the current
  text.
* **Provenance** shows everything needed to cite and reproduce the transcription: image checksum,
  segmentation, model, DOI, licence and checksum, Kraken version, processing configuration,
  contributors and policy.

## 9. Export

Choose **Export** in the editor, pick a format (TEI, PAGE, ALTO, hOCR, TXT, JSON, DOCX or PDF) and
the text layer (original HTR output, corrected, normalised). XML formats are validated against
their official schemas before download, and the result is shown.

For whole documents or collections, use the project's **Exports** tab. It produces a ZIP with a
`manifest.json` listing checksums, validation results and the text source of every page.

## 10. Measure accuracy (optional)

To know how well a model performs on *your* documents, create a ground-truth dataset under
*Project → Evaluation*. Import ALTO/PAGE transcriptions or use pages whose lines are all reviewed,
then **Evaluate models**. CER and WER are computed only against this ground truth. See the
[evaluation methodology](evaluation.md).

## Next steps

* [Researcher guide](researcher-guide.md): every feature of the workspace, comparison and training.
* [Concepts](concepts.md): how layers, revisions and provenance fit together.
* [Administrator guide](admin-guide.md): invitations, roles, storage policies and audit.

---

[← Documentation index](README.md)
