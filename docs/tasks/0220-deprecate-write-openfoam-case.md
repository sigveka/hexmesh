# 0220 — Deprecate `write_openfoam_case`, drop it from the 1.0 promise, remove it before 1.0

- **Status:** ready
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

## Questions for design

## Outcome
