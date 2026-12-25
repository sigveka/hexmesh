# 0253 — Example: a whisky pot still's neck, lyne arm and worm

- **Status:** done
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

- **Dimensions** (illustrative, in the docstring): neck top 250 mm bore,
  a 500 mm reducer to the lyne arm's 150 mm; a 95° bend (radius 300 mm)
  over into a 2.5 m lyne arm sloping 5° down; an 85° bend (250 mm) down
  into the tub; a 300 mm reducer to the worm's 100 mm and a 200 mm drop;
  a bend (200 mm) from vertical into the helix's tangent; the worm, four
  turns 1.2 m across at a 250 mm pitch (15.1 m of tube); a 250 mm
  reducer to 50 mm and a 400 mm straight out, `spirit`.  Copper is 3 mm
  at every bore.
- **The taper is outside the worm** (step 2 allowed either): `SplinePipe`
  keeps its spec along its length, so the worm is 100 mm throughout,
  and the 100 → 50 mm reducer follows it.  The helix stays whole.
- **Placing the helix:** the helix is fitted to the network, not the
  reverse.  The bend into the worm turns from straight down by 90° − β,
  where tan β = pitch / (2π R) (3.8°), toward +x.  The helix then starts
  at that bend's outlet, heading along its direction (`worm()`), so the
  spline's inlet tangent is the helix's exactly.  Its first point is the
  bend's outlet position, bit for bit.
- **Public API only** in the example.  The test of the true helix uses
  `hexmesh.assembly.fittings._cubic_spline`, as the validation case's
  `spline_deviation` does; a test may, an example shouldn't.
- **Clearance:** the turns are 250 mm apart, centre to centre, with a
  106 mm outer diameter, which leaves a 144 mm gap.  The drop and its
  bend sit above the helix's start, and the outlet leaves the bottom
  turn along its tangent.
- **The cut-away** keeps the far half of the first two turns, so the
  copper ring shows at each cut.

## Questions for design

## Outcome

- **Files:** `hexmesh/examples/applications/pot_still.py` (new);
  the applications package's docstring and `CATEGORIES`; the GUIDE's
  *Examples* row; `tests/data/examples_built.json` (its entry);
  `tests/project/test_examples.py` (two tests: the worm within 1e-3
  bore of the helix, the validation case's `DEV_LIMIT`; the regions
  and the two ends); CHANGELOG; the gallery: APPLICATIONS, GALLERY,
  FEATURES, `metrics.json`, six PNGs (0.7 MB).
- **Measurements:** 92 352 cells, predicted = meshed; 10 fittings; the
  worm's spline is within 1.9e-4 bore (0.019 mm) of the exact helix.
  Gallery: min SICN 0.078 (mean 0.31; the thin copper cells), min SJ
  0.770, max aspect 21; built in 88 s.  checkMesh (OpenFOAM 2406):
  Mesh OK, non-orthogonality 28.2°, skewness 0.52, aspect 19.5; no cell
  would invert.
- **Tests:** the example tests pass (72 in `tests/project`, and its
  platform and order-2 tests); the whole suite before the push.
- **Surprises:** none.
- **Not done:** the flow picture (optional).
- **Follow-up, proposed:** none.
- **CI:** run 51708602314 on `next` at 7397335, gate green (both macOS
  jobs got no runner and weren't counted); the docs run 51708602232
  green; `main` promoted to 7397335 on 2026-12-25.
