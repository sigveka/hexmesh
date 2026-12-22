# Pulsatile flow through the cosine constriction (Varghese et al., Part 2)

<!-- sheet:start -->

> **The question.** Does pulsating laminar flow through the same smooth 75 % constriction reproduce a published simulation of the flow at twelve moments in the cycle?

| | |
|---|---|
| Verdict | **accepted**: passed its gates; throat peak at peak flow −1.3 % from the DNS; the five flow features of its §3.1 as in the DNS |
| Reference | [V2](../GLOSSARY.md#v1v4 "How strong a case's reference is, strongest first"): DNS, Part 2: axial velocity profiles at six phases, x/D -2 ... 15 (Purdue CFD Lab database, Axi_puls) |
| [Gates](../GLOSSARY.md#gate "A pass/fail limit on a result, written down before any run.") | 2 checked from the stored results: 2 pass, 0 [misses](../GLOSSARY.md#miss "A gate that a case doesn't meet.") |

**Note.** Inlet: eq. 2.1 of the paper (Womersley), as stated.  The database's own x = -2D profiles differ from it by up to 0.145 u_c at the phases their flow rates give.  So the station-by-station profile RMS is reported, not gated.

<picture><source media="(prefers-color-scheme: dark)" srcset="img/sketch-dark.svg"><img src="img/sketch.svg" width="100%" alt="The geometry, dimensioned"></picture>

**Conditions**

| where | what |
|---|---|
| inlet | The exact Womersley profile, pulsating (Womersley number 7.5; the oscillating part 0.667 times the steady part). |
| wall | No slip; the cosine constriction of the steady case. |
| outlet | Pressure 0. |
| fluid | Run period after period until each period repeats the one before. |

**[Gates](../GLOSSARY.md#gate "A pass/fail limit on a result, written down before any run.")**, fixed before the first run, and the stored results against them:

| quantity | limit | value | verdict |
|---|---|---|---|
| throat peak, k3 | within 5% of the DNS and above 3.65 u_c | 4.566, -1.3% | pass |
| flow features of §3.1 | present, as in the DNS | 5 of 5 present | pass |

<picture><source media="(prefers-color-scheme: dark)" srcset="gates-dark.svg"><img src="gates.svg" width="100%" alt="Each gate: the share of its band the stored result uses"></picture>

<picture><source media="(prefers-color-scheme: dark)" srcset="figure-dark.png"><img src="figure.png" width="100%" alt="Pulsatile flow through the cosine constriction (Varghese et al., Part 2): the results graph"></picture>

<picture><source media="(prefers-color-scheme: dark)" srcset="img/coarse-dark.png"><img src="img/coarse.png" width="60%" alt="The mesh, its named groups coloured"></picture>

**Run it** from a clone of the repository, in its top folder: a `pip install` of hexmesh has no `validation` ([the setup](../../README.md#validate-or-volunteer)).

```bash
python3 -m validation run stenosis_pulsatile   # its quickest level, coarse: about 5 min (one period)
```

On Windows: `py -m validation run stenosis_pulsatile`.  Every level: `python3 -m validation show stenosis_pulsatile`.

More: [the words](../GLOSSARY.md) · [every number](RESULTS.md).

## For maintainers: how this case runs

The sheet above is the whole result.  Below: the method, the set-up, and how the case is run and checked.

<!-- sheet:end -->

Pulsatile laminar flow through a 75 % smooth cosine stenosis, against
the DNS of Varghese, Frankel & Fischer (2007), Part 2
([`varghese_and_frankel_etal_2007b`]; Purdue CFD Lab database).  The first time-dependent validation with a
fitting, and the canonical vascular case.  It combines
the steady case's mesh (`validation/stenosis/`, task 0032) with the
Womersley inlet (`validation/womersley/`, task 0067).

It runs as six stages (`mesh.py`, `problem.json`, `openfoam.py`,
`quantities.py`; see [validation/MAINTAINING.md](../MAINTAINING.md#how-a-case-runs)).
A level at Co 0.25, `<level>-co0.25`, starts from its base level's
directory, so run the base level first and keep it.

```bash
python3 -m validation run stenosis_pulsatile --level coarse --runner docker:opencfd/openfoam-default:2406
python3 validation/stenosis_pulsatile/run.py --levels coarse --periods-max 1   # ~5 min
python3 validation/stenosis_pulsatile/run.py --levels coarse k2 k3 --dt-halved k2 \
    --np 4 --json out.json                                                     # ~1 day
python3 -m pytest -m openfoam tests/validation_suite/test_validation.py -k pulsatile            # one period
```

Needs Docker and the `opencfd/openfoam-default:2406` image
(`--openfoam`).  The database files carry no licence: they are
downloaded into `<work>/reference/` at run time (or `--reference DIR`),
never committed.  Cases go to `validation/stenosis_pulsatile/work/`
(git-ignored), or to `--work DIR`.

**Open to volunteers: `k4`** ([VOLUNTEERS.md](../VOLUNTEERS.md)), the
steady case's 981 504-cell mesh.  Over coarse, k2 and k3 the throat
peak's observed order is 1.05 against the schemes' 2: the coarse level
is outside the asymptotic range.  k4 gives k2–k4, three levels without
it.  Its run solves k2 from rest to periodic (3 periods, about 3 h) and
maps that onto k4 with `mapFields`.  Then it runs k4 period by period
until it is periodic: about 25–30 h a period on 4 cores, so 2–3 days in
all.

## Case

| | |
|---|---|
| Geometry | task 0032's: cosine stenosis s₀ = 0.25 (throat D/2), L = 2 D, 3 D upstream and 16 D downstream of the throat, D = 1 |
| Inlet | the paper's eq. 2.1 as stated, the Womersley profile u/u_c = (1 − r²) + A·Im{[1 − J₀(i^{3/2} α r)/J₀(i^{3/2} α)] e^{iωt}}: α = 7.5, A = 0.667, Re = 600 on the mean centreline velocity (u_c = 1, ν = 1/600, bulk Re 300), ω = 0.375, T = 16.755.  `timeVaryingMappedFixedValue`, `mapMethod nearest`, boundaryData written by Python every T/480 (0067's machinery) |
| Other boundaries | outlet p = 0, U zero gradient; wall no-slip |
| Start | from rest; periodic after 3 periods at every level |
| Levels | task 0032's `refined(k)`, k = 1 ("coarse"), 2, 3: 15 336 / 122 688 / 414 072 cells |
| Solver | `pimpleFoam` (v2406), laminar, `backward` in time, `limitedLinearV 1`; `adjustTimeStep` at Co 0.5; 3 pressure correctors, 1 non-orthogonal corrector |
| Periodic | the centreline velocity at every sampled phase changes by less than 0.5 % of its peak between periods |

## Phases

The paper gives t/T ≈ 0.09 + k/6 for the database's six files, read
from its fig. 1 (±0.01).  Each file's flow rate is conserved along the
straight pipe, so it fixes the file's phase on the inlet waveform more
precisely (the root nearer the nominal phase; the median over the
stations with |x| > 1 D, where the database's profiles keep the flow
rate to 0.3 %):

| file | nominal t/T | from flow rate |
|---|---|---|
| `vel_p1.dat` | 0.090 | 0.052 |
| `vel_p2.dat` (peak flow) | 0.257 | 0.263 |
| `vel_p3.dat` | 0.423 | 0.418 |
| `vel_p4.dat` | 0.590 | 0.563 |
| `vel_p5.dat` (minimum) | 0.757 | 0.755 |
| `vel_p6.dat` | 0.923 | 0.892 |

The run writes at both sets of phases.  The comparison uses the
flow-rate phases.  At the nominal phases, p4 and p6 differ from the DNS
by up to 0.36 and 0.40 u_c; at the flow-rate phases, by up to 0.08 and
0.09 (k2).

## Measurement

Sampled by a `sets` function object at each target time (`cellPoint`
interpolation):
- **axis:** the centreline velocity along x (3 801 points);
- **probe:** the axial velocity at r = 0.48 D along x, the database's
  last point before the wall: reverse flow downstream (separation and
  its extent) and upstream (x in −2.5 … −1 D);
- **stations:** the axial velocity across the diameter at x/D = −2, 0,
  1, 2, 3, 4, 6, 10: RMS and max difference from the DNS on our points;
  the profile against its mirror image (axisymmetry); at −2 D, the
  departure from the exact Womersley profile.

Richardson extrapolation of the throat peak over the three levels
(ratios 2 and 3/2, the non-constant form of
[`celik_and_ghia_etal_2008`]).

## The database's inlet differs from eq. 2.1

The DNS's own x = −2 D profiles differ from the Womersley inlet by
0.03–0.145 u_c (max), at the phases their flow rates give; ours by 0.004–0.013
u_c at k3, falling with refinement.  At peak flow the DNS centreline
(1.696 u_c) exceeds the waveform's maximum at any phase (1.663).  And
the paper's §3.1 reports upstream centreline velocities below 0.3 u_c at
minimum flow, below eq. 2.1's minimum of 0.337.  No single scale, A or α
fits the six files.  So the DNS's upstream flow swings wider than the
stated inlet; whether through an unstated inlet, upstream influence or a
database artefact isn't known.  Per design's answer the inlet stays eq.
2.1 as stated, and the station-by-station profile RMS is reported, not
gated (RESULTS.md).

<!-- mesh:start -->
## Mesh

<!-- Generated by python3 docs/gallery/build.py --validation stenosis_pulsatile; don't edit between the markers. -->

<picture><source media="(prefers-color-scheme: dark)" srcset="img/coarse-dark.png"><img src="img/coarse.png" width="60%" alt="stenosis_pulsatile, coarse mesh"></picture>

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/coarse_section-dark.png"><img src="img/coarse_section.png" width="32%" alt="coarse: n_arc 6, n_radial 3, 142 axial layers"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/k2_section-dark.png"><img src="img/k2_section.png" width="32%" alt="k2: n_arc 12, n_radial 6, 284 axial layers"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/k3_section-dark.png"><img src="img/k3_section.png" width="32%" alt="k3: n_arc 18, n_radial 9, 426 axial layers"></picture></p>

Inlet cross-sections, left to right: coarse: n_arc 6, n_radial 3, 142 axial layers; k2: n_arc 12, n_radial 6, 284 axial layers; k3: n_arc 18, n_radial 9, 426 axial layers.

| Mesh | Cells | min SICN | min SJ (where) | max aspect |
|---|---|---|---|---|
| coarse | 15 336 | 0.365 | 0.772 (#1 Reducer) | 4.7 |
| k2 | 122 688 | 0.345 | 0.732 (#1 Reducer) | 4.8 |
| k3 | 414 072 | 0.338 | 0.718 (#1 Reducer) | 4.8 |

<!-- mesh:end -->

## Results

See [RESULTS.md](RESULTS.md).

*Background:* [decision 0012](../../docs/decisions/0012-openfoam-validation-cases.md) · [task 0068](../../docs/tasks/0068-validation-pulsatile-stenosis.md) · [decision 0018](../../docs/decisions/0018-future-vascular-networks.md).
