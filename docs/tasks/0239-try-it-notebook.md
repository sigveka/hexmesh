# 0239 — A try-it notebook that opens in Colab

- **Status:** done (the Colab run itself waits for main; below)
- **Decision:** [0077](../decisions/0077-reach-at-1-0.md) item 4
- **Depends on:** none (it installs the latest release's wheel; after
  0238, `pip install hexmesh`).
- **Blocks:** 0236 part B.  Before 1.0.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  Trying hexmesh today means a Python setup and an install.  A
notebook that runs in a browser lets a visitor see a structured hex
mesh of a tee, with its cell count, in about a minute.

**Where.**  `docs/notebooks/try-hexmesh.ipynb` (new),
`hexmesh/examples/sections/insulated_tee.py` (the network it builds),
`README.md` (*Get started*), `docs/guide/install.md`,
`docs/site.py` (if a notebook needs excluding or linking),
`tests/project/` (a test that runs the notebook's code).

**Do.**
1. **Check Colab first:** in a fresh Colab runtime, `pip install` the
   latest release's wheel and `gmsh`, then `import gmsh;
   gmsh.initialize()` and mesh a `Straight`.  Record the versions and
   the time under *Agent notes*.  If gmsh won't run there (a missing
   system library that `apt-get` can't add in a cell), try Binder
   (`requirements.txt` or `environment.yml` beside the notebook) and
   say which you chose.
2. **The notebook**, five short cells with a sentence each:
   - install (one cell, quiet, pinned to the release);
   - build the README's insulated tee and print
     `Assembly.cell_count()`, before any geometry;
   - mesh it and print the meshed count, which equals the prediction,
     and the quality report;
   - show the mesh: a picture of the cross-section and the tee's
     surface, by the gallery's own renderer if it works headless there,
     else matplotlib from the mesh's nodes;
   - "next": links to the guide, the gallery and `hexmesh estimate
     example`.
   No OpenFOAM in it.
3. **The badge:** an *Open in Colab* badge in *Get started*, and one
   line in the guide's *Installation* ("try it without installing").
   The badge's image is a local file, as the site serves no request
   from elsewhere (task 0223).
4. **A test** that executes the notebook's code cells, the install cell
   skipped, with the repository's hexmesh.  It keeps the notebook in
   step with the API.
5. Store the notebook without outputs, so it diffs cleanly; Colab runs
   it fresh.

**Accept.**
- The badge opens the notebook in Colab, and *Run all* finishes with the
  two counts equal and a picture, on a fresh runtime, in under 3 minutes
  (measured, in *Outcome*).
- The test passes in CI; the site build passes.

**Out of scope.**  OpenFOAM in the browser; more notebooks.

## Agent notes

- (From task 0243, 2026-12-14.)  0243 ran before this task, so its step
  8 is left here: when the notebook exists, put its *Open in Colab* badge
  at the head of `docs/GUIDE.md`'s *Learning path*, as "no install".
  Done: a line above the table.
- **Step 1, without Colab itself (2026-12-15).**  This session can't
  open a Colab runtime: it needs a Google sign-in in a browser.  So the
  check ran in a fresh `python:3.12-slim` container (Docker, Python
  3.12.14), which is barer than Colab, with matplotlib added first as
  Colab has it:
  - `pip install` of the 0.9.0 wheel brings gmsh 4.15.2 from PyPI;
  - `import gmsh` then fails: `libGLU.so.1` is missing, and after it
    `libGL.so.1` and `libgomp.so.1`.  gmsh's wheel links them, though
    hexmesh never opens a window.  Which of them Colab lacks wasn't
    checked here (the user's run will tell);
  - `apt-get install libglu1-mesa libgl1 libgomp1 libxcursor1 libxft2
    libxinerama1` in a cell is enough.  `ldd` then finds every library.
  So it stays on Colab, not Binder.  The install cell runs `import gmsh`
  in a child Python and calls `apt-get` only if that fails.  A runtime
  with the libraries pays nothing.
- **The picture is matplotlib from the mesh's arrays,** not the
  gallery's renderer (that needs VTK and a clone).  It shows two panels:
  - the inlet's `quad4` faces per material, in the gallery's colours;
  - the `insulation_wall` faces (1140 quads) as a `Poly3DCollection`.
  `Assembly.to_mesh()` returns the mesh as a value, so the notebook
  writes no file.
- **The badge** is `docs/badges/colab.svg`, from `tools/badges.py` like
  the others.  It reads "open in | Colab", white on `#b35a00` (4.8:1).
  The site serves no outside picture, so it is local (task 0223).
- **Release:** the install cell pins the README's wheel URL, and a test
  checks they agree.  `docs/RELEASING.md` §2 now lists the notebook
  among the places a version bump changes.

## Questions for design

## Outcome

Done 2026-12-15.  One check is the user's, once `main` has the
notebook: open the badge, choose *Run all* in a fresh Colab runtime,
and note the time here.

- **The notebook,** `docs/notebooks/try-hexmesh.ipynb`, has five steps
  with a sentence each, and four code cells.  It is stored without
  outputs, so it diffs cleanly.
  1. install 0.9.0, adding the system libraries if gmsh won't import;
  2. build the README's insulated tee and print `cell_count()` before
     any geometry: 13,164;
  3. `to_mesh()`, print the meshed count (13,164, asserted equal) and
     the quality report (minSICN worst 0.107, all three materials OK);
  4. the picture: the inlet's section and the outer surface;
  5. links to the first-network chapter, the gallery and `hexmesh
     estimate example`.
  No OpenFOAM.
- **Measured, fresh container** (`python:3.12-slim`, 2026-12-15; this
  machine; a stand-in for Colab): *Run all* took **61 s**, against a
  limit of 3 minutes.
  - install, `apt-get` included: 48 s;
  - build: 0.9 s;
  - mesh and check: 10.4 s;
  - picture: 1.3 s.
  The counts were equal, and the picture was drawn and looked at.  On
  Colab the `apt-get` step may not run, and its single core may be
  slower than this machine's.
- **Links:**
  - the *Open in Colab* badge in the README's *Get started*;
  - a line at the top of the guide's *Installation*;
  - a line above the *Learning path* table in `docs/GUIDE.md` (task
    0243's step 8).
  All three point at
  `colab.research.google.com/github/sigveka/hexmesh/blob/main/docs/notebooks/try-hexmesh.ipynb`.
- **Tests:** `tests/project/test_notebook.py`, 7 tests, in the docs job:
  - stored without outputs;
  - five steps, install first, no OpenFOAM;
  - the same wheel and version as the README;
  - the badge on its three pages, as a local picture;
  - the four code cells after the install run with the repository's
    hexmesh: equal counts and a two-panel figure (about 12 s).
- **Site:** builds on Essens 0.1.7 and passes its checks.  The badge is
  a local asset.
- **Files:**
  - new: the notebook, `docs/badges/colab.svg`,
    `tests/project/test_notebook.py`;
  - `tools/badges.py`, `tools/ci_changes.py`;
  - README, `docs/guide/install.md`, `docs/GUIDE.md`,
    `docs/RELEASING.md`, CHANGELOG.
- **After 0238 (PyPI):** the install cell becomes `%pip install -q
  hexmesh==X.Y.Z`, and the test's wheel check follows the README.

