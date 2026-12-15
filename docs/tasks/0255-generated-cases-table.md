# 0255 — The validation cases table, generated from `case.json` so it lists every case

- **Status:** ready (before 1.0)
- **Decision:** [0057](../decisions/0057-two-kinds-validation-and-export-checks.md)
  (validation cases and export checks); no new decision.  Proposed by
  task [0245](0245-validation-pages-before-1-0.md) (its *Outcome*).
- **Depends on:** 0245 (done: the scorecard and the sheets this
  follows).
- **Blocks:** [0236](0236-releases-0-9-and-1-0.md) part B.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  0245 found that `validation/README.md`'s *The cases* table,
the one someone running a case reads first, is written by hand and has
fallen behind: it lists 12 of the 16 cases (not `junction_loss`,
`taylor_bubble`, `turbulent_bend`, `vattenfall_tee`) and 1 of the 4
export checks (not `code_saturne`, `su2`, `nek`).  The scorecard above
it is generated and complete.  Generate this table too, so a new case
appears by itself.  One catch: the sheets read a case's *Quick* time
from this hand-written table (`sheet._table_time`), so the times need a
source of their own first.

**Where.**  `validation/README.md` (the table between generated-block
markers, like `<!-- scorecard:start -->`), `validation/tools/sheet.py`
(or wherever the scorecard is generated: the same command writes both),
`validation/case.schema.json`, `validation/*/case.json` and
`validation/exports/*/case.json`, `tests/validation_suite/test_validation_sheet.py`,
`CHANGELOG.md`.

**Do.**
1. **The times' source.**  An optional `run_time` in `case.json`
   (schema updated): the *Quick* and *Everything* wall times as today's
   table states them, each with its qualifier kept as a note (the
   level it was measured for, "upper bound", `--np 4`).  Copy them from
   today's table for the 13 rows it has (12 cases, 1 export check).  For the 7 missing ones, take
   them from their READMEs or stored `results.json` wall times (0245's
   rule: a stored time for the level where there is one); where there's
   none, "not recorded", as 0245 does.  Then `_table_time` reads
   `case.json`, not the README.
2. **The columns, from `case.json`:** case (linked to its sheet),
   *Checks* (`checks`), *Reference* (the category in words, V1–V4),
   *OpenFOAM default* (native or Docker with version: find where this
   lives, or add it to `case.json` if it lives only in the table),
   *Quick*, *Everything*.  The export checks' table likewise (check,
   format, consumer, quick, everything).  Keep today's order: by
   category, then as listed (or the scorecard's order: one order for
   both, say which).
3. **Generate both tables** with the same command that writes the
   scorecard, between markers, and keep the paragraph above it (what
   the times mean) hand-written.
4. **Tests:** every case directory with a `case.json` appears once in
   its table; a planted case appears without editing the README; the
   sheet's *Quick* equals the table's for every case.
5. Regenerate the sheets if their times change; CHANGELOG *Unreleased*
   (Docs): one line.

**Accept.**
- *The cases* lists all 16 cases and the export checks table all 4,
  each with a time or "not recorded".
- Both tables are generated; editing a `case.json` and regenerating
  changes them; the README has no hand-written case row left.
- The sheets' *Quick* times come from `case.json` and equal the
  table's.
- The validation-suite tests, the docs tests and the site build pass.

## Agent notes

## Questions for design

## Outcome
