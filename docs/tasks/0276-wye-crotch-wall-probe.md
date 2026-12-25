# 0276 — Probe: why the wye's crotch wall cells fail `checkMesh` as `n_arc` rises, and what fixes it

- **Status:** ready (before 1.0; after 0275 for its function, or with a
  copy of it)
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

## Questions for design

## Outcome
