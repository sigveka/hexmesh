# 0243 — The user guide before 1.0: a promise first, one way in, a way out when stuck, the first case to copy

- **Status:** ready (before 1.0; after 0233)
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

## Questions for design

## Outcome
