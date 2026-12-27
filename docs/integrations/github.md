# GitHub

**Role:** hosts the repository, runs CI (GitHub Actions,
`.github/workflows/`), and, with branch protection, keeps `main` to
commits CI has passed (decision 0052).

**Versions:** github.com as of 2026-11-13; `gh` CLI on the maintainer's
machine.  The repository is public, on a personal account
(`sigveka/hexmesh`).

**Features used:** Actions workflows on push (`next`; `main` too until
task 0161) and pull requests; required status checks, by classic branch
protection (on `main` since 2026-12-04: the seven test jobs, admins
included, as `docs/RELEASING.md` gives it); `gh run list --commit`, `gh run view --json jobs`
(`tools/promote.py`).

## Known quirks

Found by task 0156's live test, 2026-11-13: a throwaway branch
`gate-test`, protected one way at a time, with one required check
(`ubuntu-latest, Python 3.11`, from GitHub Actions, app/integration id
15368), pushed to over SSH by the repository owner (an admin).  The
branch, its protection and the ruleset were deleted afterwards; `main`
was not touched.

| push to the protected branch | protection | result |
|---|---|---|
| a commit with a new tree, no checks run on it (8d666e8) | ruleset, no bypass actors | **refused**, GH013 |
| the same | classic, "include administrators" (`enforce_admins`) | **refused**, GH006 |
| the same | classic, admins not included | **accepted** (admin bypass) |
| a commit green on `main` (07b12bd), a fast-forward | ruleset | **accepted** |
| an empty commit (896edcf) on top of 07b12bd: no checks of its own, the same tree as 07b12bd | ruleset; classic with admins included | **accepted** both |

### A required check refuses a direct push of an untested commit — *verified*
Both mechanisms refuse it, if admins are included.  The ruleset's
message:
`GH013: Repository rule violations found for refs/heads/gate-test.
- Required status check "ubuntu-latest, Python 3.11" is expected.`
Classic protection gives `GH006: Protected branch update failed`, and the
same line.  The ruleset's rule-suite log
(`gh api repos/sigveka/hexmesh/rulesets/rule-suites?ref=…`) records each
push's evaluation, rule by rule.

### A commit green on another branch is accepted — *verified*
07b12bd's checks ran on `main`; pushing it to the protected branch as a
fast-forward was accepted.  Checks belong to the commit, not the branch:
the decision's "push to `next`, then promote" works.

### An admin bypasses classic protection unless admins are included — *verified*
With `enforce_admins` off, the untested push went through (the remote
still printed the "is expected" line).  The maintainer and the agents
push with admin rights, so `main`'s rule needs "Do not allow bypassing
the above settings" (classic) or an empty bypass list (ruleset).  The
docs page *About protected branches* says both that admins can be
included and that admins "are always able to push"; the test settles it.

### A commit with the same tree as a green one passes — *verified; the cause assumed*
896edcf (empty, so 07b12bd's tree) had no check runs
(`commits/896edcf…/check-runs`: 0), yet both mechanisms accepted it;
the ruleset's log says `required_status_checks: pass`.  We infer that
GitHub matches required checks by tree, so a commit that changes no
file inherits its tree's results.  Harmless for the gate (the files are
what was tested), but a test that wants a refusal needs a commit that
changes a file.

### A new rule is in force within 30 s — *verified*
A ruleset refused 30 s after it was created (and after it was
re-enabled), and classic protection 30 s after it was set.  Shorter
waits weren't tested: the first accepted pushes, right after protecting
and 60 s after, were the same-tree commit, so they say nothing about
delay.

### A new fork runs no workflows until a person enables them — *verified*
Task 0149, 2026-11-15, on `Essens-lang/hexmesh` (forked from
`sigveka/hexmesh`).  Until someone clicked "I understand my workflows"
on the fork's Actions page, no workflow was registered and publishing a
release started nothing, although the API already reported Actions as
enabled.  After the click, deleting the release and publishing it again
started the run.  An agent can't do the click: plan a person for it.

### A workflow on `release: published` runs at the release, not the tag push — *by design*
`docs/RELEASING.md` pushes the tag first and creates the release after,
so `.github/workflows/release.yml` triggers on `release: published`
(which includes pre-releases); at the tag push there is no release to
attach files to.  `workflow_dispatch` with a tag attaches the files to
an existing release.  (Task 0149.)

### A macOS job can wait hours for a runner and then be cancelled — *verified*
On 2026-12-22 to 24 the `macos-latest` Python 3.11 job got no runner in
four full runs on `next` in a row, and both macOS jobs in a fifth
(51411113534).  Each was cancelled with the annotations "not acquired
by Runner of type hosted even after multiple attempts" and "capacity
constraints … macOS arm64".  A cancelled matrix leg makes the matrix
job's `needs.<job>.result` `cancelled`, so a gate that needs the
matrix fails.  hexmesh moved macOS to its own job outside the gate's
`needs` (decision 0083; task 0264).  A job left out of `needs` isn't in
the needs context at all, so its result can't reach the gate.  The
run's own conclusion still includes it, which is why `promote.py`
judges the jobs, not the run.  *Assumed* from the docs, not tried
here: `continue-on-error` applies to a job's steps once it runs, so it
can't help a job that never got a runner.

## Open questions

- **Rulesets vs classic protection for `main`:** both refuse an untested
  push when admins are included.  Which one the maintainer sets is their
  choice (`docs/RELEASING.md` gives both); task 0156 asks.
- **Tree matching:** the cause of the same-tree pass is assumed, not
  documented; nothing here depends on it.

## Actions: a matrix `include` that matches a combination merges into it (2026-11-24)

- **Found by:** the coding session, task 0194 (since withdrawn), while
  moving the floor.
- **What happens:** in `strategy.matrix`, an `include` entry whose `os`
  and `python` equal an existing combination (e.g. `ubuntu-latest`,
  `3.12`) is merged into that job, adding its extra keys.  It doesn't
  add a job.  So with the matrix `["3.12", "3.x"]`, the `3.12, gmsh
  4.12.1` include would have silently replaced the plain 3.12 Ubuntu job.
- **Fix if needed:** an extra axis with a blank value (`gmsh: [""]`) keeps
  every combination distinct, so the include adds a job.
- **Today:** the matrix is `["3.11", "3.x"]`, so the include (3.12) is a
  job of its own.  It matters only if the floor moves to 3.12.
- **Source:** GitHub's documentation on `jobs.<id>.strategy.matrix.include`.
  Seen in the job list the change would have produced; not pushed.

## Traffic: the endpoints need "Administration" read, and keep 14 days (2026-12-27)

- **Found by:** the coding session, task 0274, for the `traffic`
  workflow.
- **The permission:** GitHub's REST page on traffic names none; it says
  the endpoints serve "repositories that you have write access to".
  The reference *Permissions required for fine-grained personal access
  tokens* lists all four (`GET /repos/{owner}/{repo}/traffic/views`,
  `…/clones`, `…/popular/paths`, `…/popular/referrers`) under
  **Repository permissions for "Administration"**, access **read**.  So
  the `TRAFFIC_TOKEN` is a fine-grained token for this repository only,
  with Administration: read and nothing else.
- **What they return:** views and clones per day (`per=day`, the
  default) or week, for 14 days, each day `{timestamp, count,
  uniques}`, timestamps at UTC midnight.  Paths and referrers: the top
  10 over the same 14 days.  Older numbers can't be fetched.
- **Not yet seen live:** the first run with the token (task 0274 step
  5) confirms the permission; until then it is read from the reference
  page, not tested.
- **Sources:** docs.github.com, *REST API endpoints for repository
  traffic* and *Permissions required for fine-grained personal access
  tokens*, read 2026-12-27.
