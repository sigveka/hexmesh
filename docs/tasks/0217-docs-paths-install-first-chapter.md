# 0217 — Paths to first use: one install story, *Get started*, a slimmer first chapter, a user glossary

- **Status:** ready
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

## Questions for design

## Outcome
