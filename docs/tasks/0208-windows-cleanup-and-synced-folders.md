# 0208 — Volunteer runs on Windows: a failed clean-up mustn't stop a run, and `doctor` warns about synced folders

- **Status:** ready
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

## Questions for design

## Outcome
