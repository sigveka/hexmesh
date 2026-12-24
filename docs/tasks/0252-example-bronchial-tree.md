# 0252 — Example: an idealised bronchial tree (symmetric Weibel airways)

- **Status:** done
- **Decision:** none new: a showcase within today's fittings, as tasks
  [0140](0140-rocket-injector-manifold.md) and
  [0251](0251-example-race-engine-header-and-plenum.md).  Closest to the
  vascular-networks expansion ([decision 0018](../decisions/0018-future-vascular-networks.md));
  it doesn't change it.
- **Depends on:** none.  Not alongside another task that regenerates
  the gallery (0244, 0240, 0251, 0253): take turns.
- **Blocks:** none.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  The user (2026-12-14) chose this from the design session's
list of applications.  It shows what no example does at scale:
**repeated branching**, one inlet to 16 or 32 outlets, generation by
generation, with the cell count known before meshing.  It pairs with
the idealised aorta and points toward decision 0018.

**Not the existing `bifurcation_tree`.**  `hexmesh/examples/networks/bifurcation_tree.py`
(the Features page) is a two-level, one-diameter tree flat in one
plane, showing how wyes and bends connect.  This one is an application:
a 3-D tree of four or five generations, its sizes from a cited table,
with reducers and a 90° turn of plane per generation.  Link each from
the other's docstring; leave `bifurcation_tree` as it is.

**Where.**  `hexmesh/examples/applications/bronchial_tree.py` (new),
the applications package's docstring, `docs/gallery/build.py`
(`CATEGORIES`, the entry, a cut-away), `docs/gallery/APPLICATIONS.md`
(generated), the GUIDE's *Examples* table, the example registry and
`tests/data/examples_*.json`, `CHANGELOG.md`.

**Building the gallery** (from task 0244, 2026-12-14): `build.py`
refuses uncommitted changes in `hexmesh/`, `pyproject.toml` or
`docs/gallery/*.py` (unless `--allow-dirty`), so commit the code first,
then build.  Run it in `--only` parts from one commit, with `--jobs 1`
(4 jobs double each example's time); a full run is over 10 minutes.

**Do.**
1. **The model.**  Weibel's symmetric model ("model A"): each
   generation's diameter and length from his table, generations 0 (the
   trachea) to 4, or 5 if the cell count stays near the other
   applications' (say so).  Cite Weibel (1963) in the docstring and add
   it to `docs/references.bib` if it isn't there; take the numbers from
   a source you can quote, not from memory, and say which under *Agent
   notes*.  Fluid only (air); no wall region (a real airway's wall
   isn't a pipe wall).
2. **Each split:** a `Wye` (its daughters equal its inlet, so a
   `Reducer` just after each daughter, down to the next generation),
   with the branching angle Weibel or later idealised models give (or
   about 70° between daughters, inside the wye's 30–120°).  Turn each
   generation's plane 90° from its parent's (`roll`), as real airways
   do and the wye allows.  Check the tree doesn't intersect itself;
   lengthen a generation's straight if it must, and say by how much.
3. **Build it generation by generation in a loop,** not by hand: the
   code is part of the showcase (how few lines build 31 wyes).  Name the
   inlet `trachea` and the outlets by their path (`g4_LRRL` or similar:
   say the scheme in the docstring).
4. **Pictures:** the overview, the trachea's section, and a cut-away
   through the first two splits.  A flow picture (steady inspiration at
   a resting flow rate) is welcome, not required: if made, "an
   illustration, not a validation result"; keep the numbers, delete
   the run.
5. **The usual for an application:** `CATEGORIES["applications"]`, the
   GUIDE's *Examples* table, the registry and its test data, the
   gallery's metrics, `python3 -m hexmesh.examples.applications.bronchial_tree`
   runs.
6. CHANGELOG *Unreleased*: one line.

**Accept.**
- It builds and meshes all-hex with 16 or 32 outlets, passes the
  examples' usual check and appears in the gallery with its pictures
  and numbers.
- `cell_count()` equals the meshed count (as every example).
- The caption says it's the idealised symmetric model, not a patient's
  airways, and that each split is a wye then a reducer.
- The examples tests, the docs tests and the fast suite pass.

## Agent notes

- **The sizes' source** (step 1): Weibel's book isn't open access, and
  the repository has no copy.  The sizes come from Makevnina 2018
  (`makevnina_2018`), open access, Table 1, "Dimensions of human airways
  with regular dichotomy [2]", where [2] is Weibel 1963.  It counts the
  trachea as generation 0.  Generations 0 to 5: diameter 1.8, 1.22,
  0.83, 0.56, 0.45, 0.35 cm; length 12.0, 4.76, 1.90, 0.76, 1.27,
  1.07 cm.  Both are in `references.bib`; Weibel's entry says it wasn't
  read.
- **Five generations, 32 outlets:** 98 928 cells, within the other
  applications' range (the exhaust header has 130 944).  Each section is
  `n_arc` 6, `n_radial` 3, at every generation, so a reducer narrows
  radius only, as `Reducer` requires.
- **The angle:** 70° between daughters, the task's fallback (the
  Makevnina paper uses 65° from the parent's axis per daughter, i.e.
  130°, which is outside the wye's 30°–120°).
- **Lengths** (step 2): each daughter is the shortest the wye allows,
  `R·(cot 35° + 1)`, plus 10 %; the reducer is 0.6 of the new diameter;
  a straight takes what's left of Weibel's length.  Generations 2, 3
  and 4 have nothing left, so they're longer than his: 26.3 mm, not
  19.0; 17.8 mm, not 7.6; 12.9 mm, not 12.7.  `LENGTHENED` holds these,
  and the docstring says them.  Generations 1 and 5 keep Weibel's
  lengths.
- **No self-intersection:** a centreline check over every pair of pieces
  more than two joints apart, each segment's radius allowed for: the
  smallest gap is 1.1 mm, between a main bronchus and a generation-2
  daughter.
- **Names:** the inlet is `trachea`; outlets are `g5_` then L or R for
  each split from the trachea down (`g5_LRRLR`); a wye's ports are
  `[left, right]`.
- **The cut-away** cuts the first split along its plane (y < 0); the
  second splits, turned 90°, show whole on each side.

## Questions for design

## Outcome

- **Files:** `hexmesh/examples/applications/bronchial_tree.py` (new);
  the applications package's docstring and `CATEGORIES`; the GUIDE's
  *Examples* row; `bifurcation_tree`'s docstring points to it;
  `tests/data/examples_built.json` (its entry);
  `tests/project/test_examples.py` (two tests: the 32 outlets' names,
  Weibel's sizes and `LENGTHENED`); `tests/assembly/test_second_order.py`
  (`WYES`: its 31 wyes); `docs/references.bib` (`weibel_1963`,
  `makevnina_2018`); CHANGELOG; the gallery: APPLICATIONS, GALLERY,
  FEATURES, `metrics.json`, six PNGs (0.8 MB).
- **Measurements:** 98 928 cells, predicted = meshed; 128 fittings
  (31 wyes, 62 reducers, 35 straights); min SICN 0.183, min SJ 0.165
  (in a wye), max aspect 8.3; built in 81 s.  checkMesh (OpenFOAM 2406,
  `-keepOrientation` not needed: no cell would invert): Mesh OK,
  non-orthogonality 75.9°, skewness 2.06, aspect 11.5.  Each of the 31
  wyes warns of 75° non-orthogonality predicted at its crotch, the wye
  layout's own figure.
- **Tests:** the example tests for it pass (75 in `tests/project`, 90 in
  the second-order, platform and examples tests); the whole suite before
  the push.
- **Surprises:** none in hexmesh.  Weibel's generations 2 to 4 are too
  short for a wye at their diameter (see *Agent notes*).
- **Not done:** the flow picture (optional).
- **Follow-up, proposed:** none.
- **CI:** run 51662956065 on `next` at 45a37ec, every job green, macOS
  included; the docs run 51662956119 green; `main` promoted to 45a37ec
  on 2026-12-24.
