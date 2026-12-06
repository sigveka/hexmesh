# 0217 — Paths to first use: one install story, *Get started*, a slimmer first chapter, a user glossary

- **Status:** done (2026-12-06)
- **Decision:** [0067](../decisions/0067-docs-paths-to-first-use-and-diagrams.md)
  (points 1–5)
- **Depends on:** — (0218's pages are linked once they exist; until then
  the path points to the current chapters)

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  Decision 0067's assessment found five problems:
- `guide/install.md` tells guide readers to install "from a checkout",
  against the README's wheel setup;
- the README's install comes at line 338 of 598;
- *Your first network* mixes the first mesh with process pools, node
  corrections, OCC accuracy and second order;
- users meet meshing terms with no definition.

**Where.**  `README.md`, `docs/GUIDE.md`, `docs/guide/install.md`,
`docs/guide/first-network.md` and the chapters that receive its
sections, a new `docs/guide/glossary.md`, `tests/project/test_readme.py`
(its link and snippet checks).

**Do.**
1. **The paths.**  A short table at the top of GUIDE, and in the
   README's *Get started* (step 2), gives each kind of reader its first
   page: using, simulating, plant data without code, an agent,
   volunteering, contributing.
   - Simulating and plant data point to 0218's pages once they exist;
     until then, to `solvers.md` and `plant-data.md`.
2. **README *Get started*,** straight after the features table, in
   about 10 lines:
   - the wheel install (the same command as *Use hexmesh*);
   - `hexmesh estimate example`;
   - the path table or a link to it.
   The full *Install* section stays.  Keep the README's tests passing:
   the versions are checked, and so are the links.
3. **One install story:** `guide/install.md` opens with the README's
   three setups (link them, or say them as briefly), wheel first.
   - Its `pip install -e .` lines move under "from a clone".
   - It says what `hexmesh doctor` prints, since step 1 of the learning
     path promises it.
4. **Slim *Your first network*:**
   - keep the quick start, `to_mesh()` and *How it works* (the pipeline
     table);
   - move the process-pool example to `studies.md`, and *What hexmesh
     changes in gmsh's mesh* and the accuracy list to a new *How
     hexmesh meshes* section (in `sections.md`, or its own short page:
     say which and why);
   - move *Second order* to `solvers.md`;
   - leave anchors for every moved heading (`<a id=…>`, as GUIDE's
     *Moved sections* table does), so old links still land;
   - end with "open it in gmsh or ParaView" and **Next:** the first
     simulation.
5. **`docs/guide/glossary.md`:** the terms a user meets.
   - Define at least: O-H face, `n_arc`, `n_radial`, `n_layers`, core
     and shell, interface, port, fitting, fill, physical group and
     patch, region, SICN, scaled Jacobian, non-orthogonality, CHT.
   - Each entry: one or two sentences, and where it is explained in
     full.
   - Link the first use of each term in the guide's chapters, with the
     hover text (`[SICN](glossary.md#sicn "Signed inverse condition
     number: …")`, task 0199's form).
   - Add the glossary to GUIDE's chapter list and the site's sidebar
     order (`docs/site.py` `ORDER`).
6. **The README's *Website* row:** if 0216 hasn't deployed the site when
   this lands, mark the row "from (date)" or hold it back.  No dead link
   on the front page.

**Accept.**
- `test_readme` and the docs-checkout tests pass.  The site builds with
  every link and anchor resolved (`python3 docs/site.py`).
- `grep -n "pip install -e \." docs/guide/install.md` shows it only
  under "from a clone".
- *Your first network* is under about 90 lines, and every moved
  heading still resolves at its old anchor.
- Under *Outcome*: the README's line number of *Get started*, and the
  glossary's term count.

**Out of scope.**  The new pages (0218), diagrams and pictures (0219),
rewriting other chapters beyond the moves.

## Agent notes

- **Design session, 2026-12-06 (decision 0070):** write new text visual
  first: lists, tables, short paragraphs (about 60 words at most).
  Task 0225 follows with a *Concepts* page and reorders the path.

- **Where *How hexmesh meshes* went:** a section at the end of
  `sections.md`, not a page of its own.  Task 0225 builds a *Concepts*
  page from figures and reorders the path; a short page now would be
  moved again.
- **Written visual first** (decision 0070): *Get started* and GUIDE's
  reader table are tables; `install.md` is tables and lists; the
  first chapter's intro is a list and *Why structured hex?* a table.
- **The glossary is headings, not a table:** Essens drops `<a id>` in
  a table cell, so all 50 links into a table glossary broke on the site
  (integration note).
- **Fixed on the way:** the PCF page said a core's `n_radial` runs "from
  the core's centre"; it runs from the central square to the wall.

## Questions for design

## Outcome

**Files.**
- `README.md`: *Get started* at **line 52** (after the features table):
  the wheel line, `hexmesh estimate example`, and a table of six
  readers' first pages.  In *Contents*.  `docs/RELEASING.md` names it
  among the install lines to bump.
- `docs/GUIDE.md`: the same reader table at the top, a glossary line,
  and the glossary in the chapter list (120 lines, the test's limit 150).
- `docs/guide/install.md`, rewritten:
  - the three setups first, the wheel's first;
  - `hexmesh doctor`'s output shown, with what each status means;
  - the extras as a table (`[preview]` and `[study]` added);
  - `pip install -e .` only under *From a clone* (the grep shows line
    77 only);
  - the versions as a table.
- `docs/guide/first-network.md`: 165 → **101 lines**, above the
  "about 90" asked.  Most of what is left is the quick start's code and
  two tables.
  - Kept: the quick start, `to_mesh()`, *How it works*, *Why structured
    hex?*.
  - Added: *Look at it* (gmsh, ParaView) and **Next:** *Your first
    simulation*.
  - Moved:
    - the process pool to `studies.md` (*Many assemblies at once, by
      hand*);
    - the accuracy list, gmsh's mesh corrections and the worst-cell
      example to `sections.md` (*How hexmesh meshes*);
    - *Second order* to `solvers.md` (*Second order*).
  - The old anchors still land: `how-it-works`, `quick-start`,
    `why-structured-hex` and `without-a-session-to_mesh` are unchanged.
    The moved parts weren't headings; anchors `second-order` and
    `what-hexmesh-changes-in-gmshs-mesh` stay at the pointer.
- `docs/guide/glossary.md`: **19 terms**.  The 16 asked, plus open end,
  conformal, first cell and roles file.  Each term has a heading, a
  sentence or two, and *In full*.  It is in the sidebar (`docs/site.py`
  `ORDER`) and points to the validation glossary.
- **Term links:** the first use of each term in each chapter links the
  glossary with hover text: 50 links in 10 chapters.  A script did it,
  skipping code, headings, tables and existing links, and every link
  was read.  Two were removed: "region of" meaning an area, and a
  doubled link.

**Checks.**
- `test_readme`, `test_docs_checkout`, `test_docs_site`, and the two
  new pages' tests: 89 passed (19 skipped).
- The site builds: 378 pages, every link and anchor resolved.
