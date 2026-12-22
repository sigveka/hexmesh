# 0260 — A weekly CI job on gmsh's newest release

- **Status:** ready (before 1.0)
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

## Questions for design

## Outcome
