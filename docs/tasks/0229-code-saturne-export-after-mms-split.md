# 0229 — The code_saturne export check, broken by the MMS split (task 0213)

- **Status:** ready
- **Decision:** — (a bug)
- **Depends on:** —

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  Found by the coding session (task 0197, 2026-12-08); confirmed
by the design session.
- `validation/exports/code_saturne/run.py` loads `validation/mms/run.py`
  as `mms` and calls `mms._centroids` and `mms._errors`.
- Task 0213 split the MMS case into stages.  `_centroids` is now in
  `validation/mms/mesh.py`, `_errors` in `validation/mms/quantities.py`.
  `run.py` has neither.
- The other names it uses still resolve (`CASES`, `DIAGNOSTIC`,
  `assembly`, `R`, `wave_numbers`, `PHASES`, `exact`, `orders`,
  `ORDER_FLAG`).
- So the local MMS check on code_saturne fails at its first case.  CI
  doesn't run it: code_saturne isn't on the runners.

**Where.**  `validation/exports/code_saturne/run.py`; the other export
drivers (`fenicsx/`, `su2/`) for the same pattern; a test in
`tests/validation_suite/`.

**Do.**
1. **Fix the imports.**  Use the stage modules' public names.  If a
   name is private (`_centroids`, `_errors`) and two drivers need it,
   make it public in its module, with a docstring.
2. **A guard test that runs without code_saturne:** for each export
   driver, every `mms.X` (or other loaded case module's) attribute it
   uses exists.  Read them from the AST, so the test needs no solver.
   It must fail on today's code.
3. **Run the code_saturne MMS check locally** (it's installed on the
   maintainer's machine; see `docs/integrations/code_saturne.md`).  The
   orders must match the stored results.  Record the run under
   *Outcome*.  Delete its case folders afterwards.

**Accept.**
- The guard test passes, and failed before the fix.
- The local code_saturne MMS check runs to the end with the stored
  orders.

**Out of scope.**  Other changes to the export checks.

## Agent notes

## Questions for design

## Outcome
