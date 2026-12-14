# 0245 — The validation pages before 1.0: the sheet's run command and flow first, plain verdicts, a readable scorecard, the maintainers' material on its own page

- **Status:** ready (before 1.0)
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

## Questions for design

## Outcome
