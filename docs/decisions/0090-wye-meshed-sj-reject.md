# 0090 — Before 1.0: reject a wye whose meshed cells fall below `PREDICTED_SJ_MIN`

- **Status:** accepted (2026-12-26, the user chose option A)
- **Date:** 2026-12-26
- **Tasks:** [0281](../tasks/0281-wye-meshed-sj-reject.md)
- **Builds on:** RESEARCH §7.21b (task
  [0276](../tasks/0276-wye-crotch-wall-probe.md), measured 2026-12-26)
  and §4.5 (task [0268](../tasks/0268-junction-benchmark-against-moola.md))
- **Relates to:** [0017](0017-wye-junction-prototype.md) (the
  predicted-SJ tiers), [0042](0042-road-to-1-0.md) (what 1.0 promises),
  [0043](0043-wye-layout-redesign.md) (the wye's layout redesign),
  [0089](0089-checkmesh-skewness-and-gradients.md) (the probe that
  found it)

## Context

Task 0276 found a bug in a promised fitting.  `Wye(angle=120)`'s worst
corner scaled Jacobian heads for zero as the mesh is refined, then the
wall projection folds and `mesh()` raises.  In task 0268's one-layer
spec it is 0.117 up to `n_arc` 10, 0.061 at 12 and 0.060 at 16, and it
folds from 20.  With two layers: 0.117 to 14, 0.103 at 16, 0.052 at 20,
0.004 at 32.  The cause is the wall cells' size against the projection's
move (0.15 R there at every density): `n_radial` 4 keeps 0.093–0.117 to
`n_arc` 32.

Nobody is warned.  `Wye.validate` scores the block corners (0.401
predicted), and on the wye it only warns, by design, until its layout
redesign (decision 0043).  Wyes have no check of the meshed cells,
unlike round duct taps, switches and graded tees (`meshed_sj_check`).
`check_quality()` says OK at a `minSICN` of 0.016.  Across task 0268's
wyes the prediction misses the meshed value by up to 7×: 30° 0.065
against 0.064–0.065, 60° 0.211 against 0.156, 90° 0.361 against
0.159–0.164, 120° 0.401 against 0.060–0.117.

Every gallery wye meshes at 0.13–0.20 (`docs/gallery/metrics.json`),
below the 0.3 warning tier and above the 0.1 reject tier, except
`junction_walls` (30°, 0.065), which task
[0280](../tasks/0280-junction-walls-example-wider-wye.md) moves to 45°
(0.133 at `n_arc` 8, task 0276's `ceiling` cases).

## Options

### A. A meshed check, reject tier only (chosen)

`mesh()` measures each wye's meshed corner SJ and raises below
`PREDICTED_SJ_MIN` (0.1), naming the fitting, with a hint.  No warning
between 0.1 and 0.3: that band is the template's ceiling (0.13–0.20)
and a user can do nothing about it before the redesign.  It catches the
120° bug and any other way a wye's cells go bad, and leaves the gallery
quiet.  A 30° wye at task 0268's density (0.065) is rejected: the same
rule every other fitting meets.

### B. Both tiers

The same, warning below 0.3 too.  Most honest, but every wye in the
gallery and nearly every user's wye would warn, with nothing to change.

### C. A limit on `n_radial` against `n_arc` at wide angles

Refuse the measured failure before meshing (10 at `n_arc` 8, 6 at 16, 4
at 32).  It leaves the prediction blind to other failures.

## Decision

Option A, the user's choice.

1. **The check:** after the volume mesh, each `Wye`'s cells (its whole
   fill) are measured with `min_scaled_jacobians`.  Below
   `PREDICTED_SJ_MIN` the build raises `meshed_sj_below_minimum` (the
   existing code), naming the fitting, its angle and the value.  There
   is no warning tier for the wye's meshed SJ until its redesign.
2. **The hint** says what helps, from task 0276's numbers: fewer radial
   cells against `n_arc` (the largest `n_radial` above 0.1 is 10 at
   `n_arc` 8, 6 at 16, 4 at 32, at 120°), a smaller `n_arc`, or for a
   narrow wye a wider angle.
3. **No promise change if it can be avoided:** reuse the existing code
   and limit, and keep the switch private, so `docs/api-1.0.json` stays
   as it is.  If the check needs a public member on `Wye` (as
   `meshed_sj_check` is on `Tee`), that is a fix between 0.9.0 and 1.0.0
   and allowed, but ask first.
4. **Said plainly:** the CHANGELOG says that a wye which meshed in 0.9
   may now be refused, why, and what to change.  The fittings guide's
   wye limits say the same.

## Consequences

- Task 0281, before 1.0; 0236 part B waits for it.
- The predicted-SJ check on the wye stays a warning, as today.
- Task 0280's 45° `junction_walls` passes (0.133).  Every other gallery
  example is above 0.1, so no shipped mesh changes.
- Task 0271 (the junction corners) may raise the wye's ceiling; if it
  does, the warning tier can come back for wyes in a later decision.
- No DESIGN.md change.
- **Future expansions:**
  - Decision 0018 (vascular): bifurcations are wyes, often wide and
    finely meshed; the check refuses a bad mesh instead of shipping it.
  - Decision 0019 (agent SDK): the error is structured (code, fitting,
    value, limit, hint), so an agent can lower `n_radial` and retry.
  - Decision 0030 (simulation suite): a variant that crosses the limit
    fails at mesh time with a named reason.
  - Decisions 0021 and 0035: none.

## Verified vs. assumed

- **Measured (RESEARCH §7.21b, task 0276, 2026-12-26):** the 120° wye's
  minimum against `n_arc` and `n_radial`; predicted against meshed for
  task 0268's four wyes; the `ceiling` cases' corner SJ by angle.
- **Read:** `_checks._check_meshed_sj` (the tiers and the existing
  codes); `docs/gallery/metrics.json` (every wye example's `min_sj`).
- **Assumed:** that no user network outside the gallery depends on a
  wye below 0.1.  Such a mesh is below decision 0017's reject tier, so
  refusing it is the fix, not a break.
