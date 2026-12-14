# 0244 — The gallery before 1.0: what each case found, its flow, the code behind each example, a clean footer

- **Status:** ready (before 1.0; after 0243, or beside it: different files)
- **Decision:** [0080](../decisions/0080-user-guide-before-1-0-promise-one-way-in.md)
  (extended 2026-12-14 to the gallery)
- **Depends on:** none.  Coordinate with [0240](0240-dark-pictures.md)
  (dark pictures), which touches the same render step: if 0240 is in
  progress, leave image rendering to it.
- **Blocks:** [0236](0236-releases-0-9-and-1-0.md) part B.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  The design session's review of the gallery (2026-12-14,
decision 0080's *Extension*) found the range and the numbers strong.
The Validation page says nothing in words about what a case found and
shows no flow, though five cases have a flow picture.  No example shows
or links its code, though the README promises it.  The footer is a
month old and says "uncommitted changes".

**Where.**  `docs/gallery/build.py` (the pages, the README's generated
blocks, the footer), `validation/tools/sheet.py` (the flow pictures:
`img/flow_*.png`), `validation/*/case.json` (`headline`, the notes),
`docs/GALLERY.md` and `docs/gallery/*.md` (generated: never by hand),
`docs/RELEASING.md` §5 (the gallery at a release), `tests/project/test_gallery.py`.

**Do.**
1. **What each case found.**  In each case's entry on the Validation
   page, a **Result:** line right under the status, from the case's
   `headline` (the same text as the README's *Result* column, so they
   can't differ).  The export checks get theirs the same way.
2. **Its flow.**  Where a case has `img/flow_*.png` (today: stenosis,
   helical_pipe, square_bend, turbulent_bend, junction_loss), show it
   first in the entry, before the mesh picture and the convergence
   figure, with its caption.  Pick the level the sheet uses.
3. **Alt text** on every image the Validation page writes (37 have
   none): the mesh pictures ("<case>, mesh at <level>"), the
   convergence figure ("<case>: the gated quantities against cell
   size, with the gate bands"), the flow picture (its caption).
4. **The code.**  Each example's entry on Features and Applications
   links its source on GitHub (`hexmesh/examples/<family>/<name>.py`,
   at the commit the page was built from, or `main` if that's what the
   site uses: decide and say so in *Agent notes*).  If an example's
   `build()` is short (about 25 lines or fewer), show it in a folded
   `<details>` block; check that Essens renders `<details>` (record it
   in `docs/integrations/essens.md` if new).
5. **The tee's note** (`validation/junction_loss/case.json`): reword so
   it doesn't say "passes" and "outside the gate's band" in one
   sentence.  State which quantity passes, which misses, by how much,
   and that only one flow split (q = 0.6) of the gates' 20 is stored.
   Check it against `RESULTS.md` and the README's row; the figures must
   agree.
6. **A clean footer.**
   - Regenerate the three pages and the README's blocks from a clean
     commit (no "uncommitted changes").
   - `build.py` refuses to write the footer with "uncommitted changes"
     unless given `--allow-dirty` (for local trial builds), with a
     message saying why.
   - If the Validation page can be rebuilt alone (`--validation`), its
     footer says so and gives its own date, so a page never shows a
     result newer than its footer.
   - `RELEASING.md` §5: the gallery is rebuilt from the release commit
     (or the step says why not); 0236 part B follows it.
7. **Fold the repeated lists** only if it's cheap: open ends, walls,
   interfaces, colours and parameters under one `<details>` per
   example.  If `<details>` doesn't render, skip this step (1.x).
8. CHANGELOG *Unreleased* (Docs): one line.

**Out of scope (1.x).**  Reframed and coloured renders (tighter
framing, material colours on the walls, flow on applications), with or
after 0240.

**Accept.**
- Every Validation entry has a **Result:** line equal to its
  `headline`, and a test checks it.
- The five cases with a flow picture show it; every image on the page
  has alt text (a test counts `<img` without `alt`).
- Every example links its source, and the link resolves (the site
  build's link check, or a test on the paths).
- The tee's note reads without contradiction and matches `RESULTS.md`.
- No generated page says "uncommitted changes"; a planted dirty build
  without `--allow-dirty` is refused.
- The docs tests pass and the site builds with no broken link.

## Agent notes

## Questions for design

## Outcome
