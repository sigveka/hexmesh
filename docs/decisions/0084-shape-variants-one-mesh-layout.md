# 0084 — Shape variants on one mesh layout: a check before meshing, a warm start, and the docs

- **Status:** accepted (2026-12-24, the user: "I want them as tasks
  prior to 1.0")
- **Date:** 2026-12-24
- **Tasks:** [0266](../tasks/0266-shape-variants-check-and-warm-start.md)
- **Builds on:** [0025](0025-study-runner.md) (the topology key and the
  aligned export)
- **Relates to:** [0030](0030-future-simulation-suite.md) (the study
  layer and its adapters), [0042](0042-road-to-1-0.md) (what 1.0
  promises)

## Context

Moola et al. [`moola_and_gupta_etal_2026`] update a plant's mesh from
one growth stage to the next with its connectivity fixed, and present
that as the method's main advantage over remeshing.  hexmesh has the
same property by construction: topology (corners, layouts, layer stack,
counts) is separate from geometry (CLAUDE.md, *Parameter separation*).
Task 0007 tests it.  Decision 0025 builds on it: every study variant
gets a **topology key** (`hexmesh.study.stages.topology_key`), and
`hexmesh study export` writes one aligned array per key, for surrogate
models (`docs/guide/studies.md`).

Three things are missing:

1. **Nothing says before meshing whether a sweep stays aligned.**  A
   user who sweeps a bend angle and, by mistake, a count gets several
   topology groups and finds out only from the manifest, after the
   mesh stage.
2. **A converged solution can't carry over to the next shape.**  Two
   variants with one key have the same cells in the same order, so the
   previous variant's fields are a valid initial condition for the next
   one, cell for cell.  Today the user starts each variant from
   scratch, or interpolates with OpenFOAM's `mapFields`, which is
   slower and only approximate.
3. **The docs don't sell it.**  "Same mesh layout, many shapes" is the
   basis of shape optimisation, design sweeps whose results line up
   cell for cell, and training data for surrogates.  It appears in one
   bullet of the studies page and nowhere in WHY.md.

## Options

### A. Docs only
A section in the studies page and a line in WHY.md.  Cheap, but leaves
gaps 1 and 2.

### B. A check before meshing, a warm start in the OpenFOAM adapter, and the docs
- The study file can say the sweep must stay on one layout; preflight
  then fails before meshing and names what broke it.
- `hexmesh study` gets a step that starts a variant's case from another
  variant's solution, when their keys match.
- The docs as in A.

### C. Mesh morphing inside hexmesh
Displacement fields and interpolation between variants in the core.
Decision 0030's constraint 1 keeps sampling and solver control out of
the generator.  This would be the first step across that line, and it
is a larger change than 1.0 allows.

## Decision

**B**, before 1.0:

1. **The check.**  A study file may set `"layout": "fixed"`.  Preflight
   then computes every variant's topology key; it already builds every
   assembly, so this is cheap.  If the keys differ, preflight fails
   before any meshing.  The message names the first variant whose key
   differs from the first variant's, and the parameters whose values
   differ between the two.  Without the setting, preflight prints how
   many topology groups the study has.
2. **The warm start.**  `hexmesh study warm-start` (the name is the
   task's to settle) lives in `hexmesh.study.openfoam`, the OpenFOAM
   adapter (decision 0030, constraint 6).  It takes the case of a
   finished variant and the case of a variant with the same key, and
   copies the first one's latest fields into the second one's initial
   time.  It refuses when the keys differ, and when the two cases'
   cell order differs (`owner`, `neighbour` and the boundary's face
   order must be equal).  An optional study setting does this for every
   variant in parameter order.
3. **The docs.**  A *One mesh layout, many shapes* section in the
   studies page: what keeps a layout fixed (geometry parameters) and
   what doesn't (counts, `n_outer`, layouts, layers), the check, the
   warm start, the aligned export.  One line in WHY.md, and the angle
   offered to the launch posts (task 0241).
4. **Outside the 1.0 promise.**  The new study setting and command are
   *importable but not promised* at 1.0 (`docs/STABILITY.md`).  They
   don't enter `docs/api-1.0.json`, so task 0236's "fixes only since
   0.9.0" holds.  Promising them is for a 1.x release, after use.

## Consequences

- No DESIGN.md change.
- Task 0266.  Task 0236 part B waits for it.
- The study manifest gains no field; the check reuses the topology key.
- The warm start depends on OpenFOAM's mesh conversion numbering cells
  the same way for two meshes with the same connectivity.  The task
  measures that before building anything on it.
- **Future expansions:**
  - Decision 0030: fits it.  The check stays in the study layer, which
    talks to hexmesh through the topology key; the warm start is
    solver-specific, so it goes in the OpenFOAM adapter (constraints 2
    and 6).
  - Decision 0018 (vascular): variant studies of a vessel tree gain the
    same check.
  - Decision 0019 (agent SDK): the preflight message gives an agent the
    parameter to fix.
  - Decisions 0021, 0035: none.

## Verified vs. assumed

- Checked in the code on 2026-12-24: `topology_key`
  (`hexmesh/study/stages.py`), the `run`, `status` and `export`
  subcommands (`hexmesh/study/cli.py`), and the studies page's
  description of the aligned export.
- Read in Moola et al. (arXiv preprint, CC BY 4.0): Sect. 3–3.5 and
  Table 1.  The growth-stage results (Sect. 4) only in summary.
- Assumed, checked by the task: that OpenFOAM's conversion keeps the
  cell and face order for equal connectivity, and that a warm start
  saves iterations on a nearby shape.
