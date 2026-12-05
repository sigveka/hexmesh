# 0215 — A fast CI path for record-only pushes, behind one gate job

- **Status:** ready
- **Decision:** [0066](../decisions/0066-ci-fast-path-for-records-and-docs-deploy.md)
  (amends [0052](../decisions/0052-ci-gates-main.md))
- **Depends on:** —

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  Every push to `next` runs the whole matrix (about 45 minutes)
before `main` can move, including pushes that change only decisions,
tasks or integration notes.  Decision 0066 gives those a one-job run.
Branch protection and `tools/promote.py` must then accept skipped
matrix jobs, but only when that is right.

**Where.**  `.github/workflows/tests.yml`, `tools/promote.py`,
`tests/project/test_promote.py`, a new test for the classification,
`docs/RELEASING.md`, the task's steps for branch protection.

**Do.**
1. **Check the assumptions first** (decision 0066, *Verified vs.
   assumed*), on a scratch branch, and write the results under *Agent
   notes*:
   - how the gate gets a push's full diff when `next` gains several
     commits at once (the push event's `before`; or a compare with
     `origin/main`, which is the safer reference since `main` is what is
     promoted onto);
   - that branch protection accepts a commit when the required gate is
     green and the matrix jobs are skipped.
2. **The classification, in one place:** a small script or a step that,
   given the changed files, answers `record-only` or `full`.
   - Records are only decision 0066's list: `docs/decisions/*.md`,
     `docs/tasks/*.md`, `docs/integrations/*.md`, `docs/RESEARCH.md`,
     `CHANGELOG.md`.
   - Test it: each listed kind, and a mix with one non-record (README,
     a guide page, `docs/site.py`, `essens.yaml`, a workflow, a deletion,
     a rename into or out of a record folder) gives `full`.
3. **The fast job:** on `record-only`, one Ubuntu job (Python 3.x) runs
   the tests that open a record.
   - List them by reading the tests (`tests/project`, the validation
     suite's sheet and CHANGELOG checks, and any other that reads these
     files).
   - Add a test that finds every test file mentioning a record path or
     name and fails if it isn't in the list.  A grep-level check is
     enough; say how it decides.
   - `lint` runs as now.  `typecheck` may be skipped (no Python changed);
     say which.
4. **The gate, `tests passed`:** runs on every push and pull request
   (`if: always()`, needing every other job).  It recomputes the
   classification itself.  It succeeds when:
   - the classification is `full` and every job succeeded; or
   - it is `record-only`, the fast jobs succeeded, and the matrix jobs
     were skipped.
   Anything else fails it: a failed or cancelled job, or a skip on a
   `full` push.
5. **`promote.py`:** accept a run whose `tests passed` job succeeded,
   with matrix jobs `skipped`; still refuse any `failure` or
   `cancelled`.  Tests in `test_promote.py` for:
   - a record-only run;
   - a full run;
   - a run whose gate failed;
   - a run with a skipped matrix and no gate (an old run): refused.
6. **Branch protection:** write the exact steps for the user (Settings or
   `gh api`): require `tests passed` (and `lint`/`typecheck` if they are
   required today) in place of the seven job names.  The user applies
   them; don't change protection yourself.  Then the first record-only
   push, with the user's OK, is the end-to-end check: `main` moves by
   `promote.py`.
7. **Docs:** `docs/RELEASING.md` and CONTRIBUTING's CI paragraph say what
   a record-only push runs.  Tell the design session when it lands: it
   updates CLAUDE.md's *pushing* paragraph ("green on every job" becomes
   "its `tests passed` gate is green").

**Accept.**
- A record-only push runs lint, the fast job and the gate, and is
  promoted.  A push with one non-record file runs the full matrix.
  Shown by one real push of each, with run IDs under *Outcome*.
- The classification, the record-test list and `promote.py` have tests.
- The protection steps were applied by the user, as recorded under
  *Outcome*.

**Out of scope.**  Widening the record list (that is a decision);
caching or speeding the matrix itself; the docs workflow (task 0216).

## Agent notes

## Questions for design

## Outcome
