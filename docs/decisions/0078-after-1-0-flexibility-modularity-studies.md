# 0078 — After 1.0: study convergence and caching first; flexible meshing within the structured limit; the module seams through 0030

- **Status:** accepted (2026-12-13, the user: "yes, record it"); its
  tasks are written after 1.0
- **Date:** 2026-12-13
- **Tasks:** none yet
- **Amends:** [0059](0059-after-1-0-roadmap.md) (the order after 1.0)
- **Relates to:** [0025](0025-study-runner.md) (the study runner),
  [0015](0015-exact-straight-slabs-and-convergence-studies.md) (how
  convergence is judged), [0030](0030-future-simulation-suite.md) (the
  suite's layers), [0003](0003-drum-body-and-shell-nozzles.md) (density
  changes), [0007](0007-alternative-realisation-backends.md) (alternative backends),
  [0062](0062-maintainability-before-1-0.md) (maintainability)

## Context

The user was recommended (2026-12-13) to focus hexmesh on:
1. **more flexible meshing:** local refinement, boundary-layer control,
   automatic quality optimisation;
2. **a modular architecture:** geometry interpretation, mesh generation,
   solver integration and study orchestration as separate parts;
3. **reproducible, automated numerical studies:** parameter sweeps,
   convergence assessment, caching, standard datasets.

The design session checked each against the code and the records:

| Theme | Built | Planned | Gap |
|---|---|---|---|
| Boundary-layer control | `first_cell` grading, `n_radial` per layer, axial grading per fitting; y⁺ lessons in the guide (0188) | | polish |
| Local refinement | per fitting along the axis | density changes at interfaces: 0003, RESEARCH §9, probe 0133 (theme B) | across the section, by design (below) |
| Automatic quality optimisation | `advise` sizes automatically | theme F (mesh quality), first after 1.0; DESIGN §10 "reject or degrade?" | no smoothing or untangling |
| Modular architecture | intent → gmsh → writers, `hexmesh.study.openfoam` → study runner, agent leaf (0040), importers → network model → builder (0032), staged validation (0060), the boundaries enforced (0062) | 0030's layers: generators, solver adapters, study engine, datasets | one mesh backend (0007); solvers other than OpenFOAM by export only |
| Sweeps | `hexmesh.study` (0025): fixed connectivity, exact cell counts | | |
| Convergence assessment | GCI and Richardson in `validation/tools` only | | **not in the library**: a user's study can't be judged by 0015's rules |
| Caching | mesh fingerprints exist (volunteer checks) | | **none in studies**: every variant is rebuilt |
| Standard datasets | | 0044, 0030 (after 2.0, the user, 2026-11-27) | |

**The structured limit.**  In a conformal structured hex mesh, refining
one region refines the whole sheet of cells through it, across the
network.  Refinement that stays local needs hanging nodes or
non-conformal interfaces, which DESIGN's principles exclude.  hexmesh's
form of local refinement is per fitting along the axis, and density
changes at interfaces it chooses (RESEARCH §9.3–9.6).

## Options

### A. Keep 0059's order (F → C → B → 2.0 → D)
Study convergence and caching stay inside D, after 2.0, with the
surrogates.  The claim of reproducible studies holds for the validation
suite only.

### B. Study convergence and caching first, then 0059's order (chosen)
The two gaps build on code that exists (the validation GCI, the
fingerprints), are additive under 1.0's promise, and make the study
runner judge convergence by the same rules as the validation cases.
Datasets and surrogates stay in D.

### C. A modular rewrite first
The parts are already separate (0062 enforced it); a rewrite would
break the frozen surface for no user-visible gain.

## Decision

**B.**

1. **1.0 is unchanged.**  None of this is a 1.0 criterion.
2. **First after 1.0, a new theme G (studies you can trust):**
   - **convergence assessment in the library:** 0015's rules (GCI,
     observed order, Richardson extrapolation) in `hexmesh.study`, used
     by both the study runner and `validation/tools`, so there is one
     implementation;
   - **caching:** a study reuses a mesh whose fingerprint matches,
     keyed by the description, hexmesh's version and gmsh's version.
3. **Then 0059's order:** F (mesh quality, automatic optimisation and
   DESIGN §10's "reject or degrade?" settled there) → C → B (density
   changes at interfaces, the form local refinement takes) → 2.0 → D.
4. **Local refinement keeps the structured limit:** per fitting along
   the axis and density changes at chosen interfaces; no refinement
   boxes, hanging nodes or non-conformal interfaces.
5. **Modularity grows through 0030's layers**, not a rewrite: solver
   adapters and a second mesh backend (0007) where a theme needs them.
6. **Standard datasets stay in D** (0044, 0030).

## Consequences

- **DESIGN.md:** none.  Item 4 restates its principles.
- **Decision 0059:** a note: theme G first after 1.0.
- **Tasks:** written after the 1.0 tag, G first.
- **Easier:** a user's parameter study gets a convergence verdict by
  the validation suite's rules, and a re-run is cheap.
- **Harder:** the GCI code moves from `validation/tools` into the
  library and becomes public surface, reviewed as such.
- **Future expansions:**
  - simulation suite (0030): G is its study engine's first piece, so G's
    API is designed to serve it (a study's results as data, not a
    report);
  - agent SDK (0019): a cached build and a convergence verdict are tool
    results it can expose;
  - vascular networks (0018), flow restrictions (0021), pipe-in-pipe
    (0035): untouched; item 4 holds for them too.

## Verified vs. assumed

- **Checked:** no GCI or Richardson code under `hexmesh/` (only an
  unrelated mention in `agent/_calibrate.py`); no caching in
  `hexmesh/study/`; 0059's themes and the user's order of 2026-11-27;
  0044's status (ready, after 0043).
- **Assumed:** the validation GCI code can serve users' studies without
  a redesign (not read in detail); a fingerprint plus versions is a
  sound cache key.  The format-2 fingerprint (task 0207) hashes the
  topology and compares node moments within a tolerance; whether that
  is strict enough for reuse is checked when G's task is written.
