# 0275 — Report `checkMesh`'s skewness from the meshed cells, and warn past 4

- **Status:** ready (before 1.0)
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

## Questions for design

## Outcome
