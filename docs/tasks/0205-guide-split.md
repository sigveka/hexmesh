# 0205 — The user guide split into chapters, with `GUIDE.md` as the entry point, and tightened

- **Status:** done (2026-11-30)
- **Decision:** none needed: documentation structure.
  [0049](../decisions/0049-docs-site-from-markdown.md) (the docs site)
  and [0061](../decisions/0061-cli-ergonomics.md) (the CLI's pages) bear
  on it.
- **Depends on:** 0203.
- **Blocks:** 1.0 (the docs site is a 1.0 criterion, decision 0042 note
  2026-11-28, and the guide is its main page).

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  The user (2026-11-29): "The docs/GUIDE.md is very verbose.  We
probably need to split it into more files with GUIDE.md being the entry
point."  Today it is one page of 1 222 lines and 8 568 words in 17
sections.  The largest are *Reading plant data* (207 lines),
*Cross-section specification* (158), *Physical groups* (141) and
*Resolution and cell count* (130).

**The structure** (the design session; refine it if the content
argues otherwise, and record why in *Agent notes*):

| Page | Holds (today's sections) |
|---|---|
| `docs/GUIDE.md`, the entry | what hexmesh is (three lines); a **learning path** (install → first network → your own network → into a solver); an **"I want to…"** index of the common tasks, each a link to its place; the chapter list with one line each; the current limitations, short, linking to the full list |
| `docs/guide/install.md` | *Installation*, `hexmesh doctor` |
| `docs/guide/first-network.md` | *Quick start*, *How it works* (shortened), *Why structured hex?* |
| `docs/guide/networks.md` | *Fittings*, *Building a network*, *Inlet and outlet runs*, *Starting at a drum nozzle*, *Saving a network* |
| `docs/guide/sections.md` | *Cross-section specification*, *Rectangular ducts*, *Resolution and cell count*, *One density per network* (the 8× rule kept prominent) |
| `docs/guide/solvers.md` | *Physical groups*, *Insulation gaps*, *OpenFOAM*, *Other solvers* |
| `docs/guide/plant-data.md` | *Reading plant data*, the snap tolerance, cutting, joining and merging |
| `docs/guide/studies.md` | *Running studies* (with `hexmesh study`) |
| `docs/guide/cli.md` | *The `hexmesh` command* |
| `docs/guide/what-to-watch.md` | *From our validation: what to watch* (0188's hints) |
| `docs/guide/examples.md` | *Examples*, unless it fits better in `docs/GALLERY.md`: say which |
| `docs/guide/limitations.md` | *Current limitations*, in full |

**Do.**
1. **Split, then tighten.**  Each chapter opens with a short "what this
   page covers" and one small working example, then the detail.
   - Cut repetition between chapters, and with API.md: where the guide
     restates a signature or a full parameter table that API.md has,
     link to it.
   - Keep every fact.  A fact that only API.md should hold moves there.
     Nothing is dropped.
   - Report the words before and after, per page.
2. **The entry page** should fit about one screen of the docs site: say
   under ~150 lines.  The learning path and the "I want to…" index are
   its body.
3. **Links and anchors:**
   - every link into `docs/GUIDE.md#…` from the repository (Markdown,
     docstrings, error messages such as `hexmesh/agent/cli.py`'s
     quick-start link, the manifest, CHANGELOG entries of the coming
     release) points to the new page and anchor;
   - old anchors that outside readers may have bookmarked (the main
     sections) stay on `GUIDE.md` as short "moved to" lines with the
     link.  Keep the list short and say which were kept.
4. **The docs site** (`docs/site.py`): the chapters appear under "User
   guide" in the learning-path order, not alphabetically.  Add an order
   if the site has none.
5. **Tests:**
   - `tests/test_readme.py`'s link check covers `docs/guide/*.md`;
   - `tests/test_examples.py`'s table check follows the Examples section;
   - any test that reads a guide section by heading follows it;
   - every Python block in the chapters that ran before still runs.
6. **Style:** short sentences, one idea per paragraph, tables for
   options, and the 8× cell rule kept prominent where density comes up
   (CLAUDE.md asks for it in user docs).
7. CHANGELOG (Documentation): one line.

**Accept.**
- `GUIDE.md` is a one-screen entry with the learning path and index.
- Every chapter page exists, with no fact lost (spot-checked by a
  section-by-section list in *Agent notes*).
- Word counts reported.
- Links, anchors and the site's order pass their tests.
- The full suite passes.

## Agent notes

- **2026-11-29, step 1, the split** (the user's instruction via the
  design session; after 0203).  The split was mechanical first: each H2
  section moved verbatim to its chapter, with relative links and
  in-guide anchors rewritten by a script.  So the fact check is a
  section-by-section map, not a reading:

  | Old section | Now in |
  |---|---|
  | intro (the sketch, "all cells are hexahedra…") | `first-network.md`, top |
  | Why structured hex? | `first-network.md` |
  | Installation | `install.md` |
  | Quick start (with *Without a Session*) | `first-network.md` |
  | The `hexmesh` command | `cli.md` |
  | How it works | `first-network.md`: the accuracy paragraph as bullets, the corrections as a table, same facts |
  | Fittings (with *Building a network*) | `networks.md` |
  | Cross-section specification (with *Rectangular ducts*) | `sections.md` |
  | Resolution and cell count (with *One density per network*) | `sections.md` |
  | From our validation: what to watch | `what-to-watch.md` (0188's text, unchanged) |
  | Physical groups (insulation gaps, OpenFOAM, other solvers) | `solvers.md` |
  | Inlet and outlet runs, Starting at a drum nozzle, Saving a network | `networks.md` |
  | Running studies | `studies.md` |
  | Reading plant data (snap tolerance; cutting, joining, merging) | `plant-data.md`: the PCF part as headed paragraphs and a lateral-ratio table; the 0.11" reasoning shortened to its facts plus the link to `docs/integrations/pcf.md`, which holds the rest |
  | Examples | `examples.md`: kept in the guide, not `GALLERY.md`.  It is the table of what each family holds, and `test_examples` checks it against the code; the gallery shows the meshes |
  | Current limitations | `limitations.md` |

- **The chapter list follows the design session's table,** with two
  changes:
  - a chapter that holds one old section takes that section's heading as
    its title (*Running studies*, *From our validation: what to watch*),
    so its old anchor lives on as the page's own;
  - each chapter opens with what it covers (`sections.md` with the 8×
    rule) and ends with **Next:** and a link back to the guide.  The
    first or second block of each is a working example; the
    first-network, networks and sections chapters open with theirs.
- **Links:**
  - the README (5), API.md (2), WHY.md, the `hexmesh` start screen, and
    the hints in `signature.py`, `tee.py`, `assembler.py` and
    `interchange/model.py` now name the chapter;
  - the "see *X*" and "(below)" references that crossed chapters are
    links;
  - `GUIDE.md` keeps the 20 main old anchors as `<a id>` rows of a
    *Moved sections* table: every H2, plus *One density per network*,
    *Other solvers* and the snap tolerance, which the README linked.
- **The site:** `docs/site.py` gains `ORDER`.  `docs/guide/` is the
  sidebar group "Guide chapters" (the top entry stays "User guide"), in
  the learning path's order.  `test_readme` checks that the order names
  every chapter, and that the entry page links them all in at most 150
  lines.
- **Words** (`wc -w`):

  | Page | Words |
  |---|--:|
  | `GUIDE.md` (before: the whole guide, 8 568) | 835 |
  | `install.md` | 208 |
  | `first-network.md` | 958 |
  | `networks.md` | 1 011 |
  | `sections.md` | 2 009 |
  | `solvers.md` | 913 |
  | `plant-data.md` | 1 516 |
  | `studies.md` | 351 |
  | `cli.md` | 326 |
  | `what-to-watch.md` | 709 |
  | `examples.md` | 172 |
  | `limitations.md` | 618 |
  | **total** | **9 626** |

  The chapters' own text is 8 470 words before and about 8 400 after.
  The rest is navigation: the entry page's path, index and moved table
  (835), the openings and the Next lines.  **Tightening is not done
  yet.**  The text is dense with facts (numbers, codes, limits), so
  restructuring the two chapters I tried (*How it works*, the PCF and
  snap-tolerance parts) saved only 2-5 % without dropping any.  A real
  cut needs a pass per chapter, deciding what moves to API.md.  That is
  the remaining step.
- **Tightening pass, 2026-11-29.**  Each chapter was read against
  API.md.  Where the chapter restates reference detail that API.md
  holds, it keeps the teaching (the example, the reason, the one number
  that matters) and links to the API.md section.  Facts that were only
  in the guide moved to API.md before the chapter dropped them:
  - `n_outer = 8`'s detail (each side's count even, the sweeps it works
    on, junctions and H need 4, `sub_partition`), in *Cross-section
    specification*;
  - the shoe tap's "no option yet to place the hole", in `Tee`;
  - the equal tee's measured table (SJ, non-orthogonality, crease miss
    at `n_arc` 8–64), the cause of its falling quality, and the 5 GB at
    `n_arc` 64, in `Tee`.

  API.md's `GUIDE, *…*` mentions now link to the chapter.  Words, before
  → after:

  | Chapter | Before | After |
  |---|--:|--:|
  | `sections.md` | 2 009 | 1 672 |
  | `networks.md` | 1 011 | 784 |
  | `plant-data.md` | 1 516 | 1 440 |
  | `solvers.md` | 913 | 896 |
  | the other seven | 3 342 | 3 342 |
  | **chapters** | **8 791** | **8 134** (−7.5 %) |

  The others (first-network, what-to-watch, limitations, studies, cli,
  install, examples) were read and left: they hold little that API.md
  has, and first-network's corrections table isn't in API.md.  The
  8× rule stays prominent (the opening of `sections.md` and its boxed
  note).
- **Tests run** (targeted, alongside level 2):
  - `test_readme` (the link check over every chapter, and the new site
    test), `test_examples` and `test_local_check`: 83 passed and 6
    skipped, then 1 failure (`install.md` had no links; fixed with the
    Next line), then 16 passed on the link and site subset;
  - `test_signature` and `test_arc_counts` (the repointed hints): 28 passed.

## Questions for design

## Outcome

- **Files:** `docs/GUIDE.md` (the entry, 102 lines); `docs/guide/*.md`
  (11 chapters); `API.md` (the facts moved in, links to the chapters);
  `docs/site.py` (the order); `tests/test_readme.py`,
  `tests/test_examples.py`; links in README, API, WHY, `cli.py`'s quick
  start, the error hints; CHANGELOG.
- **Words:** the chapters 8 791 → 8 134 after tightening (−7.5 %; per
  page in *Agent notes*), the entry 835.  Most of the text is facts
  (numbers, codes, limits), so the cut came from reference detail moving
  to API.md links, mainly in `sections.md` (−17 %) and `networks.md`
  (−22 %).
- **No fact lost:** the section-by-section list in *Agent notes*; three
  facts moved to API.md before the chapters dropped them (`n_outer = 8`'s
  detail, the shoe tap's hole placement, the equal tee's table).
- **Tests:** the full suite passes, 2026-11-30, run in foreground batches
  of files (the harness ended background runs under memory pressure):
  every file passed; `test_install` is opt-in (`slow`).  The slowest:
  `test_fitting_conformance` 1 052 in 544 s at `-n 4`;
  `test_msh_recipe`'s subsea round trip alone takes 937 s.
- **Surprise:** that one test, 937 s here, is most of `test_msh_recipe`'s
  time, which may be worth a look (a `slow` mark, or a smaller
  subsea example).
- **Follow-ups:** none required.
