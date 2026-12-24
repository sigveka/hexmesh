# 0264 — macOS out of the gate, still in every run

- **Status:** done
- **Decision:** [0083](../decisions/0083-ci-macos-not-gating.md)
- **Depends on:** 0257 (it moves the push rules into a skill).

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  GitHub's macOS arm64 runners were short on 2026-12-22 and 23:
the macOS Python 3.11 job got no runner in four full runs in a row, and
each failed the gate though every other job passed.  Decision 0083
keeps macOS running but takes it out of what promotion waits for.

**Where.**  `.github/workflows/tests.yml` (the `suite` matrix, the
`gate` job), `tools/ci_changes.py` (`--gate`), `tools/promote.py`
(`newest_run`), their tests in `tests/project/`, `docs/RELEASING.md`
step 1, CLAUDE.md or the push-and-promote skill (the gate rule),
`CONTRIBUTING.md` if it describes the gate, `CHANGELOG.md`.

**Do.**
1. **The workflow:** macOS keeps both Pythons, but `tests passed` no
   longer needs it.  Pick the cleanest way and say why in *Agent
   notes*: a separate macOS job outside the gate's `needs`, or
   something else.  A macOS job cancelled before it starts must not
   fail the gate.  (`continue-on-error` doesn't cover a job that never
   got a runner; check.)
2. **`promote.py`:** a run counts as green when the gate succeeded and
   every non-macOS job is green.  For each macOS job that didn't
   succeed, print its name and outcome: "failed: open a task" for a
   failure, "no runner" for a cancellation.  Tests for: macOS failed,
   macOS cancelled, a non-macOS job failed (still refused).
3. **`docs/RELEASING.md` step 1:** the commit to be tagged needs every
   job green, macOS included; rerun the macOS jobs until they get a
   runner.  Add a `--release` flag to `promote.py` (or a separate
   check) that requires macOS too, and name it there.
4. **The gate rule** in CLAUDE.md or the push-and-promote skill: macOS
   doesn't gate; a macOS failure gets a task.

**Accept.**
- A full run on `next` whose gate is green with macOS's outcome left
  out, and `promote.py` promoting it.  If both macOS jobs got runners
  and passed, show the macOS-failed path with the unit tests instead.
- `promote.py --release` (or the check of step 3) refuses a run whose
  macOS job was cancelled.

**Out of scope.**  Dropping macOS or a Python version from CI
(decision 0083 option B, not chosen).

## Agent notes

- **Step 1, the workflow:** a separate `macos` job (both Pythons, the
  suite's install and test steps, no apt and no gmsh pin), on a full
  push, and not in the gate's `needs`.  The `suite` matrix keeps Ubuntu,
  Windows and the 4.12.1 job.  Why this way: a job left out of `needs`
  is not in the needs context, so neither its result nor a missing
  runner reaches the gate, and the gate doesn't wait for it.
  `continue-on-error` works on a job that runs; the docs say nothing
  for one that never got a runner (assumed, not tried;
  `docs/integrations/github.md`).  The cost: the job's steps repeat the
  suite's; a test keeps the install and test steps the same.
  `tools/ci_changes.py` names it in `UNGATED_JOBS`, and the
  workflow test checks the gate doesn't need it.
- **Step 2, `promote.py`:** it judges the jobs, not the run: the run's
  conclusion includes macOS.  Past a green gate, macOS jobs are left
  out, and each one that didn't succeed gets a line: "failed: open a
  task", "cancelled: no runner (or stopped by hand)", "timed out", or
  "still queued" when the run is still waiting for a macOS runner.
  Such a run is promoted once its gate has passed.  The gate can't
  pass before every gated job has finished.  A run in progress without
  a green gate is refused as before.
- **Step 3, `--release`:** counts macOS as any other job.  The run must
  be completed, with the run's conclusion `success`.  The refusal says
  to rerun the macOS jobs.  `docs/RELEASING.md` step 1 uses it.
- **Step 4:** the rule is in the push-and-promote skill (step 4).
  CLAUDE.md's *Pushing* names the gate and the skill only, so it is
  unchanged.

## Questions for design

## Outcome

- **Files:** `.github/workflows/tests.yml` (the `macos` job; macOS out
  of the `suite` matrix), `tools/ci_changes.py` (`UNGATED_JOBS`),
  `tools/promote.py` (macOS left out and reported; `--release`),
  `tests/project/test_promote.py` (8 new tests),
  `tests/project/test_ci_changes.py` (the workflow test; one new test),
  `docs/RELEASING.md` step 1, `.claude/skills/push-and-promote/SKILL.md`
  step 4, `CONTRIBUTING.md`, `docs/integrations/github.md` (a quirk),
  `CHANGELOG.md`.
- **Tests:** `test_promote.py` and `test_ci_changes.py`: 113 passed.
- **Accept:** run 51589240001 on `next` at 1597ea1, the first with the
  `macos` job outside the gate: every job green, macOS included, so
  the macOS-waiting path wasn't needed; `main` promoted to 1597ea1 on
  2026-12-24.  The unit tests show the macOS-failed, cancelled and
  still-queued paths, and `--release` refusing a cancelled macOS job.
