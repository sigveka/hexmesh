# 0223 — The docs site: local badges (no request leaves the site), and the sidebar folded on phones

- **Status:** done
- **Decision:** [0049](../decisions/0049-docs-site-from-markdown.md)
  (no request at view time); [0065](../decisions/0065-docs-site-visual-profile.md)
  (the site's frame).  The user, 2026-12-06: "Local badge files", "Fold
  the nav on phones".
- **Depends on:** —

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  Two findings from tasks 0172 and 0216:
- **The five README badges** come from `img.shields.io` (python, gmsh,
  OpenFOAM, version, licence).  They are the only requests that leave
  the live site, against decision 0049.
- **On a phone,** the sidebar shows the open group in full above the
  article: on a validation page, 41 links before any content.

**Where.**  `README.md` (the badges), a new `docs/badges/` or similar
(say where and why), the script that writes them, `tests/project/test_readme.py`
(its version check reads `badge/version-…-` from the shields URL),
`docs/site/hexmesh.css`, `docs/site/page.html.layout`, `docs/site.py`
(the nav markup).

**Do.**
1. **Local badges:** the five as small SVG files in the repository.
   - Write them with a short script from the values the tests already
     check (`hexmesh.__version__`, the Python floor, the gmsh and
     OpenFOAM versions the README states), the shields look kept or
     plainer: say which.
   - The README shows them with `<img>` or `![]()` and a relative path,
     so GitHub and the site both show them with no outside request.
   - Keep the alt text.
2. **The version check:** `test_readme` reads the version from the
   badge's file, or its alt text, in place of the shields URL.  A test
   that every badge file is current (regenerate and compare), so a
   version bump that forgets them fails.
3. **No outside requests:** a check in `docs/site.py`'s build (or a
   test on the built site) that no page has an `http(s)://` `src` or
   stylesheet `href` (links stay allowed).  It fails the build with the
   page and URL.
4. **The phone nav** (`max-width: 50rem` in `hexmesh.css`):
   - the whole sidebar folds into one toggle above the article,
     "Contents", with the current page's title beside it;
   - a `<details>` in the layout is enough, with no script; open on wide
     screens, closed on phones.  If `<details>` can't be open on one and
     closed on the other without a script, say so and use the smallest
     script that does;
   - the article starts on the first screen of a phone (420 × 900) on a
     validation page.  Show it with a screenshot under *Outcome*.
5. **RELEASING.md:** the release steps include regenerating the badges
   (step 2's test also catches it).

**Accept.**
- The built site makes no request outside itself, checked by the build.
- The badges show on GitHub and the site.  `test_readme`'s version
  check passes on the local files.
- On a phone, a validation page's article starts on the first screen.
  Wide screens are unchanged.

**Out of scope.**  Other layout changes; the Essens 0.1.6 pin (task 0224).

## Agent notes

- **Where the badges live:** `docs/badges/`, beside the site's other
  sources.  The README links them by relative path, so GitHub shows the
  file and Essens copies it into the site's `assets/` (checked: five SVGs,
  alt text kept).
- **The phone fold uses a one-line script.**  `<details>` can't be open on
  one width and closed on another in CSS alone.  CSS can force a closed
  `<details>` open with `::details-content`, but where a browser lacks
  that, a wide screen would get a closed sidebar.  So the layout writes
  the fold `open` and a one-line inline script closes it under the
  phone width.  Without the script (or on an old browser), phones see
  the sidebar as before.  On wide screens the toggle is hidden only while
  open, so a window narrowed and widened again still has a way back.

## Questions for design

**Q1. A docs tier in CI, between record-only and full?**  (The user,
2026-12-07: "why the 45min CI for documentation changes?"; "write it
up for design".)

- **Today** (decision 0066, `tools/ci_changes.py`): a push is
  *record-only* when every file matches `RECORDS` (decisions, tasks,
  integrations, RESEARCH, CHANGELOG), and runs lint and
  `test_readme.py`.  Anything else is *full*.  So a prose edit to a
  guide chapter, the README, GUIDE or WHY gets the full matrix.
- **What full costs** (run 47707547385, 5837316): lint, mypy and the
  changes job under a minute each; the seven suite jobs 23–33 minutes,
  so about 35 minutes to the gate with queueing.  The docs workflow's
  build takes 71 s.
- **Why user docs can't simply be records:** tests execute them.
  - The README's first block is run and its count checked against
    `cell_count()` and the metrics table; the validation table against
    each `case.json`.
  - Reading plant data's PCF block runs on the shipped sample; its
    quoted error is compared with the real one.
  - The CLI chapter's agent session is compared with what the commands
    return; Concepts' 8× table with `cell_count()`.
  - The form test (paragraph length, first screen) and the site's link
    and anchor check read every page.
  
  All of these are in `tests/project/` and run locally in about 30 s:
  `test_readme.py`, `test_docs_form.py`, `test_docs_site.py`,
  `test_docs_checkout.py`, `test_gallery.py`, `test_diagrams.py`.
- **A possible rule:** a third kind, *docs*, when every changed file is
  a record or a user page (`README.md`, `docs/*.md`, `docs/guide/*.md`,
  `validation/**/README.md`, `CONTRIBUTING.md`, `docs/gallery/*.md`,
  images under `docs/`).  It runs lint, those docs tests on one
  runner, and needs the docs workflow's site build green.  Any `.py`,
  workflow, `pyproject.toml`, `docs/site/*` or test file makes it full.
- **Points for design:**
  - does the docs tier's gate include the site build (today a separate,
    non-required workflow, CLAUDE.md "Pushing")?
  - the docs tests import hexmesh and mesh (the README's network): one
    Ubuntu runner only means a README example that breaks on Windows or
    macOS isn't caught until the next full run;
  - a `DOCS_TESTS` list beside `RECORD_TESTS`, kept complete by a test as
    `RECORD_TESTS` is (decision 0066 point 2);
  - `tools/ci_changes.py`'s `--gate` must accept the new kind's jobs.
- **Would it have helped here?**  Not for 0225 or 0223: both change code
  (`sheet.py`, the gallery scripts, `site.py`, `tools/badges.py`) and
  tests.  It helps the later prose-only edits, which decision 0070's
  rewrite makes more likely.

**Answer (the user, 2026-12-07):** yes, a docs tier, and its gate
includes the site build; the docs tests on one Ubuntu runner.  Decision
[0071](../decisions/0071-ci-docs-tier.md), task
[0227](0227-ci-docs-tier.md).

## Outcome

- **Badges:** `tools/badges.py` writes `docs/badges/{python,gmsh,openfoam,version,licence}.svg`
  from `pyproject.toml` (Python floor, gmsh pin, licence),
  `hexmesh.__version__`, and its `OPENFOAM` constant (v1912 native, v2406
  in Docker: no single constant in the package holds both).  Shields'
  flat look kept, plainer (no gradient or shadow), with each text sized
  by `textLength`.  `--check` lists stale files.  The README uses them
  with the same alt text.
- **Tests** (`tests/project/test_readme.py`): the version check reads
  the badge's alt text and its file (a mismatch shows both);
  `test_every_badge_file_is_current` regenerates and compares; a planted
  old version is reported; the README shows each badge file and no
  outside image.
- **No outside requests:** `site.check_outside` lists every `src`,
  `srcset`, `<link href>` and `<object data>` in a page, and every
  `url()` and `@import` in a CSS or SVG file, that starts `http(s)://`
  or `//`; the build fails with file and URL.  Links stay allowed.  A
  planted page tests it (`test_docs_site.py`).  The full build, with
  mmdc's 9 diagrams: "no request leaves the site".
- **Phone nav:** the layout's `<details class="nav-fold">`, summary
  "Contents" and the page's title, around the whole sidebar.
  Measured in headless Chrome at 420 × 900 on the stenosis case page:
  - closed, the article's title starts 178 px down, the first screen
    shows the question, the verdict table and the case diagram
    ([0223-phone-closed.png](img/0223-phone-closed.png));
  - opened, the whole sidebar as before ([0223-phone-open.png](img/0223-phone-open.png));
  - at 1400 × 900, the fold is open with no toggle, the page as before
    ([0223-wide.png](img/0223-wide.png)).
- **RELEASING.md** step 2 names `python3 tools/badges.py`.
- **Found:** 0225's Outcome said Essens drops a raw `<table>`.  Tested
  here, it keeps the cells and drops `align` and `width`; corrected
  there, recorded in `docs/integrations/essens.md`.
- **Tests:** test_readme, test_docs_site, test_docs_form, test_architecture,
  test_ci_changes, test_check_dist 269 passed; ruff and mypy clean.

