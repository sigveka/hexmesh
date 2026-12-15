# 0245 — The validation pages before 1.0: the sheet's run command and flow first, plain verdicts, a readable scorecard, the maintainers' material on its own page

- **Status:** done (before 1.0)
- **Decision:** [0080](../decisions/0080-user-guide-before-1-0-promise-one-way-in.md)
  (extended 2026-12-14 to the validation pages)
- **Depends on:** none.  Shares `validation/tools/sheet.py` with
  [0244](0244-gallery-before-1-0.md) (which shows the sheets' flow
  pictures in the gallery): whichever goes second rebases on the other.
- **Blocks:** [0236](0236-releases-0-9-and-1-0.md) part B.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  The design session's review of the validation pages
(2026-12-14, decision 0080's second extension) found them the strongest
of the three areas: the case sheet (task 0199) answers "does it work?"
in one screen.  Around it: `validation/README.md` serves visitors,
runners and maintainers at once; the scorecard names gates by internal
ids; the sheet has no run command; the page turns into maintainers'
notes below the sheet without a break; a verdict cites a task number;
the flow picture comes after two charts.

**Where.**  `validation/tools/sheet.py` (the sheets and the scorecard),
`validation/*/case.json` (verdict text, notes, gates),
`validation/case.schema.json` (if a gate gets a `label`),
`validation/README.md`, a new `validation/MAINTAINING.md`,
`validation/*/README.md` (below the sheet), `CONTRIBUTING.md` and
`docs/GUIDE.md` (links that point at the moved sections),
`tests/validation_suite/` or `tests/project/` (the sheet tests).

**Do.**
1. **The sheet's *Run it*.**  Under it, the command for the case's
   quickest level (`python3 -m validation run <case>`, with `--level`
   if the default isn't the quickest), its time from the cases table,
   and one line for Windows (`py -m validation …`).  Keep the link to
   the setup.
2. **The flow picture first.**  Order in the sheet: the sketch, the
   flow picture (where one exists), the gate bars, the convergence
   figure, the mesh.
3. **A break below the sheet.**  `sheet.py` ends the sheet with a
   heading such as *For maintainers: how this case runs* (or each
   README gets one right after `<!-- sheet:end -->`), so a visitor
   knows they can stop.  Check every case README reads well under it.
4. **Verdicts in words.**  No task or decision numbers in a sheet's
   verdict or note (`case.json` texts): say what is open instead
   ("whether the gap is the model or the mesh needs a finer level, not
   yet run").  The process link may stay below the break.  The tee's
   note is 0244's step 5; whichever task comes second checks it reads
   the same in both places.
5. **A readable scorecard.**
   - A *Result* column with each case's `headline` (as the README's
     table and the sheets).
   - The *tightest gate* named in words: from the gate's `quantity`,
     or an optional `label` per gate in `case.json` (schema updated)
     where `quantity` is too long.  No internal ids such as
     `Div a xi_PG q 0.6 (k = 3)`, `lowre_550` or `mu0200_k2` on this
     page; say what they are ("the branch loss ξ_PG at q = 0.6, finest
     level").
   - One sentence above the table: a case passes only if it meets
     every gate, so "5 of 6" with **missed** is one miss.
6. **The maintainers' page.**  Move *How a case runs*, *Run a case in
   your own solver*, *Adding a case*, *Tools*, and the drivers' own
   options from `validation/README.md` to `validation/MAINTAINING.md`.
   `validation/README.md` keeps: what this is, start here, what you
   need, the scorecard, the cases, reading the results, sending results
   back, and a link to the new page.
   - Keep every old anchor working: leave an `<a id>` for each moved
     heading in the README, pointing on to the new page, or update
     every link to it (`grep -rn 'validation/README.md#'`).
   - `CONTRIBUTING.md`'s reading map names the new page.
7. **Check the cases table's run times.**  Where it says "not
   recorded", fill it from `results.json` if the stored levels carry
   wall times; otherwise leave it, and list which under *Outcome*
   (measuring is 1.x).
8. CHANGELOG *Unreleased* (Docs): one line.

**Out of scope (1.x).**  Sheets for the four export checks; measuring
the missing run times.

**Accept.**
- Every case sheet has a run command and puts the flow picture (where
  one exists) before the charts; a test checks both.
- No sheet verdict or note contains "task 0" or "decision 0" (a test).
- The scorecard has a *Result* column and no internal gate ids (a test
  against a short list of id patterns, or against each gate's text).
- `validation/README.md` has no maintainers' sections; the new page
  has them; no link in the repository points at a moved anchor that is
  gone (the site build's link check).
- The docs and validation-suite tests pass; the site builds.

## Agent notes

- **The run command's level** is the one `python3 -m validation run
  <case>` picks (`cli._quickest`), so the sheet and the command can't
  disagree.  Its time: the stored wall time where the level has one,
  else the cases table's *Quick*.  A table time with a qualifier
  ("45 s* (lowre_550)", "7 min* (16 fittings)") is for another level or
  several, so it is left out rather than shown against this one: the
  sheet then names the level without a time (helical_pipe, mms,
  square_bend, turbulent_bend, turbulent_pipe, rect_duct,
  stenosis_pulsatile).
- **The break** is in the sheet (`sheet.py`), before `<!-- sheet:end -->`:
  "## For maintainers: how this case runs" and one sentence.  Every case
  README follows it with its own opening paragraph, which reads well
  under it (checked all 16).
- **Labels, not per-gate:** the scorecard's tightest gate is a recheck
  row, and rows don't map to `case.json`'s `gates` entries (one entry
  covers many rows).  So the optional field is `gate_labels`, keyed by
  the row's name (schema updated); 14 cases carry one.  A test fails on
  an ASCII underscore, a level id (`k3`) or a set-up id (`mu0200`) in
  that column, so a new tightest gate needs a label.
- **Record numbers in gate limits:** the drivers' gate texts cite
  "(decision 0063)" and "(task 0049)"; the sheet drops such a reference
  when it shows a limit (`_plain`), and the drivers keep them.
- **The tee's note** reads the same in the sheet, the gallery and the
  README: it is one `case.json` text (0244's step 5).
- **Moved anchors:** each moved heading keeps an `<a id>` in
  `validation/README.md`'s *For maintainers* section; every link in
  the repository now points at `MAINTAINING.md` (14 case READMEs, the
  glossary, CONTRIBUTING).  The glossary's "run a case in your own
  solver" link pointed at *Adding a case*; it now points at its own
  section.
- **The new page** is in the site's *Project* group, as "Validation:
  for maintainers".

## Questions for design

## Outcome

- **Files:** `validation/tools/sheet.py` (`quick`, `_table_time`,
  `_plain`; the sheet's order, run command and break; the scorecard's
  *Result* column, labels and lead sentence), `validation/case.schema.json`
  (`gate_labels`), 14 `case.json` (labels; two headlines without task
  numbers), the 16 sheets and the scorecard (regenerated),
  `validation/README.md`, the new `validation/MAINTAINING.md`,
  `validation/GLOSSARY.md`, `CONTRIBUTING.md`, `docs/site.py`, the
  gallery's Validation page and the README's table (`--markdown-only`),
  `tests/validation_suite/test_validation_sheet.py` (5 new tests, 50
  cases), CHANGELOG.
- **Tests:** the sheet tests 146 passed; the docs and validation-suite
  tests 946 passed, 29 skipped; the site builds, links and anchors
  checked.  The id check was tried with the tee's old name planted: it
  names `junction_loss`.
- **Run times (step 7), left as "not recorded":** mms (33 of 123 stored
  levels carry a wall time), turbulent_pipe (none), square_bend (none),
  fenicsx_second_order (6 of 18).  A partial sum would understate
  *Everything*; measuring is 1.x.
- **Surprise:** the cases table lacks four cases (junction_loss,
  taylor_bubble, turbulent_bend, vattenfall_tee) and three export checks
  (code_saturne, su2, nek).  Not in this task's steps.
- **Follow-up (proposed):** generate the cases table from `case.json` and
  `list`, like the scorecard, so it can't fall behind.
