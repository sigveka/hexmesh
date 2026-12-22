# Smooth cosine constriction, Re = 500

<!-- sheet:start -->

> **The question.** Does steady laminar flow through a smooth 75 % constriction, meshed by hexmesh, reproduce a published high-accuracy simulation of the jet and the recirculation behind it?

| | |
|---|---|
| Verdict | **accepted**: passed its gates; reattachment 10.97 D vs the database's 11.03 D (−0.5 %) |
| Reference | [V2](../GLOSSARY.md#v1v4 "How strong a case's reference is, strongest first"): DNS, Part 1: centreline velocity and reattachment (Purdue CFD Lab database) |
| [Gates](../GLOSSARY.md#gate "A pass/fail limit on a result, written down before any run.") | 3 checked from the stored results: 3 pass, 0 [misses](../GLOSSARY.md#miss "A gate that a case doesn't meet.") |

<picture><source media="(prefers-color-scheme: dark)" srcset="img/sketch-dark.svg"><img src="img/sketch.svg" width="100%" alt="The geometry, dimensioned"></picture>

<picture><source media="(prefers-color-scheme: dark)" srcset="img/flow_k2-dark.png"><img src="img/flow_k2.png" width="100%" alt="The flow on a plane through the geometry, level k2"></picture>

**Conditions**

| where | what |
|---|---|
| inlet | The developed laminar profile, 3 D upstream of the constriction, Re = 500. |
| wall | No slip; the pipe narrows to half its radius over 2 D (a cosine shape). |
| outlet | Pressure 0, 16 D downstream. |

**[Gates](../GLOSSARY.md#gate "A pass/fail limit on a result, written down before any run.")**, fixed before the first run, and the stored results against them:

| quantity | limit | value | verdict |
|---|---|---|---|
| reattachment, u(0.48 D) = 0 (k4) | within 5% of the database's | 10.970 D, -0.49% | pass |
| reattachment, τ_w = 0 (k4) | within 5% of the database's | 11.402 D, +3.42% | pass |
| centreline, x/D = −2 … 15 | within 2% of the DNS peak | 0.93% at 3 D (3 of 18 stations extrapolated) | pass |

<picture><source media="(prefers-color-scheme: dark)" srcset="gates-dark.svg"><img src="gates.svg" width="100%" alt="Each gate: the share of its band the stored result uses"></picture>

<picture><source media="(prefers-color-scheme: dark)" srcset="figure-dark.png"><img src="figure.png" width="100%" alt="Smooth cosine constriction, Re = 500: the results graph"></picture>

<picture><source media="(prefers-color-scheme: dark)" srcset="img/k2-dark.png"><img src="img/k2.png" width="60%" alt="The mesh, its named groups coloured"></picture>

**Run it** from a clone of the repository, in its top folder: a `pip install` of hexmesh has no `validation` ([the setup](../../README.md#validate-or-volunteer)).

```bash
python3 -m validation run stenosis   # its quickest level, k2: about 13 min of solver time (k2)
```

On Windows: `py -m validation run stenosis`.  Every level: `python3 -m validation show stenosis`.

More: [the words](../GLOSSARY.md) · [every number](RESULTS.md).

## For maintainers: how this case runs

The sheet above is the whole result.  Below: the method, the set-up, and how the case is run and checked.

<!-- sheet:end -->

Steady laminar flow through a 75 %-area axisymmetric constriction, meshed
by hexmesh with a profiled `Reducer`, compared with the DNS of Varghese,
Frankel & Fischer (2007), Part 1.

It runs as six stages (`mesh.py`, `problem.json`, `openfoam.py`,
`quantities.py`; see [validation/MAINTAINING.md](../MAINTAINING.md#how-a-case-runs)).
To measure a kept level again, rerun its extract and evaluate stages.

```bash
python3 -m validation run stenosis --level k2 --runner docker:opencfd/openfoam-default:2406
python3 validation/stenosis/run.py --levels k2 --np 4      # one level
python3 validation/stenosis/run.py --np 4 --json out.json   # k = 2, 3, 4 (about 7 h)
python3 -m pytest -m openfoam tests/validation_suite/test_validation.py -k stenosis
```

Runs OpenFOAM v2406 in Docker (`opencfd/openfoam-default:2406`) by
default; `--openfoam` or `HEXMESH_OPENFOAM` choose another runner.  The
stored levels are v2406's; v1912 gave the same results
([RESULTS.md](RESULTS.md#v1912-and-v2406)).  Cases go to
`validation/stenosis/work/<level>/` (git-ignored), or to `--work DIR`.

**Status: accepted** ([RESULTS.md](RESULTS.md)): reattachment 10.97 D
against the DNS's 11.03 D, centreline within 0.93 % of the DNS peak.

**Open to volunteers: `k5` and `k6`** ([VOLUNTEERS.md](../VOLUNTEERS.md)).
k2–k4 converge oscillatorily (u_peak and both reattachment lengths go up,
then down), so they give no observed order and no GCI.  k5 (1.9 M cells,
about 20 h on 4 cores) and k6 (3.3 M, about 50 h) test whether the finer
series turns monotone; if it does, k3–k5 and k4–k6 give the order, the
extrapolated values and the GCI by the same method.  Both start from
rest, as the stored levels did: no k4 state is kept to map from, and
remaking it costs 5 h.

## Case

| | |
|---|---|
| Geometry | D = 1; R(x) = D/2 · [1 − s0 (1 + cos(2πx/L))] for \|x\| ≤ L/2, s0 = 0.25, L = 2 D (paper eq. 2.1); throat at x = 0 |
| Domain | 3 D upstream and 16 D downstream of the throat (paper p. 5) |
| Fluid | Re = 500 on D and the mean inlet velocity Ū = 1, so ν = 1/500 |
| Boundary conditions | inlet `fixedValue` U, parabolic u = 2Ū(1 − r²/R²) per face, scaled to the discrete flow rate (paper eq. 2.3); p `zeroGradient`.  Outlet p = 0, U `zeroGradient`; wall `noSlip` |
| Mesh | straight 2 D (16 layers, graded toward the constriction), `Reducer` with `profile=Profile.cosine(0.25)` (36 layers), straight 12 D (80 layers, graded from the constriction's spacing), straight 3 D (10 layers) |
| Levels | `Assembly.refined(k)`, k = 2 / 3 / 4: `n_arc` 12 / 18 / 24, `n_radial` 6 / 9 / 12, 284 / 426 / 568 axial layers.  k = 1 (`coarse`) has no steady axisymmetric state and is only for the pipeline test |
| Solver | `pimpleFoam` from rest, laminar, Euler, Co 0.8, 2 pressure correctors; the Poiseuille case's schemes (`Gauss limitedLinearV 1`) and solvers, no relaxation.  It runs in chunks of 5 time units until the centreline and both reattachment measures change by less than 0.1 % over one chunk.  `simpleFoam` doesn't converge on this case: its iteration is unstable around the steady state (`docs/integrations/openfoam.md`) |

<!-- mesh:start -->
## Mesh

<!-- Generated by python3 docs/gallery/build.py --validation stenosis; don't edit between the markers. -->

<picture><source media="(prefers-color-scheme: dark)" srcset="img/k2-dark.png"><img src="img/k2.png" width="60%" alt="stenosis, k2 mesh"></picture>

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/k2_section-dark.png"><img src="img/k2_section.png" width="32%" alt="k2: n_arc 12, n_radial 6, 284 axial layers"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/k3_section-dark.png"><img src="img/k3_section.png" width="32%" alt="k3: n_arc 18, n_radial 9, 426 axial layers"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/k4_section-dark.png"><img src="img/k4_section.png" width="32%" alt="k4: n_arc 24, n_radial 12, 568 axial layers"></picture></p>

Inlet cross-sections, left to right: k2: n_arc 12, n_radial 6, 284 axial layers; k3: n_arc 18, n_radial 9, 426 axial layers; k4: n_arc 24, n_radial 12, 568 axial layers.

| Mesh | Cells | min SICN | min SJ (where) | max aspect |
|---|---|---|---|---|
| k2 | 122 688 | 0.345 | 0.732 (#1 Reducer) | 4.8 |
| k3 | 414 072 | 0.338 | 0.718 (#1 Reducer) | 4.8 |
| k4 | 981 504 | 0.334 | 0.710 (#1 Reducer) | 4.8 |

<!-- mesh:end -->

## Reference

The [Purdue CFD Lab database](https://engineering.purdue.edu/CFDLAB/DNS_stenoticflow_database/main.html),
axisymmetric steady flow, Re = 500 (`Axi_stdy/Re500/vel.dat`): radial
profiles of (u, v, w) at x/D = −2 … 15, 1 D apart, normalised by 0.5.
It carries no licence, so it isn't in the repository.  `run.py`
downloads it into the work directory once; `--reference FILE` takes a
local copy, `--no-reference` skips the comparison.

The database has no wall shear stress.  The reference reattachment point
is where the axial velocity at r = 0.48 D (the last point before the
wall) turns positive, interpolated between stations: 11.0 D.

## Post-processing (Python, from the ASCII case files)

OpenFOAM function objects abort on this build (`docs/integrations/openfoam.md`).

- **Centreline velocity:** per axial slab, u = c0 + c2 r² fitted to the
  cells within 0.2 R(x) of the axis; c0 is the centreline value.  A
  wider window biases it high past the throat (RESULTS.md, *Measures*).
- **Separation and reattachment:** sign changes of the axial wall shear
  stress, ν u_t / d from each wall cell, averaged per slab.
- **Reattachment as the database measures it:** where the axial velocity
  at r = 0.48 D turns positive, from a fit to the outer cells that
  vanishes at the wall; continuous in x and sampled at the 1 D stations.
- **Comparison:** the centreline at the database stations, as a fraction
  of the DNS peak; reattachment against 11.0 D like with like; Richardson
  extrapolation over the three levels at the ratios 4/3 and 3/2
  [celik_and_ghia_etal_2008].

*Background:* [decision 0012](../../docs/decisions/0012-openfoam-validation-cases.md) · [task 0032](../../docs/tasks/0032-validation-stenosis.md).
