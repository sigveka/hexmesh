# 0239 — A try-it notebook that opens in Colab

- **Status:** ready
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

## Questions for design

## Outcome
