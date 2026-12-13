# 0242 — Two release guards: quick-check options, and a CHANGELOG line for every done task

- **Status:** ready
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

## Questions for design

## Outcome
