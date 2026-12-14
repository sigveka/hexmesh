# 0252 — Example: an idealised bronchial tree (symmetric Weibel airways)

- **Status:** ready (not blocking 1.0; best before the 1.0 posts,
  [0241](0241-launch-posts.md))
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

## Questions for design

## Outcome
