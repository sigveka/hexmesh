# 0206 — The volunteer page teaches only the front door: one shared tag for every open level

- **Status:** done (2026-11-29: `main` promoted to babe7aa, CI run
  46275572608 green on all 7 jobs, and the annotated tag `volunteer-3`
  pushed on it)
- **Decision:** [0061](../decisions/0061-cli-ergonomics.md) (one story;
  `python3 -m validation`); [0044](../decisions/0044-volunteer-runs.md)
- **Depends on:** 0203 promoted to `main`.
- **Blocks:** none.  Before 1.0, with 0203.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  The user (2026-11-29): "volunteer page should only teach new
commands".  The page still teaches the `volunteer-bend-2` tag's commands,
because that tag predates `python3 -m validation` (0203's Agent notes).

**The tag:** one shared tag for every level open to volunteers,
**`volunteer-3`**, unless the user names another before it is pushed.
Per-case tags only made sense with per-case commands.

**Do.**
1. **The page and the cards** name `volunteer-3` and teach only the front
   door:
   - `git clone --branch volunteer-3 …`;
   - `python3 -m validation doctor`;
   - `list --open`;
   - `run <case> --level L --contribute`;
   - `check <file>`.
   In POSIX and PowerShell forms.  No `validation.volunteer` commands
   remain on the page, in the cards or in the README; the alias stays in
   the code for the old tags.
2. **Older tags:** one line under the table: "Started from an older tag
   (`volunteer-bend-2`, `volunteer-helical-*`)?  Its own instructions
   still work, and `check` accepts its contributions."  Test that `check`
   accepts a contribution made from each older tag's format.
3. **A newcomer pass** from the page alone, in a fresh clone of the
   commit to be tagged: through `doctor`, `list --open` and `run
   --contribute` on the cheapest open level, or the Poiseuille try-out
   if that is quicker, to a `check` that passes.  Transcript in *Agent
   notes*.
4. **Push, then CI, then promote.  Then the tag** `volunteer-3` on that
   `main` commit, annotated like the others.  The user's OK for the push
   is needed as usual.  The tag was asked for by the user (2026-11-29)
   on this condition; confirm its name with the user when asking for the
   push.

**Accept.**
- The page, cards and README teach only `python3 -m validation`.
- Old tags' contributions are still accepted, under test.
- The newcomer pass is recorded.
- `volunteer-3` is on a promoted commit.

## Agent notes

- **2026-11-29, the user:** "new shared tag", so 0206 goes before 0205's
  tightening.  The tag's name is confirmed with the user when the push is
  asked for, as step 4 says.
- **Step 1, the page** (`validation/volunteer.py`, `render`):
  - one intro;
  - the open-levels table, naming the tag, with the older-tags line;
  - a 6-step walkthrough: get the code, `doctor`, the try-out (`run
    poiseuille`), `list --open`, `run … --contribute --name --machine`,
    then send and `check`;
  - *Before you start* (runners, `--np`, a cluster job, resuming);
  - each case's cards, with a `run` line per level.
  - POSIX and PowerShell blocks throughout; no `validation.volunteer`
    command remains on the page, in the cards or in the README.  The old
    tool's own `list`/`info` output is unchanged except its clone line,
    which follows the card (`volunteer-3`), where the old commands also
    work.
  - The walkthrough's anchor is now `#step-by-step`.  README and
    `validation/README.md` link it.
- **The cards:** all three name `volunteer-3`.  Their note says "as in
  step 1".  The try-out's wall-time `how` gives the single command's
  26-30 s, keeping the 2026-11-22 per-stage times.
- **Step 2, older tags:**
  - `check` doesn't read the tag: it meshes the level with the code at
    hand and compares the fingerprint.  So "still accepted" has two
    parts, format and mesh.
  - **Format:** `test_a_contribution_from_an_older_tag_is_accepted` has
    one contribution per tag, in that tag's format:
    - `volunteer-helical-2`: the names before 0166, no `environment_from`;
    - `volunteer-bend-2`: today's format.
    Each passes the schema and `check`.  The schema only gained an
    optional field since `volunteer-helical-2`, and none since
    `volunteer-bend-2`.
  - **Mesh, measured:**
    - `volunteer-bend-2`: the try-out meshed with that tag's code (a
      worktree) gives `4b56a2adc48539d6…`, the same as `f720936`'s and
      `5d85478`'s.  The meshing code changed since only in hint strings
      and an import guard.
    - `volunteer-helical-2`: the level `re3000_n24` meshed on Linux
      with that tag's code (a worktree) and with `5d85478`'s gives the
      same `0a420c64bffbae7d…` (gmsh 4.15.2; 887 s each, one core).  The
      code hasn't drifted, so a Linux contribution from that tag passes
      today's `check`.
    - **But** the merged contribution's fingerprint is `09deb19d…`.  It
      was meshed and checked on the Windows laptop (task 0173,
      `c7a64b9+local`, gmsh 4.15.2).  So that level's fingerprint
      differed between that Windows run and Linux.  The cause isn't
      separable from here: the platform (gmsh's Windows build, libm), or
      the laptop tree's local edits.  See *Outcome*, follow-ups.
- **Step 3, the newcomer pass** (a fresh `git clone` of `f720936` in the
  scratchpad, `volunteer-3` not existing yet; then the same clone moved
  to `5d85478`).  It found two faults, both fixed in `5d85478`:
  - `pip install -e .` doesn't bring `jsonschema`, so `run` stopped at
    `[4/4] check` with `ModuleNotFoundError` and `check` failed.  `doctor`
    had flagged it, with the fix.  The page and the README now install
    `pip install -e . jsonschema`.  This was also true of the old page,
    so the Windows try-out (0176) would have hit it.
  - The page still offered the helical level, contributed 2026-11-18;
    `list --open` didn't.  The page now uses the same rule (a level in
    `results.json` isn't offered again), under test
    (`test_the_page_offers_the_levels_list_open_does`).

  Transcript at `5d85478` (paths shortened):

  ```text
  $ python3 -m validation doctor
  | jsonschema      | ok     | found |
  | OpenFOAM runner | ok     | OpenFOAM on PATH (`/usr/bin/gmshToFoam`) is OpenFOAM v1912, but the cases need v2406: `run` uses Docker |
  | Docker          | ok     | running (server 29.1.3) |
  | OpenFOAM image  | ok     | `opencfd/openfoam-default:2406` present |
  $ python3 -m validation run poiseuille
  poiseuille try_np2: about 3 min on 2 cores (the card's); in <scratch>/hexmesh/runs/poiseuille-try_np2
  [1/4] prepare: mesh, OpenFOAM case, job script
  runner 'path' has no OpenFOAM; this needs OpenFOAM v2406; using docker:opencfd/openfoam-default:2406
  mesh sha256 4b56a2adc48539d6c38c1dafc04e75a2247ae9d0079769f4852f92f418478bfc
  [2/4] run: the solver (rerun the same command to continue if stopped)
  [3/4] collect: the contribution file
  [4/4] check: as the maintainers will
  ## poiseuille try_np2: accepted
  - mesh hash matches (4b56a2adc48539d6…)
  - dp 8.036058237403601e-05 vs the card's reference 8.036058237403601e-05: +0.00e+00 (tolerance 1e-05)
  - a try-out: no pass/fail limits, nothing is stored
  $ python3 -m validation list --open
  | poiseuille     | try_np2 (try-out)  | 2 | 3 min    | … |
  | turbulent_bend | transient_fixed_k3 | 4 | ~150.0 h | … |
  $ python3 -m validation check poiseuille-try_np2.contrib.json
  ## poiseuille-try_np2.contrib.json: accepted
  ```

  The clone was deleted afterwards.
- **Tests** (targeted, alongside 0186's level 2): `test_volunteer`,
  `test_validation_cli` and `test_readme`, 101 passed, then 2 more
  (the open-levels and page tests).

- **2026-11-29, the tag is held** (design, after follow-up 1): it goes on
  the promoted commit that carries task 0207's format-2 fingerprint.
  Until then the page says the tag is being prepared, and to clone
  `main` with the same commands (`TAG_READY = False` in
  `validation/volunteer.py`; set it to True in the commit that tags).
  The user OK'd the push of this line ("push when ready").

## Questions for design

## Outcome

(Steps 1-3; step 4 waits for the user's OK.)

- **Files:** `validation/volunteer.py` (`render`, `_open_section`,
  `_try_section`, `_open_levels`, `OLD_TAGS`); `validation/VOLUNTEERS.md`
  (regenerated); the three `volunteer.json` cards; `README.md`;
  `validation/README.md`; `CHANGELOG.md`; `tests/test_volunteer.py`
  (2 older-tag cases, the page test, the open-levels test; 3 tests
  updated for the new wording).
- **Commits:** `f720936` (the page, cards, older tags) and `5d85478` (the
  newcomer pass's two fixes), plus this note.
- **Tests:** `test_volunteer`, `test_validation_cli` and `test_readme`,
  102 passed (an earlier "103" here double-counted the open-levels test).
- **Measured:**
  - the try-out's fingerprint is identical with `volunteer-bend-2`'s
    code and today's;
  - the helical level's is identical with `volunteer-helical-2`'s code
    and today's, on Linux;
  - the newcomer pass reached **accepted** in 26-30 s.
- **Surprises:**
  - `pip install -e .` never installed `jsonschema`, which `check`
    needs: the old page had the same gap;
  - the page offered a level already contributed;
  - the merged helical contribution's fingerprint (Windows) isn't
    Linux's.
- **Proposed follow-ups (for design):**
  1. **Is the mesh fingerprint the same across platforms?**  The helical
     level gave `09deb19d…` on the Windows laptop and `0a420c64…` on
     Linux, with the same gmsh version.  If Windows differs, a Windows
     volunteer's contribution fails the maintainers' Linux `check` with
     "not the same mesh".  That includes `transient_fixed_k3`, the one
     open level.  The cheap test: the try-out's fingerprint on Windows,
     which would be `4b56a2adc48539d6…` if the platform doesn't matter
     (the user's Windows try-out, 0176, can report it: `check` prints
     it).  If it does differ, options are a coarser rounding in
     `HASH_METHOD`, or comparing with a tolerance.
  2. A `validation` extra (`pip install -e ".[validation]"`) instead of
     naming `jsonschema` on the page; or `check` without jsonschema.
