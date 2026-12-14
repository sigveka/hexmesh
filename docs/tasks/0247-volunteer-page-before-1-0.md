# 0247 — The volunteer page before 1.0: a form to send a result, a place to ask, one command per step, what each level settles

- **Status:** ready (before 1.0)
- **Decision:** [0080](../decisions/0080-user-guide-before-1-0-promise-one-way-in.md)
  (fourth extension, 2026-12-14); [0044](../decisions/0044-volunteer-runs.md)
  (volunteer runs); [0077](../decisions/0077-reach-at-1-0.md) (the issue
  forms, task [0237](0237-issue-forms-and-discussions.md))
- **Depends on:** none (the `volunteer-run` label exists since
  2026-12-14).
- **Blocks:** [0236](0236-releases-0-9-and-1-0.md) part B.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  The design session's review of the volunteer page (2026-12-14,
decision 0080's fourth extension) found it the best-written page in
the project: honest costs, each level's reason, what leaves the
machine.  Its last step is broken.  The page, the `run` command's final
message and `validation/volunteer.py` say "attach it to an issue
labelled `volunteer-run`".  No such label existed, only maintainers can
label an issue, and since 0237 blank issues are off: the chooser's
"Volunteer a validation run" link leads back to the page.

**Where.**  `.github/ISSUE_TEMPLATE/` (a new form), `validation/volunteer.py`
(the page generator, `python3 -m validation dev docs`, and its
send-back text), `validation/cli.py` (the `run` message, line ~876),
`validation/*/volunteer.json` (the cards), `validation/VOLUNTEERS.md`
(generated: never by hand), `tests/project/test_issue_forms.py`, the
volunteer tests under `tests/validation_suite/`.

**Do.**
1. **A form to send a result:** `.github/ISSUE_TEMPLATE/volunteer-run.yml`,
   "Volunteer run result", `labels: [volunteer-run]`.
   - Fields: the case and level (input, required); the
     `.contrib.json` file (a textarea that says "drag the file here":
     GitHub forms take attachments in textareas; required); the output
     of `python3 -m validation check <file>` (`render: text`,
     required); anything that went wrong (optional).
   - The label must exist for GitHub to apply it.  It does: the design
     session created it on 2026-12-14 at the user's request
     (`volunteer-run`, green, "A volunteer's validation run result
     (.contrib.json)"); `gh api repos/sigveka/hexmesh/labels/volunteer-run`
     shows it.
   - `test_issue_forms.py`: four forms; the new one has its fields and
     label.
2. **Point every send-back at the form:** the page's step 6, the `run`
   command's final message (`cli.py`), and `volunteer.py`'s texts link
   `https://github.com/sigveka/hexmesh/issues/new?template=volunteer-run.yml`.
   Keep "or open a pull request, or e-mail it" if the maintainer's
   address is on the site (don't add one).  The chooser's "Volunteer a
   validation run" link stays: it leads to the page, which now leads to
   the form.
3. **A place to ask:** near the top and in *If a step fails*,
   Discussions (Q&A) for questions before or during a run; the bug form
   for a step that fails with an error.
4. **One command per step:** each step shows the Linux/macOS command
   once, with one note at the top of *Step by step*: on Windows
   (PowerShell) write `python` for `python3`, and activate with
   `.venv\Scripts\Activate.ps1`.  Keep the Windows block only where the
   commands differ by more than `python` (step 1's activation).
5. **What each level settles:** a column in *The open levels* table,
   a few words per level from a new card field (e.g. `settles`:
   "is the convergence monotone?", "does K converge?"), required in the
   card schema for open levels.
6. **Shorter cost cells:** in each card's requirement table, the
   *where it comes from* cell gives the basis in one line (e.g.
   "15 000 steps × 4.0–4.7 s, measured at 4 cores"); the full
   derivation goes in a folded `<details>` under the table (check that
   Essens renders `<details>`; 0244 may have found out already).
7. **What happens after sending:** a short paragraph under step 6: a
   maintainer runs `check`, then the case's evaluate stage; the result
   goes into the case's `RESULTS.md` with the contributor's name (from
   `--name`), whether it passes or misses.  No promise of a time.
   If any contribution has been accepted, link it as an example.
8. **Consistency:** step 5's `--machine` and the cards' commands agree
   (add `--machine` to the cards' lines, or drop it from step 5 and say
   it's optional).
9. Regenerate `VOLUNTEERS.md`; CHANGELOG *Unreleased* (Docs): one line.

**Accept.**
- A volunteer with a `.contrib.json` reaches a form from the page, the
  `run` message and the chooser, and the form applies `volunteer-run`
  (seen on GitHub after the push reaches `main`; the user checks).
- No text in the repository tells a volunteer to label an issue
  themselves (`grep -rn "labelled .volunteer-run"` finds nothing
  outside records).
- The page names Discussions; each step has one command plus the
  Windows note; the open-levels table has a *settles* column; cost
  cells are one line with the derivation folded.
- The issue-forms test, the volunteer tests and the docs tests pass;
  the site builds.

## Agent notes

## Questions for design

## Outcome
