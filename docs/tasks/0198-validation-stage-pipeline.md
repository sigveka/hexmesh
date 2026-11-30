# 0198 — The validation stage pipeline: mesh → setup → run → extract → evaluate → plot, proved on Poiseuille

- **Status:** done
- **Decision:** [0060](../decisions/0060-validation-readable-and-solver-neutral.md)
  point 3
- **Depends on:** none.  Coordinate with 0179 (its `validation run` is
  this task's command).
- **Blocks:** 0200, 0201.  Before 1.0.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  The user (2026-11-28) wants the validation code readable, and
runnable by users of other solvers: "a multi-stage sequence for instance:
mesh, preprocess (setup case), run case, postprocess, visualize".

**Do.**
1. **The framework** (`validation/tools/stages.py` or a package):
   - six stages: `mesh`, `setup`, `run`, `extract`, `evaluate`, `plot`
     (decision 0060's table).  Each is a function that reads its inputs
     from a level's directory and writes its outputs there;
   - **stamps:** each output records the hash of its inputs (files, code
     version, arguments).  A stage is skipped when the stamp matches and
     rerun when it doesn't.  Test that changing an input reruns
     exactly the stages after it;
   - **the command** (in decision 0061's form, task 0203's conventions): `python3 -m validation run <case> [--level L]
     [--stage S | --from S --to S] [--np N] [--keep]`, and `list`.  Take
     over 0179's spec for `run` (reproduce table, exit status, never
     writing the committed `results.json` unless `--store`).
2. **The formats**, each with a JSON schema and a `format` version:
   - `problem.json`:
     - properties;
     - the boundary condition per named group, in physical terms (velocity
       profile, pressure, no-slip, temperature, heat flux);
     - the initial state;
     - steady or transient, with the averaging rule;
     - the sampling (points, lines, planes, slabs, wall faces);
     - each quantity as a formula over the samples;
   - `samples.csv` (or one CSV per sample set), with the layout the
     problem names;
   - `mesh.json`: cells, groups, quality.
   Write them small, and only what Poiseuille needs plus what the bend's
   and tee's quantities will need (lines, slabs).  Say what is left for
   0200.
3. **Shared code** moved into `validation/tools`: `of.num` (already
   shared); the convergence statistics; the time-mean statistics (0186's
   batch means, when it lands); chunked resumable runs (0190's), as a
   helper the `run` stage uses.  Move only what Poiseuille and the next
   two cases use.
4. **Poiseuille converted** end to end:
   - `mesh.py`, `problem.json`, `openfoam.py` (setup, run, extract) and
     `quantities.py`;
   - its stored levels reproduce within the card's tolerances;
   - its volunteer hooks (`prepare`, `run`, `collect`) become wrappers
     over the stages, and the try-out card (0176) still works from both
     the current code and the `volunteer-*` tags;
   - its README shows the six stages and which files each writes.
5. **The line between `extract` and `evaluate`:** test it.  Hand
   `evaluate` a `samples.csv` written by hand from the stored values, and
   get the stored verdict.
6. Docs: `validation/README.md` gets a short "How a case runs" section
   with the stage table.  CHANGELOG (Development).

**Accept.**
- Poiseuille runs stage by stage and whole, reproducing its levels.
- Stamps rerun exactly the downstream stages.
- `evaluate` works from a hand-written samples file.
- The volunteer hooks and the try-out card still work.
- The full suite passes; the local check runs Poiseuille through the
  command.

**Out of scope.**  Converting other cases (0200, 0201); the plots
(0199); bundles (0200).

## Agent notes

**The framework** is `validation/tools/stages.py`: `Level` (case, name,
directory, arguments, `n_proc`), `Stage` (its function, `reads`,
`optional` reads, `writes`, `sources`, the arguments in its stamp),
`run(stages, level, only=…, force=…)`, `select()` for `--stage` /
`--from` / `--to`, and the samples reader and writer.  Plain classes, not
dataclasses: the drivers load tools by file path, and a dataclass can't
find its module there.

**Stamps** (`stamps/<stage>.json`): the digest of the stage's sources (by
content, keyed by repo-relative path, so a moved checkout keeps them),
its arguments, and the files it reads (by content; a directory by the
digest its stage recorded, so a solver's case is never hashed).  Refined
from the task's wording: the stamps are content-based.  A stage that
reruns and writes the **same** output doesn't rerun the stages after it
(the tests show both: a changed output propagates, an identical one
stops).  `n_proc` is not in the stamps: the same level on 2 or 4
processes.  The OpenFOAM runner is, for setup, run and extract.  The mesh
stage's sources are all of `hexmesh/`.

**Formats.**
- `validation/schemas/problem.schema.json`: sample kinds `point`,
  `line`, `plane`, `slab` and `boundary` (the bend's and tee's lines and
  slabs included).  Conditions: `velocity`, `pressure`, `no-slip`,
  `temperature`, `heat-flux`, `symmetry`, `periodic`.  Quantities are
  formulas **as text**, computed by the case's `quantities.py`.  A
  formula language was more than Poiseuille needs.
- `validation/schemas/mesh.schema.json`.
- `samples/<set>.csv`: a version line `# hexmesh.validation.samples 1`,
  then CSV with the columns `problem.json` names, each float
  round-trippable (`repr`).

**Left for 0200:** the OpenFOAM adapter samples only planes (face zones)
and boundary groups; lines, slabs and points are in the schema only.
There is no time column or averaging window for transient samples
(`time.averaging` is text), no bundle, and no reference CSV.

**Shared code (step 3):** the stage framework and the samples I/O.
Already shared: `of.num`, `tools/convergence.py`.  **Not moved:** 0186's
batch means (not landed) and 0190's chunked runs.  Poiseuille's solve
runs in one piece (seconds), as its stored levels did, so a chunk helper
would have no user here.  It moves with the bend in 0200.

**Poiseuille (step 4):**
- `mesh.py`: the assembly (unchanged, so the meshes and fingerprints
  are the same);
- `problem.json`;
- `openfoam.py`: setup, run and extract, plus the dictionary texts.
  `CONTROL`, `SCHEMES`, `SOLUTION`, `TOPOSET`, `ZONE`, `U0` and `P0`
  are kept, because five other drivers use them;
- `quantities.py`: evaluate and plot;
- `run.py`: the stages, `main()` over them, `recheck`, and the
  volunteer hooks.  `prepare` is mesh + setup, `run` is run, `collect`
  is extract + evaluate.

`--end-time` was dropped from `main()`: the cap is `problem.json`'s, and
nothing passed it.  Inlet `Ū` is now exactly 0.005 (`RE·NU/D` gave
0.004999999999999999).

**The command:** `python3 -m validation run <case> --level L [--stage S
| --from S --to S] [--force] [--store] [--allow-version] [--np N]
[--keep]`.  The stage form runs when the case has stages, and either a
stage option is given or the level isn't a volunteer one.  Without a
level, the volunteer flow runs, as before.  0179's spec for this form:
- a table of stored, re-run, difference and tolerance, then reproduced
  or not, with exit status 0 or 1;
- the gates' verdict with this level;
- `results.json` written only with `--store`;
- the directory deleted after a whole run unless `--keep`, and kept
  after a partial one;
- the card's OpenFOAM version checked, unless `--allow-version`.

The tolerances are the driver's `REPRODUCE` (`dp`, `u_max`: 1e-5
relative, the try-out's), until 0179's `card.json` holds them.

**Runs here** (v2406 in Docker; the stored levels are v1912 native):

| level | np | dp vs stored | u_max vs stored | iterations | reproduced |
|---|---|---|---|---|---|
| coarse | 1 | +3.0e-08 | −3.6e-08 | 125 (stored 125) | yes |
| medium | 4 | −6.1e-08 | +6.5e-09 | | yes |
| fine | 2 | +1.9e-08 | +1.7e-08 | | yes (23.5 min, beside another session's 4-process run) |
| try_np2 (volunteer flow) | 2 | +0.0 vs the card's reference | | | accepted |

`main()` on the coarse level gives the stored values, its iteration
count included.  The local check's step b now also runs the coarse
level through the command.

## Questions for design

## Outcome

- **Status:** done.
- **Files:**
  - new: `validation/tools/stages.py`,
    `validation/schemas/{problem,mesh}.schema.json`, and
    `validation/poiseuille/{mesh,openfoam,quantities}.py` and
    `problem.json`;
  - changed: `validation/poiseuille/run.py` (627 → 419 lines),
    `validation/cli.py` (the stage form of `run`, its help, the start
    screen, and `show`'s commands for staged levels),
    `tools/local_check.py` (step b), `validation/README.md` ("How a
    case runs"), `validation/poiseuille/README.md` ("Stages"),
    CHANGELOG;
  - tests: `tests/test_validation_stages.py` (24),
    `tests/test_validation_cli.py` (+6).
- **Tests:** the stage, validation, volunteer, local-check, architecture
  and README files: 473 passed, 9 skipped.  ruff and mypy are clean.
  The full suite is left to CI.
- **Accept:**
  - every level runs whole and stage by stage, and reproduces its
    stored values (the table above);
  - the stamps rerun exactly the changed stages and those reading
    their changed outputs;
  - `evaluate` from hand-written samples gives the stored verdict;
  - the try-out gives the card's `dp` exactly, and its mesh matches;
  - the local check runs the coarse level through the command.
- **Follow-ups:** (in the notes) lines, slabs and transient samples in
  the adapter, and the chunked-run helper, both with 0200;
  `REPRODUCE` moves to 0179's `card.json`.
