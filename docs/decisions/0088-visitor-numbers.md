# 0088 — Visitor numbers: keep GitHub's traffic, and maybe count the site

- **Status:** accepted (2026-12-24, the user: "accept 0088 with B only,
  traffic branch")
- **Date:** 2026-12-24
- **Tasks:** [0274](../tasks/0274-traffic-archive.md)
- **Relates to:** [0077](0077-reach-at-1-0.md) (reach at 1.0: it quoted
  GitHub's traffic), [0080](0080-user-guide-before-1-0-promise-one-way-in.md)
  (assumed readers follow the guide's path: "no analytics"),
  [0071](0071-ci-docs-tier.md) (the site, built in CI and deployed
  from `main`), [0081](0081-developer-agent-setup.md) (the push
  rules)

## Context

The user asked (2026-12-24) whether a GitHub Pages site can have view
statistics, for instance from data files and GitHub Actions.

**What a Pages site gives:** nothing.  Pages serves static files from
GitHub's CDN.  The owner gets no server logs, and no workflow runs when
a page is read.  Actions and data files can store and show numbers, but
something else must count them.

**What GitHub does count:** the repository's traffic (the REST
endpoints `traffic/views`, `traffic/clones`, `traffic/popular/paths`
and `traffic/popular/referrers`).  These count github.com, not the
site, and keep 14 days, after which the numbers are gone.  Paths and
referrers are the top 10.  The endpoints need write access to the
repository.  A workflow's `GITHUB_TOKEN` can't be given the
administration permission, so a workflow needs its own token as a
secret.

Read with the maintainer's token on 2026-12-24:
- **Views,** 14 days to 2026-12-22: 130, from 27 unique visitors.
  Decision 0077 quoted 209 and 26 for the 14 days to 2026-12-13.  The
  earlier numbers can't be fetched any more.
- **Referrers:** github.com 12 (10 unique), Google 6, qwant.com 5,
  chatgpt.com 2, the site itself 2.
- **Clones:** 1354 (326 unique).  This likely counts CI checkouts too,
  so it says little about people.

**Why it matters now:** the 1.0 posts (task 0241) are hexmesh's first
outreach.  Without numbers kept past 14 days, nobody can tell
afterwards which post brought readers, or whether readers reach the
site and the guide (decision 0080 assumed they follow its path).

**Constraints:**
- The repository is public.  Daily commits of numbers to `main` or
  `next` would start CI tiers and clutter the history, and they collide
  with the promotion rule (decision [0066](0066-ci-fast-path-for-records-and-docs-deploy.md)).
- The site is built by Essens (`.github/workflows/site-build.yml`),
  not Jekyll.  A counter script would go in its page template or in
  `docs/site.py`.
- The readers are partly in the EU.  A counter that sets no cookies and
  keeps no personal data needs no consent banner.  One that does needs
  one, and a privacy page.

## Options

### A. Nothing (today)
GitHub's 14-day view, read by hand when someone remembers.  The numbers
from before and after the posts are lost.

### B. Archive the repository's traffic
A scheduled workflow (daily, say) reads the four endpoints with a
token secret and stores the result outside the main history: on a
`traffic` branch that holds only data, or as a workflow artifact.  A
small script merges the days into one series.  No outside service and
no script in the pages.  It counts the repository, not the site.

### C. B, plus a cookieless counter on the site
A small script in the site's template sends each page view to a
counting service with no cookies:
- **GoatCounter:** open source, can be self-hosted;
- **Cloudflare Web Analytics:** free;
- **Plausible:** paid, or self-hosted.

It counts pages read on the site, per page and referrer.  It adds an
outside service, a script in every page, and a line on the site saying
what is counted.  A workflow may copy the service's numbers to the
`traffic` branch, so the record doesn't depend on the service.

### D. A full analytics product (Google Analytics and the like)
Cookies, a consent banner and personal data, for more detail than a
small project needs.  Not recommended.

## Decision

**Option B, with the data on a `traffic` branch** (the user).  No
counter on the site (C is not taken; a later decision may revisit it
from B's numbers).

1. **The workflow** (`.github/workflows/traffic.yml`): daily on a
   schedule, plus a manual trigger.  It reads the four traffic
   endpoints (views and clones per day; the top 10 paths and
   referrers) and commits them to the `traffic` branch.  Scheduled
   workflows run from `main`, so the workflow file goes through
   `next` and promotion like any other; only its data goes to
   `traffic`.
2. **The branch:** `traffic` holds only data and a README: one JSON
   file per day as fetched, plus a merged series (per day: views,
   unique visitors, clones, unique cloners) that the workflow rewrites.
   It never merges into `main` or `next`.
3. **CI stays quiet:** `tests.yml` runs on pushes to `next` and
   `docs.yml` on `next` and `main` (checked 2026-12-24), so pushes to
   `traffic` start neither.  A push made with `GITHUB_TOKEN` starts no
   workflow in any case.
4. **The token:** the user creates a fine-grained token limited to this
   repository, with the narrowest permission that reads traffic, and
   stores it as the secret `TRAFFIC_TOKEN`.  No session sees its value.
   Without the secret (a fork), the workflow ends with a notice, not a
   failure, as `site-build.yml` does without `ESSENS_TOKEN`.  Writing
   to the branch uses `GITHUB_TOKEN` with `contents: write`.
5. **The push rule:** the workflow's commits to `traffic` are the one
   exception to "only the maintainer pushes, only to `next`"
   (decisions 0052, 0066).  They touch no code and no branch that
   gates.

## Consequences

- Task 0274: the workflow, the merge script (in the workflow or under
  `tools/`), the branch and its README, a section in
  `docs/RELEASING.md` (the maintainer's notes) on reading the series,
  and the first run.  The user creates the token and the secret.
- `tools/ci_changes.py` and `tools/promote.py` need no change.  The
  task checks that this holds.
- No DESIGN.md change; nothing in the library or `docs/api-1.0.json`.
- **Future expansions:** none.  Decisions 0018, 0019, 0021, 0030 and
  0035 concern the mesher, which this doesn't touch.

## Verified vs. assumed

- **Checked on 2026-12-24:**
  - the four traffic endpoints with the maintainer's token: numbers as
    above;
  - the Pages build type is `workflow`;
  - GitHub's docs: 14 days per day or week; top 10 paths and referrers;
    "for repositories that you have write access to";
  - the workflow syntax page doesn't list `administration` among
    `GITHUB_TOKEN`'s permissions.  The table itself was read through a
    summary, not verbatim.
- **Assumed, to check in the task:**
  - which fine-grained permission the traffic endpoints need;
  - that clones include CI checkouts;
  - the counting services' current terms and prices;
  - that a cookieless counter needs no consent banner where the
    readers are (a reading of EU practice, not legal advice).
