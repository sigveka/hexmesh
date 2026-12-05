# 0216 — The docs site checked on every push to `next`, deployed when `main` moves; the README links it

- **Status:** done (2026-12-05)
- **Decision:** [0066](../decisions/0066-ci-fast-path-for-records-and-docs-deploy.md)
  (point 5); [0049](../decisions/0049-docs-site-from-markdown.md)
- **Depends on:** 0172 (done).  Finishes 0137.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  `.github/workflows/docs.yml` runs by hand only.  Its header
says so because Essens's repository is private, but `ESSENS_TOKEN` is
set, so a runner can fetch the pinned release.  The site has never been
deployed: 0137 waits on the workflow's first green run and the README
link.

**Where.**  `.github/workflows/docs.yml` (its header comment too),
`README.md`, `CONTRIBUTING.md` (*The docs site*), task 0137's status.

**Do.**
1. **Triggers** (decision 0066 point 5):
   - `push` to `next`: build and check, no deploy;
   - `push` to `main`: build, check and deploy to Pages;
   - `pull_request`: build and check.  When the token is missing (a
     fork), skip the build with a notice, and don't fail;
   - keep `workflow_dispatch` (it deploys only when run on `main`).
   - The deploy job runs only on `main` (`if: github.ref ==
     'refs/heads/main'`).  Keep `concurrency: pages`.
2. **Rewrite the header comment:** it says what runs when, and that the
   token is how a private Essens release is fetched.
3. **First deploy:** with the user's OK, run the workflow on `main` (or
   let the next promotion do it).  Check the live site:
   - a few pages in light and dark: README, the guide, RESEARCH, a
     validation page;
   - the logo and favicon;
   - that no request leaves the site (decision 0049).
   Record the run ID under *Outcome*.
4. **README:** link the live site
   (`https://sigveka.github.io/hexmesh/`) where the docs are listed.
   `test_readme`'s link check must accept an absolute https link; check
   it does.  Then set 0137 to done, in its file and the index.
5. **CONTRIBUTING:** the site is built on every push to `next` and
   deployed from `main`; how to read a failed docs run.

**Accept.**
- A push to `next` runs the docs build without deploying.  A promotion
  deploys, with the run IDs under *Outcome*.
- The site is live and linked from the README.  0137 is done.

**Out of scope.**  Making the docs build a required check (decision 0066
point 5: it isn't).  The Essens 0.1.6 fixes: the shared `assets/` and
`<picture>` (a follow-up when 0.1.6 is out).

## Agent notes

- **Concurrency by branch:** `pages-${{ github.ref }}` in place of one
  `pages` group.  GitHub keeps one pending run per group, so with one
  group a build on `next` could replace a pending deploy from `main`.
  Deploys on `main` stay one at a time.
- **The token check is a step**, not a job condition: secrets can't be
  read in `if:`.  The build's steps run only when it found the token;
  without it, the job passes with a notice.  The Pages upload runs only on
  `main`, so `next` and pull requests build and check only.

## Questions for design

- **The badges** (not blocking): the home page loads five images from
  `img.shields.io`, against decision 0049's "no request leaves the site
  at view time".  They are the README's, as GitHub shows them.  Options:
  accept them as the README's; make them static SVGs in the repository;
  or have `site.py` drop them from the site's home page.

## Outcome

**Files.**
- `.github/workflows/docs.yml`: triggers (push to `next` and `main`, pull
  requests, by hand), the token step, deploy on `main` only, concurrency
  by branch, and the header comment rewritten.
- `README.md`: a *Website* row first in *Documentation*.
- `CONTRIBUTING.md` (*The docs site*): when CI builds and deploys, and
  how to read a failed run.
- 0137 set to done.
- `test_readme` skips absolute links (`^[a-z]+:`), so the row needs
  nothing there: checked.

**The first deploy** (step 3, with the user's OK): run 47528232183, by
hand on `main` at 32fa225.  It built 359 pages with Essens 0.1.5: lint 6
`HtmlNotRead` warnings, no error, every link and anchor resolved, 71.7 MB.
It deployed to <https://sigveka.github.io/hexmesh/>.  On the live site:
- the home page, the GUIDE, RESEARCH and the stenosis page are all 200;
- the mark (`image/svg+xml`), `hexmesh.css`, `essens.css` and
  `essens.js` are all served;
- the GUIDE was screenshotted in light (headless Firefox);
- dark was checked on the same build locally (task 0172), since a
  scheme can't be forced on the live page without editing its CSS.

**The triggers, end to end** (d73143a, pushed with task 0215):
- push to `next`: docs run 47532637078, `build` success, `deploy`
  skipped;
- promotion to `main` (`promote.py`): docs run 47536871113, `build` and
  `deploy` success.  The live footer reads "at d73143aab3".

**Requests that leave the site:** only the README's five shields.io
badges (`img.shields.io`, on the home page; in the README since
2026-11-01).  Decision 0049 asks for none at view time.  No CDN,
script or face is fetched from elsewhere.  Left as they are: a question
for design.
