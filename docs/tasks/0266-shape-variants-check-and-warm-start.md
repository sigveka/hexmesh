# 0266 — Shape variants on one mesh layout: the check before meshing, the warm start, the docs

- **Status:** in progress (code and records done 2026-12-25; waits on
  CI on `next`)
- **Decision:** [0084](../decisions/0084-shape-variants-one-mesh-layout.md)
- **Depends on:** none.  Not alongside another task that changes
  `hexmesh/study/`.
- **Blocks:** 0236 part B.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  Two variants of a study with the same topology key have the
same cells in the same order, by construction.  hexmesh uses that for
the aligned export only.  Nothing checks it before meshing, a converged
solution can't start the next shape, and the docs barely mention it.
Decision 0084 has the reasons.

**Where.**  `hexmesh/study/` (the study file's schema, preflight, the
CLI), `hexmesh/study/openfoam.py` (the warm start),
`docs/api/study-runner.md`, `docs/guide/studies.md`, `docs/WHY.md`,
tests in `tests/validation_suite/test_study.py`, `CHANGELOG.md`.

**Do.**
1. **Measure first:** mesh two variants of one example with the same
   key (a bend at 60° and 90°, say), convert both to OpenFOAM the way
   the study's case stage does, and compare `owner`, `neighbour` and
   `boundary`.  Record the result under *Agent notes*.  If they differ,
   stop and write under *Questions for design*: the warm start then
   needs a cell map.
2. **The check:** `"layout": "fixed"` in the study file.  Preflight
   computes each variant's `topology_key`.  On a mismatch it fails
   before meshing, naming the first variant whose key differs from the
   first variant's and the parameters whose values differ between them.
   Without the setting, preflight prints the number of topology groups.
   Tests: a sweep of a geometry parameter passes; a sweep that also
   changes `n_arc` fails and names `n_arc`.
3. **The warm start:** a `hexmesh study` subcommand (name it; say why in
   *Agent notes*) that copies a finished variant's latest fields into
   another variant's initial time.  It refuses when the keys differ or
   the cell and face order differs.  An optional study setting chains
   it through the variants in parameter order.  Tests with a tiny case
   (no solver run needed: write fields, copy, compare).
4. **One measurement:** on the laminar bend (task 0044's case, or the
   smallest validation case with a sweep), run two neighbouring variants
   from scratch and warm-started.  Report the iterations or time to
   converge for each in *Outcome*.  If the saving is small, say so; the
   feature stays, but the docs shouldn't promise speed.
5. **The docs:**
   - a *One mesh layout, many shapes* section in `docs/guide/studies.md`:
     which parameters keep a layout (geometry) and which don't (counts,
     `n_outer`, layouts, layers); the check; the warm start; the aligned
     export; uses (shape optimisation, sweeps whose results line up cell
     for cell, surrogate training data);
   - one line in `docs/WHY.md`;
   - the API page's schema entry for `layout` and the new command.
6. **Outside the 1.0 promise** (decision 0084, point 4): don't add the
   new names to `docs/api-1.0.json`.  Mark them in the API page as not
   promised, as other unpromised names are.

**Accept.**
- Preflight refuses a mixed sweep before meshing, with the parameter
  named.
- A warm-started variant runs, and the copy is refused for different
  keys.
- The measurement of step 4 in *Outcome*, with the case and its sizes.
- `git diff v0.9.0 -- docs/api-1.0.json` shows nothing from this task.

**Out of scope.**  Mesh morphing in hexmesh (decision 0084, option C);
solvers other than OpenFOAM.

## Agent notes

- **Step 1, measured first** (OpenFOAM v2406 in Docker, converted as the
  case stage converts, with `-keepOrientation`): three pairs of variants
  with one topology key each.  A bend with a shell at 60° and 90°; the
  same bend at radius 0.30 and 0.45 m; a tee at branch length 0.15 and
  0.20 m with run length 0.10 and 0.12 m.  In each pair `owner`,
  `neighbour`, `faces` and `boundary` were identical after the header,
  and only `points` differed.  So no cell map is needed.  Recorded in
  `docs/integrations/openfoam.md`.
- **Keeping `docs/api-1.0.json` unchanged** (step 6) took three
  choices, because the inventory records more than `__all__`:
  - `Study`'s fields and members are promised, so the setting is read
    from `study.raw["layout"]`, not a new field or property.
  - The error codes are listed too, so no new code: the check and the
    warm start raise `topology_key_mismatch`, whose description now
    covers them ("variants whose topology keys or connectivity differ
    where they must match").  The inventory lists code names only.
    The other refusals reuse `study_not_run` (no solution yet),
    `openfoam_output_unparsable` (a binary field) and `option_invalid`
    (a bad value, an unknown variant).
  - `warm_start` is importable from `hexmesh.study` and
    `hexmesh.study.openfoam`, outside both `__all__`s.  `hexmesh
    study`'s subcommands aren't in the inventory.
  `python3 tools/api_inventory.py --check` passes.
- **The command's name:** `hexmesh study warm-start`.  It's OpenFOAM's
  own word for starting a run from a previous solution, it says what
  happens to the case, and it reads as a verb beside `run`, `status`
  and `export`.
- **What it copies:** only `internalField`, into each field file the
  target's initial time has (by `controlDict`'s `startFrom`) and the
  source's latest time has too, with the same `class`.  The target
  keeps its boundary conditions, so a parameter in them (a variant's
  inlet velocity, substituted by the case stage) keeps its value.
  Copying whole files would have overwritten it with the source's.
- **The chain** (`"warm_start": true` in `run`): each topology key's
  variants run one after another, in the study's order, each from the
  last one done before it.  Keys run in parallel up to `jobs`.
  `run.json` records `warm_start_from` and the fields, or
  `warm_start_error`, and the run then starts cold.  "Parameter order"
  in the task is the study's order: the sampling's, which the user
  controls (a grid's first name varies slowest).
- **Tests without OpenFOAM:** hand-made ASCII cases (a fake 4-cell
  polyMesh) test the copy and the refusals.  The chain uses a stand-in
  "solver" that adds 1 to `p`, so a warm chain counts 1, 2, 3 where cold
  runs give 1.

## Questions for design

## Outcome

- **Files:** `hexmesh/study/definition.py` (`layout`, `run.warm_start`
  in the study file), `hexmesh/study/stages.py` (`check_layout`,
  `topology_groups`, the chain in `run_stage`),
  `hexmesh/study/openfoam.py` (`warm_start`, `mesh_order_differs`,
  `initial_time`), `hexmesh/study/cli.py` (`warm-start`),
  `hexmesh/study/__init__.py` (the group count; the study-level
  `warm_start`, there because `stages` can't import `manifest`: that
  would be a module cycle, DESIGN §3.1),
  `hexmesh/errors.py` (the code's description);
  `docs/guide/studies.md` (*One mesh layout, many shapes*),
  `docs/api/study-runner.md`, `docs/WHY.md`,
  `docs/integrations/openfoam.md`, CHANGELOG;
  `tests/validation_suite/test_study.py` (9 tests),
  `tests/project/test_docs_form.py` (the studies page's sentence
  ceiling, lowered from 13.7 to 12.9 as the test asked).
- **Step 4, the measurement:** a laminar 90° pipe bend.  D 20 mm, bend
  radius 0.040 m against 0.044 m, 0.1 m straight before it and 0.2 m
  after, 14 208 cells (`n_arc` 8, `n_radial` 4), simpleFoam (OpenFOAM
  v1912), converged to `residualControl` p 1e-6, U 1e-7 from the tests'
  laminar case template.  The 0.044 m variant:

  | Re | from scratch | warm-started from 0.040 m |
  |---|---|---|
  | 200 | 198 iterations, 3.5 s | 143 iterations, 2.7 s |
  | 1000 | 399 iterations, 6.8 s | 327 iterations, 5.0 s |

  A saving of 18–28 % in iterations: real, not large.  The docs say
  "iterations, not orders of magnitude" and give these numbers.
- **Acceptance:** preflight refuses a sweep that changes `n_arc`, naming
  it, and nothing is meshed; a warm-started variant runs (the
  measurement), and the copy is refused for different keys (the CLI
  test); `api-1.0.json` unchanged.
- **Tests:** the study tests (51, and the OpenFOAM one) and the docs
  tests pass; the whole suite before the push.
- **Surprises:** the inventory's reach (*Agent notes*).
- **CI, first push** (run 51791011708 at c9f7bc3): both Windows jobs
  failed `test_a_warm_start_chain_runs_each_variant_from_the_last`, all
  four variants `run_failed`.  The run stage starts every command through
  `bash`, WSL's on Windows, so the test is now `posix_only`, as the other
  run-stage tests are.  The 3.11 job's `UnicodeDecodeError` warning came
  from another, older test (`test_pcf_without_code.py`) and failed
  nothing.
- **Follow-up, proposed:** when this is promised in a 1.x release, a
  code of its own for the fixed-layout refusal (`layout_not_fixed`),
  which `topology_key_mismatch` stands in for now.
