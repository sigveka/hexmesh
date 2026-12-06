# Current limitations

What hexmesh doesn't do yet, and what to do instead.

| Area | In short |
|---|---|
| Density | one `n_arc` and `n_radial` per connected network; grading may differ |
| Scale | lengths in metres; build very small parts at a reference size, scale on output |
| Tee | stated ranges of angle, offset and branch radius; circular shells |
| Wye | a prototype: symmetric, coplanar, 30°–120°; grid studies stop at k = 2 |
| Ducts | no duct elbow; duct tees on single-layer ducts; equal counts per side |
| Layer changes | inside a `Straight` or `Bend` only |
| OpenFOAM | buoyant and CHT solvers need v2406 or later |

- **One density per network:** [`n_arc`](glossary.md#n_arc "Cells per quarter of the circumference, the same in every layer") and every layer's [`n_radial`](glossary.md#n_radial "Cells across one layer") are the
  same in every pipe of a connected network; only radial grading may
  change.  In a network whose radii span 10×, the large pipes' cells are
  10× wider around than the small ones' ([One density per network](sections.md#one-density-per-network)).
- **Metres, and not quite scale-free:** hexmesh gives its own geometry
  tolerances relative to each face, but the geometry
  kernel keeps a fixed one of its own.  The same network at another
  scale gives the same cells and the same minimum quality.  A tee on a
  0.1 m main builds down to 1:1000 (0.1 mm radius).  The nodes match
  the full-size mesh × the scale exactly at 1:2 and 1:4.  At 1:20 they
  are off by 5e-6 of the network's size, and below about 1:30 by up to
  0.6 % (1:1000), inside the junctions.  The writers' `scale=` avoids
  it: build at a reference size and scale the output.
- **Tee:** branch perpendicular or leaning downstream (a lateral,
  `angle=`, in the range of DESIGN §7.1), centred or offset (`offset=`,
  `|offset| + r < R` and `|offset| ≤ r`), branch radius at most
  `TEE_MAX_RATIO` (0.95) R, or equal to R (an equal tee: square, centred,
  first order only); [shells](glossary.md#core-and-shell "The layers around the core, inner first: a pipe wall, insulation") circular, and the branch's copy the main's (no separate
  branch wall thickness).  Both are stated limits for 1.0 (DESIGN §7.1); either may be lifted in 1.x.
- **Wye (prototype):** circular shells from 40°, total thickness up to
  0.65 R·tan(angle/2), at most 0.55 R (`API.md`), equal daughters with the inlet's
  spec, coplanar and symmetric, angle 30°–120°. Quality is measured, not
  yet bounded: min [scaled Jacobian](glossary.md#scaled-jacobian "A cell's worst corner, 1 for a right angle, 0 or less folded") about 0.1. The wall
  nodes are exact, but the faces between them miss the wall by about 2 %
  of R at `n_arc` 8 at the inlet/daughter crease (60°–120°) and 2–3 % at
  the crotch of wyes under 45°, both first order in `n_arc`; a layout with
  the creases on block edges is planned.
  Default wyes are reliable to about `n_radial` 6; at 120° with `n_radial` 12
  only `n_split` 3 is safe.  Every wye warns of a predicted
  [non-orthogonality](glossary.md#non-orthogonality "The angle between a face's normal and the line joining the two cell centres") of 72–82° at the crotch.  `refined(k)` of a wye may fold beyond
  k = 2, and `mesh()` says so, naming the wye.  The wall error at the
  knee (3–6 % of R) doesn't converge with `n_arc`, so grid studies over
  wyes stop at k = 2.
- **Rectangular ducts and outlines:** no elbow for ducts.  A duct tee
  (`Tee(branch=…)` on a duct) takes a rectangular or round tap inside the
  face, up to 0.93 of its width, or a rectangular tap as wide as the
  face, on single-layer ducts only.  A full-width tap's quality is set by
  its length along the main (short taps warn, very short ones fail).  Narrow-face taps on deep ducts (3:1)
  mesh poorly (min SJ about 0.13, non-orthogonality to 82°) and warn.
  `validate()` predicts every junction's non-orthogonality on the 70°/80°
  tiers, before GMSH, naming the block; small-ratio tees (r/R about 0.3)
  and narrow-face taps warn.  The prediction can be up to
  3.7° optimistic at r/R ≥ 0.6, so `mesh()` checks the meshed value too.  A
  tap costs about 1.6–2.3× the cells of a plain run of the same length.
  A stack with a rectangle and a circle needs equal counts per side, and
  so does a circle ↔ rectangle `Transition`: a circle carries one count.
  A stack of rectangles keeps the core's `n_width` × `n_height`.
- **Layer changes:** outer layers start or stop inside a `Straight` or
  `Bend` only ([Insulation gaps](solvers.md#insulation-gaps)); in no other
  [fitting](glossary.md#fitting "One piece of a network: a Straight, Bend, Tee, Wye, Reducer …") yet.
- **OpenFOAM version:** buoyant and [CHT](glossary.md#cht "Conjugate heat transfer: heat solved through fluid and solids together") solvers need v2406 or later on
  hexmesh meshes (see [OpenFOAM](solvers.md#openfoam)).

*Background:* [decision 0006](../decisions/0006-layer-stack-changes-in-sweeps.md) · [decision 0017](../decisions/0017-wye-junction-prototype.md) · [decision 0029](../decisions/0029-wall-exactness-by-node-projection.md) · [decision 0051](../decisions/0051-design-9-remaining-rows.md) · [task 0056](../tasks/0056-projection-limits-and-wye-axial-counts.md) · [task 0104](../tasks/0104-junction-nonorthogonality-prediction.md) · [task 0139](../tasks/0139-relative-plate-tolerance.md).  All design decisions and planned work: [decisions](../decisions), [tasks](../tasks).

---

[Back to the guide](../GUIDE.md)
