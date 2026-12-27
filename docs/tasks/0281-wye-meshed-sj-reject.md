# 0281 — Reject a wye whose meshed cells fall below `PREDICTED_SJ_MIN`

- **Status:** done (2026-12-27; CI run 52058291818 green at b8ef156, promoted)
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

- **The switch:** `Wye._meshed_sj_reject_only = True` and
  `Wye._meshed_sj_hint(spec)`, both private.  `_check_meshed_sj` takes
  any fitting with the flag, measures its whole fill
  (`_fitting_volumes`), raises below `PREDICTED_SJ_MIN`, and skips the
  warning tier.  The tee's and switch's `meshed_sj_check` path is
  unchanged.  `tools/api_inventory.py --check` passes, and
  `docs/api-1.0.json` has no change from this task (its diff from
  v0.9.0 is tasks 0233 and 0248).
- **The hint, by angle:** under 45°, a wider angle (45° meshes at 0.133
  at `n_arc` 8; 30° stays near 0.065).  At 90° and wider, fewer radial
  cells against `n_arc`, quoting 0276's 120° numbers as 120°'s, or a
  smaller `n_arc`.  Between the two, the same advice without numbers:
  0276 didn't measure a failure there.  The hint names the angle and
  `n_arc`.
- **An existing test changed:** `test_all_hex_valid_mesh` meshed a 30°
  wye at `n_arc` 4 (0.065), which is now refused.  Its 30° case became
  45°, and the refusal has its own test.
- **A second test changed:** `test_projection.py`'s
  `test_wye_projected_without_folds` meshes 30° wyes at `n_arc` 8 and 16
  to show the projection doesn't fold.  Those are now refused, so for
  angles under 45° the test switches the private flag off
  (`monkeypatch`): it tests the projection, not the quality gate.
- **The tests** build task 0268's one-layer wye in the test file (not
  importing `benchmarks/`).  The 45° case is 0276's bare spec.
- **Step 5 without a gallery run:** the check only raises; it never
  moves a node.  So an example that builds has an unchanged mesh.  Every
  example's whole-mesh `min_sj` in `metrics.json` is at least 0.1, so no
  wye in them is below it; the suite's example tests build all 42.

## Questions for design

None.

## Outcome

- **Files:** `hexmesh/assembly/_checks.py` (the reject-only branch of
  `_check_meshed_sj`), `hexmesh/assembly/wye.py` (the private flag and
  hint), `tests/fittings/test_wye.py` (class `TestMeshedSJReject`, 4
  tests; one parameter of `test_all_hex_valid_mesh` from 30° to 45°),
  `tests/assembly/test_projection.py` (the check off for its 30° cases),
  `docs/guide/limitations.md` (the wye's limits), `CHANGELOG.md`.
- **Tests:** `test_wye.py` 65 passed (61 before, plus 4); the whole
  suite passes (5690 tests, after the projection test's change).  Refused:
  120° one layer at `n_arc` 12, and 30° at `n_arc` 4, each with the
  code, value, limit, `where`, and a hint naming the angle.  Meshing:
  120° at `n_arc` 8, and 45° bare at `n_arc` 8 (0.133, no
  `meshed_sj_low`).
- **Gallery:** no example is refused, and no mesh changes (see *Agent
  notes*).
- **Cost** on `exhaust_header` (3 wyes, 130 944 cells): `_check_meshed_sj`
  1.13 s with the check, 0.81 s without (the non-orthogonality it
  already measured), in a `mesh()` of 38 s: 0.32 s, under 1 %.
- **API:** nothing from this task in `docs/api-1.0.json`.
- **Follow-up:** if task 0271 raises the wye's ceiling, the warning
  tier can return, as decision 0090 says.  The flag then goes, and the
  wye takes `meshed_sj_check` like the tee.

