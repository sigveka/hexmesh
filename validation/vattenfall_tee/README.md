# Thermal mixing in a T-junction (Vattenfall)

<!-- sheet:start -->

> **The question.** Does hexmesh's 90° tee, with a large-eddy simulation, reproduce the measured mixing of hot and cold water: the mean velocity after the junction and the mean and fluctuating wall temperature downstream?

| | |
|---|---|
| Verdict | **in progress**: not judged yet; k = 1 (0.29 M cells) run here and reported; the gates are judged at k = 2, a run open to volunteers and not yet done |
| Reference | [V3](../GLOSSARY.md#v1v4 "How strong a case's reference is, strongest first"): the benchmark specification: geometry, flow rates, the measured inlet profiles; the measured PIV velocities and thermocouple temperatures downstream, digitised from its figures; the mesh resolution, the set-up and the run length (secondary) |
| [Gates](../GLOSSARY.md#gate "A pass/fail limit on a result, written down before any run.") | 4 checked from the stored results: 2 pass, 2 [misses](../GLOSSARY.md#miss "A gate that a case doesn't meet.") |

<picture><source media="(prefers-color-scheme: dark)" srcset="img/sketch-dark.svg"><img src="img/sketch.svg" width="100%" alt="The geometry, dimensioned"></picture>

**Conditions**

| where | what |
|---|---|
| main pipe | D = 140 mm, from 3 D upstream of the branch axis to 22 D downstream; cold water, 9.0 l/s at 19 °C, with the measured inlet profile. |
| branch | D = 100 mm on top, from 3.1 D above the main axis; hot water, 6.0 l/s at 36 °C, with the measured inlet profile. |
| wall | No slip with Spalding's wall function, adiabatic. |
| fluid | Water, constant properties at the mixed 25.8 °C, Boussinesq buoyancy, gravity down the branch. |

**[Gates](../GLOSSARY.md#gate "A pass/fail limit on a result, written down before any run.")**, fixed before the first run, and the stored results against them:

| quantity | limit | value | verdict |
|---|---|---|---|
| G1 mean U, 1.6 D, horizontal (k1) | ≥ 80 % of the points within 2 × their plotted bar | 75% of 36 | **miss** |
| G1 mean U, 1.6 D, vertical (k1) | ≥ 80 % of the points within 2 × their plotted bar | 56% of 34 | **miss** |
| G2 mean T* (k1) | ≥ 80 % within 2 × the plotted bar | 90% of 21 | pass |
| G3 RMS T* (k1) | ≥ 80 % within a factor 2, where the RMS is ≥ 5 × its bar | 100% of 18 | pass |

<picture><source media="(prefers-color-scheme: dark)" srcset="gates-dark.svg"><img src="gates.svg" width="100%" alt="Each gate: the share of its band the stored result uses"></picture>

<picture><source media="(prefers-color-scheme: dark)" srcset="figure-dark.png"><img src="figure.png" width="100%" alt="Thermal mixing in a T-junction (Vattenfall): the results graph"></picture>

**Run it** from a clone of the repository, in its top folder: a `pip install` of hexmesh has no `validation` ([the setup](../../README.md#validate-or-volunteer)).

```bash
python3 -m validation run vattenfall_tee   # its quickest level, k1: about 13.8 h (--np 4)
```

On Windows: `py -m validation run vattenfall_tee`.  Every level: `python3 -m validation show vattenfall_tee`.

More: [the words](../GLOSSARY.md) · [every number](RESULTS.md).

## For maintainers: how this case runs

The sheet above is the whole result.  Below: the method, the set-up, and how the case is run and checked.

<!-- sheet:end -->

Cold water (9.0 l/s, 19 °C) runs along a 140 mm pipe and meets hot water
(6.0 l/s, 36 °C) from a 100 mm branch on top: the OECD/NEA–Vattenfall
T-junction benchmark [oecdnea_2009; smith_and_mahaffy_etal_2011].  The
question: does hexmesh's tee, with a large-eddy simulation, reproduce
the measured mixing, that is the velocity after the tee and the wall
temperature downstream?  (Task 0120.)

**Status: in progress** ([RESULTS.md](RESULTS.md)).  k1 is stored and
compared with G1–G3, *reported, k1; the gates are judged at k2*: the
wall temperature passes both temperature gates, and the mean velocity
1.6 D after the tee misses G1 on both lines.

**Open to volunteers: `k2`** ([its card in VOLUNTEERS.md](../VOLUNTEERS.md)).
k2 (1.39 M cells) is the level the gates are judged at.  30 s of flow
take about 120 h on 4 cores, which our one desktop can't spare.

## The model

| | |
|---|---|
| Geometry | origin where the axes cross; the cold inlet at x = −3 D2 and the hot at z = 3.1 D1 (the measured inflow planes); the outlet 22 D2 downstream |
| Mesh | one `Tee` (r/R = 0.714) and three `Straight` legs; levels k = 1, 2, 3 with 0.29, 1.39 and 3.64 M cells; wall cell 0.6 mm (y⁺ ≈ 30) |
| Solver | OpenFOAM v2406, `buoyantPimpleFoam`: LES (WALE), Boussinesq buoyancy, `dpdt no` |
| Inlets | the measured LDV profiles (`data/`), axisymmetric, scaled to the flow rates |
| Walls | no slip, Spalding wall function, adiabatic |
| Time | 5 s to settle, 25 s averaged |

The temperature is not a passive scalar.  The report reads the top
thermocouples' slow approach to the mixed temperature as stratification
that the turbulence overcomes downstream.  The density difference is
0.5 %, and the bulk Richardson number 0.007.  v1912's buoyant solvers
diverge on non-orthogonal meshes, so the case needs v2406
(`docs/integrations/openfoam.md`).

## Running it

It runs as six stages (`mesh.py`, `problem.json`, `openfoam.py`,
`quantities.py`; see [validation/MAINTAINING.md](../MAINTAINING.md#how-a-case-runs)).

```bash
python3 -m validation run vattenfall_tee --level k1 --np 4 --runner docker:opencfd/openfoam-default:2406
python3 validation/vattenfall_tee/run.py --levels k1_smoke --np 4    # every stage, 0.5 s of flow
```

k1 runs 30 s of flow in about 14 h on 4 cores.  `k1_smoke` runs every
stage on k = 1 for 0.5 s, in about 25 minutes: it checks the chain, not
the physics.  A run goes in 0.5 s chunks and resumes from the latest
one.

## Files

| file | what |
|---|---|
| `problem.json` | geometry, inlets, water, stations, times |
| `mesh.py` | the levels (mesh stage) |
| `openfoam.py` | setup, run (chunked), extract (averaged fields on the PIV lines and at the thermocouples) |
| `quantities.py` | evaluate: differences against `data/`, and the gates G1–G3 |
| `run.py` | the driver: levels and stages |
| `data/` | the inlet tables and the digitised downstream measurements, with their provenance |
| `volunteer.json` | the k = 2 card |

The measured data are Vattenfall R&D's, cited with their permission as
the report states (`data/README.md`).
