# 0274 — Keep GitHub's traffic numbers: a daily workflow and a `traffic` branch

- **Status:** in progress (steps 1, 2, 4 and 6 done, and step 5's permission found; the workflow is on `main` since 2026-12-27, and its run without the secret is green with the notice; step 3 and the rest wait for the user's `TRAFFIC_TOKEN` secret)
- **Decision:** [0088](../decisions/0088-visitor-numbers.md)
- **Depends on:** the user's token and the `TRAFFIC_TOKEN` secret, for
  the first real run (step 5).  Steps 1–4 can go ahead without it.
- **Blocks:** none.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  GitHub keeps a repository's traffic for 14 days, and the
earlier numbers are gone (decision 0077's can't be fetched any more).
The 1.0 posts are hexmesh's first outreach.  Their effect is only
visible if the numbers are kept from before they go out.

**Where.**  `.github/workflows/traffic.yml` (new), the merge script (in
the workflow, or `tools/traffic.py` if it is more than a few lines: say
which), the `traffic` branch (new: data and a README only),
`docs/RELEASING.md` (a short section), tests for the merge script if it
lives under `tools/`, `CHANGELOG.md` (an *Internal* line).

**Do.**
1. **The workflow** (decision 0088, points 1, 3, 4): on a daily
   schedule (pick a quiet minute, as `gmsh-newest.yml` does) and
   `workflow_dispatch`.
   - It reads `traffic/views` and `traffic/clones` per day, and
     `traffic/popular/paths` and `traffic/popular/referrers`, with
     `TRAFFIC_TOKEN`.
   - Without the secret it ends with a `::notice` and success.
   - Permissions: `contents: write` only, for the commit to `traffic`.
2. **The branch** (point 2): an orphan branch `traffic` with a README:
   what is in it, where it comes from, and that it never merges.
   - Each run writes `raw/YYYY-MM-DD.json` (the four responses as
     fetched).
   - Each run rewrites `series.csv`: one row per day, with the date,
     views, unique visitors, clones and unique cloners.  The newest
     fetch wins for days seen twice, and days that dropped out of the
     14-day window are kept.
   - Paths and referrers stay in the raw files: they are 14-day top
     10s, not daily numbers.
3. **Seed it** with what is still there: one manual run as soon as the
   secret exists.  Today's window starts at 2026-12-09.
4. **Checks:**
   - a push to `traffic` starts neither `tests.yml` nor `docs.yml`
     (look at the runs after the first commit);
   - `tools/ci_changes.py` and `tools/promote.py` behave as before
     (they look at `next` and `main` only: confirm, say how);
   - two runs on one day leave one row per day.
5. **The token:** say in *Agent notes* which fine-grained permission
   the traffic endpoints need (GitHub's traffic page names none; test
   it, or find the doc that says), so the user can create the token
   with only that.  Then ask the user to create it and the secret, and
   run the workflow by hand.
6. **The maintainer's notes:** a section in `docs/RELEASING.md` on
   where the series is, how to read it (views against the dates of the
   posts), and what the numbers don't show (the site's own pages, by
   decision 0088).

**Accept.**
- One scheduled run (or two manual runs on different days) has
  committed to `traffic`, and `series.csv` has a row per day since
  2026-12-09 or the first available day.
- No run of `tests.yml` or `docs.yml` was started by a `traffic`
  commit.
- The workflow passes with a notice when the secret is missing (test
  it on a fork, or by a manual run with the secret's name changed; say
  which).
- No token value appears in any file, log or record.

**Out of scope.**  A counter on the site (decision 0088 didn't take
option C); charts; numbers for other repositories.

## Agent notes

- **The merge script:** `tools/traffic.py`, not inline: it reads,
  merges and writes three files, and under `tools/` it has tests
  (`tests/project/test_traffic.py`, 5).  Standard library only.  It
  also writes the branch's README each run, so the README lives in one
  place, on `main`.
- **The schedule:** daily at 05:43 UTC, a quiet minute away from
  `gmsh-newest.yml`'s (Mondays 04:17).  `concurrency: traffic` keeps a
  manual run and the schedule from racing on the branch.
- **The branch:** the first run makes it.  If `traffic` doesn't exist,
  the workflow starts an orphan worktree and removes `main`'s files
  from it.  So no one pushes the branch by hand, and the rule that only
  the maintainer pushes, only to `next`, is untouched (decision 0088
  point 5 covers the workflow's commits).  The fetched branch is
  shallow (depth 1); a commit on top of it pushes as usual.
- **Rehearsed locally** with a bare repository and a fake fetch: the
  first run makes an orphan `traffic` holding only `README.md`,
  `raw/2026-12-23.json` and `series.csv`; the second adds its day; a
  third, the same day with the same numbers, says "nothing new" and
  commits nothing.  `main` was untouched.
- **Step 4, without a run:**
  - `tests.yml` triggers on `push: branches: [next]` and pull requests,
    `docs.yml` on `[next, main]`, so a push to `traffic` starts
    neither.  The workflow pushes with `GITHUB_TOKEN`, which starts no
    workflow in any case;
  - `tools/ci_changes.py` compares `HEAD` with the `--base` it is
    given (`origin/next` or `origin/main`); `tools/promote.py` fetches
    `main`, reads `origin/main` and pushes `refs/heads/main`.  Neither
    names another branch (read in both files), so `traffic` is
    invisible to them;
  - two runs on one day leave one row per day: a test, and the
    rehearsal.
- **Step 5, the permission:** **Administration: read.**  GitHub's
  traffic page names no permission ("repositories that you have write
  access to").  The reference *Permissions required for fine-grained
  personal access tokens* lists all four endpoints under "Repository
  permissions for Administration", access read.  Recorded in
  `docs/integrations/github.md`; to be confirmed by the first run.
- **The missing-secret check:** every step after the token check runs
  only with the secret, and the check writes a `::notice` and succeeds
  (a test reads the workflow for that).  The live check is the first
  manual run made before the secret exists: it should end green with
  the notice.
- **`test_ci_changes.py`:** its page check flagged the new test,
  which reads the README the script writes into a `tmp_path`.  It is
  exempt in `PAGE_EXEMPT`, with that reason.

## Questions for design

None.

## Outcome

Not finished: steps 1, 2, 4 and 6 are done, and step 5 found the
permission.  The rest needs the workflow on `main` and the user's
secret:
1. ~~after this push is promoted, run the workflow once by hand without
   the secret: green, with the notice (the missing-secret check)~~
   done 2026-12-28 with the user's OK: run 52214062482 (manual, on
   `main` at f1fadba) succeeded with the notice "traffic not kept: no
   TRAFFIC_TOKEN here …", and no `traffic` branch was made;
2. the user creates a fine-grained token for this repository only,
   with Administration: read, and stores it as `TRAFFIC_TOKEN`;
3. run it by hand again: the seed (step 3), from the window's first
   day;
4. the next scheduled run, or a manual one on another day, adds its
   day; then check that no `tests.yml` or `docs.yml` run started from
   a `traffic` commit.

- **Files so far:** `.github/workflows/traffic.yml`, `tools/traffic.py`,
  `tests/project/test_traffic.py` (5 tests), `docs/RELEASING.md`
  (*Traffic numbers*), `docs/integrations/github.md`, `CHANGELOG.md`,
  `tests/project/test_ci_changes.py` (one exemption).

