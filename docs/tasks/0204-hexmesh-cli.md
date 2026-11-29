# 0204 — The `hexmesh` command for people: a start-here screen, real help, `doctor`, `study`, `check`; Markdown by default, `--json` for agents

- **Status:** ready
- **Decision:** [0061](../decisions/0061-cli-ergonomics.md);
  [0040](../decisions/0040-user-agents-network-design-and-resolution.md) (the envelope, unchanged under
  `--json`)
- **Depends on:** none.  Share the output module with 0203 if it lands
  first.
- **Blocks:** 1.0.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  The user (2026-11-29): "the tool right now feels clunky".
`hexmesh --help` shows nine bare command names under an internal
sentence, and every command prints JSON.

**Do.**
1. **The start-here screen** (`hexmesh` with no arguments):
   - what hexmesh does, in two lines;
   - the three commands a first user runs, with an example network
     shipped in the package: `estimate`, `preview`, `build`;
   - the docs link.
2. **Help:** every command gets a one-line purpose, its arguments in
   plain words, and one or two examples.  Remove the task and decision
   numbers from the help text.  The parser's descriptions also feed the
   manifest (decision 0040), so check the manifest stays correct.
3. **Markdown output by default** for every command, through 0203's
   output module (Markdown; colour only on a terminal; progress on
   stderr; a **Next:** block):
   - `estimate`: a table of cells per fitting and the total.  Next:
     `preview`, `build`;
   - `check` (and `validate`): the issues as a list, each with its code
     and fix.  Next: fix, `check` again, or `build`;
   - `build`: what was written, cells, quality summary.  Next: open it,
     or the solver it's for;
   - `describe`, `advise`, `preview` and the rest: readable tables.
   `manifest` and `schema` stay JSON: they are for agents.
4. **`--json`** on every command gives today's envelope exactly.  So does
   `HEXMESH_OUTPUT=json`.  The manifest's `invocation` says so.  Every
   existing CLI test gets `--json` and still passes unchanged.
5. **`hexmesh doctor`:** gmsh importable and its version against the
   supported range; the optional extras (study, the solvers' tools);
   writable temp space.  Each problem has its fix.
6. **`hexmesh study …`** with `run`, `status` and `export`, as
   `hexmesh-study` today.  `hexmesh-study` stays as an alias that warns
   once (decision 0042 rule 2).
7. **`hexmesh check`** is the name for today's `validate`.  `validate`
   stays as an alias, without a warning in 1.x: agents use it.  Both
   helps say: "For the validation cases, see `python3 -m validation`
   in a checkout."
8. **Errors:** a one-line cause, the fix, and the command to run.  The
   traceback only with `--debug`.  Error codes (`CODES`) shown as now.
9. **Tests:** Markdown snapshots per command; the JSON unchanged; the
   aliases; `doctor`'s checks with gmsh missing (mocked).
10. **Docs:** README *Use hexmesh*, GUIDE, API.md's CLI section;
    CHANGELOG with **Breaking:** "the CLI prints Markdown for people by
    default; pass `--json` (or `HEXMESH_OUTPUT=json`) for the envelope".
    A note for agent users in the manifest's `conventions`.
11. **A newcomer pass,** as in 0203: from `pip install` to a built mesh by
    following the screens only.  Transcript in *Agent notes*.

**Accept.**
- `hexmesh` and `hexmesh --help` read as a manual.
- Every command has Markdown and `--json` output, under test.
- The aliases work.
- The newcomer pass succeeds.
- The CHANGELOG marks the default change as breaking.

## Agent notes

## Questions for design

## Outcome
