# 0275 — Report `checkMesh`'s skewness from the meshed cells, and warn past 4

- **Status:** done (2026-12-26; CI run 51991955828 green at 4c29bfa, promoted)
- **Decision:** [0089](../decisions/0089-checkmesh-skewness-and-gradients.md)
  (points 1–2)
- **Depends on:** none.
- **Blocks:** 0236 part B.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  OpenFOAM's `checkMesh` fails a mesh whose face skewness
passes 4, and it counts boundary faces.  Wyes below 90° pass at
`n_arc` 8 and fail when refined (RESEARCH §7.21).  hexmesh's report says
nothing about it, so a user learns it only from OpenFOAM.

**Where.**
- `hexmesh/quality_hex.py`: the skewness function and the constant,
  beside `non_orthogonality` and `max_non_orthogonality`.
- `hexmesh/assembly/_checks.py`: the meshed check, beside
  `_check_meshed_nonorth`.
- The `check` command (`hexmesh/agent/cli.py`, `_quality_line`).
- Tests under `tests/assembly/` (or wherever the non-orthogonality
  tests live: say where).
- `docs/guide/what-to-watch.md` (one entry), `docs/guide/cli.md` if
  the quality line changes, `CHANGELOG.md`.

**Do.**
1. **The function:** per face, `checkMesh`'s skewness, from hex
   coordinates and connectivity, with the face kind (interior or
   boundary) and the cells involved.
   - The definitions and the centre construction are in
     `docs/integrations/openfoam.md` (the skewness entry, and task
     0047's non-orthogonality entry for the centres).
   - Vectorised as `non_orthogonality` is.
   - A scratch version matched `checkMesh` to the printed digits
     (RESEARCH §7.21).  Write it fresh, and test it against the two
     values below.
2. **The constant:** `CHECKMESH_SKEWNESS_MAX = 4.0` in `quality_hex`,
   with a comment saying it is `checkMesh`'s threshold (v1912 and
   v2406), not a hexmesh limit.  Register no limit (decision 0089
   point 2).
3. **The check:** after meshing, for every fitting, the max skewness of
   its faces.  Past 4, a `HexmeshWarning` with the existing code
   `fitting_quality_warning`.  The message names:
   - the fitting, the value, the face kind and the number of faces past
     4;
   - "OpenFOAM's checkMesh fails a mesh past 4";
   - a hint: for a wye, a wider angle or a lower `n_arc` (RESEARCH
     §7.21's table); otherwise none.
   Add it to `asm.warnings` as the other meshed checks do.
4. **The report:** `hexmesh check` (and `--json`) shows the max
   skewness beside the quality line, with its face kind.
5. **Tests:**
   - the function against `checkMesh`'s numbers: the 40° wye with
     1 mm steel and 3 mm wrap on R 20 mm, `n_arc` 8, `n_radial` 4
     (40 mm straight, then the wye with 40 mm run and 110 mm
     branches): 4.37494 on 12 boundary faces; the equal tee with the
     same shells: 2.40837, interior (the cases of RESEARCH §7.21);
   - the warning fires on the 40° wye and not on the 45° one at
     `n_arc` 8;
   - no gmsh in the function's test: build the hexes in numpy.
6. **Guide:** a *What to watch* entry: what `checkMesh`'s skewness
   is, that hexmesh now warns, and the wye's table.
7. **The promise:** `git diff v0.9.0 -- docs/api-1.0.json` shows
   nothing from this task.

**Accept.**
- The two reference values to four decimals.
- The warning on the 40° wye at `n_arc` 8, not on 45°.
- Every gallery example's build: say which (if any) warn now, and why.
  None should (they all pass `checkMesh`).
- Nothing from this task in `docs/api-1.0.json`.

**Out of scope.**  Changing the wye (task 0276); other `checkMesh`
measures (aspect ratio, determinant).

## Agent notes

- **The cell centre's estimate is the mean of the face centres.**
  Written fresh with `cell_centres`' vertex mean, the function gave
  4.37445 and 2.40836, wrong in the fourth digit.  With the face-centre
  mean, as `docs/integrations/openfoam.md` already says (`primitiveMesh`),
  it gives 4.37494 and 2.40837, `checkMesh`'s digits.  So
  `cell_centres` itself is fixed, which also moves non-orthogonality
  (`shared_face_angles`): no test or measured value moved.  The note now
  records the evidence.
- **The whole mesh, not per fitting:** a face between two fittings is
  interior to `checkMesh`, so the function runs once over every linear
  hex.  Each face past 4 counts for the fitting of each cell it bounds.
  It runs after `_check_meshed_sj`, before second order: `gmshToFoam`
  reads first order.
- **The report is `hexmesh build`'s, not `hexmesh check`'s** (step 4):
  `check` doesn't mesh, and the quality line is `build`'s.  It is for
  people only, as the quality line is.  Adding it to the `--json`
  envelope would change `api-1.0.json`'s CLI record.  Agents see the
  warning in the envelope's warnings.  The value comes from
  `asm._checkmesh_skewness`, set by `mesh()` (the agent already reads
  `asm._interfaces`).
- **The wye's hint is a private class attribute**
  (`Wye._checkmesh_skewness_hint`).  A public `meshed_skewness_hint`
  method, like `meshed_nonorth_hint`, would add a member to `Wye` in
  `api-1.0.json`.
- **Tests:**
  - `tests/assembly/test_quality_hex.py`: the function on hexes built
    in numpy (no gmsh).  Parallelepipeds have exact centres and
    skewness in closed form: a sheared hex's boundary skewness is its
    shear s, and a shared face gives s/2.
  - `tests/assembly/test_checkmesh_skewness.py`: `checkMesh`'s two
    reference values on the meshed wye and tee, and the warning at 40°,
    not 45°.  They need gmsh, so they live apart from the function's
    tests.
  - `tests/agent/test_cli.py`: the quality line.
- **`test_wye_projected_without_folds`** turns warnings into errors.
  Its bare wyes now warn as §7.21 predicts: 30° at `n_arc` 8 (4.53);
  30°, 40°, 45° and 60° at 16 (6.06, 5.91, 5.46, 4.34).  It checks
  projection folds, so it ignores this warning as it does the wye's
  predicted non-orthogonality.
- **Cost:** 1.3 s on 130 000 cells (the storage tank, which meshes in
  5.3 s), after computing the face centres once for both uses.

## Questions for design

None.  One example fails `checkMesh` today (see *Outcome*).

## Outcome

- **Files:**
  - `hexmesh/quality_hex.py`: `checkmesh_skewness`,
    `CHECKMESH_SKEWNESS_MAX`; `cell_centres` now uses the face-centre
    mean.
  - `hexmesh/assembly/_checks.py` (`_check_checkmesh_skewness`), called
    in `_realise.py`; `assembler.py` (`_checkmesh_skewness`); `wye.py`
    (the hint).
  - `hexmesh/agent/cli.py` (`_quality_line`).
  - Tests: `tests/assembly/test_checkmesh_skewness.py` (new, 4),
    `tests/assembly/test_quality_hex.py` (+4), `tests/agent/test_cli.py`
    (+1, and an assertion in `test_build_markdown`).
  - Docs: `docs/guide/what-to-watch.md` (*checkMesh fails a narrow
    wye*), the PCF walkthrough's build output, the OpenFOAM
    integration note, and `CHANGELOG.md`.
- **The reference values:** 4.37494 on 12 boundary faces (the 40° wye),
  and 2.40837 interior (the equal tee), to `checkMesh`'s printed digits.
- **The warning:** fires on the 40° wye at `n_arc` 8 and not on 45°
  (3.65).
- **Every gallery example** (all 42, `subsea_pipeline` included).  The
  largest values:
  - wye examples: `exhaust_header` 3.65, `cooling_channels` 2.49,
    `idealised_aorta` 2.43, `wye` 2.26;
  - others: `pcf_line` 2.79, `insulated_tee` 2.67;
  - every other example is below 2.6.

  **One warns: `fittings.junction_walls`**, 4.53 on 4 boundary faces of
  its 30° wye (bare, `n_arc` 8).  `checkMesh` (v2406) agrees: "Failed",
  max skewness 4.5302.  It failed before this task too; nothing had
  checked it.  The storage vessels match their `checkMesh` runs from
  task 0273: 0.748 and 0.854.
- **`docs/api-1.0.json`:** unchanged (`tools/api_inventory.py --check`).
- **Surprises:**
  - the cell-centre estimate;
  - the `junction_walls` failure.
- **Follow-ups (design):**
  - `junction_walls`: a wider wye (45° passes at `n_arc` 8), or leave it
    as the warning's example.  Its point is the walls, not the angle.
  - Task 0276 (the wye) can use `checkmesh_skewness` as its measure.

