# What's inside the Edition Example

The Edition Example contains small, self-contained samples for the features of [Edirom Online](https://github.com/Edirom/Edirom-Online). Use this overview to find a sample for the feature you need, look at its markup and adapt it for your own edition.

**How to read the tables**

- **File**: path in this repository (all data files are in [`content/`](content)).
- **Open in Edirom**: path in the navigator on the right. Navigator entries are shown in English by default (`application_language` is `en`, see [Edition setup](#edition-setup)); add `&lang=de` to the URL for German. The edition has three works; switch between them with the work menu in the top bar.
- **Key markup**: the elements and attributes that make the feature work in Edirom Online.

Some samples contain changes made only for testing. These are marked in the files themselves (e.g. in the `teiHeader`).

**Contents**

1. [Edition setup](#edition-setup)
2. [Sources and facsimiles](#sources-and-facsimiles)
3. [Music rendering (Verovio)](#music-rendering-verovio)
4. [Annotations](#annotations)
5. [Texts (TEI and HTML)](#texts-tei-and-html)
6. [Audio and 3D](#audio-and-3d)
7. [Tools in this repository](#tools-in-this-repository)
8. [Known limitations](#known-limitations)

## Edition setup

| Sample | File | Open in Edirom | Key markup |
|---|---|---|---|
| Edition file with three works | [`content/ediromEditions/edirom_edition_example.xml`](content/ediromEditions/edirom_edition_example.xml) | work menu in the top bar: "Trüber Abschied", "Faust: No. 1 …" and "Clarinet Quintet op. 34: 2. Fantasia" | one `edirom:work` per work, each with its own `navigatorDefinition` |
| Navigator with categories and items | same file | navigator on the right | `navigatorCategory` / `navigatorItem/@targets`, names per language in `names/name[@xml:lang]`; a window size can be appended to a target, e.g. `…work.xml[width:900]` |
| Concordance navigator | same file, `concordance name="concMain"` | button ⇄ "Open concordance navigator" in the bottom bar, or tab "Concordance" next to the navigator → "Main Concordance" | `concordance/groups/group/connections/connection/@plist` lists the corresponding measures of Neuedition, Autograph and Erstdruck |
| Language-dependent concordance | same file, concordance "Bandkonkordanz / Book concordance" | concordance navigator → "Book concordance"; only the edition matching the UI language is shown (switch with `&lang=de` / `&lang=en`) | one `group[@xml:lang]` per language; `connection/@sameAs` gives a page the same ID in both languages; an empty `@plist` marks a page that does not exist in one language (page 4 in English); see the comment in the edition file |
| Preferences | [`prefs.xml`](prefs.xml), linked via `edirom:preferences/@xlink:href` in the edition file | – | e.g. `application_language`, `annotation_layout`, `image_server` (`openseadragon`); with an empty `image_prefix`, image targets are full IIIF URLs |
| Edition-specific language files | [`content/locale/edition-lang-de.xml`](content/locale/edition-lang-de.xml), [`content/locale/edition-lang-en.xml`](content/locale/edition-lang-en.xml) | label "Custom classification" in the annotation list of "Trüber Abschied" | `edirom:language/@xlink:href` in the edition file; `langFile/entries/entry[@key][@value]` add or override labels, e.g. for a taxonomy ID |
| Citation metadata | [`CITATION.cff`](CITATION.cff) | About window | [Citation File Format](https://citation-file-format.github.io/) in the repository root |

## Sources and facsimiles

| Sample | File | Open in Edirom | Key markup |
|---|---|---|---|
| Manuscript with measure zones | [`content/sources/edirom_source_47dde5ab-….xml`](content/sources/edirom_source_47dde5ab-b8ff-4004-bfde-b65ea5a9a15e.xml) | Trüber Abschied → Sources → Autograph (Ms) | `facsimile/surface/graphic` with IIIF URL (BLB Karlsruhe) and `@width`/`@height`; `zone` per measure, `measure/@facs` points to the zone; upbeat as `measure[@type='upbeat']` |
| SVG overlays (writing layers) | same file | Trüber Abschied → Sources → Autograph (Ms) → menu "Layers…": "Blue pencil additions" (page 1), "Red ink additions" (page 2) | `annot[@type='overlay']/@plist` points to an `svg:svg` inside the `surface`; the SVG needs the image size as `@width`/`@height` and a matching `@viewBox` (percentages are not displayed); one `mei:title` per overlay is the menu label; the paths were traced automatically by colour |
| Printed score | [`content/sources/edirom_source_2b2b26e5-….xml`](content/sources/edirom_source_2b2b26e5-c85d-4edd-8806-fe126ce390a2.xml) | Trüber Abschied → Sources → First edition (Pr) | `score` with `scoreDef/staffGrp`, each staff group linked to a `perfRes` ("Singstimme", "Klavier") via `@decls`; one zone per measure. For parts, see the next row |
| Print with parts only (one page per part) | [`content/sources/edirom_source_b724dcbf-….xml`](content/sources/edirom_source_b724dcbf-ec60-46b5-a8cd-1f88dcc8d7f1.xml), work file [`content/works/edirom_work_e5a21a60-….xml`](content/works/edirom_work_e5a21a60-5cce-43db-976d-33bc0c35f17d.xml) | Clarinet Quintet → Sources → First edition I, parts (ED₁); switch to the measure view with the second button at the bottom left of the source window | no `score`, only `mdiv/parts/part` with `staffDef/@decls` pointing to a `perfRes`; multi-measure rests as one `measure` with `multiRest/@num` (e.g. clarinet m. 1–4); images are full IIIF URLs on an external server (the `/` in the image ID is encoded as `%2F`). Excerpt from the [Weber Clarinet Quintet edition](https://git.uni-paderborn.de/wega/klarinettenquintett-edirom) (CC BY 4.0), images from the Weber-Gesamtausgabe server |
| Source description from a TEI file | [`content/texts/quellenbeschreibung-autograph.xml`](content/texts/quellenbeschreibung-autograph.xml), [`content/texts/quellenbeschreibung-erstdruck.xml`](content/texts/quellenbeschreibung-erstdruck.xml) | in a source window: View → Source description (and its XML) | `mei:annot[@type='descLink']/@plist` in the source file points to the TEI file; the description is not part of the MEI file |
| Overview of all sources | [`content/texts/quellenbeschreibung-in-tei.xml`](content/texts/quellenbeschreibung-in-tei.xml) | Trüber Abschied → Introduction → Overview of sources | TEI text with links (`ref/@target`) to the sources |
| METS/MODS export of a source | [`mets-mods/mets_edirom_source_47dde5ab.xml`](mets-mods/mets_edirom_source_47dde5ab.xml) (Autograph), [`mets-mods/mets_edirom_source_2b2b26e5.xml`](mets-mods/mets_edirom_source_2b2b26e5.xml) (First edition) | not in Edirom Online; open in the [DFG-Viewer](https://dfg-viewer.de/show?tx_dlf%5Bid%5D=https%3A%2F%2Fraw.githubusercontent.com%2FEdirom%2FEditionExample%2Fdevelop%2Fmets-mods%2Fmets_edirom_source_47dde5ab.xml) (Autograph) or [DFG-Viewer](https://dfg-viewer.de/show?tx_dlf%5Bid%5D=https%3A%2F%2Fraw.githubusercontent.com%2FEdirom%2FEditionExample%2Fdevelop%2Fmets-mods%2Fmets_edirom_source_2b2b26e5.xml) (First edition) | generated from the source MEI with `ant mets` (see [Tools](#tools-in-this-repository)); MODS metadata from the source and its work file, one page per `surface`, one measure per `measure` with its zone. To open another METS file, append its URL-encoded raw URL to `https://dfg-viewer.de/show?tx_dlf[id]=` |

## Music rendering (Verovio)

| Sample | File | Open in Edirom | Key markup |
|---|---|---|---|
| Edited score of a song | [`content/editions/edirom_edition_7bade454-….xml`](content/editions/edirom_edition_7bade454-c1b2-499f-8100-7b3e369e2d65.xml) | Trüber Abschied → Edition → New edition (Ed) | MEI file with `body//measure` and `note` → rendering view; its measures are part of the concordance |
| Larger score (Open Faust No. 1) | [`content/editions/open_faust_edition_score_no1.xml`](content/editions/open_faust_edition_score_no1.xml) | Faust → Edition → Score (No. 1) | 113 measures for choirs, speaker and organ, from the [Open Faust](https://open-faust.zenmem.de/) edition (CC BY 4.0) |

## Annotations

| Sample | File | Open in Edirom | Key markup |
|---|---|---|---|
| Annotations in the work file | [`content/works/edirom_work_291f7ad8-….xml`](content/works/edirom_work_291f7ad8-9bb8-45eb-9186-801dec2f80d9.xml) | Trüber Abschied → Work → Critical remarks (list and single view); icons in the source windows | `notesStmt/annot[@type='criticalCommentary']/annot[@type='editorialComment']`; `@plist` lists the measures (or text passages) the annotation refers to |
| Categories and priorities as taxonomy | same file, `encodingDesc/classDecls` | columns "Category" and "Priority", menu "Annotations" in source windows | `mei:taxonomy`/`mei:category`; `annot/@class` references categories, e.g. `#ediromAnnotPrio2 #annotation.category.pausensetzung` – see [MEI taxonomies support](https://github.com/Edirom/Edirom-Online/blob/develop/docs/mei-taxonomies-support.md) |
| Custom taxonomy | same file, category `customAnnotation` (annotations 1 and 10) | additional column, single-view field and filter menu "Custom classification" | additional taxonomy group; its label comes from the edition-specific language files |
| Links in annotation texts | same file, annotation 12 "References in annotations (mei:ref)" | Critical remarks → annotation 12 | `mei:ref/@target` to a whole source, a measure, a measure with `[useExisting=true]`, a TEI note, an external URL; `ref` without `@target` is not a link |
| Annotations in a TEI text | same file, annotations 10 and 11 → [`content/texts/tei-test.xml`](content/texts/tei-test.xml) | Trüber Abschied → Introduction → TEI test file, show annotations (button at the bottom right) | `@plist` points to a `tei:note` (empty placeholder or wrapping text) |
| Annotation in a libretto | [`content/works/edirom_work_c98b4b55-….xml`](content/works/edirom_work_c98b4b55-827e-413b-8572-4bd39dc6711d.xml) → [`content/texts/libretto-test.xml`](content/texts/libretto-test.xml) | Faust → Edition → Libretto (excerpt), show annotations; Faust → Work → Critical remarks | `@plist` points to the empty `tei:note` after a verse line |

## Texts (TEI and HTML)

| Sample | File | Open in Edirom | Key markup |
|---|---|---|---|
| Styling and GUI terms | [`content/texts/tei-test.xml`](content/texts/tei-test.xml) | Trüber Abschied → Introduction → TEI test file | `@style` and `@rendition` (with `tagsDecl/rendition`); `term[@type='ediromGui'][@key]` shows an Edirom label in the current language; `note[@type='commentary']` |
| Text with facsimile | [`content/texts/text-facsimile-test.xml`](content/texts/text-facsimile-test.xml) | Trüber Abschied → Edition → Libretto edition (TEI with facsimile) | `tei:facsimile/surface/graphic` (IIIF) and `pb/@facs` → text-facsimile split view; `pb[@rend='none']` avoids an image in the text |
| Libretto (drama) | [`content/texts/libretto-test.xml`](content/texts/libretto-test.xml) | Faust → Edition → Libretto (excerpt); menu "Go to…" | `div[@type='act']//div[@type='scene']` and `milestone[@unit='number']` → "Go to…" menu; `sp`/`speaker`/`stage`, verse lines `l`, split verses `l/@part`; `ref/@target` to the score; excerpt from [Open Faust](https://open-faust.zenmem.de/) (CC BY 4.0) |
| HTML text | [`content/texts/vorwort.html`](content/texts/vorwort.html) | Trüber Abschied → Introduction → preface | HTML file → shown in a frame |
| Start text | [`content/startwindow.xml`](content/startwindow.xml) | Trüber Abschied → Introduction → Read me! | TEI text |

## Audio and 3D

| Sample | File | Open in Edirom | Key markup |
|---|---|---|---|
| Recordings | [`content/recordings/edirom_recording_1.xml`](content/recordings/edirom_recording_1.xml) | Trüber Abschied → Recordings → Chord Samples | `performance/recording/avFile/@target` with `@mimetype` (MP3 and Ogg files from Wikimedia Commons) → audio view |
| 3D models | [`content/3d-files/`](content/3d-files) | Trüber Abschied → 3D Files | X3D files → 3D view |

## Tools in this repository

| Tool | Purpose |
|---|---|
| [`Dockerfile`](Dockerfile) | Edirom Online with the Edition Example in one container, see [README](README.md#starting-in-edirom-online) |
| [`build.xml`](build.xml) | builds the XAR package with Apache Ant (`ant xar`), see [README](README.md#build-edition-example-xar-package) |
| `ant mets` (in [`build.xml`](build.xml)) | updates the METS/MODS files in [`mets-mods/`](mets-mods) after a source has changed (commit the result). Downloads Saxon-HE and the stylesheet [`edirom.mei2metsmods.xsl`](https://github.com/Edirom/data-configuration/blob/dev/scripts/edirom.mei2metsmods.xsl) from data-configuration into `build-tools/` on first use; not needed for the XAR |
| [`.existdb.json.sample`](.existdb.json.sample) | template for syncing the data with a running eXist-db from VS Code, see [Data creation workflow](https://github.com/Edirom/Edirom-Online/blob/develop/docs/data-creation-workflow.md) |
| [`scaleZones.xql`](scaleZones.xql) | helper query that rescales the measure zones of a source by fixed factors (source and factors are set in the query) |

## Known limitations

- Annotations stored in the work file are not shown in the Verovio rendering: https://github.com/Edirom/EditionExample/issues/28
- Measure view of the Clarinet Quintet parts: a measure inside a multi-measure rest (e.g. m. 2) is not shown for the parts that rest (clarinet, viola): https://github.com/Edirom/Edirom-Online-Frontend/issues/95, fix in progress in https://github.com/Edirom/Edirom-Online-Backend/pull/223

## Adding a sample

When you add a sample to the Edition Example, please add a row to the matching table above in the same pull request.
