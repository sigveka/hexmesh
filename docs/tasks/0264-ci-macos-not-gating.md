# 0264 — macOS out of the gate, still in every run

- **Status:** ready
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

## Questions for design

## Outcome
