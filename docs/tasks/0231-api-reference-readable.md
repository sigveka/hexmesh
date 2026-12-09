# 0231 — The API reference, readable at a glance: short headings, one entry shape, pages by area, figures

- **Status:** ready (after 0224 and 0230, which change the site it renders in)
- **Decision:** [0072](../decisions/0072-api-reference-readable.md)
- **Depends on:** 0224 (Essens 0.1.6: `<details>`), 0230 (the TOC)

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  The user finds most of `API.md` hard to take in at a glance;
the top figure works.  Decision 0072's *Context* has the findings:
signature headings, one 2 600-line page, prose entries, numbers in
sentences, records in the text, one figure.

**Where.**  `API.md`, new `docs/api/*.md`, `tools/api_headings.py`,
`tests/project/test_api_headings.py`, the API inventory test,
`tests/project/test_docs_form.py`, `docs/site.py` (`GROUPS`, `ORDER`),
`tools/ci_changes.py` (user pages), `docs/gallery/build.py`, pages that
link `API.md#…`, figure scripts.

**Do.**  One commit per step, the site and tests passing after each.
1. **Measure first:** per section, its lines, inline record citations,
   and paragraphs over decision 0070's limit.  Table under *Agent
   notes*.
2. **The tool:** `tools/api_headings.py` writes short headings and the
   signature block under each, one parameter per line; `--check` and
   the test read the blocks.  Run it on today's `API.md` first, in one
   commit, so the change is reviewable on its own.
3. **The split:** `API.md` becomes the figure plus an index table (every
   public name, one line, its page).  Move the sections to the pages of
   decision 0072 point 3, unchanged in text.
   - Hidden anchors in `API.md` for every old heading, pointing on; the
     link check proves each lands.
   - Update the 24 inbound `API.md#…` links and the gallery's.
   - The sidebar: an *API* group under *Use*, in reading order.
   - `tools/ci_changes.py`: `docs/api/*.md` are user pages.
4. **The entry shape,** page by page (decision 0072 point 2):
   parameter tables, *Returns* and *Raises*, *Limits* tables, *Details*,
   *Background*.  Meaning unchanged; no new claims.  Check whether
   Essens 0.1.6 renders `<details>` from Markdown; if not, use a plain
   subsection and say so.
5. **The figures** (point 5): scripts beside the gallery's, alt text,
   readable in light and dark.  Reuse 0219's cross-section and gallery
   thumbnails where they fit.
6. **The form test** covers `docs/api/*.md`, *Details* exempt from the
   paragraph limit.

**Accept.**
- No heading in the API pages is longer than its name; every signature
  block matches the code (`--check`).
- `API.md` is the figure and the index; every old anchor lands.
- Every entry has a parameter table; numbers are in tables; no inline
  record citation outside *Background*.
- The inventory (`docs/api-1.0.json`) is unchanged.
- *Outcome*: step 1's table before and after; the figures and their
  scripts; screenshots of the Tee entry, light and dark.

**Out of scope.**  Changing the API; docstrings (task 0188's area);
`hexmesh describe` output.

## Agent notes

## Questions for design

## Outcome
