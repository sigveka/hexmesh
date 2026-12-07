# 0225 — User docs, visual first: a *Concepts* page, the sidebar by reader, a figure for every chapter, a front-page README

- **Status:** done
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

- **Step 1, measured 2026-12-06** (before any 0225 change; after 0217
  and 0219).  A paragraph is a block of prose lines: not a heading,
  list, table, quote, fence, picture or HTML, and not indented.  Words
  are counted with links reduced to their text.  "First screen" is the
  first 25 lines (guide chapters only).  `CONTRIBUTING.md`: its first
  screen only.

  | Page | Lines | Paragraphs > 60 words | Figure or table in first screen | Where (line, words) |
  |---|---|---|---|---|
  | `README.md` | 618 | 6 | - | 132 (108), 202 (87), 390 (61), 455 (74), 495 (156), 603 (98) |
  | `docs/WHY.md` | 82 | 1 | - | 62 (100) |
  | `docs/GUIDE.md` | 134 | 0 | - |  |
  | `docs/GALLERY.md` | 51 | 0 | - |  |
  | `validation/README.md` | 385 | 6 | - | 3 (69), 14 (63), 79 (61), 203 (98), 260 (85), 301 (89) |
  | `CONTRIBUTING.md` | 25 | 1 | - | 3 (61) |
  | `docs/guide/cli.md` | 69 | 1 | False | 41 (84) |
  | `docs/guide/examples.md` | 33 | 0 | True |  |
  | `docs/guide/first-network.md` | 124 | 0 | True |  |
  | `docs/guide/first-simulation.md` | 254 | 2 | False | 202 (70), 232 (70) |
  | `docs/guide/glossary.md` | 96 | 0 | False |  |
  | `docs/guide/install.md` | 113 | 0 | True |  |
  | `docs/guide/limitations.md` | 62 | 0 | False |  |
  | `docs/guide/networks.md` | 117 | 1 | True | 59 (105) |
  | `docs/guide/pcf-without-code.md` | 209 | 1 | False | 53 (123) |
  | `docs/guide/plant-data.md` | 205 | 7 | False | 20 (79), 30 (76), 39 (85), 89 (112), 102 (97), 113 (73), 122 (169) |
  | `docs/guide/sections.md` | 310 | 6 | True | 58 (65), 166 (74), 183 (76), 206 (68), 276 (124), 289 (79) |
  | `docs/guide/solvers.md` | 174 | 4 | True | 75 (80), 119 (73), 129 (91), 158 (91) |
  | `docs/guide/studies.md` | 83 | 0 | False |  |
  | `docs/guide/what-to-watch.md` | 87 | 6 | False | 8 (111), 31 (82), 39 (107), 50 (87), 59 (74), 78 (66) |

  **42 paragraphs over 60 words** in 20 pages; **8 chapters without a
  figure or table** in the first screen (cli, first-simulation, glossary,
  limitations, pcf-without-code, plant-data, studies, what-to-watch).
  60 words doesn't look like it forces awkward cuts: the long ones are
  lists written as prose.

## Questions for design

## Outcome

**Summary, against the acceptance.**

| Measure | Before | After |
|---|---|---|
| README length | 618 lines | 471 lines |
| *Install*'s line in the README | 358 | 202 |
| paragraphs over 60 words (the form test's pages) | 32 | 0; no exceptions left |
| chapters without a figure or table in the first screen | listed at step 2 | 0 |
| decision, task, RESEARCH citations in running text | 30 (guide, validation/README, README) | 0; 15 *Background:* lines |

- **Figures added, each with its script:**
  - `insulated_tee_section_annotated.png`, `insulated_section_densities.png`
    (Concepts): `docs/gallery/section_figure.py`;
  - `first_simulation_result.png`, `insulated_tee_patches.png`,
    `pcf_isometric_and_mesh.png`, `study_bend_sweep.png`:
    `docs/gallery/guide_figures.py`;
  - the sidebar screenshots `docs/tasks/img/0225-sidebar-{light,dark}.png`.
- **The site** builds with every link and anchor checked; the sidebar
  has the four groups; 6 HtmlNotRead warnings, as before the task.
- **Tests:** `tests/project` and `tests/validation_suite` 941 passed, 29
  skipped (the gallery's examples, `test_examples.py` and
  `test_h_examples.py`, left to CI); ruff and mypy clean.

**Step 9, the README as a front page** (618 lines, Install at 358 → 471, Install at 202).
- **Kept:** hero, features, *Get started*, the ten lines with their
  metrics, validation (the generated table), Install, Stability,
  Documentation, Licence, Citing.
- **A gallery strip** replaces the gallery paragraph: a four-column
  table (features, applications, validation, studies), one image each.
- **PCF:** the isometric-and-mesh figure, three bullets, two links.  The
  worked sample, the quoted error and *Not read yet* moved to *Reading
  plant data* (new section *The sample line, in Python*).
- **Agents:** a two-row table (manifest, `--json`) and links.  The
  session moved to the CLI chapter (*An agent session*).
- `test_readme`'s PCF and session tests read the chapters now; their
  messages say "agent session:" instead of "README primer:".
- **Fittings** grid moved to *Building networks*, as a Markdown table of
  linked images with alt text (Essens keeps a raw `<table>` but drops its
  `align` and `width`; corrected in task 0223, which tested it).  Rectangular ducts and *Not yet* moved with it.  *Not yet*'s
  "insulation starting inside a fitting" now reads "starting or stopping
  inside a fitting other than a `Straight` or `Bend`", as limitations
  says.
- **One density per network:** one line with a link to limitations.
  limitations gained the paragraph's one fact it lacked (radii 10×
  apart give cells 10× wider around).
- **Where it fits** moved to WHY as a table (point 7 doesn't keep it).
- The gallery's generated export-checks line lost its "(decision 0057)"
  (`docs/gallery/build.py`), as step 8 did elsewhere.
- *Install*'s two long paragraphs became lists.
- Found by the full project batch: step 6's `guide_figures.py` wrote a
  file without `newline=` (decision 0039's test); fixed.

**Proposed follow-up.**  The README's validation block is still 15 rows
plus 3 export checks: a table, so it meets point 7, but not short.  A
summary line (counts by status) with the table left to the gallery
would need `build.py`'s generator and `test_gallery`'s `readme_facts`
to change; a design question if wanted.

**Step 3, the sidebar by reader.**
- `docs/site.py`: `TOP` and `GROUPS` become one `SIDEBAR`, four groups:
  - **Start:** Home, Get started (the README's section), Why hexmesh,
    Concepts (from step 4);
  - **Use:** User guide with its chapters under it, Gallery,
    Applications, Features, API reference;
  - **Evidence:** Validation, Validation in pictures (the gallery's
    page, relabelled: its title repeats the cases' group), the
    validation glossary, Help wanted, and the cases, folded;
  - **Project**, folded unless a page of it is open: Design, Research
    notes, Decisions, Tasks, Integrations, Changes, Contributing,
    Releasing, and any page not placed ("More").
- The gallery's index is labelled *Gallery*, not *Examples*: the guide
  has an *Examples* chapter.
- A test (`test_the_sidebar_is_grouped_by_reader`): the four groups in
  order, Project folded, every page once.
- Phone layout: unchanged rules (task 0223 makes it).
- Screenshots, headless Chrome, 1280 px wide, on *Cross-sections*:
  [light](img/0225-sidebar-light.png), [dark](img/0225-sidebar-dark.png).

**Step 4, *Concepts*.**
- `docs/guide/concepts.md`, from figures: the insulated tee as a graph
  and the pipeline (moved from *Your first network*), the annotated
  cross-section, the same section at `refined(1)` and `refined(2)`, and
  the 8× rule as a table of the README tee's counts (13 164 → 842 496).
  Bullets and tables between them; glossary links with hover text.
- The new figure, `docs/gallery/img/insulated_section_densities.png`
  (276 and 1104 cells per section), is drawn by
  `docs/gallery/section_figure.py`'s `draw_densities`: the figure
  scripts live beside the gallery's build, which calls both when it
  renders `sections.insulated_tee`.
- *Your first network* opens with the gallery's `smooth_bend` render
  (the quick start's own elbow) and links *Concepts*; its *How it works*
  keeps the step table and links the diagram.
- The learning path's step 2, `ORDER`, GUIDE's chapter list, and
  *Installation*'s **Next:**.
- A test keeps the 8× table and the 13 164 equal to `cell_count()`.

**Step 5, the path and GUIDE.**
- The path: Installation → Concepts → Your first network → Your first
  simulation (step 4, was 6).  Then a table of the reference chapters
  (networks, sections, solvers, plant data, PCF without code, studies,
  the command), then a *To look up* line (what to watch, examples,
  limitations, glossary).  `ORDER` follows it, and a test
  (`test_the_site_orders_every_guide_chapter`) checks GUIDE names the
  chapters in `ORDER`'s order.
- GUIDE keeps *Who starts where*, the path and *I want to…*: the
  chapter list, the cubic-refinement note (now in *Concepts* and
  *Cross-sections*) and *Limitations, in short* (the chapter is linked)
  are gone.  134 → 92 lines.
- *Moved sections* is its 20 `<a id>` anchors and one line: old GitHub
  links still land.  On the site they don't exist (Essens drops inline
  anchors), and no site page links them: the build's link check passes.
- *Your first simulation*'s **Next:** is *Building networks*, the path's
  next step.

**Step 6, a figure or table in every chapter's first screen.**
- New figures, each drawn from a run by `docs/gallery/guide_figures.py`
  (new; `python3 docs/gallery/guide_figures.py [result|patches|pcf|sweep]`).
  Each is one PNG on a white card, quantized to 256 colours (a third of
  the size):
  - **`first_simulation_result.png`**, in *Your first simulation*: the
    page's own two Python blocks and seven files, run on OpenFOAM
    v2406 in Docker (95 iterations, as the page says).  The converged
    speed on the plane the elbow turns in is read with VTK's OpenFOAM
    reader;
  - **`insulated_tee_patches.png`**, in *Into a solver*: the gallery's
    render with the patch names placed by VTK's projection.
    `build.py`'s `render` is split so its renderer, `scene_renderer`,
    is shared;
  - **`pcf_isometric_and_mesh.png`**, in *Reading plant data* and *From
    an isometric*: the sample PCF drawn as an isometric from its
    components, beside its mesh through the same camera;
  - **`study_bend_sweep.png`**, in *Running studies*: the page's
    3 × 3 grid (radius × angle), each variant meshed, one view and scale.
- Moved or added in place:
  - *Into a solver* opens with the mesh-to-solver diagram (moved from its
    *OpenFOAM* section);
  - *The `hexmesh` command* opens with *The loop* (anchor kept);
  - *What to watch*: each trap a `##` heading, and a table of traps and
    what you see;
  - *Current limitations*: an *In short* table;
  - the glossary: its terms as a table by group;
  - *Cross-sections*: the annotated section was already there (0219).
- `networks.md` opens with the fittings table; the thumbnail grid comes
  with the README's fittings table, in step 9.
- **Fixed on the way:** *Current limitations* said insulation can't
  start or stop inside a fitting, but `Straight` and `Bend` take
  `stack_changes` (decision 0006, API.md).  It now says so, and that no
  other fitting does.
- The form test's first-screen exceptions are gone (8 → 0).

**Step 7, long paragraphs.**
- **The count, corrected:** step 1's 42 counted prose that runs into a
  list (no blank line between) as one paragraph.  Markdown renders that
  as a paragraph and a list, and the form test now does too.  The same
  pages, measured again at a0b2652: **32 paragraphs over 60 words**.
- **Rewritten as lists, tables or two paragraphs** (meaning and numbers
  unchanged): 28, in *What to watch* (5: tables of y⁺ and friction, of
  K per algorithm), cli (an output table), first-simulation, networks,
  plant data (4, one a table of equal-tee runs), sections (4), solvers
  (4, two tables), validation/README (6) and CONTRIBUTING (1).
- **The scorecard's paragraph** is written by `validation/tools/sheet.py`,
  so its text changed there; the sheet regenerated.
- **Left: 4, the README's,** rewritten with it in step 9.
- *What to watch*'s "split region" no longer links the glossary's
  *region* (a solver region): it meant the part of the wye.

**Step 8, *Background:* lines.**
- 26 decision, task and RESEARCH citations left the running text of the
  guide's chapters and validation/README.  12 *Background:* lines now
  sit at their sections' ends, linking each record: limitations (7
  records, beside the links to all decisions and tasks), sections (4
  lines), solvers (3), plant data (1), validation/README (3).
- One sentence was rewritten so it doesn't lean on its citation: "Decision
  0003 keeps density changes as a later, additive feature" became
  "Density changes are kept for later, as an additive feature".
- Not moved: the README's four (step 9).  WHY's link to RESEARCH.md
  reads as a pointer to the mathematics, not a citation.

