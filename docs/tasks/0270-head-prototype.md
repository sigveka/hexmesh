# 0270 — A `Head` prototype: half a cubed sphere on the O-H port

- **Status:** ready (before 1.0)
- **Decision:** [0086](../decisions/0086-head-prototype.md)
- **Depends on:** none.
- **Blocks:** 0236 part B, [0273](0273-public-head-and-vessel-examples.md).

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  hexmesh can't close a pipe or mesh a vessel's head.  RESEARCH
§14 found that half a cubed-sphere O-grid has hexmesh's O-H face as its
cut, so a head joins a pipe with no transition.  This prototype builds
and measures it; a later decision makes it public or not.

**Where.**  `hexmesh/assembly/_head_probe.py` (new; not exported, not
in `__all__`, like `_wye_probe.py`), tests under `tests/fittings/` (a
`test_head_probe.py`), RESEARCH §14 (the measurements), `CHANGELOG.md`.
Read RESEARCH §14, `sections/oh.py` (the core arcs, `OH_RATIO`) and
`equipment.py` (the head profiles) first.  Delete meshes after each
measurement.

**Do.**
1. **The blocks** (decision 0086, point 2), for a hemisphere on a
   one-layer port:
   - the half inner block on the port's core, its side faces containing
     the core's arcs (say what surfaces you chose and why in *Agent
     notes*);
   - four side blocks on the port's ring patches;
   - the cap block over the inner block's top.
   Counts from the port's spec: `n_arc` along the cube edges, `n_radial`
   across the side and cap blocks.  The inner block's height count is
   yours to choose; say how.
2. **Join it** to a `Straight` (a pipe closed at one end) and check:
   all hex; conformal (`removeDuplicateNodes` removes nothing); the
   head's surface a closed wall group with the straight's.
3. **Layers:** two and three layers (fluid, wall, insulation), each
   layer a shell over the side and cap blocks, of constant thickness:
   its outer surface the offset of the profile by the layer's thickness
   (decision [0087](../decisions/0087-public-head-and-vessel-examples.md)
   point 4, added 2026-12-24).
4. **Exact walls** (decision 0015): wall nodes on the head surface.
   Record the largest distance of a wall node from the exact surface
   before and after, in *Outcome*.
5. **Profiles:** hemispherical, 2:1 ellipsoidal, torispherical (take
   ASME-like crown and knuckle radii and state them).  For each, at
   `n_arc` 8 and 16: corner scaled Jacobian (`quality_hex`) minimum, mean
   and P10, and gmsh's `minSICN`.  Compare the hemisphere with RESEARCH
   §14.2's table (straight edges: 0.577 at every size).
6. **The dial** (point 5): if a profile's worst cell falls below what
   decision 0017's limits accept, try curved radial lines or a curved
   inner block, and report both versions.
7. **A closed drum:** head, straight, head.  All hex, conformal, one
   closed wall.  Its cell count from `cell_count()` before meshing
   matches the mesh.
8. **Record** the table and what it shows in RESEARCH §14 (a 14.4), and
   under *Outcome*: which profiles pass, the inner block's surfaces,
   the assembly changes if any.

**Accept.**
- The checks of steps 2 and 7 pass, for one and two layers.
- The measurement table for three profiles at two densities.
- `git diff v0.9.0 -- docs/api-1.0.json` shows nothing from this task.
- If the assembly needs to accept a fitting with no outlet, the change
  is asked under *Questions for design* before it's made.

**Out of scope.**  Nozzles in a head (decision 0003, cases 2 and 3); a
meshed `Drum`; a public `Head`; a sphere with no port (two heads joined
need a closed assembly with no inlet: note whether that works, don't
build for it).

## Agent notes

## Questions for design

## Outcome
