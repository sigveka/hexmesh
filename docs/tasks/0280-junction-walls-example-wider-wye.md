# 0280 — The `junction_walls` example: a 45° wye, so it passes `checkMesh`

- **Status:** done (2026-12-27; CI run 52046521777 green at f308ce1, promoted)
- **Decision:** none (an example's parameters; design review of task
  [0275](0275-checkmesh-skewness-report.md), 2026-12-26).
- **Depends on:** [0276](0276-wye-crotch-wall-probe.md), which measures
  the wye with the shipped meshes unchanged.  Not alongside another task
  that regenerates the gallery: take turns, as
  [0251](0251-example-race-engine-header-and-plenum.md) says.
- **Blocks:** 0236 part B.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  Task 0275 found that `fittings.junction_walls` fails
`checkMesh` (v2406): max skewness 4.53 on 4 boundary faces of its bare
30° wye at `n_arc` 8, and `mesh()` now warns about it.  A gallery
example should pass `checkMesh`.  The example's point is the projected
junction walls, not the angle, and a 45° wye passes at `n_arc` 8 (3.65).
The wye template doesn't change before 1.0 (task 0276 is a probe), so
the example changes instead.

**Where.**  `hexmesh/examples/fittings/junction_walls.py`, the gallery
(`docs/gallery/build.py` regenerates its entry, pictures and
fingerprint), `tests/data/examples_*.json`, `CHANGELOG.md`.

**Do.**
1. **The wye at 45°** (`Wye(angle=45, …)`), the lengths adjusted only
   if the wider layout needs it.  Keep the tee as it is.
2. **The docstring:** the filling's error for the 45° wye, measured
   (it says 16 % at 60° and 77 % at 30° today; keep those as
   context), and one sentence that a 30° wye builds and projects
   without folding but fails `checkMesh`'s skewness at the crotch, so
   `mesh()` warns (task 0275), with a pointer to `docs/RESEARCH.md`
   §4.5 (task 0268's wye numbers) or task 0276's section.
3. **Check:** `checkMesh` (v2406) Mesh OK; `mesh()` gives no
   `fitting_quality_warning`; the projection report's largest move.
4. **Regenerate** the gallery entry and the example's data, and record
   the cell count, min SICN and the skewness before and after.

**Accept.**
- `checkMesh`: Mesh OK, with its max skewness recorded here.
- No skewness warning from `mesh()` on the example.
- The record and docs-form tests; the example's tests.

**Out of scope.**  The wye template or its limits (`WYE_ANGLE_MIN`
stays 30; task 0276 and a later decision); other examples.

## Agent notes

- **The lengths stay** (`run_length` 0.4, `branch_length` 0.7): the 45°
  layout builds with them and the picture shows no crowding.
- **The example data:** only `tests/data/examples_built.json` is
  regenerated, as `test_intent.py` says; `examples_current.json` and
  `examples_v2.json` are fixed migration fixtures (2026-11-17) and stay.
- **Also changed:** the *What to watch* entry *checkMesh fails a narrow
  wye* said the shipped example fails; it now says the example moved to
  45° (3.27).
- **Warnings left:** the predicted non-orthogonality one every wye gets
  (79.0°, above `OUTLINE_NONORTH_WARN` 70°).  The two other warnings at
  30° (`PREDICTED_SJ_MIN`, and the skewness) are gone.

## Questions for design

None.

## Outcome

- **Files:** `hexmesh/examples/fittings/junction_walls.py` (`Wye(angle=45,
  …)`, docstring), `tests/data/examples_built.json` (its entry),
  `docs/guide/what-to-watch.md` (one sentence), the gallery (its
  pictures, `metrics.json`, `FEATURES.md`, and the footers of
  `GALLERY.md` and `APPLICATIONS.md`), `CHANGELOG.md`.
- **Before and after** (30° → 45°, `n_arc` 8, bare):

  | | 30° | 45° |
  |---|---|---|
  | cells | 16 576 | 18 656 |
  | min SICN | 0.041 | 0.121 |
  | min scaled Jacobian (meshed) | 0.065 | 0.133 |
  | `checkMesh` skewness (hexmesh) | 4.53, 4 faces past 4 | 3.27, none |
  | wye wall nodes moved, of the radius | 76.6 % | 37.6 % |
  | tee wall nodes moved | 0.02 % | 0.02 % |
  | `fitting_quality_warning`s | 3 | 1 (predicted non-orthogonality) |

- **`checkMesh` (v2406):** Mesh OK; max skewness 3.26706, as hexmesh
  measures it; max non-orthogonality 79.53° (216 faces past 70°, which
  `checkMesh` reports but doesn't fail); max aspect 14.3.
- **The docstring** gives the 45° filling's error (38 %, from the
  projection's largest move), keeps 16 % at 60° and 77 % at 30°, and
  says a 30° wye builds and projects but fails `checkMesh`'s skewness,
  with a pointer to RESEARCH §7.21b.
- **Tests:** the example's tests (9) and `test_intent.py` /
  `test_spec_keys.py` pass.

