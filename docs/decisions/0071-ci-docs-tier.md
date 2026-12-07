# 0071 — CI: a *docs* tier between record-only and full, gated on the site build

- **Status:** accepted (2026-12-07, the user: "Yes, gate includes site
  build", "Accept one runner")
- **Date:** 2026-12-07
- **Tasks:** 0227
- **Amends:** [0066](0066-ci-fast-path-for-records-and-docs-deploy.md)
  (two kinds of push become three)
- **Relates to:** [0052](0052-ci-gates-main.md), [0070](0070-docs-visual-first-reader-grouping.md)

## Context

Task 0223's *Q1*, from the user ("why the 45min CI for documentation
changes?"):
- **Today** a push is *record-only* (lint and `test_readme.py`, about a
  minute) or *full* (about 35 minutes to the gate; run 47707547385).
- A prose edit to the README or a guide chapter is *full*, though only
  the docs tests read it.
- User pages can't simply be records: tests execute them.  The README's
  example is meshed and its count checked; the PCF chapter's block runs
  on the sample; the CLI session and the 8× table are compared with the
  code; the form test and the site's link check read every page.
- Those tests (`tests/project/`: `test_readme`, `test_docs_form`,
  `test_docs_site`, `test_docs_checkout`, `test_gallery`,
  `test_diagrams`) run locally in about 30 s.  The site build takes
  71 s.
- Decision 0070's rewrite makes prose-only pushes more frequent.

## Decision

1. **Three kinds of push** (`tools/ci_changes.py`):
   | Kind | When every changed file is | Runs |
   |---|---|---|
   | record-only | a record (`RECORDS`, as today) | lint, `RECORD_TESTS` |
   | **docs** | a record or a user page | lint, `DOCS_TESTS` on one Ubuntu runner, the site build |
   | full | anything else | everything |
   - **User pages:** `README.md`, `docs/*.md`, `docs/guide/*.md`,
     `docs/gallery/*.md`, `validation/**/README.md`, `CONTRIBUTING.md`,
     and images under `docs/` (`*.png`, `*.webp`, `*.svg`).
   - **Always full:** any `.py`, `pyproject.toml`, a workflow,
     `docs/site/*`, a test file, `validation/**/*.json`, or anything not
     listed.
2. **The docs kind's gate includes the site build.**  A docs push's
   risk is a broken page, link or diagram, so `tests passed` waits for
   it.  For record-only and full the site build stays optional, as
   today (CLAUDE.md, *Pushing*).
3. **One Ubuntu runner** for the docs tests.  A prose push can't change
   the code, so a platform-only break of a README example is very
   unlikely; the next full run catches it.
4. **`DOCS_TESTS` beside `RECORD_TESTS`,** kept complete by a test as
   `RECORD_TESTS` is (decision 0066 point 2): every test that reads a
   user page is in it.
5. **`promote.py`** names the kind it promoted ("docs", as it says
   "record-only").

## Consequences

- **Task 0227.**
- **CLAUDE.md, *Pushing*:** the third kind and its time; the design
  session updates it when 0227 lands (the user's OK of 2026-11-11).
- **Risk:** a docs test that misses some effect of a page lets a break
  reach `main` until the next full run.  Point 4's completeness test
  bounds it.
- **Future expansions:** none constrained (0018, 0019, 0021, 0030,
  0035); new chapters for them benefit.

## Verified vs. assumed

- **Verified:** 0223's measurements (run 47707547385; the 71 s build;
  the tests' 30 s locally, by the coding session).
- **Assumed:** a docs run reaches the gate in about 3 minutes.  Task
  0227 measures it.

## Note (2026-12-07, after task 0227)

Point 5 assumed `promote.py` already named the record-only kind; it
didn't.  Task 0227 made it name all three (its *Agent notes*).  The
docs tier's trial push (685e16b) reached the gate in 2 min 28 s.
CLAUDE.md's *Pushing* now lists the three kinds.

