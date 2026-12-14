# 0243 — The user guide before 1.0: a promise first, one way in, a way out when stuck, the first case to copy

- **Status:** done (before 1.0)
- **Decision:** [0080](../decisions/0080-user-guide-before-1-0-promise-one-way-in.md)
- **Depends on:** [0233](0233-api-reference-review-fixes.md) (both edit
  reader pages; do 0233 first to avoid conflicts).
- **Blocks:** [0236](0236-releases-0-9-and-1-0.md) part B.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  The design session's review of the user guide (2026-12-14,
decision 0080's table) found the learning path strong.  It also found
two wrong lines, a crowded entry page, no stated reason to use hexmesh
at the top, no word on where to ask, and a first case typed by hand.
The 1.0 posts (0241) send newcomers to these pages.

**Where.**  `README.md` (the lines under the title, *Stability*),
`docs/GUIDE.md`, `docs/guide/first-network.md`,
`docs/guide/first-simulation.md`, `docs/guide/install.md`,
`docs/guide/concepts.md`, `docs/guide/glossary.md`,
`docs/guide/sections.md`, `docs/guide/solvers.md`,
`docs/guide/limitations.md`, `docs/WHY.md` (read; edit only if a claim
needs its evidence linked), `tests/project/test_first_simulation.py`,
a new folder for the case (suggested: `docs/guide/first-simulation/elbow/`).

**Do.**
1. **The wrong and stale lines.**
   - The glossary: a *Material interface* entry (the face two touching
     materials share, conformal; an OpenFOAM `mappedWall` pair after
     `splitMeshRegions`).  `sections.md:67`, `solvers.md:78` and
     `first-simulation.md:240` link it, with its hover text.  Search
     the other reader pages for "interface" meaning materials and do
     the same.
   - README *Stability*: "(0.8 is the release candidate)" goes; say
     what holds until 1.0 without naming a version that will go stale.
2. **A promise first** (decision item 1).
   - `GUIDE.md`'s opening and the README's lines under the title: one
     or two sentences on what hexmesh saves, from `WHY.md`'s claim (a
     junction network with walls and insulation, all-hex, from a short
     script, in seconds, where hand blocking takes hours per junction),
     linking `WHY.md`.  Don't repeat `WHY.md`'s figures; cite it.
   - `WHY.md` on the learning path as an optional step 0 ("Why
     hexmesh?").
   - `first-network.md`'s *Why structured hex?* table: source the
     "roughly 5–10× fewer cells" row (RESEARCH or a reference) or drop
     the number.  Prefer a link to `WHY.md` over a second, thinner case.
3. **One way in** (item 2).  `GUIDE.md`, top to bottom:
   - the promise; then the learning path, each step with its time
     (measure: install, read concepts, run the quick start, run the
     first simulation with the Docker image already pulled, and say so);
   - the "start with" table once; the Mermaid diagram that repeats it
     goes (check `tests/project/test_diagrams.py` for a count);
   - "I want to…"; then the chapters and *To look up*.
   - Keep every `<a id>` anchor at the bottom (old links).
   - `first-network.md`'s "Read it first." goes or says "after
     Concepts".
4. **A way out when stuck** (item 3).  `GUIDE.md` and the closing
   *Next* line of the four path pages: one line, "Stuck? Ask in
   [Discussions](https://github.com/sigveka/hexmesh/discussions/categories/q-a); a network that won't
   mesh: [an issue](https://github.com/sigveka/hexmesh/issues/new/choose)."  Use the README's links.
5. **The first case to copy** (item 4).
   - The seven case files as a folder in the repository.
   - `first-simulation.md` links it near step 2 (download or copy, and
     the `git` or `curl` line that fetches it), and still shows each
     file.
   - `test_first_simulation.py` checks that each file in the folder
     equals the page's block, byte for byte after the fence is
     stripped.
   - The site serves the folder or links to it on GitHub: check which
     works with Essens, and record it in `docs/integrations/essens.md`
     if it's new.
6. **The Docker image.**  `first-simulation.md`'s *What you need*: the
   image is about 1.5 GB on its first pull (take the size from
   `validation/README.md`; re-measure if it says so).
7. **Words used without a word on them** (item 5, reader pages only).
   In `limitations.md` and `sections.md`, every term that isn't common
   CFD usage gets a short clause or a link: at least `n_split`, "the
   70°/80° tiers", the wye's shell limit `0.65 R·tan(angle/2)` (say
   what R and the angle are).  The ASCII O-H sketch in `sections.md`
   goes (the annotated figure above it says more).
8. **The notebook** (item 6): if 0239 is done, its *Open in Colab*
   badge heads the learning path as "no install"; if not, note it in
   0239's *Agent notes* so 0239 does it.
9. CHANGELOG *Unreleased* (Docs): one line.

**Accept.**
- The glossary has *Material interface*, and no reader page links the
  fittings' *Interface* where it means materials.
- `GUIDE.md` opens with the promise, then the path with times; one
  "start with" table; no repeated diagram; old anchors still resolve.
- Each path page ends with the way to ask.
- The case folder exists, the page links it, and the test fails when
  one file is changed (plant it once, then restore).
- The docs tests (`tools/ci_changes.py`'s `DOCS_TESTS`) pass, and the
  site builds with no broken link.
- `GUIDE.md` looked at on the built site, light and dark, at desktop
  and phone width; what was seen goes under *Outcome* (screenshots in
  scratch, not committed).

## Agent notes

- **The promise's numbers** come from the gallery's metrics
  (`docs/gallery/metrics.json`): the insulated network meshes 18 012
  cells in 10.4 s, from 29 lines of code (docstring and comments left
  out).  `WHY.md` gives "hours of manual blocking" a junction; the promise
  cites it and repeats none of its figures.
- **The *Why structured hex?* row** "roughly 5–10× fewer cells" had no
  source in `RESEARCH.md` or `WHY.md`.  The number went; the row says why
  (a hex can be long along the flow and fine across it), and a line
  under the table links `WHY.md`.
- **Times** (one 8-core Linux machine, 2026-12-14):
  - the install from the v0.9.0 wheel into a new venv, gmsh included:
    26.7 s with pip's cache, 38.1 s with `--no-cache-dir`;
  - `hexmesh doctor` 0.8 s;
  - the quick start script 3.5 s;
  - *Your first simulation* end to end (`-m openfoam`, image pulled):
    9.7 s for conversion, checkMesh and simpleFoam.
  - Reading times (Concepts about 5 minutes, 794 words with figures)
    are estimates, not measured.
- **The Docker image** measured 1.52 GB (`docker images`), as
  `validation/README.md` says ("about 1.5 GB").
- **The case folder** is linked on GitHub
  (`…/tree/main/docs/guide/first-simulation/elbow`) and fetched with
  `curl` from `raw.githubusercontent.com`.  The site builds
  Markdown pages only and doesn't serve extensionless files; an absolute
  link needs nothing from Essens, so nothing new for
  `docs/integrations/essens.md`.
- **Two tests changed with the page's shape:**
  `test_diagrams.py` no longer requires a diagram on `GUIDE.md`; and
  `test_readme.py`'s sidebar-order check reads the learning path and the
  chapters, not the "start where you are" table and "I want to…" now
  between them.  Two sentence-length ceilings fell (GUIDE 14.8 → 11.0,
  limitations 14.9 → 14.3).
- **Step 8:** 0239 isn't done, so its *Agent notes* carry the badge.
- Beyond the three named terms, `r/R` got a clause in both pages.

## Questions for design

## Outcome

- **Files:** `README.md` (the promise under the title; *Stability*
  without a version), `docs/GUIDE.md`, `docs/guide/{glossary,
  first-network,first-simulation,install,concepts,sections,solvers,
  limitations,pcf-without-code}.md`, the new
  `docs/guide/first-simulation/elbow/` (7 files),
  `tests/project/{test_first_simulation,test_diagrams,test_readme,
  test_docs_form}.py`, `docs/tasks/0239-try-it-notebook.md` (a note),
  CHANGELOG.
- **Glossary:** *Material interface*; the four reader links that meant
  materials (sections, solvers, first simulation, the PCF page) point
  to it.  The fittings' *Interface* entry says the two apart.
- **GUIDE.md:** the promise, the way to ask, the path (step 0 *Why
  hexmesh?*) with times, one "start with" table, "I want to…", the
  chapters, *To look up*; the Mermaid diagram gone; every old `<a id>`
  kept.
- **Tests:** two new in `test_first_simulation.py` (the folder equals
  the page's blocks byte for byte, and holds those seven only; the fetch
  loop names them).  Planted `0.005 → 0.006` in `0/U`: the test failed
  naming `0/U`; restored, it passed.  The docs tests (`DOCS_TESTS`):
  373 passed, 29 skipped.  The site builds, links and anchors checked.
- **Looked at** on the built site (headless Chromium, 1400 and 390 px,
  light and dark; screenshots in scratch only): the promise reads first,
  then the way to ask, then the path.  At phone width the path's four
  columns wrapped long *Takes* cells into tall rows, so they became
  short ("under a minute", "a 4 s script"), with the measured detail in
  the line below the table.  Dark mode: links and table headers
  readable.
- **Follow-up:** none new; 0239 places the Colab badge.
