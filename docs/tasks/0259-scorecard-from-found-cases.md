# 0259 — The scorecard and the cases tables from one list of cases

- **Status:** ready (after 1.0)
- **Decision:** [0060](../decisions/0060-validation-readable-and-solver-neutral.md)
  (validation people can read); proposed by task
  [0255](0255-generated-cases-table.md) (its *Outcome*), answered by
  design 2026-12-22.
- **Depends on:** 0255 (done).

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  `validation/README.md` has three generated parts: the
scorecard, the cases table and the export checks table.  Since 0255,
both tables come from `cases.found()`, so a new case appears in them by
itself.  The scorecard still loops over `recheck.CASES`, a hand-kept
tuple (`validation/tools/sheet.py:359`).  A new case is missing from
the scorecard until someone adds it there, and no test says so.

**Where.**  `validation/tools/recheck.py` (`CASES`),
`validation/tools/sheet.py` (the scorecard and `listed`),
`validation/tools/cases.py` (`found`), the tests in
`tests/validation_suite/`, `CHANGELOG.md`.

**Do.**
1. One function gives the cases in reading order: `found()`'s
   directories, ordered by today's `CASES` order where it should be
   kept (it puts the V1 cases first).  If that order follows from
   `case.json` (category, then name), use that instead and drop the
   hand order.
2. The scorecard, the two tables and `recheck`'s default all use it.
   `CASES` goes, or becomes that function's result.
3. A test plants a case (as 0255's test does) and finds it in the
   scorecard too.

**Accept.**  The scorecard and the tables list the same cases in the
same order; the planted-case test passes; `README.md`'s generated
parts are unchanged, apart from order, if step 1 changes it (say so
in *Outcome*).

## Agent notes

## Questions for design

## Outcome
