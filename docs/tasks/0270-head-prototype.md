# 0270 — A `Head` prototype: half a cubed sphere on the O-H port

- **Status:** ready (step 7 left: the drum, by option A; steps 1–6 and 8 done)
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

- **The inner block's surfaces** (step 1).  Its bottom is the port's
  core patch, its four sides the core's arcs swept straight up along the
  axis (ruled surfaces, so each side's trace on the port is a core arc),
  its top flat with straight edges.  Its height is a cube's half-height
  over the core, 0.6 R / √2 = 0.424 R.  The flat top gives 0.577, the
  floor of RESEARCH §14.2.  A top whose edges are the core's arcs, lifted,
  gives 0.446 (0.547 at 0.6 R).  A taller flat top gets worse again (0.500
  at 0.6 R).  So the default is the flat top (`top="flat"`; `"arcs"` stays,
  to measure).
- **The inner block's height count** is `ceil(n_arc / 2)`: the block is
  half as high as it is wide (0.424 R against 0.849 R), so half the
  cells keep them near cubes.  `n_height` overrides it.
- **The dial** (step 6) is `inner="fit"`.  It keeps the wall corners,
  the reference top corners projected from the centre and mapped onto
  the profile.  The inner block is lowered until the straight radial
  line from its top corner rises at a cube's angle, atan(1/√2), so the
  corner's cells come back to 1/√3.  For the hemisphere it changes
  nothing.  `inner="squash"` maps the whole hemisphere's layout onto the
  profile, as RESEARCH §14.2 did.  The radial lines stay straight in both.
- **Shells** (step 3): each level's wall corners are on the profile's
  offset by the layer's thickness, along its normal.  The edges are
  splines through mapped points.  Each projector is
  the offset meridian, a polyline of 4001 points, searched in the
  point's meridian plane.
- **No assembly change for one head:** `asm.add(end, HeadProbe())`
  works and returns `()` (no outlets).  Only the tail form
  `asm.add(HeadProbe())` fails, on `outlets[0]`.
- **classy_blocks' `Hemisphere`** (read 2026-12-25) has the same six-block
  topology, but its core is flat-sided at 0.8 R and isn't projected;
  only its shell is.  Here the core's arcs are the port's own, so the
  head joins hexmesh's O-H port with no transition.
- **Measuring:** `_head_probe.measure(asm)` does every check of steps 2
  to 5; the benchmark and the tests share it.  "After projection" is
  measured against the meridian sampled 50 times finer than the
  projector's, or the projector would measure itself.  A full run takes
  about 13 minutes, so the benchmark merges partial runs (`--n_arc`,
  `--layers`) into its JSON.

## Questions for design

1. **A head upstream of the start** (step 7, the closed drum; asked
   before any assembly change, as **Accept** says).  The drum's second
   head must close the assembly's first interface, and nothing attaches
   upstream of it.  `prepend` takes a `Straight` only, and
   `_check_degree` allows an interface to be the inlet of one fitting and
   the outlet of one.  Options I see:
   - **A.** `prepend` takes a fitting with no outlet too, and places it
     with its frame reversed: it closes the start.  Smallest change; the
     drum is `asm.add(end, Head())` plus `asm.prepend(Head())`.
   - **B.** An `asm.cap(iface, fitting)` that attaches a no-outlet
     fitting to any interface in the free role, the inlet or the outlet,
     reversing the frame as needed.  One verb for both ends, and for open
     ends anywhere (a blind tee's run, RESEARCH §14.3 point 5).
   - **C.** Leave the drum to `Drum` (decision 0003, proposed) and
     change step 7 to a drum made of two assemblies' meshes: that
     wouldn't be conformal by construction.
   I'd take B.  It needs the frame reversal in the fill and a
   `to_dict` form.  It also answers the sphere question: two heads
   joined on one internal O-H face is a `cap` on each side of a
   zero-length interface.  That interface has no fitting
   of its own, and the assembly needs one to start from, so a sphere
   still needs a start with no inlet fitting.  I haven't built for it.
2. Is the **torispherical fit's thin inner block** (0.064 R under
   `ceil(n_arc / 2)` cells, flat cells; `minSICN` 0.264) acceptable,
   or should a public `Head` scale `n_height` with the block's height?
   The corner scaled Jacobian doesn't see it (0.557).

**Design answer (2026-12-26):** question 1, **option A**, which decision
[0087](../decisions/0087-public-head-and-vessel-examples.md) point 3
already names (`asm.prepend(Head(…))`; dated note there).  `prepend`
accepts a fitting with no outlet and reverses its frame; its signature
stays as `docs/api-1.0.json` records it.  B adds a method to the
promised `Assembly`, so it waits for 1.x, with the blind tee.  What
`prepend` returns and what happens to the inlet's name when the start
is closed: your call, recorded under *Agent notes*.  The two heads
joined at a start interface (`add(start, …)` and `prepend(…)`) are the
sphere: try it, as step 7's drum allows, and note the result.
Question 2: scale the inner block's height count by its height, at
least 1 (0087's second note); `n_height` overrides.  Do it in the probe
if it's small and rerun the torispherical row, or leave it to 0273.

## Outcome

Steps 1–6 and 8 done; step 7 waits for question 1.

- **Files:** `hexmesh/assembly/_head_probe.py` (new, not exported):
  `Profile`, `ProfileWall`, `HeadProbe` and `measure`.  Also
  `tests/fittings/test_head_probe.py` (15 tests),
  `benchmarks/head_probe.py` with `head_probe.json` (36 cases), RESEARCH
  §14.4 (and a pointer in §14.2) and `CHANGELOG.md`.
  `docs/api-1.0.json` is unchanged.
- **Every case passes steps 2–4:** 3 profiles × 2 versions × `n_arc` 8
  and 16 × 1, 2 and 3 layers.  All hex, conformal (`removeDuplicateNodes`
  removes nothing), the boundary closed by the wall and open-end groups,
  `cell_count()` equal to the mesh.
- **Walls:** the largest wall-node distance before projection is
  1.3e-4 R (hemisphere), 0.013 R (2:1 ellipsoid) and 0.091 R
  (torispherical, at the knuckle).  After projection it is at most
  1.6e-7 R.
- **Quality** (corner SJ min, at both densities and every layer count):

  | Profile | squash | fit |
  |---|---|---|
  | hemispherical | 0.577 | 0.577 |
  | 2:1 ellipsoidal | 0.333 | 0.577 |
  | torispherical (crown 2 R, knuckle 0.12 R) | 0.227 | 0.557 |

  The hemisphere matches RESEARCH §14.2 (0.577), and the squashed
  ellipsoid repeats its 0.333.  All three profiles pass decision 0017's
  tiers with the fit; the squashed torispherical head is below the
  warning tier (0.3).  Mean, P10 and `minSICN` are in §14.4.
- **Assembly changes:** none so far; the drum needs one (question 1).
- **Surprises:** gmsh's fill puts the torispherical head's wall nodes
  0.09 R off before projection, because the knuckle's curvature isn't
  in the face fill.  Edge sampling isn't the cause: 9, 17 or 33 points
  give the same.  A top with the core's arcs is worse than a flat one.
- **Follow-ups:** the drum (question 1); a public `Head` takes `fit` as
  its only version (0273).
