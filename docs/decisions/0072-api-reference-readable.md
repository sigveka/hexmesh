# 0072 — The API reference, readable at a glance: short headings, one entry shape, pages by area, figures

- **Status:** accepted (2026-12-09, the user: "yes", to the design
  session's assessment of `API.md`)
- **Date:** 2026-12-09
- **Tasks:** 0231
- **Amends:** [0064](0064-typed-public-api-and-reference.md) (where the
  generated signature goes); [0070](0070-docs-visual-first-reader-grouping.md)
  (its rule extends to the API pages)
- **Relates to:** [0053](0053-api-hardening-before-freeze.md) (the 1.0
  promise, unchanged)

## Context

The user: some of the API reference is good, "especially the figure at
the top", and some "more challenging for a human to understand at a
glance".  The design session's reading (2026-12-09):

| Finding | Evidence |
|---|---|
| Headings are whole signatures (decision 0064) | `Tee`'s has 21 parameters on one line; on the site it is the *On this page* entry, and its anchor is about 700 characters |
| One page for every reader | 2 600 lines: building (~1 200), quality and I/O (~400), studies (145), errors (406), agent and CLI (~340) |
| No index after the figure | only the page outline |
| Entries are bullet prose, rarely tables | `Tee`: 240 lines, no parameter table; `Assembly`'s `axial_cell` row is 100 words |
| Numbers inside sentences | the lateral limits ("0.20 at 90°, 0.29 at 60°, …") |
| Records and history in the text | 98 inline decision, task and RESEARCH citations; "exactly as before" |
| One figure | no fitting shows its shape, ports or `roll`/`angle`/`offset` |

## Decision

1. **Short headings; the signature below.**
   - An entry's heading is its name: `### Tee`, `### Assembly.add`.
   - The signature, still generated from the code by
     `tools/api_headings.py`, goes in a `python` block right under it,
     one parameter per line.  The tool's `--check` and its test check
     the blocks instead of the headings.  Decision 0064's guarantee
     (every parameter's type and default, from the code) holds.
   - Anchors become short (`#tee`).
2. **One shape for every entry**, in this order:
   1. one line: what it is;
   2. a figure, where geometry is the point (point 5);
   3. the signature block;
   4. a minimal example;
   5. **Parameters:** a table of name, type, default, and meaning in
      one line;
   6. **Returns**, and **Raises** as a table of error codes and when;
   7. **Limits**, as a table where there are numbers;
   8. **Details:** the rest, folded (`<details>`) where it is long;
   9. **Background:** decision, task and RESEARCH links, one line.
   - Wording that tells history ("as before", "unchanged since") goes;
     the CHANGELOG has it.
3. **Pages by area.**
   - `API.md` stays the entry point: the figure, then an index table of
     every public name with one line and its page.
   - Pages under `docs/api/`: building a network (Session, Assembly,
     Interface, Frame, equipment), cross-sections, fittings, meshing and
     quality, readers and interchange, studies, errors and codes, agent
     and CLI.  Units and types where they fit best (say where).
   - Every old anchor of `API.md` still lands: hidden anchors in
     `API.md` that point on (decision 0070's GUIDE form), and the
     site's link check passes.  The 24 links into `API.md#…` from other
     pages, and `docs/gallery/build.py`'s, are updated to the new pages.
   - The site's sidebar shows the API pages as a group under *Use*.
4. **Decision 0070's rule applies to the API pages:** figures, tables,
   short paragraphs, checked by the form test.  An entry's *Details*
   is exempt from the paragraph limit, but not from tables where there
   are numbers.
5. **Figures for the geometric entries,** each drawn by a script (as
   0219's cross-section), with alt text:
   - `Tee`: the run and branch ports, and what `roll`, `angle` and
     `offset` do;
   - `Bend`, `Elbow`, `MiterBend`: `radius`, `angle`, `roll`;
   - `Wye`: the ports and `angle`;
   - `Reducer`, `Transition`: the profile and the outlet;
   - `PipeSpec`: reuse 0219's annotated cross-section;
   - the gallery's thumbnail where one fits.

## Consequences

- **Task 0231.**  Large; one commit per page.
- **`docs/api-1.0.json` and the promise are unchanged.**  Its inventory
  test, `test_api_headings.py` and the docs tests change to read the
  pages and the signature blocks.
- **The docs tier** (decision 0071): `docs/api/*.md` are user pages, so
  `tools/ci_changes.py`'s list gains them.
- **Agents** (decision 0019): short anchors and parameter tables are
  easier to cite and parse; `hexmesh describe` and the manifest are
  unaffected.
- **Future expansions** (0018, 0021, 0030, 0035): new public names land
  in the right page in the same shape; no constraint.

## Verified vs. assumed

- **Verified:** the table in *Context* (the tree and the live site,
  2026-12-09); `tools/api_headings.py` rewrites level-3 signature
  headings today.
- **Assumed:** that Essens renders `<details>` in Markdown (task 0172
  found `<details>` in a task gave `HtmlNotRead` on 0.1.5).  Task 0231
  checks on 0.1.6.  If it still doesn't, *Details* is a plain
  subsection.
