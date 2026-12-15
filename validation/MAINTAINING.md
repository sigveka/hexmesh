# Validation: for maintainers

How a case is built and run, how to run one in your own solver, how to
add a case, and the tools.  Everything here runs from a clone of the
repository, set up as the [validation README](README.md#what-you-need)
says; for running the cases as they are, start there.

**Contents:** [Running a case](#running-a-case) ·
[How a case runs](#how-a-case-runs) ·
[Run a case in your own solver](#run-a-case-in-your-own-solver) ·
[Adding a case](#adding-a-case) ·
[Tools](#tools)

## Running a case

From the repository root:

```bash
python3 validation/poiseuille/run.py --help                     # every option, explained
python3 validation/poiseuille/run.py --levels coarse --no-trend # one quick level
python3 validation/poiseuille/run.py                            # every level
```

Each case's README starts with its own commands.  The options most
drivers share:

| Option | What it does |
|---|---|
| `--levels …` | which meshes to run; the coarsest is quick, each finer one costs about 8× more |
| `--np N` | MPI processes per solve (default 1) |
| `--openfoam RUNNER` | `native`, `path`, `docker:IMAGE` or `apptainer:IMAGE`, for this run |
| `--json FILE` | where results go (default: the case's `results.json`); levels already in the file are **reused, not rerun**, so pass a new file to run them again |
| `--work DIR` | where the OpenFOAM cases are built (default: the case's `work/`) |
| `--keep-work` | keep each level's OpenFOAM case, to inspect it in ParaView |

A run that stops can be started again: finished levels are in the
results file and are skipped.

**Quick checks in the test suite.**  `python3 -m pytest -m openfoam
tests/validation_suite/test_validation.py` runs the cheap levels of poiseuille (all three
levels, about 22 min), heated_rod, layered_conduction, stenosis (coarse),
womersley, the pulsating stenosis (one period) and rect_duct, and asserts
their gates.  It needs an **installed** OpenFOAM (`native`): with only
Docker it skips.

## How a case runs

Every case runs each level as six stages, each reading the files the stages before it wrote in the
level's directory:

```mermaid
flowchart LR
  accTitle: A validation case's stages and their files
  accDescr: Each level runs six stages in order, each reading what the ones before it wrote. mesh writes the mesh files and mesh.json. setup reads them and problem.json and writes the solver's case directory. run writes the raw output. extract writes samples/*.csv and solver.json. evaluate writes level.json, judged against case.json's gates. plot draws plots/. setup, run and extract are the solver-specific stages.
  problem[problem.json] --> setup
  mesh[mesh] -->|"mesh files, mesh.json"| setup
  subgraph solver [solver-specific]
    direction LR
    setup[setup] -->|case directory| run[run]
    run -->|raw output| extract[extract]
  end
  extract -->|"samples/*.csv, solver.json"| evaluate[evaluate]
  evaluate -->|level.json| plot[plot]
  evaluate -->|"vs case.json's gates"| verdict[verdict]
```

| Stage | Does | Writes | Solver-specific |
|---|---|---|---|
| `mesh` | hexmesh builds the level's mesh | the mesh files, `mesh.json` (cells, groups, quality) | no |
| `setup` | turns `problem.json` and the mesh into the solver's case | the case directory | yes |
| `run` | runs the solver | its raw output | yes |
| `extract` | reads the raw output into the standard samples | `samples/<set>.csv`, `solver.json` | yes |
| `evaluate` | computes the level's quantities from the samples | `level.json` | no |
| `plot` | draws the figures | `plots/` | no |

`problem.json` states the problem in physical terms: properties, the
condition on each named group, the initial state, steady or transient,
where to sample, and each quantity's formula.
- **Another solver:** its user writes the samples (`samples/<set>.csv`,
  the columns `problem.json` names, after the line
  `# hexmesh.validation.samples 1`), and `evaluate` gives the same
  values.  The gates stay in `case.json`.
- **Skipped while unchanged:** each stage records the digest of its
  inputs (its code, `problem.json`, its arguments, the files it reads) in
  `stamps/<stage>.json`.  Change a stage's code, and it and the stages
  after it run again.

```bash
python3 -m validation run poiseuille --level coarse                # every stage, vs the stored level
python3 -m validation run poiseuille --level coarse --stage mesh   # one stage (the directory is kept)
python3 -m validation run poiseuille --level coarse --from extract --to evaluate
```

A whole run compares the re-run with the stored level (reproduced or
not, exit status 0 or 1) and gives the gates' verdict with it.  It never
writes `results.json` unless `--store` is given.

A transient or slowly converging case runs its `run` stage in chunks
(`validation/tools/march.py`): after each chunk it writes its record
before it deletes old time directories, so a run that stops resumes
after its last chunk.

*Background:* [decision 0060](../docs/decisions/0060-validation-readable-and-solver-neutral.md) · [task 0198](../docs/tasks/0198-validation-stage-pipeline.md) · [task 0213](../docs/tasks/0213-validation-driver-interface.md)

## Run a case in your own solver

Two cases can be run in another solver and judged as ours are:
`poiseuille` and `turbulent_bend` (the others follow).  Build the
level's bundle locally; there is no download:

```bash
python3 -m validation bundle poiseuille --level coarse     # into bundles/ (git-ignored)
```

The bundle holds:
- the mesh in five formats (gmsh MSH 2.2 and 4.1, UNV, SU2, and CGNS
  where gmsh has it);
- the problem in physical terms (`problem.json`);
- the reference and example samples;
- a README with each boundary condition in four codes' terms.

It can be large (the bend's is 305 MB): delete it when you are done.

Run the problem, write the [samples](GLOSSARY.md#samples "The numbers a
solver hands to the evaluation") the README names, one directory per
level, then compare:

```bash
python3 -m validation compare poiseuille --level coarse run1/ --level medium run2/ --level fine run3/
```

Each level's values are shown beside ours.  The
[gates](GLOSSARY.md#gate "A pass/fail limit on a result, written down
before any run.") are judged on your levels alone, once you give every
level they need; with fewer, the verdict is "incomplete" and says which
are missing.  A `mesh.json` beside your samples (the bundle's, or your
own mesh's) gives the refinement ratios.

The gates compare your values with the reference at the flow your run
carried, measured from your samples.
- **Why:** the same inlet condition carries different flows in different
  codes.  In a vertex-based code, the inlet's rim nodes belong to the
  no-slip wall.
- **So** each run is judged on the problem it solved, and the realised
  flow and its Reynolds number are reported beside it.
- **Where the reference depends on Re** (the bend), the realised Re must
  be within 1 % of the stated one.

*Background:* [decision 0063](../docs/decisions/0063-gates-at-realised-conditions-compare-series.md)

## Adding a case

A case is a folder `validation/<case>/`.  Its `run.py` is the *driver*:
a module with the names `validation/tools/driver.py`'s `Driver` lists.
The driver supplies only what is the case's own; the levels' runs, the
stamps, `results.json`, the volunteer hooks and the `python3 -m
validation` commands come from the interface.  `heated_rod` is the
smallest example to copy.

| File | Holds |
|---|---|
| `problem.json` | the problem in physical terms: properties, the condition on each named group, the initial state, where to sample (each sample set's columns), the references |
| `mesh.py` | the geometry: each level's assembly, meshed with hexmesh into `mesh/`, and `mesh.json` |
| `openfoam.py` | the solver stages: `setup`, `run` and `extract` (the samples, in `samples/<set>.csv`) |
| `quantities.py` | `evaluate` (the level's values from the samples, into `level.json`) and `plot`; no solver code |
| `run.py` | the driver: the names below, the series runs and tables, `recheck` |
| `case.json` | title, status, the gates (fixed before any run), the features covered |
| `README.md`, `RESULTS.md`, `results.json` | the case, its verdicts, every level's numbers |

The names in `run.py`:

| Name | What it is |
|---|---|
| `CASE` | the case's name |
| `LEVEL_ARGS` | level name → its arguments; each includes `level`, its own name |
| `mesh`, `setup`, `run`, `extract`, `evaluate`, `plot` | the stages, each a function of a level (`lv.dir`, `lv.args`, `lv.n_proc`) |
| `FILES` | stage → (files it reads, files it writes), in the level's directory; a name ending in `/` is a directory |
| `OPTIONAL` | stage → files it reads if they are there |
| `SOURCES` | stage → the code and data its result depends on (`st.code(...)`); a change to one reruns that stage and the ones after it |
| `MSH` | the mesh file the volunteer tool fingerprints |
| `recheck(data)` | the gate rows, from a `results.json` |
| `REPRODUCE` (optional) | quantity → relative tolerance for `run --level` to call a rerun reproduced |

Shared code is loaded by path, since `validation/` isn't a package, and
passed to the case's stages:
- the sample files (`stages.write_samples`, `read_samples`);
- clean-up that never stops a run (`housekeeping.tidy`, `remove`);
- the chunked run (`march.march`).

Rules the stages keep:
- a stage writes every file `FILES` says it writes, or the stage fails;
- the volunteer tool's `collect` refuses a level whose values say
  `converged: false`, unless they also say `finished: true` (stopped at
  its step limit by design, say);
- the main entry runs a level with `driver.run_level`, which skips
  levels already in `results.json`.

Then add the case to `PORTED` in `tests/validation_suite/test_validation_stages.py`.
That test checks the driver against the interface
(`driver.problems`).  Run the cheapest level with `python3 -m validation
run <case> --level <level>`, and store it with `--store`.

## Tools

From the repository root, with no OpenFOAM and no gmsh:

```bash
python3 -m validation dev recheck [case …]   # the gates, recomputed from results.json
python3 -m validation dev plots [case …]     # figure.png, img/*.png and RESULTS.md's graphs
python3 -m validation dev summary            # the summary the manifest reports
python3 -m validation dev docs               # regenerate VOLUNTEERS.md
python3 -m validation dev local-check        # what CI doesn't run (tools/local_check.py)
```

The old module paths (`python3 -m validation.tools.recheck`, …) keep
working.

Regenerate the graphs whenever a case's `results.json` changes, then
commit them, and rebuild the gallery's text:
`python3 docs/gallery/build.py --markdown-only`.

Each case folder holds `README.md` (the case), `case.json` (title,
status, gates, the features it covers), `run.py` (the driver),
`results.json` (every level's numbers) and `RESULTS.md` (tables, gates
and graphs).
