# 0204 — The `hexmesh` command for people: a start-here screen, real help, `doctor`, `study`, `check`; Markdown by default, `--json` for agents

- **Status:** done (2026-11-29)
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

- **2026-11-29, the order** (the user, via the design session: "Coding
  agent should start now").  Started alongside the tee's level 2 (0186).
  Targeted test files only, two workers at most; no full suite while
  level 2 is timing.
- **The shared output module is `hexmesh/agent/output.py`** (step 3,
  0203 step 2).  It lives in the package, so a checkout's
  `python3 -m validation` imports it from there.  It provides:
  - `Doc` with `h`, `p`, `bullets`, `table` (aligned pipe tables), `code_block`
    and `next`;
  - `use_color` (a terminal, no `NO_COLOR`, no `TERM=dumb`);
  - `json_mode` (`--json` or `HEXMESH_OUTPUT=json`);
  - `progress` (stderr) and `write` (UTF-8, `\n`).
  The envelope stays `cli._emit`; 0203 needs its own envelope keys.
- **Refinements to the steps:**
  - **`docs/API.md` doesn't exist** (step 10).  The CLI section went into
    the GUIDE instead, as *The `hexmesh` command* after *Quick start*.
    The GUIDE's study section now teaches `hexmesh study`.
  - **`advise --out table.json`** writes the resolution table, and
    **`apply --out`** writes the description.  The first newcomer try
    needed `--json > advice.json` and digging out `result.table`.  Both
    are new options; the JSON results are unchanged.
  - **`build` shows the mesh quality for people only:** the worst minSICN,
    its region and the bad elements, computed in the same gmsh session.
    The envelope's `result` stays as it was (step 4).
  - **`doctor`'s gmsh check imports gmsh in a child process,** so `doctor`
    stays a light command (the architecture test runs it with the
    others).  Its floors (Python 3.11, gmsh 4.12) are tested against
    pyproject.  The optional checks are matplotlib (`preview`), psutil
    (`study`) and `gmshToFoam` on PATH.  `doctor` exits 2 when a
    required check fails.
  - **The study command moved to `hexmesh/study/cli.py`** (public).
    `__main__.py` is a thin wrapper, so `python3 -m hexmesh.study` and
    the `hexmesh-study` entry point are unchanged.  The architecture
    test's `AGENT_IMPORTS` gains `hexmesh.study.cli`: the agent CLI may
    import only public modules.  An unreadable study file now gives a
    one-line error, not a traceback.
  - **`COMMANDS` is in the help's order:** a first run's commands
    first, the agents' JSON last.  The manifest sorts its keys, so its
    bytes don't change.  The manifest's workflow says `check`.
  - **Errors** go to stderr, so `> out.md` stays clean.  An error with
    no code, or `gmsh_unavailable`, adds `hexmesh doctor` to its Next.
  - **The example network** (`hexmesh/examples/networks/example.json`,
    package data) is a straight, an equal tee, a bend in the
    horizontal plane and a straight on the branch: 2 448 cells.  A test
    checks it is in today's save format.
  - **`docs/api-1.0.json`** was regenerated (`tools/api_inventory.py`):
    - the CLI section gains `check`, `doctor`, `--json` and `--debug`
      on every command, and `--out` on `advise` and `apply`;
    - the `invocation` lines gain `--json`;
    - the Python surface is unchanged.
- **The newcomer pass** (step 11), 2026-11-29: a fresh venv
  (`--system-site-packages`, for gmsh and NumPy without a download),
  `pip install` of the checkout, an empty directory.  Following only the
  screens:

  ```
  $ hexmesh
  # hexmesh 0.8.0 … ## Try it: 1 `hexmesh estimate example`, 2 `hexmesh
  preview example --out view.png`, 3 `hexmesh build example --out mesh.msh`
  $ hexmesh estimate example
  | 0 Straight 512 | 1 Tee 1 168 | 2 Bend 384 | 3 Straight 384 | total 2 448 |
  Next: preview, build
  $ hexmesh preview example --out view.png      → view.png (70 kB)
  $ hexmesh build example --out mesh.msh        → mesh.msh (404 kB)
  - cells: 2 448 hexahedra; corrections 28; quality: worst minSICN 0.290, no bad elements
  Next: `gmsh mesh.msh`, `gmshToFoam mesh.msh`
  $ hexmesh doctor                              → every check ok; Ready.
  ```

  It succeeded first time.  Fixed after the pass:
  - nothing said how to go from `example` to your own network.  The
    start screen gained *Your own network*, and `build example` adds
    `hexmesh` to its Next;
  - `doctor` checked jsonschema, a test dependency, so it checks
    `gmshToFoam` instead;
  - preview without matplotlib, and build without gmsh, give no
    traceback, and their Next now names `hexmesh doctor`;
  - gmsh's error listed `validate` among the commands that work without
    it, so it now lists `check` and `doctor`.

## Questions for design

## Outcome

**Done, 2026-11-29.**  The accept list:
- `hexmesh` alone shows the start screen, and `hexmesh --help` and each
  command's help read as a manual: purpose, arguments, examples, no task
  numbers (tested).
- Markdown and `--json` for every command, under test.
- The aliases work: `validate`, `hexmesh-study`.
- The newcomer pass reached a built mesh.
- The CHANGELOG marks the default change as **Breaking**.

**Files:**
- **new:**
  - `hexmesh/agent/output.py`;
  - `hexmesh/study/cli.py` (moved from `__main__.py`, which is now a wrapper);
  - `hexmesh/examples/networks/example.json`;
  - `tests/test_cli.py` (33 tests) and its snapshots in `tests/data/cli/`
    (estimate, check, validate, describe, advise, apply, preview).
- **changed:**
  - `hexmesh/agent/cli.py`: the start screen, the renderers, `doctor`,
    errors and the `study` hand-off;
  - `hexmesh/agent/_commands.py`: the help table, aliases and `--json`/`--debug`;
  - `hexmesh/agent/_manifest.py`: the `invocation`, the workflow's
    `check` and a convention for agents;
  - `hexmesh/_gmsh.py`: the without-gmsh list;
  - `pyproject.toml`: the example as package data;
  - `docs/api-1.0.json`;
  - README (*Use hexmesh*, *With an agent*, the PCF line), GUIDE, CHANGELOG.
- **existing tests:** `--json` added to every CLI call
  (`test_agent_advise`, `test_readme`, `test_corrections`,
  `test_architecture`).  Updated:
  - the manifest's argument set and workflow;
  - the README primer's `check`;
  - the insulation test's command list;
  - the slow install test also runs the installed `hexmesh` on `example`.

**Tests** (targeted, two workers, alongside level 2):
- `test_cli` 33 passed;
- `test_cli`, `test_readme`, `test_agent_manifest`, `test_agent_advise`,
  `test_corrections` and `test_check_dist`: 105 passed;
- `test_architecture`, `test_agent_advise` and `test_study`: 182 passed;
- `test_api_inventory` 4 passed;
- `-m slow` on `test_install` and `test_check_dist`: 6 passed.

The full suite is left to CI while level 2 times.

**Surprises:**
- argparse subcommand defaults overwrite the same option given before
  the command (`hexmesh --json estimate x`), so the top-level `--json`
  and `--debug` have their own dests.
- The GUIDE says Python ≥ 3.11; `doctor` reads that floor.

**Proposed follow-ups:**
- 0203 imports `hexmesh.agent.output`.
- The Windows (PowerShell) forms of rule 8 need nothing here: the
  `hexmesh` command is the same there.  `gmshToFoam` in `build`'s Next
  assumes OpenFOAM's tools; on Windows it may be worth showing the
  Docker form once 0203's runner wording settles.
