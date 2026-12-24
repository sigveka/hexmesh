# 0266 — Shape variants on one mesh layout: the check before meshing, the warm start, the docs

- **Status:** ready (before 1.0)
- **Decision:** [0084](../decisions/0084-shape-variants-one-mesh-layout.md)
- **Depends on:** none.  Not alongside another task that changes
  `hexmesh/study/`.
- **Blocks:** 0236 part B.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  Two variants of a study with the same topology key have the
same cells in the same order, by construction.  hexmesh uses that for
the aligned export only.  Nothing checks it before meshing, a converged
solution can't start the next shape, and the docs barely mention it.
Decision 0084 has the reasons.

**Where.**  `hexmesh/study/` (the study file's schema, preflight, the
CLI), `hexmesh/study/openfoam.py` (the warm start),
`docs/api/study-runner.md`, `docs/guide/studies.md`, `docs/WHY.md`,
tests in `tests/validation_suite/test_study.py`, `CHANGELOG.md`.

**Do.**
1. **Measure first:** mesh two variants of one example with the same
   key (a bend at 60° and 90°, say), convert both to OpenFOAM the way
   the study's case stage does, and compare `owner`, `neighbour` and
   `boundary`.  Record the result under *Agent notes*.  If they differ,
   stop and write under *Questions for design*: the warm start then
   needs a cell map.
2. **The check:** `"layout": "fixed"` in the study file.  Preflight
   computes each variant's `topology_key`.  On a mismatch it fails
   before meshing, naming the first variant whose key differs from the
   first variant's and the parameters whose values differ between them.
   Without the setting, preflight prints the number of topology groups.
   Tests: a sweep of a geometry parameter passes; a sweep that also
   changes `n_arc` fails and names `n_arc`.
3. **The warm start:** a `hexmesh study` subcommand (name it; say why in
   *Agent notes*) that copies a finished variant's latest fields into
   another variant's initial time.  It refuses when the keys differ or
   the cell and face order differs.  An optional study setting chains
   it through the variants in parameter order.  Tests with a tiny case
   (no solver run needed: write fields, copy, compare).
4. **One measurement:** on the laminar bend (task 0044's case, or the
   smallest validation case with a sweep), run two neighbouring variants
   from scratch and warm-started.  Report the iterations or time to
   converge for each in *Outcome*.  If the saving is small, say so; the
   feature stays, but the docs shouldn't promise speed.
5. **The docs:**
   - a *One mesh layout, many shapes* section in `docs/guide/studies.md`:
     which parameters keep a layout (geometry) and which don't (counts,
     `n_outer`, layouts, layers); the check; the warm start; the aligned
     export; uses (shape optimisation, sweeps whose results line up cell
     for cell, surrogate training data);
   - one line in `docs/WHY.md`;
   - the API page's schema entry for `layout` and the new command.
6. **Outside the 1.0 promise** (decision 0084, point 4): don't add the
   new names to `docs/api-1.0.json`.  Mark them in the API page as not
   promised, as other unpromised names are.

**Accept.**
- Preflight refuses a mixed sweep before meshing, with the parameter
  named.
- A warm-started variant runs, and the copy is refused for different
  keys.
- The measurement of step 4 in *Outcome*, with the case and its sizes.
- `git diff v0.9.0 -- docs/api-1.0.json` shows nothing from this task.

**Out of scope.**  Mesh morphing in hexmesh (decision 0084, option C);
solvers other than OpenFOAM.

## Agent notes

## Questions for design

## Outcome
