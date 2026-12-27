# Current limitations

What hexmesh doesn't do yet, and what to do instead.

| Area | In short |
|---|---|
| Density | one `n_arc` and `n_radial` per connected network; grading may differ |
| Scale | lengths in metres; build very small parts at a reference size, scale on output |
| Tee | stated ranges of angle, offset and branch radius; circular shells |
| Wye | a prototype: symmetric, coplanar, 30°–120°; grid studies stop at k = 2 |
| Ducts | no duct elbow; duct tees on single-layer ducts |
| Circles and rectangles | a circle's arcs: opposite arcs equal (`arcs=[a, b, a, b]`) |
| Layer changes | inside a `Straight` or `Bend` only |
| OpenFOAM | buoyant and CHT solvers need v2406 or later |

- **One density per network.** [`n_arc`](glossary.md#n_arc "Cells per quarter of the circumference, the same in every layer") and every layer's [`n_radial`](glossary.md#n_radial "Cells across one layer") are the
  same in every pipe of a connected network; only radial grading may
  change.  In a network whose radii span 10×, the large pipes' cells are
  10× wider around than the small ones' ([One density per network](sections.md#one-density-per-network)).
- **Metres, and not quite scale-free.**  hexmesh's own tolerances are
  relative to each face, but the geometry kernel keeps a fixed one.
  - The same network at another scale gives the same cells and the
    same minimum quality.  A tee on a 0.1 m main builds down to 1:1000
    (0.1 mm radius).
  - The nodes match the full-size mesh × the scale exactly at 1:2 and
    1:4.  At 1:20 they are off by 5e-6 of the network's size.  Below
    about 1:30 they are off by up to 0.6 % (at 1:1000), inside the
    junctions.
  - *Instead:* build at a reference size and scale the output with the
    writers' `scale=`.
- **Tee.**
  - The branch is perpendicular, or leans downstream (a lateral,
    `angle=`, in the range of DESIGN §7.1).
  - It is centred or offset (`offset=`), with `|offset| + r < R` and
    `|offset| ≤ r`.
  - The branch radius is at most `TEE_MAX_RATIO` (0.95) R, or equal to
    R.  An equal tee is square, centred and first order only.
  - [Shells](glossary.md#core-and-shell "The layers around the core, inner first: a pipe wall, insulation")
    are circular, and the branch's are a copy of the main's: no
    separate branch wall thickness.
  - These are stated limits for 1.0 (DESIGN §7.1); either may be lifted
    in 1.x.
- **Wye (a prototype).**
  - Symmetric and coplanar, with equal daughters that take the inlet's
    spec; angle 30°–120°.
  - Circular shells from 40°: their total thickness up to
    0.65 R·tan(angle/2), and at most 0.55 R.  R is the core's radius.
    The angle is the wye's, between the daughters.
  - `mesh()` refuses a wye whose meshed cells fall below 0.1
    (`meshed_sj_below_minimum`), so a wye that meshed in 0.9 may now be
    refused.  Fewer radial cells against `n_arc` help a wide wye, a
    wider angle a narrow one (30° gives 0.065 at any density).
  - Quality is measured: the minimum
    [scaled Jacobian](glossary.md#scaled-jacobian "A cell's worst corner, 1 for a right angle, 0 or less folded")
    is about 0.13–0.2.  Every wye warns of a predicted
    [non-orthogonality](glossary.md#non-orthogonality "The angle between a face's normal and the line joining the two cell centres")
    of 72–82° at the crotch.
  - The wall nodes are exact, but the faces between them miss the wall.
    At `n_arc` 8 the gap is about 2 % of R at the inlet–daughter crease
    (60°–120°), and 2–3 % at the crotch of wyes under 45°.  Both fall
    with `n_arc` (first order).  A layout with the creases on block
    edges is planned.
  - Default wyes are reliable to about `n_radial` 6.  At 120° with
    `n_radial` 12, only `n_split` 3 is safe (`n_split`: the axial cells
    of each daughter's turning block, `Wye(n_split=…)`).
  - *Grid studies stop at k = 2.*  `refined(k)` may fold a wye beyond
    k = 2, and `mesh()` says so, naming the wye.  The wall error at the
    knee (3–6 % of R) doesn't fall with `n_arc`.
- **Rectangular ducts.**
  - No elbow for ducts.
  - A duct tee (`Tee(branch=…)` on a duct) works on single-layer ducts
    only.  Its tap is rectangular or round inside the face, up to 0.93
    of its width, or rectangular and as wide as the face.
  - A full-width tap's quality depends on its length along the main:
    short taps warn, very short ones fail.
  - Narrow-face taps on deep ducts (3:1) mesh poorly (min SJ about
    0.13, non-orthogonality up to 82°) and warn.  So do small-ratio
    tees (r/R about 0.3: the branch radius over the main's).
  - `validate()` predicts every junction's non-orthogonality before
    gmsh, naming the block.  Above 70° it warns: OpenFOAM's checkMesh
    counts such faces as severe.  Above 80° it refuses.  The prediction can
    be up to 3.7° optimistic at r/R ≥ 0.6, so `mesh()` checks the
    meshed value too.
  - A tap costs about 1.6–2.3× the cells of a plain run of the same
    length.
- **Circles and rectangles together.**
  - A circle may give each arc its own count,
    `CircleShape(r, arcs=[a, b, a, b])`, opposite arcs equal.  It then
    joins a rectangle with `n_width = a` and `n_height = b`, in a layer
    stack or through a `Transition`
    ([A round pipe into a duct](sections.md#rectangular-ducts)).
  - Arcs that differ all round are not supported yet.
  - A stack of rectangles keeps the core's `n_width` × `n_height`.
- **Layer changes.** outer layers start or stop inside a `Straight` or
  `Bend` only ([Insulation gaps](solvers.md#insulation-gaps)); in no other
  [fitting](glossary.md#fitting "One piece of a network: a Straight, Bend, Tee, Wye, Reducer …") yet.
- **OpenFOAM version.** buoyant and [CHT](glossary.md#cht "Conjugate heat transfer: heat solved through fluid and solids together") solvers need v2406 or later on
  hexmesh meshes (see [OpenFOAM](solvers.md#openfoam)).

*Background:* [decision 0006](../decisions/0006-layer-stack-changes-in-sweeps.md) · [decision 0017](../decisions/0017-wye-junction-prototype.md) · [decision 0029](../decisions/0029-wall-exactness-by-node-projection.md) · [decision 0051](../decisions/0051-design-9-remaining-rows.md) · [task 0056](../tasks/0056-projection-limits-and-wye-axial-counts.md) · [task 0104](../tasks/0104-junction-nonorthogonality-prediction.md) · [task 0139](../tasks/0139-relative-plate-tolerance.md).  All design decisions and planned work: [decisions](../decisions), [tasks](../tasks).

---

[Back to the guide](../GUIDE.md)
