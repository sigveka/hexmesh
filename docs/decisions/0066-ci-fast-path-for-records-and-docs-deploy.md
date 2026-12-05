# 0066 — A fast CI path for record-only pushes; the docs site checked on `next`, deployed from `main`

- **Status:** accepted (2026-12-05, the user: "Narrow fast path", "Check
  on next, deploy on main")
- **Date:** 2026-12-05
- **Tasks:** 0215, 0216
- **Amends:** [0052](0052-ci-gates-main.md): what "green"
  means for a commit that changes only records.

## Context

Decision 0052 moves `main` only to a commit CI has passed.  Task 0161
made branch protection require the seven test jobs by name.
`tools/promote.py` refuses a run if any of its jobs has a result other
than `success`.  The full matrix (three operating systems, two Pythons,
the reference gmsh) takes about 45 minutes, so every design-session push
(decisions, tasks, integration notes) waits that long before `main`
moves.  hexmesh is public, so the minutes cost nothing; the cost is the
wait.

The coding session proposed a one-job run for documentation pushes, at
the user's request (2026-12-05).  Its points:
- docs changes still need tests: many tests read the docs, and a
  Markdown edit broke the case sheets on 2026-12-04;
- the doc checks don't depend on the platform, so three operating
  systems add nothing for them.

**Some Markdown is code, though:**
- `tests/project/test_readme.py` executes the README's code;
- the guide's snippets are executed too;
- `test_docs_checkout.py` checks the Windows command lines on about 30
  pages (README, API.md, CONTRIBUTING, the guide, the gallery,
  `validation/`).
An edit to those pages can pass on Ubuntu and fail on Windows: the
platform findings in `docs/integrations/platforms.md` are of that kind.
Decisions, tasks, integration notes, RESEARCH and the CHANGELOG are
read by tests as text (indexes against files, version strings,
links), never run.

Separately, the docs site's workflow (`docs.yml`, tasks 0137, 0172)
runs only by hand.  Essens's repository is private, and `ESSENS_TOKEN`
is set, so a runner can fetch the pinned release on a push.  0137's
design answer planned push and pull-request triggers once a release
existed.  0172's *Out of scope* still said "while Essens's repository is
private", a line carried over without checking (the design session's
miss).  This decision replaces both.

## Options

### CI for documentation
- **A. Narrow fast path (chosen):** one Ubuntu job (lint and the tests
  that read records) when *every* changed file is a record (list below).
  Anything else gets the full matrix.
- **B. Broad fast path:** the same run for any `*.md`, `docs/**`,
  `essens.yaml` and `docs.yml`.  More pushes go fast, but a README or
  guide edit could break on Windows unseen until the next full run.
- **C. Keep the full matrix:** no change; about 45 minutes per push.

### The docs site
- **D. Check on `next`, deploy on `main` (chosen).**
- **E. Deploy on `main` only:** site errors show only after promotion.
- **F. Manual:** as now.

## Decision (accepted: A and D)

1. **Records** are these files, and only these:
   - `docs/decisions/*.md`, `docs/tasks/*.md`, `docs/integrations/*.md`;
   - `docs/RESEARCH.md`, `CHANGELOG.md`.
   A push whose changed files are all records is **record-only**.
   Everything else is code for CI, Markdown included: README, API.md,
   CONTRIBUTING, the guide, the gallery, `validation/`, `docs/site/`,
   `docs/site.py`, `essens.yaml` and the workflows.  The list grows only
   by a decision, with evidence that no test runs code from the new
   files.
2. **The fast path:** on a record-only push, `tests.yml` runs `lint` and
   one Ubuntu job.  That job runs every test that opens a record.  A
   test keeps that list complete, so a new test that reads a record and
   isn't in it fails.  The matrix jobs are skipped.
3. **One gate job,** `tests passed`, runs on every push.  It succeeds
   when either:
   - the full matrix ran and every job succeeded; or
   - the push was record-only, the fast jobs succeeded and the matrix
     was rightly skipped.
   It fails otherwise.  It **recomputes** "record-only" from the push's
   diff itself, so a wrong skip can't pass.
   - **Branch protection** on `main` requires `tests passed` (plus
     `lint` and `typecheck` if the task finds them required today),
     instead of the seven job names.  The user changes the setting; the
     task gives the steps.
   - **`promote.py`** accepts a run whose gate succeeded, with skipped
     matrix jobs, and still refuses any failed or cancelled job.
4. **A full run still covers records:** every non-record push runs the
   whole matrix, record tests included, so platform drift in a record
   test shows up at the next code push.
5. **The docs site** (`docs.yml`):
   - **push to `next`:** build the whole site and check it (Essens lint,
     links, anchors, `docs/site.py`'s checks), without deploying.  It
     runs on every push to `next`, records included, because RESEARCH
     and the decisions are pages too.  It isn't a required check
     (point 3): a site failure doesn't block `main`, but it is fixed
     before the next promotion;
   - **push to `main`** (that is, `promote.py`): build and deploy to
     GitHub Pages, so the site is always what `main` holds;
   - **pull requests:** build and check when the token is available.  A
     pull request from a fork can't read `ESSENS_TOKEN`: the job says so
     and is skipped, not failed;
   - **by hand:** `workflow_dispatch` stays.

## Consequences

- **Tasks:**
  - 0215: the fast path, the gate, `promote.py`, the protection steps,
    RELEASING.md and CLAUDE.md's *pushing* paragraph (the
    `promote` sentence);
  - 0216: the docs triggers, and the README's link to the live site,
    which finishes 0137.
- **CLAUDE.md** (*Both sessions, pushing*): "when the run on that commit
  is green on every job" becomes "when its `tests passed` gate is
  green".  The design session edits it when 0215 lands, as the user
  allowed (2026-11-11).
- **What becomes harder:** CI has a classification step, and both the
  gate and the record list need tests.
- **Risk:** a record test that fails only on Windows goes unseen until
  the next code push (point 4).  That has never happened, since these
  tests only compare text.  If it does, the file leaves the record
  list.
- **Future expansions:** none affected.  The simulation suite (0030)
  keeps a green `main`; the agent SDK (0019) docs deploy with `main`.

## Verified vs. assumed

- **Verified (2026-12-05):**
  - the required checks are the seven matrix job names
    (`gh api …/branches/main/protection/required_status_checks`);
  - `promote.py` refuses any job whose conclusion isn't `success`
    (`tools/promote.py`, `newest_run`);
  - Essens's repository is private (`gh api repos/Essens-lang/essens`);
  - `docs.yml` reads `secrets.ESSENS_TOKEN`;
  - `test_readme.py` executes README code;
  - `tests/project` passed in 8 minutes locally (8 min 4 s on 2026-12-05).
- **Assumed:**
  - that a gate job can recompute the diff of a push to `next`, which
    may hold several commits (compare with `main`, or with the push's
    `before`);
  - that a required check from a skipped matrix plus a green gate
    satisfies branch protection when only the gate is required;
  - the fast job's time (about 10 minutes, from the local run).
  Task 0215 checks all three before the protection changes.
