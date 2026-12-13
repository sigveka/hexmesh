# 0220 — Deprecate `write_openfoam_case`, drop it from the 1.0 promise, remove it before 1.0

- **Status:** done (2026-12-13: step 4 in release 0.9.0, task 0236)
- **Decision:** [0068](../decisions/0068-write-openfoam-case-out-of-1-0.md)
- **Depends on:** — (the removal, step 4, goes in the last release
  before 1.0)

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  `hexmesh.io.write_openfoam_case` writes a directory skeleton
that no OpenFOAM solver runs (task 0218, step 1).  It is in the 1.0
promise, which would freeze it until 2.0.

**Where.**  `hexmesh/io/writers/openfoam.py`, `hexmesh/io/__init__.py`,
`hexmesh/io/writers/__init__.py`, `docs/api-1.0.json` (and its
generator), `tests/io_formats/test_openfoam_output.py`, `CHANGELOG.md`,
the 1.0 checklist (decision 0042's task list, or `docs/RELEASING.md`:
say which).

**Do.**
1. **Warn:** `write_openfoam_case` raises a `DeprecationWarning` (as
   `hexmesh/core/spec.py` does) that says it writes a skeleton, not a
   runnable case, names *Your first simulation*
   (`docs/guide/first-simulation.md`, task 0218), and says it goes
   before 1.0.
2. **Out of the promise:** remove it from `hexmesh.io.__all__` and
   regenerate `docs/api-1.0.json`.  The test that checks the promise
   against the code must pass.  It still imports from
   `hexmesh.io.writers.openfoam` until step 4.
3. **The line-endings test** (decision 0068 point 3):
   - if hexmesh writes any other text that OpenFOAM or its shell reads
     (`roles.json`, files from `hexmesh.study.openfoam.convert`), move
     the test there;
   - otherwise mark it as testing a deprecated function, and drop it in
     step 4 with the reason.
   - A test that the warning is raised.
4. **Removal, in the last release before 1.0:** delete the function and
   its helpers, and the re-export in `hexmesh/io/writers/__init__.py`.
   The CHANGELOG notes it under **Breaking**, with what to do (*Your
   first simulation*).  Add "`write_openfoam_case` removed" to the 1.0
   checklist now, so it isn't forgotten.
5. **CHANGELOG** (steps 1–2): *Deprecated*: the function, why, and what
   to use.

**Accept.**
- Calling it warns.  It isn't in `hexmesh.io.__all__` or
  `docs/api-1.0.json`.  The API-inventory tests pass.
- The 1.0 checklist lists the removal.  After step 4, `grep -rn
  write_openfoam_case hexmesh tests` finds nothing.

**Out of scope.**  Any new case-writing API (decision 0068 point 4).

## Agent notes

- **The 1.0 checklist** is a new last section of `docs/RELEASING.md`,
  *Before 1.0: the last release before it*, with a tick box per removal.
  Decision 0042 has exit criteria but no task list, and a decision
  record isn't mine to edit.
- **`hexmesh.io` still imports it** (`import write_openfoam_case as
  write_openfoam_case`, the explicit re-export form ruff accepts), so
  `hexmesh.io.write_openfoam_case` keeps working, with the warning, until
  step 4.

## Questions for design

## Outcome

**Steps 1–3 and 5 done (2026-12-06); step 4 waits for the last release
before 1.0.**
- **Warning:** `write_openfoam_case` raises a `DeprecationWarning` that
  says it writes a skeleton no solver runs and goes before 1.0, and
  names *Your first simulation*.  The docstring has a `deprecated` note.
- **The promise:** `hexmesh.io.__all__` is `["read_recipe"]`;
  `docs/api-1.0.json` regenerated, which drops only this function's
  entry (55 lines).  `test_api_inventory.py` passes.
- **The line-endings test moved** to the boundary file hexmesh rewrites
  for OpenFOAM (`apply_boundary_roles`, `_atomic_write`):
  `test_retyped_boundary_has_lf_line_endings_on_any_platform` in
  `tests/io_formats/test_openfoam_boundary.py` simulates Windows text
  mode through `os.fdopen`.  Checked against the bug: with `newline=`
  removed from `_atomic_write` it fails; restored, it passes.  hexmesh
  writes other OpenFOAM text too (`decomposeParDict` and the case
  placeholders in `hexmesh.study.openfoam`, all with `newline="\n"`);
  one test of the shared rule seemed enough.
- **A warning test:** `test_write_openfoam_case_is_deprecated` (the
  warning, its message, not in `__all__`, still writes).
- **Checklist and CHANGELOG:** RELEASING's new last section lists the
  removal with what to delete; the CHANGELOG has *Deprecated*.
- Nothing else in the repository calls it.

**Step 4 done (2026-12-13, task 0236 part A, release 0.9.0).**
`hexmesh/io/writers/openfoam.py` is deleted (the function and its
helpers: nothing else used them), with its re-exports in
`hexmesh/io/__init__.py` and `hexmesh/io/writers/__init__.py` and the
warning test.  `docs/api-1.0.json` is unchanged (the function was
already out of `__all__`).  A test docstring that named it is reworded,
so `grep -rn write_openfoam_case hexmesh tests` finds nothing.
CONTRIBUTING's package table names `writers/openfoam_boundary.py` for
`hexmesh/io` instead.  RELEASING's box is ticked; the CHANGELOG has it
under **Breaking**.
