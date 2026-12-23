# 0260 — A weekly CI job on gmsh's newest release

- **Status:** done (2026-12-23)
- **Decision:** [0082](../decisions/0082-gmsh-5-before-1-0.md) point 5;
  proposed by task [0258](0258-gmsh-5-support.md) (*Agent notes*,
  step 7), accepted by the user 2026-12-22 ("add the weekly job").
- **Depends on:** 0258.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  gmsh 5.0.0 reached PyPI on 2026-12-18, and the project
learned of it four days later, from a push that went red.  With
`gmsh>=4.12,<6` (decision 0082), released hexmesh is safe from gmsh 6,
but then CI's newest-gmsh jobs won't see gmsh 6 either.  A scheduled
job on gmsh's newest release, pre-releases included, shows a new
gmsh in the week it appears, before anyone pushes.

**Where.**  A new workflow under `.github/workflows/`,
`tools/ci_changes.py` and its tests if they list workflows,
`CONTRIBUTING.md` (what CI runs), `docs/integrations/gmsh.md`,
`CHANGELOG.md` only if it lists CI changes.

**Do.**
1. **The workflow:** `schedule` once a week (Monday early morning,
   UTC) and `workflow_dispatch`.  One `ubuntu-latest` job, the newest
   Python the project supports.  Install hexmesh with its test
   extras, then gmsh's newest release over it:
   `pip install --pre --upgrade gmsh`.  Check that pip really
   installs a version past the `<6` bound when one exists (it may
   refuse or warn); if it refuses, install with `--no-deps` and say
   so in a comment.
2. **Say what ran:** print gmsh's version and `General.BuildInfo`
   (the OCC version) in the log and the job summary, as `tests.yml`'s
   *Versions* step does.
3. **The fast suite**, as the test jobs run it, with `-rfE` so failing
   names are in the log.
4. **Never gating:** a separate workflow, not a job in `tests.yml`, so
   the `tests passed` gate and `tools/promote.py` don't see it.  It
   doesn't run on push or pull requests.
5. **When it fails:** GitHub mails whoever last changed the schedule.
   Write in `CONTRIBUTING.md` (where CI is described) what a red run
   means: a new gmsh changed something; record it in
   `docs/integrations/gmsh.md` and raise it with design.  It doesn't
   block anything.
6. **Run it once** with `workflow_dispatch` on `next` after the push,
   and put the run's id, gmsh version and time in *Outcome*.

**Accept.**
- The run of step 6 is green on today's newest gmsh (5.0.0, or a
  newer one if out), and its summary names the gmsh and OCC versions.
- The gate's required checks are unchanged.
- `CONTRIBUTING.md` says what the job is and what to do when it's red.

**Out of scope.**  More platforms or Python versions in the weekly
job (one job is the agreed cost, about 35 minutes a week).  Raising
the `<6` bound (a minor release, decision 0082 point 5).

## Agent notes

- **Step 1, pip and the `<6` bound (checked 2026-12-22).**  pip 26.3.1
  installs past an installed package's upper bound.  In a scratch venv
  a package requiring `packaging>=22,<24`, with 23.2 installed, didn't
  stop `pip install --pre --upgrade packaging` from installing 26.4.
  pip printed *dependency conflicts* (`... requires packaging<24,>=22,
  but you have packaging 26.4`) and exited 0; `pip check` then exited 1.
  So the job installs with plain `--pre --upgrade` and no `--no-deps`.
  A comment says so, and that `pip check` must not be added.
- **Step 2.**  `General.BuildInfo` names the OCC version as
  `OCC version: 8.0.1` (gmsh 5.0.0) and `7.6.3` (4.12.1).  The step
  writes gmsh, OCC, hexmesh and Python to the log and the job summary,
  and the whole BuildInfo to the log only.  `tests.yml`'s *Versions*
  step prints no OCC version; it's left as it is.
- **Step 6 needs the file on `main`.**  GitHub dispatches
  `workflow_dispatch`, and runs `schedule`, only for a workflow file on
  the default branch.  So the hand run is `gh workflow run
  gmsh-newest.yml` after the promotion, not before.
- `tools/ci_changes.py` lists no workflows: a push of the new file is
  a *full* push and needs no change there.  A test,
  `test_the_weekly_newest_gmsh_run_never_gates`
  (`tests/project/test_ci_changes.py`), checks the triggers (schedule,
  Mondays, and by hand only), that `tests.yml`, `promote.py` and
  `ci_changes.py` don't name it, the install line, and the summary.
- When a gmsh past the bound is installed, `hexmesh doctor` reports it
  as unsupported.  The doctor tests mock the version, so this doesn't
  fail the suite; a red weekly run means a real change.

## Questions for design

## Outcome

- **Files:** `.github/workflows/gmsh-newest.yml` (new),
  `tests/project/test_ci_changes.py`
  (`test_the_weekly_newest_gmsh_run_never_gates`), `CONTRIBUTING.md`
  (*The weekly newest-gmsh run*), `docs/integrations/gmsh.md` (pip and
  the bound; the OCC version in `General.BuildInfo`), `CHANGELOG.md`.
- **The hand run (step 6):** run 51247929329, `workflow_dispatch` on
  `next` at 6e284ae (= `main`), 2026-12-23: **green**.  gmsh 5.0.0,
  OpenCASCADE 8.0.1, Python 3.15.3; 5345 passed, 59 skipped in 20 min
  51 s of pytest, 22 min for the job.  The summary names gmsh, OCC,
  hexmesh and Python.  So the weekly cost is about 22 runner-minutes,
  below the 35 estimated.
- **The gate is unchanged:** the workflow is its own, runs on schedule
  and by hand only, and `tests.yml`, `promote.py` and `ci_changes.py`
  don't name it (the test checks).
- **Python:** `setup-python`'s 3.x gave 3.15.3; the suite passes on it.
- **Follow-ups:** none.  When gmsh 6 appears, a red Monday run is the
  signal; raising the `<6` bound is a minor release (decision 0082).
