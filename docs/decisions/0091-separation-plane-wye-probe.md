# 0091 — After 1.0: probe the separation-plane wye on `n_outer = 8` ports

- **Status:** accepted (2026-12-26, the user: "yes, write the decision
  for the post-1.0 probe")
- **Date:** 2026-12-26
- **Tasks:** [0282](../tasks/0282-separation-plane-wye-probe.md)
- **Builds on:** RESEARCH §4.9 (design session, 2026-12-26), §4.1–4.2
  (the published topology and geometry), §4.5 (task 0268, against
  Moola), §7.21b (task 0276, the crotch skewness)
- **Relates to:** [0043](0043-wye-layout-redesign.md) (option B and why
  B1 was closed), [0005](0005-n-outer-as-sub-partition.md) (`n_outer`
  as a partition), [0046](0046-gmsh-meshes-hexmesh-corrects.md) (gmsh
  meshes), [0090](0090-wye-meshed-sj-reject.md) (the wye's reject tier),
  [0045](0045-rounded-branch-intersections.md) (a rounded crotch,
  proposed)

## Context

Today's wye is the symmetric hub (decision 0017).  Its worst corner
scaled Jacobian is 0.12–0.16 at 60° to 120°, against 0.63–0.74 for
Moola's wyes (task 0268), at every density, on the edges where five of
the hub's blocks meet.  Moving the hub's corners gains at most a quarter
(RESEARCH §4.9).  Its crotch fails `checkMesh`'s skewness once refined
below 64° (shelled) or 70° (bare), because cells straddle the crease as
it shifts between layers (task 0276).  Both are the topology.

The published topology (Decroocq's separation half-planes, Marcinnó's
Hermite and ellipse geometry) puts the creases on block edges.  It needs
each section halved along its 90°/270° line.  Decision 0043 closed it
(B1, B2) because an `n_outer = 4` port's core is one patch, so a block
that follows the split has 7 faces.  An `n_outer = 8` port is already
cut along that line at no mesh cost (decision 0005, DESIGN §7).  On such
ports every block can be a 6-face sweep that gmsh meshes, and P2 holds,
because every neighbour has the cut.  Nobody has measured it.

## Options

### A. A probe after 1.0, with gates fixed now (chosen)

A private prototype of the separation-plane wye on `n_outer = 8` ports,
measured against today's hub on the same specs.  It is shipped only by
a later decision, and only if it passes.

### B. Build it before 1.0

It's unmeasured and needs `Tee` on `n_outer = 8` too.  The 1.0 promise
changes by fixes only, and decision 0090's check already stops a bad
wye shipping silently.

### C. Revisit written nodes (task 0124)

The best published numbers, but against decision 0046 (gmsh meshes
every element of a default build).  It stays held.

### D. A rounded crotch (decision 0045)

It eases the crotch skewness but not the hub's worst cell.  It stays
proposed.

## Decision

Option A, the user's choice.

1. **After 1.0**, as a probe: a private module, nothing exported,
   `docs/api-1.0.json` unchanged.
2. **The topology:** Decroocq's three half-planes through the line
   `CT0–X–CT1`, along the wye's `up`.  The inlet's and each daughter's
   section is halved along its 90°/270° line, which an `n_outer = 8`
   port already has.  Every half-section patch sweeps to its half-plane
   as one block.  The probe checks that every block has 6 faces
   (or 5) before gmsh, and stops if one doesn't.
3. **The geometry:** Marcinnó's closed form: Hermite edges between
   anchors, ellipse-quadrant edges on the dividing faces, every crease
   a block edge.  No smoothing (RESEARCH §4.4 point 4).
4. **The gates,** fixed now, for symmetric wyes of 60°, 90° and 120°,
   bare and with one shell:
   - **worst corner scaled Jacobian ≥ 0.3** (decision 0017's warning
     tier, about 3× today's hub) at `n_arc` 8 and 16, and not falling
     towards zero with `n_arc` to 32;
   - **`checkMesh` skewness under 4** (v2406) at `n_arc` 16, including
     the 45° wye, which today's hub fails once refined;
   - **an exact crease:** every wall node on the wall (the conformance
     kit), and no cell face across the crease;
   - all hex, conformal by construction (`removeDuplicateNodes`
     removes nothing), `cell_count()` equal to the mesh.
5. **Also measured, not gated:** 30° and 45°; one pair of unequal
   daughters (angles and radii, through Decroocq's X); the time
   against the hub's; how the `n_outer = 8` partition's
   `sub_partition` corrections meet the junction's internal faces.
6. **If it passes,** a later decision ships it: which `Wye` gets it
   (decision 0031: users don't choose a layout, so the ports'
   `n_outer` would choose it), `Tee` on `n_outer = 8` ports so networks
   can mix them, and DESIGN §7.  **If it fails,** RESEARCH records why,
   and the hub stays.

## Consequences

- Task 0282, after 1.0.  Nothing before 1.0 changes.
- Task 0271 (the hub's corners) and task 0281 (the reject tier) go
  ahead as they are: they serve today's wye.
- Task 0124 (written nodes) stays held; decision 0045 stays proposed.
- No DESIGN.md change until a decision ships the layout.
- **Future expansions:**
  - Decision 0018 (vascular): unequal and odd-angle bifurcations are
    native to this topology; the probe measures one unequal pair.
  - Decision 0019 (agent SDK): none until it ships.
  - Decision 0021 (flow restrictions): none.
  - Decision 0030 (simulation suite): wye variants could pass
    `checkMesh` at the densities a study refines to.
  - Decision 0035 (pipe-in-pipe): a layered wye's shells through the
    half-planes are measured with one shell; multi-core sections stay
    out of scope.

## Verified vs. assumed

- **Measured (RESEARCH §4.9, 2026-12-26):** the hub's corner placement
  (45 cases); its ceiling of about 0.15–0.19.
- **Read:** decision 0043's B1/B2 closure; decision 0005 and DESIGN
  §7's "a template that needs corners at 0°/90°/180°/270° asks for
  `n_outer = 8` at no mesh cost"; `wye.py` and `tee.py`, which take
  `n_outer = 4` only.
- **Assumed:** that every block of the topology can be a 6-face sweep
  on `n_outer = 8` ports (the probe's first step checks it); that
  Marcinnó's 0.49 without smoothing carries over to gmsh's transfinite
  fill.  Decroocq report no minimum, and smooth near their planes;
  Moola's 0.63–0.74 includes a vertex-averaging step.
