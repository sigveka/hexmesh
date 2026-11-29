# 0203 — The validation command: one front door, `doctor`, `list`, `show`, Markdown output, a next step after each command

- **Status:** done (2026-11-29)
- **Decision:** [0061](../decisions/0061-cli-ergonomics.md);
  [0060](../decisions/0060-validation-readable-and-solver-neutral.md)
- **Depends on:** none for `doctor`, `list`, `show` and the aliases.
  `run`'s form is built in 0198, and `bundle`/`compare` in 0200, to this
  task's conventions.
- **Blocks:** 1.0.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  The user (2026-11-29): "really easy to get started with and
use", "each command is clear and invites you to do the next step", output
that "looks good for humans to read", in Markdown "such that it could be
put into an editor or pasted in an email".

**Do.**
1. **`validation/__main__.py`:** the front door of decision 0061.
   - No arguments shows a start-here screen.
   - The commands: `doctor`, `list [--open]`, `show <case>`, `check
     <file>`, `dev …`.  `run`, `bundle` and `compare` are hooked in as
     0198/0200 land; until then `run` calls today's volunteer path.
   - Help for each, with examples in POSIX and PowerShell form.
2. **A shared output module** (`validation/tools/out.py`, or in
   `hexmesh` if 0204 can share it):
   - Markdown: headings, pipe tables with aligned columns, code spans,
     lists;
   - colour and bold only when stdout is a terminal and `NO_COLOR` is
     unset;
   - progress on stderr;
   - a **Next:** block;
   - `--json` with the envelope.
   Snapshot tests for each command's Markdown, and the JSON against a
   schema.
3. **`doctor`**, each check with its fix:
   - Python version;
   - NumPy's major version (and whether it matches what pip gives);
   - gmsh importable, and its version;
   - the runner: Docker installed and running, the image present or
     pullable, or native OpenFOAM found;
   - free disk in the work directory against the cheapest level's need;
   - physical cores.
   Exit status 0 when ready.  The NumPy and Docker failures of the last
   weeks must each give a one-line fix.
4. **`list`:**
   - one row per case: name, verdict, levels with their state (run
     here, open to volunteers, contributed by whom), and the cheapest
     level's measured cost (or "estimated");
   - export checks in their own table;
   - `--open` lists the levels open to volunteers, cheapest first;
   - Next: `show` and `run` on the cheapest case.
5. **`show <case>`:** the sheet's content in Markdown, from the same
   generator as 0199: the question, verdict, gates, levels with state,
   cost and the command for each, and links to the README and RESULTS.
   Next: run its cheapest level; `--open` levels if any.
6. **The vocabulary** (decision 0061, one story):
   - "a level open to volunteers" everywhere: docs, cards, the help;
   - `VOLUNTEERS.md` generated as the help-wanted list.
7. **Aliases:** `python3 -m validation.volunteer …` keeps working,
   printing the new command once.  The volunteer tags' instructions stay
   valid.  `check` reads contributions from both.
8. **`dev`:** `docs`, `recheck`, `plots`, `summary` and `local-check`
   behind `python3 -m validation dev`.  The old module paths stay working.
9. **Docs:** README, GUIDE, `validation/README.md` and `VOLUNTEERS.md`
   teach only the front door.  The drivers' `run.py` flags are
   maintainers' tools.  CHANGELOG.
10. **A newcomer pass:** a fresh shell, no OpenFOAM.  Run `python3 -m
    validation`, then follow only the Next blocks to a finished
    Poiseuille run (with Docker) or to a clear `doctor` fix (without).
    Record the transcript in *Agent notes*.  Fix every step that needed
    knowledge the screen didn't give.

**Accept.**
- The newcomer pass reaches a verdict by following Next blocks only.
- Every command has Markdown and JSON output under test.
- `doctor` diagnoses missing Docker and NumPy 1.
- The old commands work as aliases.
- The docs teach one front door.

## Agent notes

- **2026-11-29:** started alongside the tee's level 2 (the user's
  instruction, via the design session).  Targeted test files only.
- **Where things are:**
  - `validation/cli.py` holds the commands, and `validation/__main__.py`
    is a thin wrapper, as `hexmesh.study` does it;
  - `validation/` stays a namespace package (`python3 -m` runs its
    `__main__` without an `__init__.py`);
  - the output is 0204's `hexmesh.agent.output` (step 2).
- **Refinements to the steps:**
  - **`show` reads the case's files directly:** `case.json`, the card
    and `results.json`.  0199's sheet generator doesn't exist yet;
    when it lands, `case_info` and `cmd_show` should take their content
    from it.
  - **A level's state** comes from `results.json` and the card:
    - *run here*: stored by the maintainers;
    - *contributed by …*: `environment.contributed` in the stored level;
    - *try-out*, or *open to volunteers*: offered on a card and not
      stored.
    Most cases have no card yet (0179), so they show "maintainers'
    driver" for every level, and `run` says so.
  - **`run` chains the volunteer tool's prepare, run, collect and check**
    (step 1: "until then `run` calls today's volunteer path").
    - Their own lines go to stderr as progress, with their `next:`
      hints cut: the front door gives the Next.
    - The run directory is `runs/<case>-<level>` (now in
      `.gitignore`, with `/*.contrib.json`).  It is deleted after a
      collect unless `--keep`.
    - Ctrl-C prints "Rerun the same command to continue".
  - **`run` and `doctor` check the OpenFOAM version.**  On this machine
    `gmshToFoam` on PATH isn't v2406.  `doctor` called the runner fine,
    and `run` failed at prepare.  Now `doctor` reports the found
    runner's version against the card's.  When it differs, `run`'s
    default uses Docker with the card's image if Docker runs (an
    explicit `--runner` is never replaced).
  - **The NumPy check** warns on NumPy 1: pip gives volunteers NumPy 2,
    so a run here may differ from theirs (task 0196).  It isn't required.
  - **The volunteer tags vs one front door** (step 9).  The tag
    `volunteer-bend-2` predates `python3 -m validation`.  So
    `VOLUNTEERS.md`'s step-by-step guide, which clones that tag, keeps
    the tag's commands.  The page is now titled *Help wanted: levels
    open to volunteers*, opens with the table of open levels cheapest
    first, and gives the front door's commands for a clone of `main`.
    Teaching only the front door there needs a new volunteer tag
    carrying it, which needs the user's OK (proposed below).
  - **The alias notice** prints for `list`, `info`, `check` and `docs`,
    which have new names.  `prepare`, `run` and `collect` print none:
    the job scripts call `run`, and a cluster workflow keeps them.
  - **The tests check Markdown content, not whole-text snapshots:**
    every case, level states, gates, Next blocks and errors.  `list`'s
    text changes with every stored level, so a snapshot would churn.
    The envelope's keys are tested for every command; there is no
    separate JSON Schema file.
- **The newcomer pass** (step 10), 2026-11-29, at the clone's root, in
  `env -i HOME PATH bash` (Docker running, the image present).
  Following only the Next blocks:

  ```
  $ python3 -m validation          → Next: doctor, list
  $ python3 -m validation doctor   → every required check ok (NumPy 1.26: warn,
                                     with the fix); the PATH OpenFOAM isn't v2406:
                                     "`run` uses Docker"; Next: run poiseuille
  $ python3 -m validation run poiseuille
    [1/4] prepare … using docker:opencfd/openfoam-default:2406
    [2/4] run … [3/4] collect … [4/4] check
    ## poiseuille try_np2: accepted (mesh hash matches; dp +0.00e+00 of the card's)
    Next: show poiseuille, list --open                    (about 30 s)
  $ python3 -m validation show poiseuille   → the sheet; Next: run poiseuille
  $ python3 -m validation list --open       → Next: the bend's open level with
                                              --contribute, then the try-out
  ```

  Fixed after the pass, in order of finding:
  - the run directory's parent wasn't created;
  - the found OpenFOAM's version wasn't checked;
  - the old `next:` hints reached the progress;
  - `list --open` sent you back to the try-out;
  - a crash printed a traceback (it now prints the error, and
    `--debug` gives the traceback).

  Without Docker, `doctor` gives "install Docker" or "start Docker
  Desktop … `sudo systemctl start docker`" (tested with mocks).

## Questions for design

## Outcome

**Done, 2026-11-29.**  The accept list:
- **The newcomer pass reached a verdict by Next blocks only.**
- **Markdown and the envelope for every command, under test.**
- **`doctor` diagnoses missing and stopped Docker, and NumPy 1.**
- **The old commands work:**
  - `python3 -m validation.volunteer …`, with the notice;
  - `check` reads the same contribution files;
  - the `validation.tools.*` module paths still work.
- **The docs teach one front door:** README *Run the validation
  cases*, `validation/README.md` (*Start here*, `dev` for the tools),
  `VOLUNTEERS.md` (the open levels and the front door for a clone of
  `main`).  The exception is the tag's step-by-step, as above.

**Files:**
- **new:**
  - `validation/cli.py`;
  - `validation/__main__.py`;
  - `tests/test_validation_cli.py` (23 tests).
- **changed:**
  - `validation/volunteer.py`: the alias notice, collect's `keep`, and
    `VOLUNTEERS.md`'s title, intro and open-levels table;
  - `validation/VOLUNTEERS.md` (regenerated);
  - README, `validation/README.md` and CHANGELOG;
  - `.gitignore`;
  - `tests/test_volunteer.py`: its stderr helper drops the notice.

**Tests** (targeted, alongside level 2):
- `test_validation_cli` 23 passed;
- `test_volunteer` 49 passed;
- `test_volunteer`, `test_validation_cli`, `test_readme`,
  `test_validation_meta` and `test_local_check`: 241 passed (before the
  helper fix, 2 failed on the notice line).

**Measured:** the try-out through `run`, from the clone's root, takes
26-30 s with the image present.

**Proposed follow-ups:**
- A new volunteer tag (the user's OK), so `VOLUNTEERS.md`'s
  step-by-step can teach `python3 -m validation run … --contribute`.
- 0199: `show` takes its content from the sheet generator.
- 0179: cards for every case, so more levels are runnable and `list`
  shows their costs.
- 0198: `run` takes the stage pipeline.
