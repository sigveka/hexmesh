# 0281 — Reject a wye whose meshed cells fall below `PREDICTED_SJ_MIN`

- **Status:** ready (before 1.0)
- **Decision:** [0090](../decisions/0090-wye-meshed-sj-reject.md)
- **Depends on:** [0276](0276-wye-crotch-wall-probe.md) (the numbers).
- **Blocks:** 0236 part B.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  Task 0276 found that `Wye(angle=120)`'s worst corner scaled
Jacobian falls towards zero as the mesh is refined (0.004 at `n_arc` 32,
two layers) with no warning: the wye's prediction misses the meshed
value by up to 7×, and wyes have no check of their meshed cells.
Decision 0090 adds that check, reject tier only.

**Where.**  `hexmesh/assembly/_checks.py` (`_check_meshed_sj`),
`hexmesh/assembly/wye.py`, tests under `tests/fittings/` (the wye's),
the fittings guide's wye limits in `docs/guide/`, `CHANGELOG.md`.

**Do.**
1. **The check** (point 1): `mesh()` measures every `Wye`'s cells (its
   whole fill) and raises `meshed_sj_below_minimum` below
   `PREDICTED_SJ_MIN`, naming the fitting, its angle and the value.  No
   warning tier for the wye's meshed SJ.  The predicted-SJ check stays
   a warning.
2. **The hint** (point 2): fewer radial cells against `n_arc` (task
   0276's largest `n_radial`: 10 at `n_arc` 8, 6 at 16, 4 at 32, at
   120°), a smaller `n_arc`, or for a narrow wye a wider angle.  Pick
   the advice from the wye's angle; don't quote numbers the case
   doesn't support.
3. **The promise** (point 3): reuse the existing code and limit; keep
   any switch private.  `git diff v0.9.0 -- docs/api-1.0.json` shows
   nothing from this task.  If a public member is needed, stop and ask
   under *Questions for design*.
4. **Tests:**
   - task 0268's one-layer 120° wye at `n_arc` 12 is refused, with the
     code, the fitting and the hint;
   - the same at `n_arc` 8 meshes;
   - a 30° wye at task 0268's `n_arc` 4 is refused (0.065);
   - a 45° bare wye at `n_arc` 8 meshes (0.133).
5. **Every gallery example** still builds, and its fingerprint is
   unchanged.  If one is refused, stop and say which.
6. **Docs** (point 4): the CHANGELOG says a wye that meshed in 0.9 may
   now be refused, why, and what to change; the fittings guide's wye
   limits say the same in a sentence.
7. **Cost:** the check's time on the largest wye example
   (`exhaust_header`), against its build time.

**Accept.**
- The tests of step 4, and the wye's existing tests.
- Every gallery example builds unchanged (step 5).
- Nothing from this task in `docs/api-1.0.json`.
- The record and docs-form tests.

**Out of scope.**  The wye template (decision 0043's redesign, task
0271's probe); a warning tier for the wye; the crotch skewness (task
0276: geometric, a template change).

## Agent notes

## Questions for design

## Outcome
