# 0242 — Two release guards: quick-check options, and a CHANGELOG line for every done task

- **Status:** done (2026-12-13)
- **Decision:** [0042](../decisions/0042-road-to-1-0.md) (the frozen
  surface changes only by fixes, each with a CHANGELOG line);
  `docs/RELEASING.md` §3–4
- **Depends on:** none.
- **Blocks:** 0236 part B.  Before 1.0.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  Release 0.9.0 (task 0236 part A, 2026-12-13) found two gaps
by hand:
- **The stenosis quick check had been broken since fd00000:** its driver
  lost `--end-time`, and nothing ran the check until the release.  The
  quick validation checks need OpenFOAM, so CI doesn't run them.
- **About twenty done tasks had no CHANGELOG line;** the coding session
  added them for 0.9.0.

Both are cheap to check without OpenFOAM.

**Where.**  `docs/RELEASING.md` §4 (the quick checks: which drivers and
options), the drivers under `validation/*/run.py` or their CLI,
`CHANGELOG.md`, `docs/tasks/`, `tests/project/` or
`tests/validation_suite/`.

**Do.**
1. **Quick-check options:** a test that, for each quick check
   `RELEASING.md` §4 lists, builds the driver's argument parser (or
   runs it with `--help`) and checks that every option the check passes
   is accepted.  Read the commands from one place, so `RELEASING.md`
   and the test can't drift: move the list into a small table in code
   (or JSON) that both use, if it isn't already.
2. **A CHANGELOG line per done task:** a test that every task whose
   status turned `done` after the last release tag (from
   `git log <tag>..HEAD -- docs/tasks/`, or the status line's date)
   appears in *Unreleased* by number, unless its file says
   `CHANGELOG: none` (records-only tasks, design work).  On a shallow
   CI checkout without tags, skip with a reason.
3. **Plant each failure once** (an option removed from a parser; a done
   task without a line) to see the test fail, then restore.
4. Mark the records-only tasks done since v0.9.0 with `CHANGELOG: none`
   where that's true, so the test starts green.

**Accept.**  Both tests pass and are seen to fail on a planted fault;
`RELEASING.md` names them.

## Agent notes

- **Step 2 refined (2026-12-13):** a task named in a *released* section
  counts as having its line, as well as one named in *Unreleased*.  On
  4b60e81 the first version of the test failed on 0235: its reader-facing
  work shipped in 0.9.0, with its line there, and only its last check
  (A5, records only) came after the tag.  The gap 0.9.0 found was done
  tasks with no line anywhere, which the test still catches.  What it
  lets through: a task split across a release whose later part changes
  code and gets no new line.

## Questions for design

## Outcome

Done 2026-12-13.
- **Quick-check options (step 1):** the seven drivers' calls are in one
  table, `validation/tools/quick_checks.py` (`CALLS`, with `{work}` and
  `{json}` filled per run); `tests/validation_suite/test_validation.py`
  builds its seven `subprocess` calls from it.
  `tests/validation_suite/test_quick_checks.py` loads each driver and
  runs its own `main(argv)` with the check's arguments, with
  `ArgumentParser.parse_args` patched to stop once parsed: nothing runs
  and no OpenFOAM is needed (0.3 s for all seven).
- **CHANGELOG lines (step 2):** `tests/project/test_changelog_tasks.py`.
  A task whose status line reads `done` now but not at the last `v*` tag
  (`git describe --tags --match 'v*'`; `git show <tag>:<file>`) must
  appear by number in the CHANGELOG (*Unreleased*, or a released section
  for a task split across a release: Agent notes), unless its file says
  `CHANGELOG: none`.  No tag in the checkout: skipped with the reason.
  - **CI had no tags:** the suite, records and docs jobs checked out
    shallow, so the test would always skip there.  They fetch the full
    history now (`fetch-depth: 0`; the pack is 20 MiB), and the test is
    a record test (`tools/ci_changes.py`'s `RECORD_TESTS`), so a
    record-only push runs it too.
- **Planted (step 3):**
  - the stenosis's `--end-time` renamed to `--stop-time`: its test
    fails with the driver's own "unrecognized arguments: --end-time 10";
    restored.  A rename that keeps the old name as a prefix
    (`--end-time-gone`) passes, because argparse accepts unique
    prefixes; a real run accepts it too, so the test matches what a
    release would see;
  - 0079's number taken out of *Unreleased*: the test fails with
    `['0079']`; restored.  A planted unit test of each stays
    (`test_a_dropped_option_fails`, `test_a_done_task_without_a_line_fails`).
- **Step 4:** since v0.9.0, 0079 and 0235 are done: 0079 has its line
  in *Unreleased*, 0235 its in 0.9.0; this task has its own.  Nothing to mark `CHANGELOG: none` yet.
- **First CI run (76f8aec, 06ce740): Windows, Python 3.11 failed** the
  CHANGELOG test: `git show`'s output was decoded in the locale's cp1252,
  a task file's UTF-8 didn't decode, and stdout came back `None`.  Fixed
  by `encoding="utf-8"` in the test's `subprocess.run`.  The other
  Windows job passed (Python 3.x, where UTF-8 mode is more often on).
- `RELEASING.md` §3 and §4 name both tests and the table; §4 says the
  checks take about an hour, so they run detached.
- **Tests:** the two new files, `test_ci_changes.py`, `test_readme.py`,
  `test_docs_form.py`: all pass.  ruff and mypy clean.
