# 0225 — User docs, visual first: a *Concepts* page, the sidebar by reader, a figure for every chapter, a front-page README

- **Status:** ready (after 0217 and 0219)
- **Decision:** [0070](../decisions/0070-docs-visual-first-reader-grouping.md)
- **Depends on:** 0217 (glossary, *Get started*, the first chapter's
  moves), 0219 (diagrams, the annotated cross-section)

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  The user: figures, lists and tables over dense paragraphs.
The design session's assessment (decision 0070, *Context*) found a
sidebar mixing audiences, no page for the model behind hexmesh, the
first simulation at step 6, and long paragraphs throughout.

**Where.**  `README.md`, `docs/GUIDE.md`, `docs/guide/*.md` (and a new
`concepts.md`), `docs/WHY.md`, `docs/site.py` (`TOP`, `GROUPS`,
`ORDER`, the nav markup), `docs/site/hexmesh.css` (group headings),
figure scripts (beside the gallery's build, or `docs/figures/`: say
which), `tests/project/` (the form test).

**Do.**  One commit per step.
1. **Measure first.**  Count, per user-facing page (decision 0070
   point 1's list), the paragraphs over 60 words and whether a figure or
   table is in its first screen.  Table under *Agent notes*.  If 60
   words would force awkward cuts, ask under *Questions for design*.
2. **The form test** in `tests/project/`: paragraph length on the
   pages, a figure or table in each chapter's first ~25 lines; an
   exceptions list with reasons.  It starts with today's offenders as
   exceptions, and each later step removes its own.
3. **The sidebar by reader** (point 2): Start, Use, Evidence, Project
   (folded by default).  Phone layout as task 0223 makes it.
   Screenshot light and dark under *Outcome*.
4. ***Concepts*** (point 3):
   - `docs/guide/concepts.md`, built from figures: 0219's network and
     pipeline diagrams (move them here; their old places link), the
     annotated cross-section, one section at two densities side by
     side (a script), the 8× rule as a table (`refined(k)` → cells);
   - short bullets between; glossary links;
   - the learning path's step 2; `ORDER` updated.
5. **The path and GUIDE** (points 4, 5): install → concepts → first
   network → first simulation → reference chapters.  GUIDE keeps the
   path table and *I want to…*; *Moved sections* becomes `<a id>`
   anchors only (every old anchor still resolves: the site's link
   check).
6. **Every chapter's first screen** gets a figure or table, reusing
   gallery images where they fit:
   - `networks.md`: the fittings as a thumbnail grid (from the README's
     fittings table, point 7);
   - `sections.md`: the annotated cross-section;
   - `solvers.md`: the mesh-to-solver diagram and a render with patch
     names;
   - `plant-data.md` and `pcf-without-code.md`: the isometric beside
     its mesh;
   - `first-simulation.md`: the result picture;
   - `studies.md`: a sweep's variants side by side;
   - the others as you judge; say which and why.
7. **Long paragraphs become lists, tables or figures,** page by page,
   removing each page's exceptions from the test.  Meaning unchanged;
   no new claims.
8. ***Background:* lines** (point 6): decision, task and RESEARCH links
   in user pages move to one line at the section's end.
9. **The README as a front page** (point 7): measure its length before
   and after.  `test_readme` and the gallery's README markers keep
   passing; the moved fittings table and density paragraph land where
   point 7 says.

**Accept.**
- The form test passes with an exceptions list shorter than step 1's
  count; each remaining exception has a reason.
- The site builds with every link and old anchor resolved; the sidebar
  has the four groups.
- Every guide chapter has a figure or table in its first screen.
- *Outcome*: the README's length and *Install*'s line number before and
  after; paragraphs over the limit before and after; the figures added
  and their scripts.

**Out of scope.**  Records' form; API.md's reference sections (0219's
second set gives it a diagram); new content beyond what the moves and
figures need.

## Agent notes

## Questions for design

## Outcome
