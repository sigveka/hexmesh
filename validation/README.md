# Validation cases

Each case meshes a flow or heat problem with hexmesh, solves it with
OpenFOAM (one case with FEniCSx), and compares the answer with a
reference: an exact solution, a published simulation, or an experiment.
- Each case is judged on several meshes, finer and finer.
- Its pass/fail limits ("gates") are written down before any run.
- A case that misses a gate is reported as a miss, not tuned until it
  passes.

The gallery's [Validation page](../docs/gallery/VALIDATION.md) shows
every case with its mesh and verdict, and which hexmesh features each one
covers.  This page is about running them yourself.

**You need a clone of the repository**, not only `pip install hexmesh`.
- The cases' drivers, reference data and results live in this folder,
  which isn't in the package (about 12 MB).
- A volunteer's mesh is checked against the exact code of a tag.
- After a plain `pip install`, `python3 -m validation` fails with
  `ModuleNotFoundError`.

Set up as [What you need](#what-you-need) says (README:
[Validate or volunteer](../README.md#validate-or-volunteer)).

**Start here**, from the clone's top folder (`py -m validation` on Windows):

```bash
python3 -m validation                    # where to start
python3 -m validation doctor             # is this machine ready? each problem with its fix
python3 -m validation list               # every case: verdict, levels, the command to try it
python3 -m validation show <case>        # a case's sheet: gates, levels, the command for each
python3 -m validation run <case>         # any case, its quickest level; --level L, --stage S
```

`run poiseuille` is the try-out.  It meshes and solves the coarse
Poiseuille pipe with OpenFOAM in Docker on 2 processes, checks the
result as the maintainers would, and ends with the verdict: about 30 s
once the image is downloaded.

Each command ends with what to do next.  A case has levels, and each
level runs here (by the maintainers), as a try-out, or is open to
volunteers (`list --open`).  The drivers' own options are the
maintainers' tools: [for maintainers](MAINTAINING.md).

**Contents:** [What you need](#what-you-need) · [Scorecard](#scorecard) ·
[The cases](#the-cases) · [Reading the results](#reading-the-results) ·
[Sending results back](#sending-results-back) · [For maintainers](#for-maintainers)

## What you need

1. **hexmesh**, from a clone: `git clone https://github.com/sigveka/hexmesh`,
   then, in a venv in its top folder, `pip install -e . jsonschema` (Python
   3.11 or later).  This brings gmsh; `jsonschema` is for `check`.
2. **OpenFOAM v2406**, one of three ways:

   | | How | Then |
   |---|---|---|
   | **Docker** (easiest; Linux, macOS, Windows) | Install [Docker](https://docs.docker.com/get-started/get-docker/).  The image `opencfd/openfoam-default:2406` downloads itself on the first run (about 1.5 GB of disk) | nothing: most cases use it by default |
   | **Apptainer / Singularity** (clusters) | [Apptainer](https://apptainer.org/docs/user/latest/quick_start.html) | `export HEXMESH_OPENFOAM=apptainer:docker://opencfd/openfoam-default:2406` |
   | **Installed OpenFOAM** | [precompiled packages](https://develop.openfoam.com/Development/openfoam/-/wikis/precompiled) | `export HEXMESH_OPENFOAM=native` (and `HEXMESH_OPENFOAM_RC=/path/to/etc/bashrc` if it isn't `/usr/share/openfoam/etc/bashrc`), or load it yourself and use `path` |

   `HEXMESH_OPENFOAM` sets the runner for every case; a driver's
   `--openfoam RUNNER` sets it for one run.  Without either, a case uses
   the default in the table below.  Every run records the OpenFOAM
   version it used.
3. **FEniCSx** (only for the export check `fenicsx_second_order`): Docker; the image
   `dolfinx/dolfinx:v0.11.0` downloads itself (about 3.4 GB of disk).  It isn't a hexmesh
   dependency.
4. **Disk and memory:** each level's case is built in the case's
   `work/` folder (not committed) and deleted once its numbers are
   stored.  The coarse levels need well under 1 GB; the finest levels of
   the large cases need several GB of memory and disk.
5. **On Windows (PowerShell):**
   - Write `py` (or `python`) for `python3`; activate the venv with
     `.\.venv\Scripts\Activate.ps1`; set a runner with
     `$env:HEXMESH_OPENFOAM = "…"` for `export HEXMESH_OPENFOAM=…`.
   - A volunteer level runs with the same command as on Linux, `py -m
     validation run <case> --level <level> --contribute`, and rerunning
     it continues a stopped run.  On a cluster a level's `job.sh` needs
     bash; on Windows, `run` does the same work.
   - Start the Docker engine first (Docker Desktop, or Rancher Desktop
     with `dockerd`).  If it isn't running, hexmesh says the runner
     "could not run" and shows Docker's own error.
   - Keep run folders (`--dir`) outside OneDrive, which can lock a folder
     `prepare` deletes and remakes.
   - Keep the machine from sleeping during a run: sleep pauses Docker and
     the solver.

## Scorecard

<!-- scorecard:start -->

Each case's verdict, what it found, how many of its [gates](GLOSSARY.md#gate "A pass/fail limit on a result, written down before any run.") the stored results meet, and the gate closest to its limit.  A case passes only if it meets every gate, so "5 of 6" with **missed** is one miss.
- The bar is the share of the band the result uses: a reference value is an empty bar, a full bar is at the limit.
- Gates that aren't a number (converging, present, every level) have no bar.
- Generated by `python3 -m validation.tools.sheet`.

| Case | Reference | Verdict | Result | Gates met | Tightest gate (share of its band used) |
|---|---|---|---|---|---|
| [poiseuille](poiseuille/README.md) | [V1](GLOSSARY.md#v1v4 "How strong a case's reference is, strongest first") | accepted | Δp and u_max extrapolated within 0.05 % of Poiseuille at the realised flow (+0.049 %, −0.009 %) | 7 of 7 | ▰▰▰▰▰▰▱▱▱▱ 62%: the peak velocity's observed order of convergence |
| [heated_rod](heated_rod/README.md) | [V1](GLOSSARY.md#v1v4 "How strong a case's reference is, strongest first") | accepted | centre ΔT extrapolated within 0.01 % (uniform and graded cells) | 2 of 2 | — |
| [layered_conduction](layered_conduction/README.md) | [V1](GLOSSARY.md#v1v4 "How strong a case's reference is, strongest first") | accepted | temperatures extrapolated within 0.001 %; second order in every region | 12 of 12 | ▰▱▱▱▱▱▱▱▱▱ 12%: energy balance (convection) |
| [heated_pipe](heated_pipe/README.md) | [V1](GLOSSARY.md#v1v4 "How strong a case's reference is, strongest first") | accepted | Nu extrapolated +0.08 % from 48/11; shell ΔTs within 0.001 % | 5 of 5 | ▰▱▱▱▱▱▱▱▱▱ 8%: the Nusselt number, extrapolated |
| [womersley](womersley/README.md) | [V1](GLOSSARY.md#v1v4 "How strong a case's reference is, strongest first") | accepted | profile error at most 0.31 % of u_c at every phase | 8 of 8 | ▰▰▰▱▱▱▱▱▱▱ 31%: max profile error, every phase (finest) |
| [stenosis](stenosis/README.md) | [V2](GLOSSARY.md#v1v4 "How strong a case's reference is, strongest first") | accepted | reattachment 10.97 D vs the database's 11.03 D (−0.5 %) | 3 of 3 | ▰▰▰▰▰▰▰▱▱▱ 68%: the reattachment length (zero wall shear), level 4 |
| [stenosis_pulsatile](stenosis_pulsatile/README.md) | [V2](GLOSSARY.md#v1v4 "How strong a case's reference is, strongest first") | accepted | throat peak at peak flow −1.3 % from the DNS; the five flow features of its §3.1 as in the DNS | 2 of 2 | ▰▰▰▱▱▱▱▱▱▱ 26%: the throat's peak velocity, level 3 |
| [rect_duct](rect_duct/README.md) | [V1](GLOSSARY.md#v1v4 "How strong a case's reference is, strongest first") | accepted | f·Re extrapolated within 0.011 % at aspect ratios 1, 2 and 4 (H section) | 36 of 36 | ▰▰▰▰▰▱▱▱▱▱ 50%: the centre velocity's observed order, aspect ratio 2 (control) |
| [mms](mms/README.md) | [V1](GLOSSARY.md#v1v4 "How strong a case's reference is, strongest first") | accepted | L2 error falls on all 16 fittings; 5 converge at the straight's order, the rest reported | 32 of 32 | — |
| [turbulent_pipe](turbulent_pipe/README.md) | [V2](GLOSSARY.md#v1v4 "How strong a case's reference is, strongest first") | accepted | f within 2.5 % of McKeon et al. at three Re; within 3.3 % with wall functions | 8 of 8 | ▰▰▰▰▰▰▰▰▱▱ 80%: the friction factor, wall-resolved, at Reτ 550, level 4 |
| [square_bend](square_bend/README.md) | [V3](GLOSSARY.md#v1v4 "How strong a case's reference is, strongest first") | accepted | peak velocity at the measured position at six stations; peak U/V_c converging (GCI ≤ 0.05 %) | 8 of 8 | — |
| [helical_pipe](helical_pipe/README.md) | [V3](GLOSSARY.md#v1v4 "How strong a case's reference is, strongest first") | accepted | f within 0.6 % of Ito at n_arc 24 (Re 1800 to 3000), converging at order 1.8 to 1.9; GCI at most 1.4 % | 7 of 7 | ▰▱▱▱▱▱▱▱▱▱ 11%: the friction factor at Re 3000, finest mesh (24 cells a quarter arc) |
| [junction_loss](junction_loss/README.md) | [V3](GLOSSARY.md#v1v4 "How strong a case's reference is, strongest first") | missed | ξ_MGb 0.459 against 0.437 measured (gate 0.025); ξ_PG 0.605 against 0.50 missed (gate 0.03), at every level; whether the gap is the model and set-up or the mesh is open: y+ fell with each level, and the finer levels with the wall cell held fixed are not yet run | 5 of 6 | ▰▰▰▰▰▰▰▰▰▰ 3.5× the band: the branch loss ξ_PG, dividing flow at q = 0.6, finest level |
| [turbulent_bend](turbulent_bend/README.md) | [V3](GLOSSARY.md#v1v4 "How strong a case's reference is, strongest first") | in progress | two levels, time-accurate to steady: at 450 k cells within 0.060–0.096 U_b RMS of the LDA at six planes, peaks on the measured side; K 0.262 (Ito 0.263); level 3 left for volunteers | 16 of 16 | ▰▰▰▰▰▰▰▰▰▰ 96%: the axial velocity 30.82 D after the bend, its RMS error along the centre line, level 2 |
| [taylor_bubble](taylor_bubble/README.md) | [V3](GLOSSARY.md#v1v4 "How strong a case's reference is, strongest first") | missed | film thickness within 3 % of the measured at k = 2; rise speed 8–10 % slow, beside Viana's correlation | 4 of 6 | ▰▰▰▰▰▰▰▰▰▰ 1.9× the band: the bubble's rise speed in the 0.200 Pa s liquid, level 2 |
| [vattenfall_tee](vattenfall_tee/README.md) | [V3](GLOSSARY.md#v1v4 "How strong a case's reference is, strongest first") | in progress | k = 1 (0.29 M cells) run here and reported; the gates are judged at k = 2, a run open to volunteers and not yet done | 2 of 4 | ▰▰▰▰▰▰▰▰▰▰ 1.4× the band: the mean velocity 1.6 D after the tee, vertical line, level 1 |

[Export checks](GLOSSARY.md#export-check "A check that a mesh written in another format arrives intact and usable in another code (code_saturne, SU2, FEniCSx)"):

| Case | Format | Verdict | Result | Gates met | Tightest gate (share of its band used) |
|---|---|---|---|---|---|
| [fenicsx_second_order](exports/fenicsx/README.md) | `.msh`, Hex8, Hex27 | passes | Q2 on Hex27 converges at L2 order 2.78–2.98 on the straight, bend and tee; on Hex8, with the exact wall's flux, 2.0–2.6 | 7 of 7 | ▰▰▰▰▰▰▰▰▰▰ 97%: tee, neumann: L2 order, Q2 on Hex27 |
| [code_saturne_poiseuille](exports/code_saturne/README.md) | `.unv`, Hex8 | passes | code_saturne 9.2.0 reads every cell and group of the .unv; laminar Poiseuille Δp converges at order 2.05 to +0.18 % | 21 of 21 | ▰▱▱▱▱▱▱▱▱▱ 9%: the pressure drop's error against Poiseuille, level 3 |
| [su2_poiseuille](exports/su2/README.md) | `.su2`, Hex8 | passes | SU2 v8.6.0 reads every hexahedron and marker of the .su2; laminar Poiseuille Δp and u_max converge at order 2.02 to +0.26 % | 5 of 5 | ▰▱▱▱▱▱▱▱▱▱ 13%: the pressure drop's error against Poiseuille, level 3 |
| [nek_poiseuille](exports/nek/README.md) | `.msh`, Hex27 | passes | Nek5000 v19.0 reads every Hex27 element, boundary and periodic face through gmsh2nek; the start-up of Poiseuille converges spectrally in N to the geometry's error, order 4 in h with curved edges (u_c −3.3e-6) | 4 of 4 | ▰▱▱▱▱▱▱▱▱▱ 6%: the bulk velocity at t = 2 against the exact start-up, curved edges, order 9 |

<!-- scorecard:end -->

## The cases

Run times are wall time on one 8-core desktop, from the case READMEs
and the stored results; "quick" is the coarsest level alone.  Times
marked * were measured on 2026-11-11 while other jobs shared the
machine, so they are upper bounds.  Each finer level costs roughly 8×
the one before.

Both tables are generated from each case's `case.json` (`subject`,
`run_time`) by `python3 -m validation.tools.sheet`.

<!-- cases:start -->

| Case | Checks | Reference | OpenFOAM default | Quick | Everything |
|---|---|---|---|---|---|
| [poiseuille](poiseuille/README.md) | laminar pipe flow | exact (V1) | native | 5 s | 22 min |
| [heated_rod](heated_rod/README.md) | conduction in a heated rod | exact (V1) | native | 2 s | 3 min* |
| [layered_conduction](layered_conduction/README.md) | conduction through pipe, wall and insulation | exact (V1) | native | 1 min per variant | 45 min |
| [heated_pipe](heated_pipe/README.md) | flow and heat through a pipe wall and insulation (CHT) | exact (V1) | Docker v2406 | 15 min | 17 h (`--np 4`) |
| [womersley](womersley/README.md) | pulsating pipe flow | exact (V1) | Docker v2406 | 2 min | 6 h (`--np 4`) |
| [stenosis](stenosis/README.md) | steady flow through a constriction | simulation (V2) | Docker v2406 | 13 min of solver time (k2) | 7 h (`--np 4`) |
| [stenosis_pulsatile](stenosis_pulsatile/README.md) | pulsating flow through the constriction | simulation (V2) | Docker v2406 | 5 min (one period) | about a day (`--np 4`) |
| [rect_duct](rect_duct/README.md) | laminar flow in rectangular ducts | exact (V1) | Docker v2406 | 1 s (solver) | 1.5 h of solver time, 30 meshes |
| [mms](mms/README.md) | conduction on every fitting, manufactured solutions | exact (V1) | Docker v2406 | 7 min* (16 fittings) | not recorded |
| [turbulent_pipe](turbulent_pipe/README.md) | turbulent pipe flow, wall-resolved and wall functions | simulation (V2) | Docker v2406 | 45 s* (lowre_550) | not recorded |
| [square_bend](square_bend/README.md) | laminar flow round a square-duct bend | experiment (V3) | Docker v2406 | 13 min* (matched inlet) | not recorded |
| [helical_pipe](helical_pipe/README.md) | laminar flow in a coil | experiment (V3) | Docker v2406 | not recorded | 5–6 h per Reynolds number on the finest mesh (`--np 4`; Re 3000 is [a volunteer run](VOLUNTEERS.md)) |
| [junction_loss](junction_loss/README.md) | turbulent flow dividing at an equal tee: its loss coefficients | experiment (V3) | Docker v2406 | 20 min | not recorded |
| [turbulent_bend](turbulent_bend/README.md) | turbulent flow round a 90° pipe bend | experiment (V3) | Docker v2406 | not recorded | not recorded |
| [taylor_bubble](taylor_bubble/README.md) | a gas slug rising through viscous liquid (VOF) | experiment (V3) | Docker v2406 | 19 min | about 22 h (`--np 4`) |
| [vattenfall_tee](vattenfall_tee/README.md) | hot and cold water mixing in a tee (LES) | experiment (V3) | Docker v2406 | 13.8 h (`--np 4`) | 13.8 h (`--np 4`; k = 2 is [a volunteer run](VOLUNTEERS.md)) |

<!-- cases:end -->

**Export checks** ask a different question: does a mesh
arrive intact and usable in another code?  One consumer per export
format, coarse meshes, exact answers; each passes or fails, with no
V-category.  They live in `exports/<consumer>/`.

<!-- exports:start -->

| Check | Format | Consumer | Quick | Everything |
|---|---|---|---|---|
| [fenicsx_second_order](exports/fenicsx/README.md) | `.msh`, Hex8 and Hex27 | FEniCSx (dolfinx) v0.11.0 in Docker | 4 min* | not recorded |
| [code_saturne_poiseuille](exports/code_saturne/README.md) | `.unv`, Hex8 | code_saturne 9.2.0 in Docker | not recorded | not recorded |
| [su2_poiseuille](exports/su2/README.md) | `.su2`, Hex8 | SU2 v8.6.0 in Docker | 2 min | 1.5 h |
| [nek_poiseuille](exports/nek/README.md) | `.msh`, Hex27 | Nek5000 v19.0 in Docker | 57 s | 4.5 h |

<!-- exports:end -->

*Background:* [decision 0057](../docs/decisions/0057-two-kinds-validation-and-export-checks.md)

## Reading the results

A run writes `results.json`: every level's numbers at full precision,
and the environment it ran in (date, hexmesh commit, gmsh, OpenFOAM,
runner), taken when the run started.  Then:

```bash
python3 -m validation dev recheck poiseuille   # the verdict table, from results.json
python3 -m validation dev plots poiseuille     # the graphs in RESULTS.md and the gallery
```

`recheck` prints one row per gate:

| Column | Meaning |
|---|---|
| quantity | what is measured, e.g. the pressure drop `dp` or the peak velocity `u_max` |
| status | how the error behaves as the mesh gets finer: `converging` (the change shrinks steadily), `oscillatory` (it changes sign), `diverging` (it doesn't shrink), `zero_difference` (the meshes agree exactly) |
| order | how fast it shrinks: order 2 means halving the cell size quarters the error |
| gate | the limit, fixed before the run |
| value | what the run gave, e.g. the error of the value extrapolated to an infinitely fine mesh (Richardson extrapolation) |
| verdict | `pass` or `miss` |

Some cases also report a GCI (grid convergence index): an error band on
the finest mesh's answer, from the same extrapolation.

`RESULTS.md` in each case is written by people: it explains the verdicts
and the history.  Its graphs come from `plots`, and its tables match
`recheck`; `tests/validation_suite/test_validation_meta.py` fails if a graph is out of
date and names the command that refreshes it.

## Sending results back

- **A heavy level we can't run ourselves:** see
  [Volunteer runs](VOLUNTEERS.md), and start with its
  [step-by-step guide](VOLUNTEERS.md#step-by-step), for Linux, macOS
  and Windows.  You send one small file with the
  [volunteer run form](https://github.com/sigveka/hexmesh/issues/new?template=volunteer-run.yml).
  It is checked mechanically; you can run the same check yourself
  first.
- **Anything else** (a rerun, another OpenFOAM version, a finer level):
  - Open a pull request with the case's updated `results.json`, the
    regenerated graphs (`plots`) and gallery text
    (`python3 docs/gallery/build.py --markdown-only`).
  - Say in the pull request what you ran and where.  The environment is
    already recorded in `results.json`.
  - Don't change a case's gates: they were fixed before the runs, and
    changing them is a design decision
    ([the contributing guide](../CONTRIBUTING.md)).

## For maintainers

How a case runs, running one in your own solver, adding a case, the
drivers' own options and the tools: [for maintainers](MAINTAINING.md).

<a id="running-a-case"></a> <a id="how-a-case-runs"></a> <a id="run-a-case-in-your-own-solver"></a> <a id="adding-a-case"></a> <a id="tools"></a>
