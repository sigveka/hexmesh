# 0268 — The wye and tee against a published junction table (Moola et al. 2026, Table 1)

- **Status:** done (2026-12-26; CI run 51866621151 green at 0dfc216, promoted)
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

- **Where:** `benchmarks/junction_moola.py`, beside
  `benchmarks/junction_nonorth.py` (task 0104), which is the same kind
  of thing: a junction measurement that isn't a test, with its JSON
  committed next to it.  `tools/` holds the project's own machinery
  (checks, CI, release), and `docs/research/` doesn't exist.
- **Step 2, refined:** Moola's proportion (inner radius 0.5 of the
  outer: a shell as thick as the core) is past every wye's shell limit,
  R · min(0.65 tan(angle/2), 0.55), and a 30° wye takes no shells at all
  (`WYE_SHELL_MIN_ANGLE` 40°).  So the two-layer wyes use the thickest
  shell each angle allows (98 % of the limit): a core of 0.73 at 60°
  and 0.65 at 90° and 120°, outer radius 1.  The equal tee builds
  Moola's 0.5 (`branch_radius` is the core's).  The table gives each
  core radius.
- **Scope of the numbers:** the junction fitting's own hexes; Moola's
  mean and P10 include their branches.  An inlet straight's cells are
  given as the section's baseline, so the topology's share of the gap
  shows.
- **Densities:** `n_arc` 4, 8 and 16 (16, 32 and 64 cells round);
  4 is nearest Moola's 14.  One layer: `n_radial` = max(2, n_arc / 2);
  two layers: n_arc / 4 each.
- **Worst cell's location:** its material, the nearest block of that
  material in the fitting's `BlockLayout` (by its vertex ids), its
  distance from the junction centre, and the irregular edges it
  touches (inside and not 4 cells round, on the boundary and not 2:
  task 0269's rule, in NumPy over the whole mesh).

## Questions for design

## Outcome

- **Files:** `benchmarks/junction_moola.py` (new);
  `benchmarks/junction_moola.json` (new: 30 runs, 92 s; meshes built in
  memory, none written); `docs/RESEARCH.md` §4.5 (the table, the
  baseline, what it shows); `docs/WHY.md` (one sentence in
  *Limitations*); `CHANGELOG.md`.  No library code, no tests.
- **Result, `n_arc` 4** (min / mean / P10 of the corner scaled
  Jacobian; Moola first):

  | Angles | Moola | One layer | Outer layer |
  |---|---|---|---|
  | 165-30-165 | 0.305 / 0.971 / 0.937 | 0.065 / 0.698 / 0.209 | not built (40° minimum) |
  | 150-60-150 | 0.634 / 0.985 / 0.979 | 0.156 / 0.757 / 0.395 | 0.235 / 0.852 / 0.486 |
  | 135-90-135 | 0.740 / 0.988 / 0.979 | 0.164 / 0.766 / 0.455 | 0.217 / 0.879 / 0.651 |
  | 120-120-120 | — | 0.117 / 0.756 / 0.429 | 0.159 / 0.880 / 0.613 |
  | 90-90-180 (equal tee) | 0.598 / 0.985 / 0.974 | 0.577 / 0.870 / 0.667 | 0.597 / 0.865 / 0.631 |

  60-240-60 and 45-45-270: not buildable (a folded-back pair past
  `WYE_ANGLE_MAX`; an asymmetric wye).
- **Where ours is worse:** every wye, at the minimum, by 4–5×.  At 60°
  to 120° the worst cell is in the hub, between station `Sa` and the
  front face `F`, 0.6–1.0 R from the centre, touching the two
  irregular edges where the hub's five blocks meet; in the outer layer,
  the ring block over that corner.  At 30°, a daughter's turn (`Sa` to
  `SR`), 2.7 R downstream.  The wyes' minimum is the same at `n_arc` 4,
  8 and 16: a topology fact.
- **The tee** matches Moola's minimum at `n_arc` 4 (0.58 one layer,
  0.60 outer, against 0.60), in a wall-side cube block (`F` to `C`),
  and falls with density (0.51 at 8, 0.40 at 16): the projection
  effect task 0122 recorded.
- **gmsh's `minSJ`** isn't ordered with the corner measure: it's higher
  in one layer (0.32–0.41) and lower in some outer layers (0.14 at 90°),
  where the cells taper.
- **Surprise:** `Wye(angle=120)` at `n_arc` 16 drops to 0.060 (gmsh
  `minSJ` 0.094), near station `SL`, against 0.117 at 4 and 8.
- **Follow-ups, proposed:**
  - look at the 120° wye's cell at `n_arc` 16 (a fold starting?);
  - when task 0269's report exists, run it on the wye's hub: the
    two irregular edges at the front face are where a better hub
    (Moola's splitting lines, a cut along the daughters' plane) would
    gain;
  - a hollow-branch wye (shells to 1 R) would need the shell limit
    lifted; it isn't needed for CFD, only for a like-for-like table.
