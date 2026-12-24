# 0268 — The wye and tee against a published junction table (Moola et al. 2026, Table 1)

- **Status:** ready (before 1.0)
- **Decision:** none new: a measurement.  Sources in RESEARCH §4.5
  [`moola_and_gupta_etal_2026`].
- **Depends on:** none.
- **Blocks:** none (0236 part B reads its result for WHY.md, if done
  by then).

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  Moola et al. publish the element scaled Jacobian (minimum,
mean and 10th percentile) of their bifurcations at six angle sets
(RESEARCH §4.5).  hexmesh's junction quality has been compared with
gmsh (task 0263), never with a published structured method at the same
angles.  This is that comparison.

**Where.**  A script under `docs/research/` or `tools/` (say which, and
why, in *Agent notes*), its results as committed JSON, RESEARCH §4.5
(a table next to Moola's), `docs/WHY.md` if the result says something a
reader needs, `CHANGELOG.md`.  Delete the meshes after the run.

**Do.**
1. **The cases hexmesh can build** (angles between neighbouring
   branches around the junction, as in Moola's Table 1):
   - (165°, 30°, 165°): `Wye(angle=30)`, at `WYE_ANGLE_MIN`;
   - (150°, 60°, 150°): `Wye(angle=60)`;
   - (135°, 90°, 135°): `Wye(angle=90)`;
   - (120°, 120°, 120°): `Wye(angle=120)`, not in Moola's table, for
     the trend;
   - (90°, 90°, 180°): an equal `Tee`.
   The other two, (60°, 240°, 60°) and (45°, 45°, 270°), are outside
   what `Wye` and `Tee` build (a folded-back pair, an asymmetric wye):
   list them as not buildable, with the limit that stops each.
2. **Like for like.**  Moola's branches are hollow (inner radius 0.5 of
   the outer).  Mesh each case twice:
   - one layer (the full O-H section);
   - two layers with the interface at 0.5 R, reporting the outer layer
     on its own: the closest match to Moola's annulus.
   Report the same three numbers: minimum, mean and P10 of the corner
   scaled Jacobian, the minimum over each hex's corners as Moola's
   Eq. 24 (hexmesh's `quality_hex.corner_scaled_jacobians`).  Not gmsh's
   `minSJ`: it ignores shear and isn't Moola's measure
   (`docs/integrations/gmsh.md`, 2026-12-24).  Give `minSJ` beside it,
   so the table links to task 0263's numbers.
3. **Two densities** (`n_arc` 8 and 16, say): Moola's lattice has 14
   points around; say which of ours is nearer.
4. **The table** in RESEARCH §4.5: case, Moola's three numbers, ours
   for one layer and for the outer layer.  One paragraph on what it
   shows, including where ours is worse.

**Accept.**
- The table, with every buildable case and the reason for the two that
  aren't.
- The JSON and the script committed; the meshes deleted.
- If ours is worse at an angle, the cell's location (which block,
  next to which irregular edge, as task 0269 will report).

**Out of scope.**  Moola's trifurcations: hexmesh has no `Cross`
(RESEARCH §4.6).  Changing a fitting to score better.

## Agent notes

## Questions for design

## Outcome
