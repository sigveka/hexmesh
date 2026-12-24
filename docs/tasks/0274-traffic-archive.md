# 0274 — Keep GitHub's traffic numbers: a daily workflow and a `traffic` branch

- **Status:** ready (before the 1.0 posts, [0241](0241-launch-posts.md);
  doesn't block 1.0)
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

## Questions for design

## Outcome
