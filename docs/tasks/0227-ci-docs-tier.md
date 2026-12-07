# 0227 — CI: the *docs* tier, gated on the site build

- **Status:** ready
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

## Questions for design

## Outcome
