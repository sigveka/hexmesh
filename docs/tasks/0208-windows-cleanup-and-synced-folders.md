# 0208 — Volunteer runs on Windows: a failed clean-up mustn't stop a run, and `doctor` warns about synced folders

- **Status:** done (2026-11-29; pushed, `main` promoted to babe7aa and
  tagged `volunteer-3`; follow-up a5229a9 runs the read-only test on
  Windows, not pushed yet)
- **Decision:** [0044](../decisions/0044-volunteer-runs.md);
  [0061](../decisions/0061-cli-ergonomics.md) (`doctor`)
- **Depends on:** none.
- **Blocks:** none.  Before 1.0 (Windows is first-class, decision 0061).

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  The user's Windows run of the bend's level 3 (2026-11-29, tag
`volunteer-bend-2`) stopped after its first chunk on the level mesh:
`PermissionError: [WinError 5] Access is denied` in `shutil.rmtree`.
The failing operation was `os.rmdir` on
`level/transient/<old time>/uniform/functionObjects`.
- `transient_run` deletes the chunks' older time directories right after
  pimpleFoam returns, as disk housekeeping.
- The run directory was inside a OneDrive-synced folder.  OneDrive (and
  Defender, and Docker Desktop's file sharing just after a container
  exits) can hold a handle on new files and folders for a while.  On
  Windows a held handle makes the delete fail.  Read-only attributes do
  the same, and `rmtree` doesn't clear them.
- The crash came before the chunk was recorded in `chunks.json`, so that
  chunk's wall time is lost from the record.  The next run retries the
  same delete after its next chunk, and fails the same way while the
  cause persists.

**Do.**
1. **Housekeeping never stops a run.**  One helper (`validation/tools`)
   for every driver's directory clean-up:
   - on Windows, `onexc` clears the read-only attribute and retries;
   - it retries a few times with a short back-off (handles held for
     seconds);
   - if it still fails, it warns once, naming the folder and the likely
     cause (a synced folder, an antivirus scan), and the run goes on.
     The next chunk retries the leftovers.
2. **Record before tidying:** each chunk's record (`chunks.json`) is
   written before the clean-up, in every resumable driver.
3. **`doctor`, and `run` at its start, warn when the work directory is
   inside a synced folder:**
   - detect OneDrive (`OneDrive`, `OneDriveCommercial` and
     `OneDriveConsumer` environment variables; a path under them),
     Dropbox, iCloud Drive and Google Drive by their usual roots;
   - the message: it slows the run, uploads gigabytes, and can lock
     files; use a folder such as `C:\hexmesh-runs\` (shown as an
     example, not a path from any machine);
   - not an error: a warning with the fix.
4. **Moving a run directory:** check that a prepared or partly run level
   can be moved to another folder and resumed with the same command
   (no absolute paths in its state files).  If it can't, make it so, or
   say how in the page.  The volunteer page gets one line: "Keep run
   folders outside OneDrive, Dropbox or iCloud."
5. **Tests:** a clean-up that fails twice then succeeds; one that keeps
   failing warns and continues; the synced-folder detection with mocked
   environment variables; a moved run directory resumes.
6. **The page and the cards** (VOLUNTEERS, generated): the synced-folder
   line in the walkthrough's first step.  CHANGELOG (Fixed).

**Accept.**
- No clean-up failure stops a run, under test on every platform CI has.
- `doctor` warns for a synced work folder.
- A run directory can be moved and resumed.

## Agent notes

- **2026-11-29, the user:** 0208 before 0205's tightening.  **Design:**
  `volunteer-3` waits for 0208, so that Windows volunteers don't clone
  the crash.  The first commit (`18003c6`) set `TAG_READY = False`
  again.  4c452b9 (0207) isn't promoted on its own: its page named the
  tag as existing.
- **Step 1, the helper** (`validation/tools/housekeeping.py`).  Two
  functions, because not every deletion is housekeeping:
  - **`tidy`** (warn and go on) for folders the run no longer needs:
    - the bend's older time directories, `source` and per-level work;
    - the tee's chunk times (`_tidy_times`) and the steady case once
      copied;
    - the helical older times and mapped source (was `ignore_errors`,
      which hid the failure);
    - Womersley's, the stenosis's and the pulsatile stenosis's older
      times and boundary-data times;
    - `collect --delete`.
  - **`remove`** (retry, then stop with the cause) for fresh starts,
    where leftovers would change the run.  `rmtree(case)` before
    writing a case, in the bend, helical and Poiseuille drivers (the
    volunteer levels).  Poiseuille's earlier-attempt times too: a
    leftover time would change where simpleFoam starts.  The other
    drivers' fresh starts are unchanged.
  - Both clear read-only attributes (on POSIX also the folder's write
    bit) and retry five times with a doubling 0.5 s back-off, 7.5 s in
    all.  `onexc` on Python 3.12 and later, `onerror` on 3.11.  `tidy`
    warns once per folder.
- **Step 2, record before tidying:**
  - the bend's `transient_run` now writes `chunks.json` before deleting
    old times;
  - the tee's `_ta_chunk` deleted inside the chunk, before the caller
    wrote `history.json`, and now tidies after it;
  - Womersley keeps no per-period record on disk, so there is nothing
    to reorder;
  - the helical and stenosis drivers tidy before or between solver runs,
    with no chunk record in between.
- **Step 3, synced folders:** `synced_folder()` checks the `OneDrive`,
  `OneDriveCommercial` and `OneDriveConsumer` variables, and under the
  home folder `Dropbox`, `Google Drive`, `My Drive`, `iCloudDrive`,
  `Library/Mobile Documents` and `Library/CloudStorage`.  `doctor` has a
  "run folder" row (a warning, not required), and `run` warns at its
  start about the folder it will use.
- **Step 4, moving:**
  - the run state (`volunteer-run.json`) holds no path;
  - the drivers compute every path from the run folder at run time;
  - only `job.sh` names the folder, in its `run` line and its Slurm
    output line.  `run` now rewrites it when it names another folder.
  - Measured with Docker: the try-out prepared in one folder, moved,
    then `python3 -m validation run poiseuille --dir <new>` skipped
    prepare ("done before"), said the folder was moved, and ended
    **accepted** (format-2 mesh match).  `job.sh` then named only the
    new folder.
  - A move in the middle of a run is covered by the stub-driver test
    only.  The drivers hold no absolute paths in their records (the
    helical `mapFields` path is computed per run).
- **Tests:** `tests/test_housekeeping.py` (5):
  - two failures, then success;
  - a delete that keeps failing warns once and goes on;
  - a fresh start that can't clear raises, naming the cause;
  - a read-only tree is removed (POSIX);
  - synced-folder roots, with mocked variables.

  `test_volunteer`: a moved run folder resumes and its job names it;
  `doctor` warns for a synced folder.
- **Tests run** (targeted, beside level 2): the volunteer,
  validation-command and link tests, `test_housekeeping`, and the
  driver tests (`test_bend_history`, `test_validation`,
  `test_validation_drivers_import`, `test_local_check`): 170 passed and
  6 skipped.
- `docs/integrations/platforms.md` records the WinError 5 behaviour.

## Questions for design

## Outcome

- **Files:**
  - `validation/tools/housekeeping.py` (new);
  - the drivers `turbulent_bend`, `junction_loss`, `helical_pipe`,
    `poiseuille`, `womersley`, `stenosis` and `stenosis_pulsatile`;
  - `validation/volunteer.py` (`housekeeping()`, `_job_here`, `collect
    --delete`, the page lines, `TAG_READY`);
  - `validation/cli.py` (`doctor`'s row, `run`'s warning);
  - `validation/VOLUNTEERS.md`;
  - `tests/test_housekeeping.py`, `tests/test_volunteer.py`;
  - `docs/integrations/platforms.md`;
  - `CHANGELOG.md` (Fixed).
- **Tests:** 170 passed, 6 skipped (targeted).
- **Surprise:** the tee's driver had the same order problem as the bend
  (deleting inside the chunk, before the record).
- **Follow-ups:**
  - the tag: `TAG_READY = True` in the commit to tag, after this is
    promoted, with the user's OK;
  - for the user's stopped bend run: move it out of OneDrive and rerun.
    On `volunteer-bend-2` the old code still deletes as before, so the
    move is what helps there; from `volunteer-3` the run warns and goes
    on.  (2026-11-29: the second failure was outside OneDrive, so it wasn't
    the only cause; the design session told the user to resume on
    `volunteer-3`.  A level prepared on bend-2 resumes there: the case
    files and state keys are identical between the tags, and the
    contribution stays stamped with bend-2's commit and a format-1
    mesh record);
  - **collect should record the code that ran the last chunk** (design
    session, 2026-11-29).  Today `environment` is prepare's stamp
    (`run.environment_from = "prepare"`), so a level resumed under a
    newer tag doesn't say so.  Add something like
    `run.code_at_collect` = the hexmesh commit (and tag, if any) at
    collect, beside `environment_from`, with the schema and a test.  A
    follow-up on `main`; not a reason to re-tag.
