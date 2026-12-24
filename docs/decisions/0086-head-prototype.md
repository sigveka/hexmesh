# 0086 — A `Head` prototype before 1.0: half a cubed sphere on the O-H port

- **Status:** accepted (2026-12-24, the user: "Prototype before 1.0")
- **Date:** 2026-12-24
- **Tasks:** [0270](../tasks/0270-head-prototype.md)
- **Settles in part:** [0003](0003-drum-body-and-shell-nozzles.md),
  case 1 (drum bodies: "a new single-port fitting that caps an O-grid
  cylinder").  Its cases 2 to 4 (head and shell nozzles, density
  changes) stay proposed.
- **Relates to:** [0015](0015-exact-straight-slabs-and-convergence-studies.md)
  (exact walls), [0017](0017-wye-junction-prototype.md) (quality
  limits), [0042](0042-road-to-1-0.md) (what 1.0 promises)

## Context

hexmesh meshes no closed end: a network ends at an open port, and
`Drum` only places nozzles.  RESEARCH §14 found:

- The cubed-sphere O-grid, cut through its centre, gives exactly the
  five-patch O-H face.  A hemispherical head is six blocks: the half
  inner cube, the four side blocks cut in half, and the cap block.  Its
  counts match a pipe's (`n_arc` per cube edge, `n_radial` across the
  ring).
- hexmesh's core has curved sides (corners at 0.6 R, circular arcs), so
  the inner block's side faces must curve to contain them.
- With straight radial lines, the worst cell's corner scaled Jacobian is
  1/√3 = 0.577 for any size and density; a 2:1 ellipsoid drops it to
  0.333.  The user's hand-built dome, with a curved inner block, reaches
  0.657.
- No published work joins a head to a pipe's O-grid or places nozzles
  in one.
- **Note (2026-12-24, later the same day):** one open-source code does
  join them: classy_blocks' `Hemisphere` (four eighth-spheres) chains
  onto its cylinder, its outer blocks projected onto the sphere, marked
  "TODO: TEST" in its source (RESEARCH §15).  Task 0270 should read it
  before building; the decision stands, since its core is a flat-sided
  four-core disk, not hexmesh's curved O-H core.

## Options

### A. Wait until after 1.0
The topology is settled and the measurements are good, but nothing is
built.

### B. A measurement prototype before 1.0, outside the promise
A head built from a port, measured on the three profiles `Drum` knows,
not exported.  The public fitting is decided after, on its numbers.

### C. A public `Head` in 1.0
The fitting's parameters (profile, inner block, radial lines) are not
known well enough to promise.

## Decision

**B.**

1. **A prototype module**, not exported and not in `__all__`, like
   `_wye_probe.py`: `hexmesh/assembly/_head_probe.py`.  It builds a head
   on an existing O-H port (`n_outer` = 4), for one or more layers.
2. **The blocks:** RESEARCH §14.1's six per layer.  The port face is the
   pipe's: the head fills between it and the head surface, as every
   fitting fills between its faces (DESIGN, "fittings are fills").  The
   inner block's side faces contain the port's core arcs.  Layers are
   concentric shells over the four side blocks and the cap block.
3. **Exact walls** (decision 0015): wall nodes on the head's surface,
   recorded as corrections where hexmesh places them after gmsh.
4. **Profiles:** hemispherical first, then 2:1 ellipsoidal and
   torispherical, from `Drum`'s profiles (`equipment.py`).
5. **One dial if needed:** if straight radial lines leave a profile's
   worst cell below what decision 0017's limits accept, try curved
   radial lines (or a curved inner block) and report both.
6. **Not in scope:** nozzles in a head (decision 0003 cases 2 and 3), a
   meshed `Drum`, and a public API.  A decision after the prototype
   settles those, on its measurements.

## Consequences

- No DESIGN.md change while it's a prototype.  A public `Head` would be
  a new template (DESIGN, "new fitting variants are new templates") and
  needs its own decision.
- Task 0270, before 1.0.  0236 part B waits for it (the user's
  request); it adds nothing to `docs/api-1.0.json`.
- The assembly may need to accept a fitting with no outlet port; the
  task finds out and asks if it does.
- **Future expansions:**
  - Decision 0018 (vascular): aneurysm domes and blind ends are heads.
  - Decision 0035 (pipe-in-pipe): a layered head closes a layered pipe;
    a second fluid layer in a head is not in scope.
  - Decision 0030: a closed vessel is one more template for studies.
  - Decisions 0019, 0021: none.

## Verified vs. assumed

- Measured on 2026-12-24 (RESEARCH §14.2, gmsh 4.12.1, scratch scripts):
  the straight-edged head and ball at seven inner-cube sizes; the 2:1
  ellipsoid; the user's dome.
- Checked in the code: `Drum`'s head profiles; `OH_RATIO` 0.6 and the
  core arcs (`sections/oh.py`); the probe pattern (`_wye_probe.py`).
- Assumed: that curved inner faces through hexmesh's core arcs keep the
  head's cells near the straight version's; that torispherical heads
  (crown and knuckle) work with the same blocks.  The task measures both.
