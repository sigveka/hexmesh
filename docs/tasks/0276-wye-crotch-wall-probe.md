# 0276 — Probe: why the wye's crotch wall cells fail `checkMesh` as `n_arc` rises, and what fixes it

- **Status:** done (2026-12-26; CI run 52008320873 green at 5ffc307, promoted)
- **Decision:** [0089](../decisions/0089-checkmesh-skewness-and-gradients.md)
  (point 3)
- **Depends on:** [0275](0275-checkmesh-skewness-report.md) (the
  skewness function).
- **Blocks:** 0236 part B.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  RESEARCH §7.21's table: 45° wyes pass `checkMesh` at `n_arc`
8 (boundary skewness 3.65 shelled, 2.43 bare) and fail at 16 (5.95 and
4.55); 60° fails at 16; 90° passes.  The failing faces are on the outer
wall in the crotch, on cells the crotch pinches into wedges.  The
corner scaled Jacobian doesn't change with `n_arc`, so the existing
checks can't see it.

**Where.**  A private probe module (`hexmesh/assembly/_crotch_probe.py`
or a script under `benchmarks/`: say which), its JSON results, RESEARCH
§7.21 (a "7.21b" with the outcome), `CHANGELOG.md` (*Internal*).  No
change to `wye.py`'s behaviour.

**Do.**
1. **Locate:** for 45° and 60°, shelled and bare, at `n_arc` 8, 12 and
   16, list the faces past 4: which block of the wye layout, which
   layer, where along the crease.  Show one picture of the worst
   cells (scratch, not committed if large).
2. **Explain:** what grows with `n_arc`.  The guess (decision 0089,
   *Assumed*) is that the wall cells thin relative to their faces near
   the crease.  Measure the cell's normal distance, its face's extent
   and the sideways offset of its centre (the three parts of the
   boundary skewness) against `n_arc`.
3. **Fixes**, each at `n_arc` 8, 12 and 16, on 45° shelled and bare:
   - the crotch's wall-node spacing (along the crease and across it);
   - `n_split`;
   - the crotch corner placement (`_W_OFFSET`, `_BULGE`, `_KINK` in
     `wye.py`; through the probe, not by editing the constants);
   - task 0271's corner optimisation, if done by then.
   For each: boundary and interior skewness, min corner SJ, max
   non-orthogonality, and whether the wall stays exact (the projector,
   decision 0029).
4. **The widest wye at higher density** (design review of task 0268,
   2026-12-25): `Wye(angle=120)`'s minimum corner scaled Jacobian is
   0.117 at `n_arc` 4 and 8 but 0.060 at 16, near station `SL`.  Measure
   it, one layer and shelled, at `n_arc` 16, 24 and 32: the minimum,
   where it sits, and whether it heads for zero.  If it does (a fold
   starting), that is a bug in a promised fitting: say so in *Outcome*,
   and give the largest `n_arc` that stays above `PREDICTED_SJ_MIN`
   (0.1), so a fix or a limit goes in before 1.0.  Also say whether a
   user is warned: the wye's SJ tiers score only its predicted block
   corners, and only warn (`Wye.validate`: the reject tier is off until
   the layout redesign), while task 0268 meshed cells of 0.06–0.16.
   Give the predicted value beside the meshed one for task 0268's four
   wye cases.
5. **Recommend** in *Outcome*: the fix (or none), its cost, and the
   densities and angles it makes pass.  If nothing fixes it, the
   largest `n_arc` per angle that passes, as a table a warning hint
   could quote.

**Accept.**
- The location and the explanation, with numbers.
- Every fix of step 3 measured at three densities, or a reason it
  couldn't be.
- The 120° wye's minimum at `n_arc` 16, 24 and 32, and its trend.
- `wye.py` unchanged; the shipped meshes unchanged (the gallery
  fingerprints still match).

**Out of scope.**  Changing the wye template (a later decision);
`Wye` with unequal daughters (RESEARCH §4.7).

## Agent notes

- **Where:** `benchmarks/wye_crotch.py` with its JSON (233 cases), beside
  task 0268's `junction_moola.py`: a measurement, not library code.  It
  runs in parts (`--part locate|fixes|grading|ceiling|wide|predicted`)
  and merges results case by case.
- **The knobs through the probe:** `knobs()` sets `_W_OFFSET`,
  `_BULGE`, `_KINK` for one case and empties the layout cache, which
  doesn't key on them, then puts them back.  `crotch_grading()` wraps
  `Wye._layout` and grades the crotch patch's wall and shell edges
  (`own_grading`, the core's left alone).  The grading of a whole class
  would reach the port faces.  `wye.py` is unchanged.
- **Blocks from volumes:** `_fitting_volumes` groups a fitting's
  volumes by material.  The fill makes one volume per block, in block
  order, so the sorted tags are the blocks.  Checked: every volume's
  physical group matches its block's material.
- **Added to step 3:** milder `_BULGE` (0.2, 0.45), `_KINK` (40, 50) and
  `_W_OFFSET` (0.4) values.  The first extremes folded the wall
  projection, so they gave no skewness.
- **Added: the `ceiling` part** (7 angles, 40° to 90°, `n_arc` 8 to
  24), to test the explanation.
- **Step 4 in task 0268's specs**, so its 0.060 is the starting point;
  plus a sweep of `n_arc` × `n_radial` to separate the two.
- **The picture** (step 1): a scratch render of the 45° shelled wye at
  `n_arc` 16.  The 40 faces past 4 are a narrow strip on the crease at
  the apex.  Not committed.
- **Task 0271** isn't done, so its corner optimisation isn't measured.

## Questions for design

None.  Two findings may need decisions; see *Outcome*.

**Design review (2026-12-26), after the Outcome:** accepted.  The crotch
skewness is the crease's geometry: no fix in the current template, and
the warning's hint may quote the angle rule (shelled 64° and wider,
bare 70°).  The 120° wye's fall is a bug: the user chose a meshed SJ
check on wyes, reject tier only (decision
[0090](../decisions/0090-wye-meshed-sj-reject.md), task
[0281](0281-wye-meshed-sj-reject.md)).  Task 0280 goes ahead at 45°
(2.43, SJ 0.133).

## Outcome

- **Files:** `benchmarks/wye_crotch.py` and `benchmarks/wye_crotch.json`
  (new), RESEARCH §7.21b, `CHANGELOG.md`.  No library code, no tests;
  `wye.py` unchanged, so the shipped meshes are too.
- **Location** (step 1): every face past 4 is on the outer wall, on
  the crease at the crotch apex, next to the daughters' plane (3.4 R
  downstream of the bifurcation point at 45°, 2.4 R at 60°).  They are
  the outer layer of the crotch patch's blocks: the wrap when shelled,
  the core's outer ring when bare.
- **Explanation** (step 2): each layer boundary is an offset of the
  wall, and an offset surface's crease lies ρ cot(h) along the
  daughter, so a cell on the crease is sheared by cot(h).  Its centre
  sits dn · cot(h) sideways of its wall face.  Measured offset over
  normal distance: 2.48 at 45° (cot 2.41), 1.74 at 60° (1.73), 1.60
  at 64° (1.60), 0.98 at 90° (1.00).
  - With `n_arc` the thickness and offset stay (45° shelled: dn about
    1.5 mm, offset about 3.5 mm) and the face shrinks (0.94 → 0.37 mm).
  - Once the face is under 0.4 dn, the skewness stops at
    **2.5 cot(angle / 2)**: 6.20 at 45° (6.04), 4.35 at 60° (4.33),
    4.00 at 64° (4.00), 2.44 at 90° (2.50).
- **Fixes** (step 3): none passes 45° at 8, 12 and 16 in both stacks.
  - `n_split` doesn't move the ceiling (5.9533 at every count).
  - `_W_OFFSET` 0.5 passes shelled to 16 (3.96) but fails bare at
    every density (7.0), at a corner SJ of 0.058.
  - Grading the crotch edges across the crease (Bump 2) passes bare to
    16 (3.82), at no cost in SJ or non-orthogonality, and leaves
    shelled failing.
  - The extremes of `_BULGE` and `_KINK` fold the wall projection.
  - The wall nodes stayed on the wall (3e-17 R) in every case that
    meshed.
  - The full table is in RESEARCH §7.21b.
- **The 120° wye** (step 4): **a bug in a promised fitting.**
  - Its min corner SJ heads for zero, then the wall projection folds
    and `mesh()` raises.  One layer: 0.117 to `n_arc` 10, 0.061 at 12,
    0.060 at 16, folds from 20.  Two layers: 0.117 to 14, 0.103 at 16,
    0.052 at 20, 0.004 at 32.
  - Its worst cell is at the wall, in a daughter's top or bottom ring
    block (`Sa` to `SL` or `SR`), 0.6 R upstream of the bifurcation
    point.
  - The cause is the wall cells' size against the projection's move
    (0.15 R there, at every density).  With `n_radial` 4 it keeps
    0.093–0.117 to `n_arc` 32.
  - The largest `n_radial` above `PREDICTED_SJ_MIN`: 10 at `n_arc` 8,
    6 at 16, 4 at 32.  In task 0268's specs, the largest `n_arc` is 10
    for one layer and 16 for two.
  - **Users aren't warned.**  `Wye.validate` predicts 0.401 from the
    block corners.  There's no meshed SJ check on a wye, and
    `check_quality()` says OK (minSICN 0.016).  The only warning is
    the predicted non-orthogonality every wye gets.
  - Predicted against meshed, task 0268's wyes: 30° 0.065 / 0.064–0.065;
    60° 0.211 / 0.156; 90° 0.361 / 0.159–0.164; 120° 0.401 /
    0.060–0.117.
- **Recommendation** (step 5):
  - **The skewness:** no fix in the current template.  The ceiling is
    the crease's geometry.  For a warning hint, quote the rule: shelled,
    64° and wider passes at any `n_arc`; bare, 70°.  Narrower wyes
    fail once refined.  In §7.21's stack, the largest `n_arc` that
    passes:

    | angle | shelled | bare |
    |---|---|---|
    | 40° | below 8 | 12 |
    | 45° | 8 | 12 |
    | 50° | 8 | 12 |
    | 60° | 12 | 12 |
    | 64° | any | 16 |
    | 70°, 90° | any | any |

    A real fix would keep the cells on the crease from straddling the
    shift between layers.  That's a template change for a later
    decision; grading across the crease is a cheap partial step for
    bare wyes.
  - **The 120° wye** needs a fix or a limit before 1.0, as the task
    says.  The data suggests both:
    - a meshed SJ check for wyes, as tees and switches have
      (`meshed_sj_check`): the prediction misses by up to 7×;
    - or a limit on the wall cells' size at the widest angles
      (`n_radial` against `n_arc`, from the table above).
- **For task 0280:** a bare 45° wye at `n_arc` 8 gives 2.43, so
  `junction_walls` at 45° passes.

