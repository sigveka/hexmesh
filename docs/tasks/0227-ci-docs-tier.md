# 0227 — CI: the *docs* tier, gated on the site build

- **Status:** done
- **Decision:** [0071](../decisions/0071-ci-docs-tier.md)
- **Depends on:** —

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  A prose edit to a user page waits about 35 minutes for the
full matrix, though only the docs tests read it (task 0223, *Q1*).

**Where.**  `tools/ci_changes.py`, `.github/workflows/tests.yml`,
`.github/workflows/docs.yml`, `tools/promote.py`, their tests.

**Do.**
1. **`ci_changes.py`:** `USER_PAGES` and `DOCS_TESTS`; the kind is
   `record-only`, `docs` or `full`, decided as decision 0071 point 1
   says.  `--gate` accepts each kind's jobs.  Tests for each kind,
   including a docs push with one `.py` (full) and one with a
   `docs/site/` file (full).
2. **The completeness test:** every test file that reads a user page is
   in `DOCS_TESTS`.  Find them the way the `RECORD_TESTS` test does; say
   how.
3. **The workflow:** a docs push runs lint, `DOCS_TESTS` on one Ubuntu
   runner, and the site build, and `tests passed` needs all three.
   - Prefer calling the docs workflow's build as a reusable workflow
     (`workflow_call`) from `tests.yml`, so the build is defined once.
     Say if that doesn't work and what you did instead.
   - The site build needs `ESSENS_TOKEN` and `mmdc` as in `docs.yml`.
   - Record-only and full: unchanged.
4. **`promote.py`** says "docs" for that kind.
5. **Try it end to end:** a prose-only push (a real small fix, not an
   empty change).  Record the run, its kind, and the time to the gate
   under *Outcome*.

**Accept.**
- A push of only user pages and records runs the docs tier, and its
  gate waits for the site build.  The time is recorded.
- Any code, test, workflow or `docs/site/` change still runs full.
- The completeness test passes.

**Out of scope.**  Changing what the full run does; making the site
build required for full runs.

## Agent notes

- **The build is defined once, as asked** (step 3): a new
  `.github/workflows/site-build.yml` (`on: workflow_call`, one input,
  `upload`) holds the steps and both pins (`ESSENS_VERSION`,
  `MERMAID_CLI_VERSION`).  `docs.yml` keeps its triggers, concurrency and
  deploy, and its `build` job calls it with `upload` true on a push to
  `main`.  `tests.yml`'s `site` job calls it on a docs push.  Both pass
  `secrets: inherit`, so a fork's pull request still skips with the
  notice.  The pages that named `docs.yml` for the pins
  (`CONTRIBUTING.md`, `essens.md`, `mermaid.md`) and the pin test
  (`test_docs_site.py`) now name `site-build.yml`.
- **User pages** are matched with `**` (any depth), a small matcher in
  `ci_changes.py`: `RECORDS` patterns stay one folder deep.  So
  `validation/**/README.md` takes `validation/README.md` too, and images
  anywhere under `docs/`, task screenshots included.  `docs/site/**` is
  excluded (`NEVER_PAGES`).  `docs/guide/deeper/x.md` isn't a user page:
  the decision lists `docs/guide/*.md`.
- **A deletion is still full**, as for records: a removed page may be
  linked from code or tests the docs tier doesn't run.
- **`DOCS_TESTS` may name one test** (`file::test`) where the file is
  mostly unrelated and slow: `test_examples.py` (it meshes every
  example) and `test_volunteer.py`.  It includes `RECORD_TESTS`: a docs
  push may change records too.  Locally the list runs in about 65 s.
- **How the completeness test finds page readers** (step 2): the
  records' reader with the user pages' names.  A string in a test's code
  (not a docstring) matching `README.md`, `CONTRIBUTING.md`, a
  `docs/*.md` page by name (`GUIDE`, `WHY`, `GALLERY`, `FEATURES`,
  `APPLICATIONS`, `VALIDATION`) or `docs/guide`/`docs/gallery`; or the
  strings `"docs"` and `"guide"`/`"gallery"` in one file.  A file named
  in `DOCS_TESTS` by one test counts as covered.  `PAGE_EXEMPT` gives
  the reason for each flagged file that reads no page: `test_install`
  (README is in the sdist list), `test_local_check` (fake staged
  names), `test_validation_cli` (a README path in output; the bundle's
  own README), `test_architecture` and `test_validation_meta`
  (`docs/gallery` as Python).
- **`promote.py` didn't say "record-only"** before, though decision 0071
  point 5 says "as it says": task 0215's test asserted it didn't, since
  a full run skips `records` too.  It now tells the kinds apart by which
  tier's job succeeded (`records (…` or `docs (…`, else full) and says
  "a record-only run", "a docs run" or "a full run".

## Questions for design

## Outcome

Done 2026-12-07.  ae1569a (the tier) and 685e16b (the trial push) are on
`main`.

- **Files:** `tools/ci_changes.py` (`USER_PAGES`, `NEVER_PAGES`,
  `DOCS_TESTS`, `is_user_page`, the `docs` kind, `--docs-tests`),
  `tools/promote.py` (names the kind), `.github/workflows/site-build.yml`
  (new: the build, `workflow_call`), `docs.yml` (calls it; triggers,
  concurrency and deploy unchanged), `tests.yml` (`docs-tests`, `site`,
  the gate needs both), `tests/project/test_ci_changes.py` (the docs
  kind, its gate, the workflow wiring, the build defined once, and the
  completeness test), `test_promote.py`, `test_docs_site.py` (the pin
  read from `site-build.yml`); `CONTRIBUTING.md`, `docs/RELEASING.md`,
  `essens.md`, `mermaid.md`.
- **Tests:** test_ci_changes and test_promote 103 passed; the whole
  fast suite passed on ae1569a locally (in batches, in a worktree);
  ruff and mypy clean.
- **The full push** (ae1569a, run 47903846851): `changes` said full;
  typecheck and the seven suite jobs ran, `docs`, `site build` and
  `records` were skipped; gate green; promote said "a full run, 11
  jobs, 3 skipped".  The deploy from `main` (run 47913229018) built
  through `site-build.yml` with `upload` and deployed.
- **The docs push** (685e16b, run 47915416171; one user page, a real
  fix: `validation/README.md` still taught `validation.volunteer run
  run/` for Windows):
  - `changes`: "docs: 1 changed file(s)"; lint 11 s; the docs tests
    252 passed, 32 skipped in 11 s (52 s with the install); the site
    build 2 min 05 s;
  - the gate started after the site build (20:49:33 → 20:49:37) and
    said "tests passed: yes (docs)";
  - **2 min 28 s from the run's start to the gate**, against about
    35–45 min for a full run; promote said "a docs run, 5 jobs, 3
    skipped".
- **Surprise (cosmetic):** a skipped matrix job is listed with its
  name template unexpanded (`${{ matrix.os }}, Python …`), as GitHub
  does for a matrix that never expanded.  `promote.py` counts it as a
  skip behind the gate, which is right.
- **Proposed follow-up (design):** CLAUDE.md's *Pushing* names two
  kinds (record-only, full); it could name the docs kind and its time
  (about 2.5 min).
