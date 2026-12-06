# 0215 — A fast CI path for record-only pushes, behind one gate job

- **Status:** done (2026-12-06)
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

- **Step 1, refined: checked by real runs, not a scratch branch.**
  `tests.yml` runs only on `next` and pull requests, so a scratch branch
  would need a pull request.  The two real pushes the task ends with are
  the check:
  - the push carrying this task is full (it changes workflows and
    tools): its run shows the gate on a full run, under today's
    protection;
  - then the user changes protection;
  - then a record-only push shows the fast path, the gate and promotion
    end to end.
- **The diff's base:** the merge base of `HEAD` with `origin/main` (a
  pull request: with its base branch), from a `fetch-depth: 0` checkout.
  A push is judged on everything `main` would gain by promotion, however
  many commits `next` gained at once.  Not the push event's `before`:
  that misses commits pushed earlier and not yet promoted.
- **Deletions are full:** `--no-renames`, so a rename is a deletion and
  an addition, and any deletion or type change gives `full`.  A deleted
  record could break a link elsewhere.  Records only *added* or
  *modified* make a record-only push.
- **The gate's job names** are `tools/ci_changes.py`'s `ALWAYS`,
  `FULL_JOBS` and `FAST_JOBS`.  A test compares them with `tests.yml`,
  which it reads line by line (PyYAML isn't a dependency).  The gate
  takes the workflow's `needs` as JSON and checks:
  - every job's result for the kind it recomputes;
  - that the `changes` job's kind agrees.
- **`typecheck` is skipped** on a record-only push: no Python changed.
- **Step 3, the record tests** (confirming the design session's
  finding): no test compares the task or decision index with its files.
  Only `tests/project/test_readme.py` opens records: it reads
  CHANGELOG's version, and its link check follows the guide's links into
  records and checks their anchors.  The other hits for record paths in
  `tests/` are docstrings citing a task.  Code outside the tests cites
  records in comments only.
- **How the completeness test decides** (`test_ci_changes.py`): a test
  file opens a record when any of these holds:
  - a string in its code (not a docstring, not a comment, by the AST)
    names one (`CHANGELOG`, `RESEARCH`, `docs/decisions|tasks|integrations`);
  - it holds the strings `"docs"` and a record folder's name (a path
    built with `/`);
  - it calls `rglob("*.md")`.
  It flags three files: `test_readme` (listed), `test_architecture`
  (decisions cited in failure messages) and `test_local_check` (a fake
  staged name); the last two are exempt, with the reason.  A stale
  exemption fails too.

## Steps for the user: branch protection (step 6)

After the run on this task's push is green and `main` has moved to it,
require the gate in place of the seven jobs (`docs/RELEASING.md`, the
same command):

```sh
gh api -X PUT repos/sigveka/hexmesh/branches/main/protection --input - <<'JSON'
{"required_status_checks": {"strict": false, "checks": [
   {"context": "tests passed", "app_id": 15368}]},
 "enforce_admins": true, "required_pull_request_reviews": null,
 "restrictions": null, "allow_force_pushes": false, "allow_deletions": false}
JSON
gh api repos/sigveka/hexmesh/branches/main/protection \
  --jq '.required_status_checks.contexts, .enforce_admins.enabled'
```

It should print `["tests passed"]` and `true`.  Today (2026-12-05) the
seven matrix jobs are required, and `lint` and `typecheck` are not.

## Questions for design

## Outcome

**Files:**
- `tools/ci_changes.py` (new): `RECORDS`, `RECORD_TESTS`, `classify`,
  `changes`, `gate`, and its CLI;
- `.github/workflows/tests.yml`: the jobs `changes`, `records` and
  `tests passed`, with `typecheck` and the matrix only on `full`;
- `tools/promote.py`: `GATE`, skips accepted only behind it;
- `tests/project/test_ci_changes.py` (new, 50 tests);
- `tests/project/test_promote.py`: 16 tests, 5 new;
- docs: `docs/RELEASING.md` (the promotion note and the protection
  section), `CONTRIBUTING.md` (*What CI runs*), CHANGELOG.

Locally: `tests/project` passes (339 passed, 25 skipped), and ruff is
clean.

**The full push** (d73143a, with task 0216's commit): tests run
47532637165.  `changes` said `full: 17 changed file(s) since the merge
base with origin/main`.  The seven matrix jobs, `typecheck` and `lint`
succeeded, `records` was skipped, and the gate said `tests passed: yes
(full)`.  The protection then still required the seven jobs.
`promote.py` moved `main` 32fa225 → d73143a.  Its line read "11 jobs, 1
skipped (record-only)": the label is wrong on a full run, whose one skip
is the fast job.  Fixed in the next code push, which says only "1
skipped".

**Branch protection** (step 6): the user applied it on 2026-12-06 with
the `gh api` command under *Steps for the user*.  GitHub's reply:
`contexts: ["tests passed"]`, `enforce_admins: true`, force pushes and
deletion off.  Before that, the seven matrix jobs were required (`lint`
and `typecheck` were not).

**The record-only push** (12d5884: the run IDs above, three task files):
- tests run 47545288410, 59 s from start to end.  `changes` said
  `record-only: 3 changed file(s)`, and `records` ran `test_readme`
  (27 passed).  `typecheck` and the matrix were skipped: the matrix
  shows as one skipped check under its unexpanded name, which is why
  the seven job names couldn't stay required.  The gate said `tests
  passed: yes (record-only)`;
- docs run 47545288368 built the site on `next` without deploying;
- after the protection change, `promote.py` moved `main` d73143a →
  12d5884 ("4 jobs, 2 skipped").  So GitHub accepts the gate alone, with
  the matrix skipped.  Before the change, `--dry-run` accepted the run,
  but a push would have been refused, since the seven checks never came.

**Tests:** `test_promote.py` (16) and `test_ci_changes.py` (50) cover it.
`tests/project` passes.  `promote.py`'s label: it says "N skipped" with
no "(record-only)", since a full run skips `records` too.

**Told the design session** (2026-12-06): CLAUDE.md's *pushing*
paragraph ("green on every job") becomes "its `tests passed` gate is
green".
