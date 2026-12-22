# 0255 — The validation cases table, generated from `case.json` so it lists every case

- **Status:** done (2026-12-22)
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

- **The *Checks* column's source is a new `subject`, not `checks`.**  An
  export check's `checks` is an object (import, exact, order), and the
  schema forbids `checks` on a validation case, so the few words the
  table shows went into an optional `subject` (5 to 80 characters).
- **`run_time` = `{quick, everything}`**, each `{time, level?, note?,
  upper_bound?}`: `time` free text ("1 min per variant", "about a
  day", "not recorded"), `note` the bracketed qualifier, `upper_bound`
  the old *, and `level` the level the time is for, by its driver name.
  The table shows `time`, `*`, `(note)`.  Written out twice in the schema,
  not as `$ref`: the schema's relative `$id` breaks `$ref` resolution
  under the system jsonschema.
- **The *OpenFOAM default* column is derived**, from
  `tags.toolchain` (`native`, else `Docker <openfoam>`).  It needed no
  new field.  It corrected one row: the hand table had `stenosis` as
  *native*, but its `case.json`, its driver and its README all say
  v2406 in Docker.
- **One order for both tables: the scorecard's** (recheck's `CASES`),
  with any other case with a `case.json` after it, by name.  A planted
  case therefore appears in the cases table at once.  The scorecard
  still needs it in `CASES`, as before.
- **The sheet's quick time.**  The sheet now reads it from `case.json`,
  not from stored wall times or the README.  Where the time is for the
  level `run` picks, or names no level: `# its quickest level, k1: about
  15 min`.  Where it is for another level, it says so: `# its quickest
  level, try_np2; quick, for coarse: 5 s` (poiseuille, square_bend,
  turbulent_pipe).  Backticks are dropped there, inside the bash block.
- **The 7 new rows' times** (0245's rule: a stored time for the level):
  junction_loss 20 min (fixed_div_a_q0.6_k1), everything not recorded
  (two levels have no stored time); taylor_bubble 19 min (mu1500_k1),
  about 22 h (`--np 4`, its README; the stored six sum to 22.8 h);
  turbulent_bend not recorded for both (k1 has no stored time);
  vattenfall_tee 13.8 h (k1, `--np 4`) for both, with k = 2 as a volunteer
  run; su2 2 min (k1) and 1.5 h; nek 57 s (curved_a1_N3) and 4.5 h (all
  20 stored); code_saturne not recorded for both (k1 to k3 have no
  stored time).  helical_pipe's quick "—" became "not recorded".

## Questions for design

## Outcome

- **Files:** `validation/case.schema.json` (`subject`, `run_time`);
  the 20 `case.json` (16 cases, 4 export checks);
  `validation/tools/sheet.py` (`run_time`, `listed`, `cases_tables`,
  `quick` from `case.json`; `_table_time` gone; `write_scorecard` also
  writes the two tables between `<!-- cases:… -->` and
  `<!-- exports:… -->`); `validation/README.md` (both tables generated,
  the paragraphs around them hand-written, plus one saying how they are
  made); 8 regenerated sheets (mms, poiseuille, rect_duct, square_bend,
  stenosis, stenosis_pulsatile, turbulent_pipe, vattenfall_tee);
  `tests/validation_suite/test_validation_sheet.py`; `CHANGELOG.md`.
- **Tests:** 21 new (the tables current; every case with a `case.json`
  once in its table, with `run_time` and, for a validation case,
  `subject`; no hand-written row left; a planted case appears; a time's
  `*` and note; the sheet's quick time is the table's, per case).
  `tests/validation_suite` and the agent manifest: 702 passed.
  `tests/project`: 776 passed, 39 skipped, after one fix (the paragraph
  above the table went over 60 words, so I split it).  ruff 0.17.6 and
  mypy 2.4.1 clean.  The site build is left to CI.
- **Surprise:** the hand table's `stenosis` *native* was wrong (Docker
  v2406).
- **Follow-up (proposed):** the scorecard iterates recheck's fixed
  `CASES`.  A new case reaches the cases table by itself, but reaches
  the scorecard only when it's added to `CASES`.  `cases.found()` could
  order both, if design wants one source.
  **Design answer (2026-12-22, the user: "yes"): one source, after
  1.0.**  Task [0259](0259-scorecard-from-found-cases.md).  No new case
  is expected before the tag, so nothing is missed meanwhile.
