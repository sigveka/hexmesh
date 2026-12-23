# 0083 — CI: macOS runs on every full push but doesn't gate promotion

- **Status:** accepted (2026-12-23, the user chose "make macOS
  non-blocking" over one macOS job or rerunning)
- **Date:** 2026-12-23
- **Tasks:** [0264](../tasks/0264-ci-macos-not-gating.md)
- **Amends:** [0052](0052-ci-gates-main.md) (`main` moves only to a
  commit CI passed: macOS is no longer part of "passed")
- **Relates to:** [0066](0066-ci-fast-path-for-records-and-docs-deploy.md),
  [0071](0071-ci-docs-tier.md)

## Context

A full push runs the suite on Ubuntu, Windows and macOS, on Python 3.11
and the newest Python, plus Ubuntu on gmsh 4.12.1.  The `tests passed`
gate needs every job, and `tools/promote.py` needs every job green.

On 2026-12-22 and 23 the macOS Python 3.11 job got no runner in four
full runs in a row (51180244419, 51361989777, 51377629688, and earlier
attempts).  Each time it was cancelled after 15 minutes with no step
run, and the gate failed.  GitHub's annotation on the job: "The job was
not acquired by Runner of type hosted even after multiple attempts",
and "Due to capacity constraints, jobs targeting macOS arm64 runners
may experience longer queue times."  Every other job passed in each
run.  When a macOS job got a runner, it passed.  0256 waited from
14:56 to after 18:49 UTC, through three reruns, for runner capacity
alone.

## Options

### A. Keep both macOS jobs gating, rerun as needed
No work.  Promotion waits on GitHub's capacity, for hours at a time.

### B. One macOS job (the newest Python), still gating
Halves the demand for macOS runners and keeps macOS in the gate.  It
still blocks when that one job gets no runner.

### C. macOS runs but doesn't gate (chosen)
Promotion waits only for Ubuntu, Windows and the reference job.  A real
macOS-only failure could reach `main`; it is seen in the run, and a
release still needs macOS green.

## Decision

**C.**
1. **macOS keeps running** on every full push, on both Pythons, as now.
2. **The gate and `promote.py` don't wait for it.**  `tests passed`
   needs Ubuntu, Windows, the 4.12.1 job, lint, types and the tier's
   jobs.  `promote.py` ignores the macOS jobs' outcome.
3. **A macOS failure is shown, not hidden.**  When a macOS job failed
   (not cancelled for lack of a runner), `promote.py` still promotes
   but prints the failing job and says to open a task.  A
   cancellation is reported as such.
4. **A release still needs macOS green.**  `docs/RELEASING.md` step 1:
   the commit to be tagged has a run with every job green, macOS
   included; rerun the macOS jobs until they get runners.

## Consequences

- **CLAUDE.md** (or the push-and-promote skill, after task 0257): the
  gate rule says macOS doesn't gate.
- **`docs/RELEASING.md`** step 1 says macOS must be green for a tag.
- **Harder:** a macOS-only regression can sit on `main` until someone
  reads the run or the release finds it.  The suite's macOS-specific
  paths are few (path handling, the OpenFOAM runner's Docker check).
- **Future expansions:** none affected.

## Verified vs. assumed

- **Verified (2026-12-23):** the four runs and their cancelled jobs
  (`gh run view`); the annotation text (the check run's annotations
  for job 158738910697); that every other job passed in them.
- **Assumed:** that the capacity shortage lasts long enough to matter;
  that macOS-only failures are rare (no macOS-only failure is recorded
  in the task files since macOS joined CI).
