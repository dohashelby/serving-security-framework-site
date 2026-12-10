# English version

The site is served in two languages:
- `ko/` holds the Korean original.
- `en/` holds the English version, built from `ko/` with the files in this folder.

Translations are written by hand, never by a machine-translation library. They are stored as
units in `tm.en.json`, which maps each Korean unit to its English unit. `i18n.py` finds the units
and puts translations back without touching markup, ids or links.

## What a unit is

A unit is the inner HTML of one text block (`p`, `li`, `td`, `h2`, `summary`, ...), or one plain
string from the reader data (a lifecycle question, for example). Inline tags inside a unit
(`a`, `strong`, `code`, `mark`, ...) stay in the unit and may move to fit English word order. Every
tag and attribute must survive unchanged. The only exception is the text of `alt`, `title`,
`aria-label` and `placeholder` values, which are translated.

## Translation rules

Terminology:
- Use `glossary.tsv`.
- Keep ids, code, commands, file names, URLs, option names and product names as they are. This
  covers CHK-REQ-001, SC-01-02, q-1-1-1-1, vLLM, SGLang, LoRA, KV cache, GPU, TP/PP/DP/EP and
  Kubernetes.
- Write `부록 B` as `Appendix B`, with the same letter. The site renumbers appendix letters while it
  runs, so never renumber them yourself.
- Write `N장` as `Chapter N` and `N.M` sections as `Section N.M`.

Modal verbs:
- `~해야 한다` becomes "must", and `~하지 않아야 한다` becomes "must not".
- `~할 수 있다` becomes "can" or "may". A recommendation becomes "should".

Procedures and statements:
- Procedural sentences ending in `~한다` or `~확인한다` become imperatives ("Verify that ...",
  "Record ..."). Descriptions stay in the present tense.
- Check questions (`~했는가?`) become yes/no questions: "Are the deployment configuration and
  request paths documented?"

Style:
- Use US English and sentence case for headings.
- Keep digits as digits.
- Write `A·B` as "A and B" or "A or B", whichever the sentence means.
- Leave no Korean in the English text. Where a Korean name matters (a law, a certification), put
  the English name first and the Korean in parentheses.

## Progress

Phase 1 is done:
- the UI
- the landing page and Chapters 1 to 6
- Appendices C and E
- the lifecycle checks data

Phase 2 is done:
- the detailed checks (`06_보안점검표와_보완방법.md`) and the reference procedures
  (`참고자료/생명주기별_점검연결.md`)
- the setup and run reference and the guide data (`readerGuideWorkflows`, `readerCommonReferences`,
  `readerGuideFieldRoles`, `readerPractical*`, `readerProfileFindings`)
- the "Applies to" text of every check, and the alt text of the figures
- the seven figures, redrawn in English in `assets/en/` (see `figures/README.md`)

All page titles are also translated, so the sidebar reads in one language.

Still in Korean:
- phase 3: Appendices A, B and D, and the threat map. Pages in this group show a notice.
- the scenario titles, cards and tags that check pages take from Appendix B. These are part of
  phase 3.

To add a phase:
1. Add the documents and data keys to `SCOPE_PAGES` and `SCOPE_DATA` in `build_en.py`.
2. Extract their units with `i18n.units()` / `i18n.walk_strings()`.
3. Translate the units by hand and check them with `check_batch.py`.
4. When batches were translated in parallel, run `harmonize.py WORK`. It makes recurring labels
   read the same, such as status badges, "Normal behavior:" and requirement names in links.
5. Merge them with `merge.py`.
6. Build.

Some reader code finds content by its Korean wording; `CODE_PATCHES` in `build_en.py` lists those
places. Examples are the headings and table labels in the detailed checks, and the phrases
highlighted by `readerMarkImportant`. When a document joins the scope, give those comparisons the
English wording as well:
- `pinned.tsv` lists the English wording such code expects. `check_batch.py` enforces it.
- A pinned sentence start takes precedence over the engine-name rule.
- A `<summary>` that starts with an engine name (vLLM, SGLang) must start with it in English too.
  The reader shows those sections only for the selected engine.

To verify, render every route in `ko/` and `en/` and compare the markup (tags, classes, ids, links
and `data-check-id`). Block structure must match in order. Inline tags only have to match as a
multiset, because English word order can move them within a sentence. Ignore
`mark.reader-marker`; the highlighted phrases differ between languages.

At the end of phase 2, all 149 routes matched.

## Building

`build_en.py` reads `ko/index.html` and `ko/위협지도_탐색.html` and writes the `en/` files. Units
that have no translation yet stay in Korean, and the page then shows a notice that the section is
not translated yet.

The build stops with an error if markup, ids or links differ from the Korean source anywhere,
except in translated text.
