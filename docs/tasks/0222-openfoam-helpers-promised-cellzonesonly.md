# 0222 — The OpenFOAM helpers the guide teaches enter the 1.0 promise; `split_regions` keeps material names

- **Status:** done (2026-12-06)
- **Decision:** [0069](../decisions/0069-no-code-path-follow-ups.md) (points 3, 4)
- **Depends on:** —

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  The guide now teaches five functions of `hexmesh.study.openfoam`
(`set_runner`, `convert`, `check_mesh`, `foam`, `would_invert`), but the
module isn't in `docs/api-1.0.json`.  And `convert(split_regions=True)`
runs `splitMeshRegions -cellZones`, which names a material that is in
pieces `domainN`.  `apply_boundary_roles_to_regions` then can't find
it.  Task 0218, *Outcome* items 1 and 7.

**Where.**  `hexmesh/study/openfoam.py`, `docs/api-1.0.json` and its
generator, API.md's *OpenFOAM helpers*, `docs/guide/solvers.md`,
`docs/integrations/openfoam.md`, `CHANGELOG.md`, tests (the API
inventory; an OpenFOAM-marked test for the split).

**Do.**
1. **Review the five before freezing them.**  For each: the name, the
   arguments (positional or keyword-only), the defaults, the return
   value, and the errors.  Is it what 1.0 should promise until 2.0?
   Record a line each under *Agent notes*.  A change that is more than
   adding keyword-only markers or docs is a question for design.
2. **`__all__`** in `hexmesh/study/openfoam.py` with exactly the five.
   Regenerate `docs/api-1.0.json`; the inventory tests pass.  API.md
   marks the module's other functions *not promised*.
3. **`-cellZonesOnly`:**
   - `convert(split_regions=True)` runs it;
   - `solvers.md` shows it and says why (a material in pieces), linking
     the integration note;
   - test with a network whose insulation stops at a bare valve (as the
     PCF sample), under `-m openfoam`: the regions are the material
     names, and `apply_boundary_roles_to_regions` retypes their walls.
4. **The validation cases:** check that no CHT case's regions change
   (decision 0069's assumption).  Read the stored region lists, or run
   `recheck` on the CHT cases.  Say which under *Outcome*.
5. **CHANGELOG:**
   - *Added:* the five promised helpers;
   - *Behaviour:* `split_regions` gives material names
     (`-cellZonesOnly`) where `-cellZones` gave `domainN` for a material
     in pieces.

**Accept.**
- The five are in `docs/api-1.0.json` and `__all__`, and API.md says
  which are promised.
- The split test passes with OpenFOAM v2406; no validation case's
  regions change.

**Out of scope.**  Promising other helpers (each by a decision);
`write_openfoam_case` (task 0220).

## Agent notes

**Step 1, the review** (2026-12-06).  One line each; nothing more than
keyword-only markers and docs, so no question for design.
- **`set_runner(spec: str) -> None`:** one argument; a bad spec raises
  `StudyError` (`option_invalid`, the allowed forms in `limit`).
  Process-wide state, with `HEXMESH_OPENFOAM` as the default.  Fine to
  promise.  The docstring now says what it does.  (`runner()`, its
  getter, stays unpromised: the guide doesn't use it.)
- **`foam(cmd, case, *, log, mounts=()) -> str`:** `log` and `mounts`
  are keyword-only now.  Decision 0053's rule (`test_no_public_callable_
  takes_more_than_two_positional_arguments`) failed once `foam` was
  public with three positional arguments.  The marker was the fix the
  task allows; the alternative was an exception in that test.  40 calls
  in the repository passed `log` positionally: rewritten by the AST
  (hexmesh/study, 14 validation drivers and tools, tests, one evidence
  script), and the first-simulation page.  Only mesh hashes are stored
  with validation results, so no stored result is invalidated.  The
  docstring said it raises `RuntimeError`; it raises `FoamCommandFailed`
  (a `StudyError` and a `RuntimeError`): docs fixed.  `case` must exist.
- **`convert(case, msh, *, split_regions=False, keep_orientation=False)
  -> list[str]`:** the flags keyword-only.  One internal caller passed
  `split_regions` positionally (`hexmesh/study/stages.py`; mypy found
  it): fixed.  The return value is the retyped patches (`region/patch`
  after a split).  The roles file is `<msh>.roles.json`, so it needs
  `write_openfoam`'s output, not `hexmesh build`'s (task 0221 adds
  `--openfoam`).  The split needs `fvSchemes` and `fvSolution` in
  `system/`: documented.
- **`check_mesh(case, region=None) -> dict`:** two positional, as the
  CHT drivers call it (`check_mesh(case, r)`).  The dict's keys
  (`mesh_ok`, `cells_foam`, `max_non_orthogonality`, `max_skewness`,
  `max_aspect_ratio`) become part of the promise: now listed in the
  docstring and API.md.  Failed mesh checks are `mesh_ok: False`, not
  an error.
- **`would_invert(msh) -> int`:** MSH 2.2 ASCII only; another format
  raises `ReaderError` (`msh_format_invalid`).  Needs neither OpenFOAM
  nor gmsh.  Fine.
- **Paths:** all five take `str` or `Path` (they did; the annotations
  now say so).
- **Annotations** (decision 0064's rule, `test_public_types.py`, failed
  once the module was public): `foam`'s `mounts` is `Sequence[str |
  Path]`; `check_mesh` returns `JSONObject` (`hexmesh.types`), since it
  is stored as JSON with validation results.

## Questions for design

## Outcome

**Files.**
- `hexmesh/study/openfoam.py`: `__all__` with the five; the review's
  markers and docstrings; `convert(split_regions=True)` runs
  `splitMeshRegions -cellZonesOnly -overwrite`.
- `hexmesh/study/stages.py`: `split_regions=` by name.
  `hexmesh/study/definition.py`'s docstring says `-cellZonesOnly`.
- `foam(…, log=…)` in 40 calls across 19 files, and the first-simulation
  page.
- `docs/api-1.0.json` regenerated: the module's five entries added.
- API.md's *OpenFOAM helpers*: the five, promised, with signatures,
  returns and errors; the rest marked not promised.
- `docs/guide/solvers.md`: `-cellZonesOnly`, why, and the five named
  as promised.
- `docs/integrations/openfoam.md`: the note says fixed here.
- CHANGELOG: *Added* (the five) and *Behaviour* (`-cellZonesOnly`; the
  keyword-only arguments).

**Tests.**
- `test_convert_splits_by_cell_zone_only` (fast): the command and the
  keyword-only flags.
- `test_a_material_in_pieces_keeps_its_name` (`-m openfoam`, v2406 in
  Docker, 29 s): the PCF sample (insulation in two pieces), written by
  `write_openfoam`, converted with `split_regions=True`.  It gives
  regions `fluid`, `insulation` and `steel`, the role file's walls are
  retyped in `steel` and `insulation`, and `check_mesh` says OK for
  each.  Checked against the bug: with `-cellZones` put back it fails
  (`domain2` among the regions).
- The API inventory and decision 0053's positional rule pass.

**Step 4, the CHT validation cases** (read, not rerun).  The stored
results don't list regions.  But both CHT drivers
(`heated_pipe/openfoam.py`, `layered_conduction/openfoam.py`) and the
gallery's `hero_run.py` write `constant/<material>` and call
`check_mesh(case, material)` for each material by name after the split.
A `domainN` region would have failed them, so their stored runs had one
region per material.  `-cellZones` and `-cellZonesOnly` differ only for
a material in pieces, so no case's regions change.
