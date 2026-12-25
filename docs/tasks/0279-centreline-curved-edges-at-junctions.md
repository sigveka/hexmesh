# 0279 — Centreline graphs: re-fit a curved edge next to a junction, so the aorta meshes from its graph

- **Status:** ready (after 1.0)
- **Decision:** [0085](../decisions/0085-centreline-graph-importer.md)
  (point 3, and its dated notes of 2026-12-25).
- **Depends on:** [0267](0267-centreline-graph-importer.md).
- **Blocks:** none.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  Task 0267 found that the idealised aorta (task
[0121](0121-idealised-aorta-example.md)), written as a graph and read
back, doesn't mesh (RESEARCH §4.8).  The reader's tee run, 1.1 × the
`Tee`'s own (about 15 mm), is longer than the example's hand-shortened
11 mm.  The arch's spline is cut at the ball, and the points it keeps
hook into the run: radius 1.7 mm on a 13.25 mm pipe.  Centrelines from
segmentation (VMTK) curve into most junctions, so this will be common.

**Where.**  `hexmesh/interchange/importers/centrelines.py`, its tests in
`tests/interchange/test_centrelines.py`, the guide page
`docs/guide/centrelines.md` (*What isn't supported*, if that changes),
RESEARCH §4.8, `CHANGELOG.md`.

**Do.**
1. **Find the cause** on the aorta's graph: the points kept next to the
   brachiocephalic tee's ball, the spline's end tangent there, and the
   bend radius they give.
2. **Re-fit at the ball:** where an edge is cut at a ball, drop the
   points within a distance of the cut (say one leg radius) and end the
   spline along the junction leg's direction, or re-fit the remaining
   points with that end tangent.  Choose one, and say why in *Agent
   notes*.  A deterministic rule; no smoothing after meshing.
3. **Report the change:** the reader's report lists each edge whose
   points were dropped or re-fitted, by node, with how far the curve
   moved (largest distance from the original polyline).  If that passes
   a tolerance (say half a leg radius), it warns.
4. **Tests:** the aorta's graph meshes; a straight edge is unchanged;
   the bronchial tree still round-trips with an equal key (task 0267's
   three checks).
5. **Measure** the aorta from its graph: cells, `checkMesh`, max
   non-orthogonality, and the largest move.  Record them in RESEARCH
   §4.8.

**Accept.**
- The aorta's graph meshes, `checkMesh` OK.
- The tests of step 4 pass; the report names every re-fitted edge.
- Nothing from this task in `docs/api-1.0.json`.

**Out of scope.**  Naming an end without marking it as equipment
(decision 0085's note: it changes the promised `NetworkModel`, so it
waits for a 1.x decision); the `.vtp` reader (decision 0085, option C);
a radius varying smoothly along a curved edge.

## Agent notes

## Questions for design

## Outcome
