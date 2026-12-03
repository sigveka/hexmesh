# 0170 — Validation needs a checkout: say so, on every platform, with a test

- **Status:** done
- **Decision:** [0054](../decisions/0054-validation-needs-a-checkout.md)
- **Depends on:** none.  Docs and tests only: not part of the 0.8.0
  API work, and not blocking the tag.
- **Blocks:** none.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  A user on Windows installed the wheel, ran
`python -m validation.volunteer list` and got `ModuleNotFoundError`.
Validation is repository tooling (decision 0054).  The docs must say so
before they show a validation command, and they must work on Windows.

**Do.**
1. **Find every validation command shown to people:** README, GUIDE,
   API.md, CONTRIBUTING, `validation/README.md`, the case READMEs,
   `VOLUNTEERS.md` (generated: edit its generator in
   `validation/volunteer.py` and the cards), the gallery's Validation
   page and its generator, and the printed hints in `volunteer.py`
   (`PROG`, "next: …" lines).  Record the count in *Agent notes*.
2. **README *Install*:** the three setups of decision 0054, rule 1, as
   short subsections or one table: *use*, *run validation or volunteer*
   (clone a tag, venv, `pip install -e .`, run from the clone's root),
   *develop* (link to CONTRIBUTING).  The platform table's validation
   rows say "from a source checkout".
3. **validation/README.md and VOLUNTEERS.md:** the checkout requirement
   in the first lines, before any command, saying that a `pip install`
   of the wheel is not enough and why (drivers and data live in the
   repository; the mesh check needs the tag's code).
4. **Windows forms** (rule 3).  Give each page one short note, not
   duplicated command blocks: `python`/`py` for `python3`, the venv's
   `.\.venv\Scripts\Activate.ps1`, and `python -m validation.volunteer
   run run/` in place of `bash run/job.sh`.  Check `job.sh`'s hint lines
   in `volunteer.py` too: on Windows, `prepare` should print the
   `run` form.  Check whether `export HEXMESH_OPENFOAM=…` needs a
   PowerShell form (`$env:HEXMESH_OPENFOAM = "…"`).  Anything else
   found that doesn't work on Windows: a note under *Agent notes*,
   and in `docs/integrations/platforms.md` if it is tool behaviour.
5. **Tests** (rule 5), in `tests/test_install.py` (slow, opt-in):
   - **the boundary:** from the installed wheel, with the working
     directory outside the repository, `python -c "import validation"`
     fails, and the wheel holds no `validation/` (the wheel content test
     may already cover the second; extend it if not);
   - **the documented checkout workflow:** from a copy of the checkout
     (or a `git worktree` at HEAD) in `tmp_path`, `pip install -e .`
     into a fresh venv with the system's site packages, then
     `python -m validation.volunteer list` from the copy's root succeeds
     and names the cards' cases.  Run it with the venv's interpreter,
     never `sys.executable`, so the repository's own path can't leak in.
   - A fast test that the README's validation rows and every page from
     step 1 mention the checkout before their first `validation.`
     command (a text check, like the existing README tests).
6. CHANGELOG: an *Unreleased* (or 0.8.0, if not yet tagged) *Docs* line.

**Accept.**
- Every page from step 1 states the checkout requirement before its
  first validation command; the text test passes.
- The Windows note on each validation and volunteer page; `prepare`'s
  hint correct on Windows.
- The two slow tests pass locally, and on the Windows CI job if the slow
  tests run there (say if they don't).
- `validation/` stays out of the wheel; no new public name in `hexmesh`.

**Out of scope.**  Moving any of `validation/` into the package (decision
0054); a console command for volunteers.

## Agent notes

- **Step 2 done by the design session (2026-11-17, the user's request):**
  README *Install* has three subsections (*Use hexmesh*, *Validate or
  volunteer*, *Develop*), each with what you get, what you don't, and a
  check command, plus *Platforms*.  Both checks were run on Linux:
  `python3 -m hexmesh.examples.fittings.equal_tee` (about 7 s) and the
  coarse Poiseuille level in Docker with `--json check.json` (15 s,
  e(Δp) circle +0.451 %).  It also names the Windows `prepare` crash as a
  known issue, with WSL 2 as the way round.  Update that paragraph when
  the crash is fixed.  Steps 3–6 remain.  Step 5's text test can use
  the README's validation subsection as its first case.
- **The crash was fixed by task 0173** (2026-11-18, gmsh's `PATH` on
  Windows).  The README's paragraph now says it was fixed in 0.8.0, and
  the Platforms row says native Windows works.
- **Added to step 4 (the design session, 2026-11-18), from 0173's
  follow-ups:**
  - **1 (OneDrive):** VOLUNTEERS.md and validation/README.md say to use a
    `--dir` outside OneDrive.  The README already does.  A retry in
    `setup_level` isn't needed.
  - **3 (`prepare`'s "next:" line):** quote the path.  On Windows, print
    the `python -m validation.volunteer run <dir>` form, not `bash …job.sh`.
    This is the hint step 4 already asks for.
  - **4 (sleep):** a note on those pages to keep the machine awake.
    Holding the system awake from `volunteer run` is not in scope.

- **Step 1 (the coding session, 2026-12-03):** 22 pages people read show
  a validation command, 117 mentions in all.  The pages: README.md (9),
  API.md (1, a maintainer's line after "from a checkout"),
  `docs/guide/cli.md` (1, "in a checkout"), validation/README.md (25),
  VOLUNTEERS.md (12), the 14 case READMEs (3–8 each) and the 3 export
  checks (3–5).  GUIDE.md is now `docs/guide/`, and has no other
  command.  CONTRIBUTING and the gallery pages have none.  The package's
  own mentions (`hexmesh/agent`) already say "in a checkout".  At HEAD
  (2d691e6), 18 of the 22 failed the new text test: validation/README.md,
  the 14 case READMEs and the 3 export checks.
- **Already done before this session:** README *Install* (step 2, with the
  Windows bullets and `$env:HEXMESH_OPENFOAM`); VOLUNTEERS.md's PowerShell
  blocks, Activate.ps1 and OneDrive notes (task 0173's follow-ups); and
  `prepare` printing the `run` form on Windows (`volunteer.py`, `os.name
  == "nt"`).  `validation/cli.py` already prints `py -m validation` on
  Windows.
- **Case READMEs through the sheet:** the 14 case READMEs open with the
  generated sheet (task 0199), so one "**Run it** from a clone…" line in
  `validation/tools/sheet.py`'s `markdown()` puts the requirement before
  each page's first command.  The export checks have no sheet, so they
  got one hand-written line each.
- **`PROG` in `volunteer.py`** now says `python` on Windows, as `_here()`
  did: its error hints and `list`/`info` output.  VOLUNTEERS.md doesn't
  use it, so the generated file doesn't depend on the platform.  The
  "the validation command is now …" note follows it.
- **`export HEXMESH_OPENFOAM`** needs a PowerShell form: added to
  validation/README.md's Windows item (the README had it).  VOLUNTEERS.md
  uses `--runner`, which needs none.
- **The slow tests don't run in CI** (`tests.yml` never selects `-m
  slow`), so not on the Windows job either.  They ran here (Linux): 8
  passed in 61 s.  The checkout test installs with `--no-index --no-deps
  --no-build-isolation`, so it needs no network.  `validation` is a
  namespace package (no `__init__.py`), so the test checks
  `validation.__path__`, not `__file__`.

## Questions for design

## Outcome

- **Files:** validation/README.md (the requirement and why, before the
  first command; a clone in *What you need*; item 5, Windows);
  `validation/volunteer.py` (VOLUNTEERS.md's checkout paragraph and sleep
  bullet; `PROG` per platform); `validation/tools/sheet.py` (the "Run it"
  line), with the 14 case READMEs and validation/VOLUNTEERS.md
  regenerated; the 3 export-check READMEs; `tests/project/test_docs_checkout.py`
  (new, fast: 26 passed, 16 pages skipped as having no command);
  `tests/project/test_install.py` (two slow tests, and the copy and venv
  helpers shared with the existing fixtures); CHANGELOG.
- **Tests:** `tests/validation_suite`, the docs, gallery and README
  tests: 597 passed, 16 skipped.  `-m slow tests/project/test_install.py`:
  8 passed.
- **Surprise:** regenerating the sheets also refreshed the tee's sheet
  for task 0191's new mesh image.  That fixes a sheet test failing at
  2d691e6 (see 0191's Outcome).
- **Caught by CI's Windows jobs (fbb8685, run 47222476291):** two tests
  hard-coded `python3` in the volunteer CLI's output, which `PROG` now
  gives as `python` on Windows (`test_list_and_info_fit_a_terminal`,
  `test_the_old_volunteer_names_say_the_new_command`).  They now compare
  with `vol.PROG` and `cli.PROG`.  The redirect note now names the front
  door as `cli.PROG` does (`py -m validation` on Windows), not `python -m
  validation`.
- **Follow-up, proposed:** none.
