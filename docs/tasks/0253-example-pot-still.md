# 0253 — Example: a whisky pot still's neck, lyne arm and worm

- **Status:** ready (not blocking 1.0; best before the 1.0 posts,
  [0241](0241-launch-posts.md))
- **Decision:** none new: a showcase within today's fittings, as tasks
  [0140](0140-rocket-injector-manifold.md) and
  [0251](0251-example-race-engine-header-and-plenum.md).
- **Depends on:** none.  Not alongside another task that regenerates
  the gallery (0244, 0240, 0251, 0252): take turns.
- **Blocks:** none.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  The user (2026-12-14) chose this from the design session's
list of applications: an instantly recognised object, and a long
copper helix, the geometry the helical-pipe validation case already
checks for laminar flow, so the gallery can link a picture to evidence.

**Where.**  `hexmesh/examples/applications/pot_still.py` (new), the
applications package's docstring, `docs/gallery/build.py`
(`CATEGORIES`, the entry, a cut-away), `docs/gallery/APPLICATIONS.md`
(generated), the GUIDE's *Examples* table, the example registry and
`tests/data/examples_*.json`, `CHANGELOG.md`.  Read
`validation/helical_pipe/mesh.py` for how the helix is built (a
`SplinePipe` through points of the exact helix, clamped to its
tangent); use the public API only, so if it needs a private helper,
say so under *Agent notes* rather than import it.

**Building the gallery** (from task 0244, 2026-12-14): `build.py`
refuses uncommitted changes in `hexmesh/`, `pyproject.toml` or
`docs/gallery/*.py` (unless `--allow-dirty`), so commit the code first,
then build.  Run it in `--only` parts from one commit, with `--jobs 1`
(4 jobs double each example's time); a full run is over 10 minutes.

**Do.**
1. **Illustrative dimensions** of a small distillery's spirit still:
   the neck's top (about 150–250 mm bore), the lyne arm (a few metres,
   sloping down a few degrees), the worm (about 100 mm bore narrowing
   to 50 mm, a few metres of coil diameter, several turns).  Say in the
   docstring they're illustrative; no distillery or brand named.
2. **The parts:** the top of the swan neck as a `Reducer` (the pot
   itself is out of scope: the network starts at the neck, inlet
   `neck`); a `Bend` over into the lyne arm (`Straight`); a `Bend` down
   into the worm; the worm as a helical `SplinePipe` (several turns,
   tapering with a `Reducer` before it, or along it if a sweep allows);
   a `Straight` out of the bottom, outlet `spirit`.
3. **Layers:** vapour (fluid) and a copper wall (about 3 mm), two
   regions.  The worm tub's water is out of scope (a pipe inside a
   tank isn't meshable today; decision 0035's pipe-in-pipe is later):
   the caption says the worm is shown without its tub.
4. **Pictures:** the overview, the neck's section, and a cut-away of a
   few turns of the worm showing the copper.  Link the helical-pipe
   validation case from the caption ("the worm's geometry is the one
   checked in …").  A flow picture is welcome, not required: if made,
   "an illustration"; keep the numbers, delete the run.
5. **The usual for an application:** `CATEGORIES["applications"]`, the
   GUIDE's *Examples* table, the registry and its test data, the
   gallery's metrics, `python3 -m hexmesh.examples.applications.pot_still`
   runs.
6. CHANGELOG *Unreleased*: one line.

**Accept.**
- It builds and meshes all-hex in vapour and copper regions, passes
  the examples' usual check and appears in the gallery with its
  pictures and numbers.
- The worm is a true helix (its points on the helix within the
  spline's tolerance, as the validation case checks), and the caption
  links the validation case.
- The caption says the dimensions are illustrative and the tub is left
  out.
- The examples tests, the docs tests and the fast suite pass.

## Agent notes

## Questions for design

## Outcome
