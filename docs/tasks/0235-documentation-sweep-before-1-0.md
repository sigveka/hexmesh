# 0235 — The documentation before 1.0: correctness, the rendered site, and readability page by page

- **Status:** done (2026-12-13)
- **Decision:** [0070](../decisions/0070-docs-visual-first-reader-grouping.md)
  (visual first, the form test); [0075](../decisions/0075-no-runs-beyond-this-machine-before-1-0.md)
  item 3 (the tee's open question); [0042](../decisions/0042-road-to-1-0.md)
- **Depends on:** none.  Coordinate with 0079 (the Taylor bubble's rows),
  0233 (the API pages) and 0234 (the README's *Contents*, the header):
  this task leaves those parts to them.
- **Blocks:** 1.0.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  The user (2026-12-12): "do a sweep of documentation to ensure
its readability and correctness.  Assess each page in the pages for
readability as well to look at the finished product."

**How design swept it (2026-12-12, site at `04edb6d`).**
- **Measured:** every page the site renders, except the records
  (decisions, tasks, integrations), 80 pages.  For each: words per
  sentence, sentences over 35 words, paragraphs over 100 words, list
  items over 60 words, the widest table.
- **Read in full:** the README, GUIDE, *Concepts* and *Current
  limitations*.  The claims about the tee, the volunteer tags, versions
  and counts were checked on every page.
- **Looked at on the live site:** 14 pages at 1366 px and 390 px wide,
  in headless Chromium: the front page, GUIDE, first-network,
  first-simulation, sections, cli, GALLERY, FEATURES, VALIDATION,
  validation/README, VOLUNTEERS, the tee's RESULTS, api/fittings and
  WHY.
- **Checked against the code:** the 35 examples (36 modules, one a
  helper), and the gallery's counts (generated, right).

## Findings

### A. Wrong or stale (fix first)

1. **The tee "has converged", in four places.**
   - The places: the README's validation table (from `case.json`'s
     summary), `validation/junction_loss/README.md` (the verdict row and
     line 56), and `RESULTS.md` lines 5–6.  RESULTS says: "The mesh has
     converged, so the miss is the model and set-up's: refining further
     won't close it."
   - Task 0186 found this unsafe.  `refined(k)` split the wall cell, so
     y⁺ fell as 1/k, and the "order 1.9" mixes refinement with a change
     of wall layer.  The guide's own *What to watch* teaches that lesson.
   - Decision 0075 item 3: say once, in README and RESULTS, that this is
     open.  The fixed-wall level 1 is stored and reported; level 2 and
     the diagnosis need more hardware than the project has, and come in
     1.x.  The status stays `missed`, since ξ_PG misses at every level
     either way.
   - Fix the summary in `case.json`, then regenerate the README table,
     the gallery and the sheet, in that order: `stored.dumps`, then the
     plots, summary, sheet and meta tests.  A hand-written `json.dump`
     once failed every CI job.
2. **Circles carry per-arc counts now; *Current limitations* says they
   don't.**
   - The table row *Ducts*: "equal counts per side".
   - The last bullet: "A stack with a rectangle and a circle needs
     equal counts per side, and so does a circle ↔ rectangle
     `Transition`: a circle carries one count."
   - Task 0147 (done) added `CircleShape(r, arcs=[a, b, a, b])`, and
     *Cross-sections* teaches it.  Restate the rule as *Cross-sections*
     does: opposite-equal arcs, with `n_width = a` and `n_height = b`.
3. **`pip install hexmesh  # once it is on PyPI (not yet)`** in the
   README's *Use hexmesh*: decision 0042 put PyPI outside 1.0.  Delete
   the line.  The wheel and git lines stay.
4. **The README's *Stability* has only a background link to decision
   0032** (network interchange).  The promise itself is decision 0042's:
   link 0042 first, and keep 0032 for the saved descriptions' versions.
5. **The Taylor bubble's rows** (the README's table, the gallery) still
   say `in progress` and cite Nogueira 2004.  0079's steps change them.
   Check them here after 0079, and don't edit them before.

### B. The rendered site

1. **The ASCII banner on the front page.**
   - On the site it is a grey code box with a *Copy* button.
   - It repeats the header's logo and title, and the page's own
     "hexmesh" heading, so the title appears three times on the first
     screen.
   - On a phone it is cut off mid-word ("structured a"), with sideways
     scrolling.
   - Fix: `docs/site.py` leaves the banner out of the site's front page,
     as it already puts the README's `<picture>` back.  GitHub keeps
     it.  Test that the built `index.html` has no banner.
2. **The CLI chapter's loop diagram is clipped** (`docs/guide/cli.md`,
   *The loop*).
   - Every box's label is cut off: "check net.jsor", "estimat", "advise
     --inputs inputs.jsc", "apply --tabl", "build --out mesh.ms".
   - The text is about 9 px at desktop width.
   - Likely cause: mmdc measured the labels in one font and the page
     draws them in another.  Fix the cause where it's general: give
     mmdc the page's font, or pad the boxes.  Otherwise use a top-down
     layout with short labels.
   - Then screenshot **every** Mermaid diagram on the site (task 0219's
     five and any since) and list them in *Outcome*.
3. **The gallery's status marks read as a second bullet.**
   - In FEATURES' and APPLICATIONS' *Validated by* lists, each item
     renders "• ● Laminar flow…".
   - The README shows the same statuses as ✅ 🔄 ⚠️ 📋.  Use those in
     `docs/gallery/build.py`, so every page marks status the same way.
4. **GUIDE's old-anchor row** ends the page with an italic note: "Old
   links to this page's sections land here".
   - On the site the 20 `<a id>` are dropped (Essens 0.1.6), so the note
     is false there.  On GitHub it's a line readers don't need.
   - Keep the anchors, since GitHub uses them and task 0232 will check
     them on the site.  Delete the visible sentence.
5. **Wide tables on phones.**
   - The gallery's coverage matrix is 17 columns with case folder names
     as headers, and grows with each case.  Turn it round: features as
     columns, cases as rows, or a list per feature.
   - The RESULTS pages' tables are 11–13 columns (layered_conduction,
     poiseuille, rect_duct, taylor_bubble, heated_rod, mms).  Check that
     each scrolls inside its own box on a 390 px screen, not the page.

### C. Readable for a user

1. **Project process on reader pages.**
   - The validation pages open with "(decision 0012)", "(decision
     0015)", "(task 0035)".
   - Their provenance reads "hexmesh d1baada+local".
   - Every RESULTS page shows the maintainer note "*Drawn from
     results.json by …; don't edit between the markers.*" as text
     (`validation/tools/plots.py:1053`, `docs/gallery/build.py:1006`).
   - Fix:
     - the marker note becomes an HTML comment;
     - decision and task numbers move to a closing *Background:* line,
       as the README does;
     - provenance stays in RESULTS' *Runs* bullet and leaves the gallery
       and the validation intro.
2. **Version history in user text, which 1.0 should state in the
   present tense:**
   - the README's Windows bullet "Fixed in 0.8.0: with an older tag…"
     and its *Background: task 0173*;
   - *Platforms*: "(before 0.8.0, WSL 2 only)";
   - "4.15.2 on 2026-11-11" (README and `guide/install.md`).  Say "the
     version `pip` gives", and let CI's matrix state the number.
3. **Long sentences.**  The pages averaging over 26 words a sentence:

   | Page | Words a sentence |
   |---|---|
   | gallery/FEATURES (generated) | 31 |
   | gallery/APPLICATIONS (generated) | 29 |
   | guide/cli | 29 |
   | poiseuille/README | 29 |
   | stenosis_pulsatile/README | 28 |
   | guide/examples | 28 |
   | VOLUNTEERS | 27 |
   | junction_loss/README | 27 |
   | mms/README | 27 |

   - Bring the guide chapters, VOLUNTEERS and the case READMEs to about
     22 or less, with none over 35 words.
   - For generated pages, change the generator or the docstrings it
     reads.
4. **Dense list items** (over 60 words):
   - *Current limitations*: the *Wye* bullet (about 170 words) and the
     *Ducts* bullet.  Split each into sub-bullets or a small table of
     limit, value and what to do.
   - VOLUNTEERS (12 items), CONTRIBUTING (10), DESIGN (11), RELEASING
     (5).  The form test (task 0225) counts these on the user pages
     only.  Extend it to VOLUNTEERS and CONTRIBUTING's first screen,
     which decision 0070 names.
5. **The API's *Fittings* page opens with internals**: the methods
   `ports`, `validate` and `cell_count`, which users don't call.  Add
   this to 0233's list (the page should open with what each fitting
   is) rather than doing it here.

## Page by page

What design found, page by page.  *Fix*: findings above.  *Good*:
nothing found.  *Measured*: only the numbers checked, not read.

| Page | Assessment |
|---|---|
| README | Fix: A1, A3, A4, B1, C2; 0234 drops *Contents*.  Otherwise a good front page: the hero, *Get started*, ten lines, one table per topic |
| GUIDE | Good, except B4.  The flowchart, the learning path and *I want to…* work at both widths |
| guide/concepts | Good: a figure for each idea, short sentences (13 a sentence) |
| guide/install | Good, except C2 |
| guide/first-network | Good (measured; the screenshot is clean) |
| guide/first-simulation | Good: it opens with its result picture, and reads well on a phone |
| guide/networks, sections, solvers, plant-data | Measured: 19–25 words a sentence.  *Sections* has 10 sentences over 35 words; shorten them (C3) |
| guide/pcf-without-code | Measured: 23 a sentence, 6 over 35 |
| guide/studies | Measured: 24 a sentence |
| guide/cli | Fix: B2, C3 |
| guide/what-to-watch | Good: one table, then a section per trap |
| guide/examples | Fix: C3 (84 words in 3 sentences) |
| guide/limitations | Fix: A2, C4 |
| guide/glossary | Good |
| WHY | Good (18 a sentence) |
| GALLERY | Good |
| gallery/FEATURES, APPLICATIONS | Fix: B3, C3 (generated) |
| gallery/VALIDATION | Fix: B5, C1 |
| API and docs/api/* | Task 0233, plus C5 |
| validation/README | Fix: C1.  Its tables work |
| validation/GLOSSARY | Measured: 24 a sentence, 6 items over 60 words |
| VOLUNTEERS | Fix: C3, C4.  Its *open levels* table is good |
| junction_loss README and RESULTS | Fix: A1, C1, C3 |
| taylor_bubble README and RESULTS | After 0079 (A5) |
| the other case READMEs and RESULTS | Fix: C1; B5 where wide; C3 for poiseuille, stenosis_pulsatile, mms and womersley |
| the export checks' READMEs and RESULTS | Measured: 22–26 a sentence, nothing wrong found |
| DESIGN, RESEARCH, CHANGELOG, RELEASING, CONTRIBUTING | Measured only.  These are contributor and history pages, so this sweep doesn't rework them, apart from C4's form test |

**Do.**
1. A1–A4, then B1–B4, then C1–C2.  Check every generated page after
   its generator changes.
2. C3–C4 page by page.  Record each page's words a sentence before and
   after in *Outcome*, with the script from step 5.
3. B5 and C5 as written.
4. **Look at the finished product.**  Build the site, then screenshot
   at 1366 px and 390 px, light and dark:
   - every page in the *Start*, *Use* and *Evidence* groups;
   - every Mermaid diagram.
   List what you fixed from them.  Keep the pictures in your scratchpad,
   not committed.
5. **A readability measure as a test**, a ratchet like 0209's lint: for
   the guide chapters, README and VOLUNTEERS,
   - words a sentence at most this sweep's result;
   - no sentence over 40 words;
   - no list item over 60 words (the form test's rule, widened).
   Generated pages are measured through their generator's output.

**Accept.**
- A1–A4 fixed, and the tee's open question stated once in README and
  RESULTS.
- B1–B4 fixed, seen in screenshots.
- C1–C5 done or handed to 0233.
- The ratchet test passes.
- The page-by-page table in *Outcome* has a before and after for every
  page marked *Fix*.

## Agent notes

## Questions for design

## Outcome

So far (design session, branch `design-0235`, landed 2026-12-13):
- **Done:** A1–A4, B1–B5, C1–C5, and step 5's ratchet
  (`tests/project/test_docs_form.py`: no sentence over 40 words on a
  reader page; a per-page ceiling on words a sentence, which may only
  go down).  C5 went to task 0233 as its step 11.  B2's cause: Mermaid
  11 reads the label setting under a new name, so labels were sized by
  CI's fonts (`docs/integrations/mermaid.md`).
- **A5** (2026-12-13, after task 0079 at 59921ee): the README's row
  and the gallery's entry read ⚠️ missed and cite Nogueira et al. 2006,
  with the 2004 conference paper as the secondary reference.  Nothing to
  change.
- **Step 4** (2026-12-13, the site built at c48b956, 405 pages, links
  and anchors checked):
  - all nine diagrams in light and dark: no label clipped;
  - all 79 *Start*, *Use* and *Evidence* pages in dark at 1366 px
    (contact sheets in the scratchpad, not committed), and measured at
    a 390 px viewport (a headless browser can't open a window that
    narrow, so each page ran in a 390 px frame, and a script listed
    anything past the right edge outside a scroll box);
  - **fixed:** three pages were wider than a phone.  Two API headings
    (`hexmesh.interchange.importers`) and the gallery's VALIDATION page,
    whose *Reference* lines printed raw BibTeX keys
    (`stigler_and_klas_etal_2014`, 26 characters, no break).  Now
    `.site-main > article { overflow-wrap: break-word; }` in
    `hexmesh.css`; `docs/gallery/build.py` writes "Štigler et al. 2014"
    for every key and drops the "(digitised: `<path>`)" note, as the case
    sheet already did; `validation/turbulent_pipe/case.json` names its
    data set by DOI (the `_data` BibTeX entry has no year).  After: all
    79 pages fit 390 px.
  - **seen, for follow-ups:** in dark, every plot, sketch and mesh
    picture is a light PNG in a white panel (the diagrams have dark
    variants; the pictures don't).  The case pages' prose and the
    RESULTS pages still cite as `[varghese_and_frankel_etal_2007b]`
    (hand-written, about 20 places).
- **Words a sentence**, before (main at f805074) and after, with the
  count of sentences over 40 words:

| Page | Before | After |
|---|---|---|
| `README.md` | 14.2 (1) | 13.7 (0) |
| `docs/GUIDE.md` | 14.7 (0) | 14.3 (0) |
| `docs/WHY.md` | 12.1 (0) | 12.1 (0) |
| `docs/guide/cli.md` | 17.8 (0) | 17.8 (0) |
| `docs/guide/concepts.md` | 10.5 (0) | 10.5 (0) |
| `docs/guide/examples.md` | 16.8 (1) | 10.1 (0) |
| `docs/guide/first-network.md` | 12.4 (0) | 12.4 (0) |
| `docs/guide/first-simulation.md` | 13.6 (0) | 13.6 (0) |
| `docs/guide/glossary.md` | 9.5 (0) | 9.5 (0) |
| `docs/guide/install.md` | 9.9 (0) | 9.9 (0) |
| `docs/guide/limitations.md` | 20.0 (2) | 14.4 (0) |
| `docs/guide/networks.md` | 11.8 (0) | 11.8 (0) |
| `docs/guide/pcf-without-code.md` | 13.8 (0) | 13.8 (0) |
| `docs/guide/plant-data.md` | 14.5 (0) | 14.5 (0) |
| `docs/guide/sections.md` | 16.6 (1) | 15.9 (0) |
| `docs/guide/solvers.md` | 13.7 (0) | 13.5 (0) |
| `docs/guide/studies.md` | 13.2 (0) | 13.2 (0) |
| `docs/guide/what-to-watch.md` | 15.4 (0) | 15.4 (0) |
| `validation/README.md` | 15.5 (1) | 14.9 (0) |
| `validation/VOLUNTEERS.md` | 19.1 (7) | 16.8 (0) |

  Also split, outside the ratchet: five case pages and 13 example
  descriptions the gallery prints.
- The fast suite passes on the merged branch (the subsea pipeline's two
  example-meshing tests left to CI); ruff and mypy are clean.
