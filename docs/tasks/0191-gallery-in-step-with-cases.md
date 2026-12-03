# 0191 — The gallery in step with the cases: regenerate, fix the printed path, and a test that catches drift

- **Status:** done
- **Decision:** none needed (keeps decision 0057 rule 4's tables true)
- **Depends on:** 0178 (done).
- **Blocks:** none.  Worth doing before 1.0: the gallery is the public
  face of validation.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  Task 0178 found the gallery behind the cases.
`docs/gallery/VALIDATION.md` counts 13 cases and 1 export check, but
there are 14 and 3.  `build.py --validation <case>` prints FEniCSx's old
path, though it writes the right file.  Nothing tests that the gallery
matches `validation/`, so it drifted silently, as the agent file did
before its stale test.

**Do.**
1. **Regenerate** the gallery's pages with `docs/gallery/build.py`.
   Pass whatever flags keep renders that haven't changed (say which).
   Check the landing page's counts, VALIDATION's two tables, and
   FEATURES' *Validated by*.
2. **The printed path:** `build.py` prints the path it writes, through
   `validation/tools/cases.py`, for both kinds.
3. **A stale test, cheap** (no meshing, no renders):
   - the case and export-check names and statuses, as the gallery
     pages state them, match `validation/*/case.json` and
     `validation/exports/*/case.json`;
   - so do the counts on the landing page.
   If `build.py` can produce the text without renders, compare against
   that.  Otherwise parse the pages.  It must fail on today's stale
   pages, so show that before regenerating.
4. **The local check:** if regeneration is cheap enough, add "gallery
   current" to `tools/local_check.py`; otherwise only the test.
5. CHANGELOG *Unreleased* (Docs): one line.

**Accept.**
- The pages match the cases.
- The test fails on the stale pages and passes on the new ones.
- The printed path is right.

**Out of scope.**  Redesigning the gallery.

## Agent notes

- **Step 1, flags (2026-12-03):** `--validation su2_poiseuille
  code_saturne_poiseuille junction_loss --jobs 3` (5.5 min, the tee's
  526 336 cells most of it): the three cases with `meshes()` and no
  images.  Then `--markdown-only` for the pages and README.md's blocks.
  No example re-run: every render kept.  The page drift was larger than
  the counts: every *Parameters*/*Fittings* link in FEATURES and
  APPLICATIONS pointed at API.md's untyped anchors, which task 0214's
  typed signatures had changed; and README.md's validation table still
  listed the turbulent bend as planned, without the two newer export
  checks.
- **Step 3, what is compared:** the facts, not whole pages.  A whole-page
  comparison would also fail on each planned task's status line and on a
  rerun's last-run date.  The design session changes those often, so CI
  would fail on its commits.  Compared: the Validation page's cases
  (heading and **Status:**) and export rows, the landing page's counts
  and per-status counts, and README.md's validation rows (added: the same
  drift, more visible), each against `case.json`.  Another test checks
  that the parsers find every case in generated text, so a parser that
  matches nothing cannot pass.  `build.py` gained `markdown_pages()` (the
  pages' text without writing) and `saved_metrics()` for this.
- **Shown failing on the stale pages:** `stale()` on `git show HEAD:` of
  GALLERY.md, VALIDATION.md and README.md (6f2cb44) reports: the bend
  and the SU2 and code_saturne checks missing from VALIDATION.md, counts
  13 ≠ 14 and 1 ≠ 3, the per-status counts, and three README rows
  missing.
- **Step 4:** only the test.  `--markdown-only` takes 3 s, but the test
  runs in CI, and the local check holds only what CI doesn't run
  (decision 0055).
- **Found on the way:** `update_readme` appended a new Mesh block to a
  README without a "## Case" section straight after its last paragraph
  line.  Now a blank line apart, one newline at the end.

## Questions for design

## Outcome

- **Files:** `docs/gallery/build.py` (`markdown_pages`, `saved_metrics`,
  the printed path through `cases.rel`, the Mesh block's placement);
  `tests/project/test_gallery.py` (new, 3 tests, about 8 s); regenerated
  `docs/GALLERY.md`, `docs/gallery/{FEATURES,APPLICATIONS,VALIDATION}.md`,
  `docs/gallery/metrics.json` (validation entries for the three cases),
  README.md's validation block; Mesh sections and images (about 450 kB
  in all) in `validation/junction_loss/`, `validation/exports/su2/`,
  `validation/exports/code_saturne/`; CHANGELOG.
- **Tests:** `tests/project/test_gallery.py`,
  `tests/validation_suite/test_validation_meta.py`,
  `tests/project/test_readme.py`: 178 passed.
- **Measurements:** the tee's mesh at k = 2: 526 336 cells, min SICN 0.028,
  min SJ 0.398 (in the Tee), max aspect 103.6; the Poiseuille k = 1 pipe
  (SU2, code_saturne): 5 184 cells, min SICN 0.192.
- **Missed, fixed in task 0170's commit:** the tee's new mesh image
  changed its case sheet (the sheet shows `img/<first>.png`), and
  `tests/validation_suite/test_validation_sheet.py` was not among the
  tests run here, so `test_every_case_readme_holds_its_current_sheet[junction_loss]`
  fails at 2d691e6 (checked in a worktree).  The rule: after
  `build.py --validation`, regenerate the sheets
  (`python3 -m validation.tools.sheet`) and run the validation suite.
- **Follow-up, proposed:** the example renders and metrics are from the
  last full build, 2026-11-19 at 3bf6edf with uncommitted changes (the
  pages' footer says so).  A full `build.py` run (not needed here) would
  refresh them.
