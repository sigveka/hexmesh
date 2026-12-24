# 0265 — The check before a push builds the site when a push can break it

- **Status:** done
- **Decision:** [0081](../decisions/0081-developer-agent-setup.md)
- **Depends on:** 0257 (on `next` with it), 0264 (both change the push
  steps; do this one after).

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  Task 0257 added five `.claude/skills/*/SKILL.md`.  Every check
before the push passed, and the docs run on `next` failed: Essens lint
read the five as one document id, `SKILL` (docs run 51411113559).  Only
a real build sees that; the links step (`k`) reads each page alone.
The coding session's local build took about a minute (Essens 0.1.9,
452 pages).  That cost is fine on the few pushes that can break the
site, and too much on every push.

**Where.**  `tools/local_check.py` (a new step, `--before-push`),
`docs/site.py` (only if a function to build into a given folder needs
exposing), `tests/project/` (the local check's tests), CONTRIBUTING if
it lists the steps, the pre-push skill if it names them, `CHANGELOG.md`.

**Do.**
1. **When:** the step builds the site if the pushed files (step `f`'s
   list) include `docs/site.py`, `essens.yaml`, anything under
   `docs/site/`, or a Markdown path added or renamed since the merge
   base (a new path can collide with a document id, or break a link to
   it).  An edit to an existing page doesn't trigger it: step `k`
   covers its links.  Read the added and renamed paths from `git diff
   --name-status`, as `branch_files` reads the names; with
   `--files-from`, which gives names only, treat every `.md` in it as
   possibly new and say so in the step's line.
2. **How:** `python3 docs/site.py --out <the check's temporary folder>`,
   so the build leaves nothing in the tree; delete the output with the
   folder (disk is short here).  No `--require-mmdc` or
   `--require-pygments`: those are CI's.
3. **Without Essens:** the step passes with "not run: Essens isn't
   installed (CI builds the site)".  With an Essens older than
   `ESSENS_VERSION`, the same, naming both versions.  A missing Essens
   must never fail the check: a contributor without it can still push.
4. **On failure:** the step fails with the build's first error line
   and the log's path, as step `f` does.
5. **Tests:** which pushes trigger it (`site.py`, a new `.md`, a
   renamed `.md`, an edited `.md`: not), Essens missing, Essens too
   old.  Stub the build; the tests mustn't need Essens.

**Accept.**
- `--before-push` on a branch that adds two `docs/x/SKILL.md` with the
  same name next to an existing one fails at the new step with
  Essens's duplicate-id error (try it on a scratch branch or worktree,
  then delete it), and passes once one is renamed.
- On a branch that only edits existing pages, the step's line says
  "not needed" and the check takes no longer than before.
- The time of one triggered build on this machine, in *Outcome*.

**Out of scope.**  Building the site in the pre-push hook for every
push; diagrams and code colours in the local build (CI keeps those).

## Agent notes

- **Step letter:** `w` (the website), between `k` and `v`; `--steps`
  still takes it alone.
- **Step 1:** `new_paths()` reads `git diff --name-status --no-renames`
  from the merge base with `origin/next`.  `--no-renames` lists a
  rename's new name as added, so one rule covers both.  With
  `--files-from` (the hook) `args.new` is None, and every pushed `.md`
  counts; the step's line says so.  Edits to existing pages don't
  trigger it.
- **Step 2:** `python3 docs/site.py --out <tmp>/w-site`; the output is
  deleted right after the build, pass or fail, and only the log
  stays.  `docs/site.py` needed no change: its `need_version` and
  `ESSENS_VERSION` decide "too old".  It still draws diagrams when
  `mmdc` is installed; nothing requires it.
- **Step 4:** `build_error` takes the build's last `site:` line, and
  the next line when it ends in a colon (`essens lint failed:` then
  the JSON), cut at 300 characters.

## Questions for design

## Outcome

- **Files:** `tools/local_check.py` (`new_paths`, `site_reasons`,
  `essens_says`, `build_error`, `step_site`; step `w`),
  `tests/project/test_local_check.py` (15 new tests; the step strings),
  `tools/hooks/pre-push` (header), `CONTRIBUTING.md` (two places),
  `CHANGELOG.md`.
- **Tests:** `test_local_check.py`: 54 passed, 9 skipped.
- **Accept:**
  - A scratch worktree adding `docs/a/SKILL.md` and `docs/b/SKILL.md`:
    `--before-push --no-suite` failed at w with Essens 0.1.9's
    "duplicate document ids … 'SKILL': 'docs/a/SKILL.md',
    'docs/b/SKILL.md'" (lint fails at once: 0 s).  After `git mv` of
    one to `OTHER.md` it passed: 455 pages.
  - A branch editing only `docs/guide/install.md`: "not needed", 0 s.
  - **Time of one triggered build here:** 169 s (455 pages, with the
    diagrams, since `mmdc` is installed); 181 s for the whole check
    without the suite.  The worktree was removed.
- **Surprises:** none.
- **CI:** run 51603763159 on `next` at 3d1b4fb, gate green (macOS 3.x
  got no runner; 0264's `promote.py` left it out); the docs run
  51603762976 green; `main` promoted to 3d1b4fb on 2026-12-24.  The
  step's first real use was that push: it built the site for the
  design session's new records in 197 s.
