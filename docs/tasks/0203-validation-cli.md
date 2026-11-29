# 0203 — The validation command: one front door, `doctor`, `list`, `show`, Markdown output, a next step after each command

- **Status:** ready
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

## Questions for design

## Outcome
