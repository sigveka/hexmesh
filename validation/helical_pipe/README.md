# Laminar flow in a helical pipe (the SIET coil)

<!-- sheet:start -->

> **The question.** Does laminar flow through a helically coiled tube, meshed by hexmesh along the helix, give the friction factor of the coil's validated correlation?

| | |
|---|---|
| Verdict | **accepted**: passed its gates; f within 0.6 % of Ito at n_arc 24 (Re 1800 to 3000), converging at order 1.8 to 1.9; GCI at most 1.4 % |
| Reference | [V3](../GLOSSARY.md#v1v4 "How strong a case's reference is, strongest first"): [De Amicis et al. (2014)](https://doi.org/10.1016/j.pnucene.2014.05.019) (the SIET coil; Ito (1959) as their eq. 2; Fig. 12 digitised in data/) |
| [Gates](../GLOSSARY.md#gate "A pass/fail limit on a result, written down before any run.") | 7 checked from the stored results: 7 pass, 0 [misses](../GLOSSARY.md#miss "A gate that a case doesn't meet.") |

<picture><source media="(prefers-color-scheme: dark)" srcset="img/flow_re1800_n8-dark.png"><img src="img/flow_re1800_n8.png" width="100%" alt="The flow on a plane through the geometry, level re1800_n8"></picture>

**Conditions**

| where | what |
|---|---|
| inlet | The developed laminar profile, at Re 1800, 2400 or 3000 by level, after a straight 5 d lead-in. |
| wall | No slip; a 12.53 mm tube coiled on a 0.5 m radius, 0.8 m pitch, four turns. |
| outlet | Pressure 0. |

**[Gates](../GLOSSARY.md#gate "A pass/fail limit on a result, written down before any run.")**, fixed before the first run, and the stored results against them:

| quantity | limit | value | verdict |
|---|---|---|---|
| spline vs helix, 32 points per turn | within 0.1% of d | 3.41e-04 d | pass |
| Re 1800: f (n_arc 12, 16, 24) | converging | GCI 0.55% | pass |
| Re 1800: f (n_arc 24) | within 5% of Ito | -0.27% | pass |
| Re 2400: f (n_arc 12, 16, 24) | converging | GCI 0.95% | pass |
| Re 2400: f (n_arc 24) | within 5% of Ito | +0.26% | pass |
| Re 3000: f (n_arc 12, 16, 24) | converging | GCI 1.44% | pass |
| Re 3000: f (n_arc 24) | within 5% of Ito | +0.53% | pass |

<picture><source media="(prefers-color-scheme: dark)" srcset="gates-dark.svg"><img src="gates.svg" width="100%" alt="Each gate: the share of its band the stored result uses"></picture>

<picture><source media="(prefers-color-scheme: dark)" srcset="figure-dark.png"><img src="figure.png" width="100%" alt="Laminar flow in a helical pipe (the SIET coil): the results graph"></picture>

<picture><source media="(prefers-color-scheme: dark)" srcset="img/n12-dark.png"><img src="img/n12.png" width="60%" alt="The mesh, its named groups coloured"></picture>

**Run it** from a clone of the repository, in its top folder: a `pip install` of hexmesh has no `validation` ([the setup](../../README.md#validate-or-volunteer)).

```bash
python3 -m validation run helical_pipe   # its quickest level, re1800_n8
```

On Windows: `py -m validation run helical_pipe`.  Every level: `python3 -m validation show helical_pipe`.

More: [the words](../GLOSSARY.md) · [every number](RESULTS.md).

## For maintainers: how this case runs

The sheet above is the whole result.  Below: the method, the set-up, and how the case is run and checked.

<!-- sheet:end -->

Steady laminar flow through a helically coiled tube, meshed as a
`SplinePipe` through points on the exact helix.  It is checked against
Ito's laminar correlation, which De Amicis et al. (2014) validated on
this coil (V3).

It runs as six stages (`mesh.py`, `problem.json`, `openfoam.py`,
`quantities.py`; see [validation/MAINTAINING.md](../MAINTAINING.md#how-a-case-runs)).

```bash
python3 -m validation run helical_pipe --level re1800_n8 --runner docker:opencfd/openfoam-default:2406
python3 validation/helical_pipe/run.py --np 4          # 3 Re × n_arc 12, 16, 24 (24 from mapped 16)
# resumable: run it again with the same --work after an interruption
python3 -m validation.tools.recheck helical_pipe        # gates, from results.json
```

The runs need OpenFOAM v2406 (Docker `opencfd/openfoam-default:2406` by
default).

## Case

| | |
|---|---|
| Coil | De Amicis et al. (2014), Table 2: d = 12.53 mm, helix diameter 1 m, pitch 0.8 m/turn (κa = 0.0118, λ = 0.255); 4 turns after a 5 d straight |
| Centreline | a `SplinePipe` through 32 points per turn, clamped to the helix tangent at both ends; within 3.4e-4 d of the helix |
| Flow | steady laminar `simpleFoam` (SIMPLEC, `linearUpwind`); Poiseuille inlet profile (an `expression` boundary value); zero pressure at the outlet |
| Re | 1800, 2400, 3000 (De 201, 269, 336), inside the measured laminar range (Re 1750–3200) |
| Levels | n_arc 12, 16, 24 (core n_radial = n_arc/2), with 195, 260, 390 layers per turn; n_arc 8 (130) reported, not gated |
| f | from turn-averaged pressure: f_D = Δp d / (L_turn ½ u_b²) between consecutive turns.  The helical symmetry makes the difference of turn means exactly one turn's drop.  u_b and Re come from the bulk velocity the mesh carries.  Gated on turns 2 → 3 |
| Reference | Ito (1959): f_c/f_s = 21.5 De / (1.56 + log₁₀ De)^5.73, De = Re √(r/R), f_s = 64/Re |

Data: [data/README.md](data/README.md) (Fig. 12, digitised).  Results:
[RESULTS.md](RESULTS.md).
<!-- mesh:start -->
## Mesh

<!-- Generated by python3 docs/gallery/build.py --validation helical_pipe; don't edit between the markers. -->

<picture><source media="(prefers-color-scheme: dark)" srcset="img/n12-dark.png"><img src="img/n12.png" width="60%" alt="helical_pipe, n12 mesh"></picture>

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/n12_section-dark.png"><img src="img/n12_section.png" width="48%" alt="n_arc 12, 195 layers per turn"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/n16_section-dark.png"><img src="img/n16_section.png" width="48%" alt="n_arc 16, 260 layers per turn"></picture></p>

Inlet cross-sections, left to right: n_arc 12, 195 layers per turn; n_arc 16, 260 layers per turn.

| Mesh | Cells | min SICN | min SJ (where) | max aspect |
|---|---|---|---|---|
| n12 | 338 688 | 0.043 | 0.752 (#1 SplinePipe) | 40.3 |
| n16 | 803 328 | 0.043 | 0.741 (#1 SplinePipe) | 40.3 |

<!-- mesh:end -->

*Background:* [decision 0012](../../docs/decisions/0012-openfoam-validation-cases.md) · [task 0075](../../docs/tasks/0075-validation-helical-pipe.md).
