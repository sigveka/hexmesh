# Laminar 90° square-duct bend (Taylor, Whitelaw & Yianneskis, Re 790)

<!-- sheet:start -->

> **The question.** Does developing laminar flow through a strongly curved bend of square section, meshed by hexmesh, reproduce measured velocity profiles?

| | |
|---|---|
| Verdict | **accepted**: passed its gates; peak velocity at the measured position at six stations; peak U/V_c converging (GCI ≤ 0.05 %) |
| Reference | [V3](../GLOSSARY.md#v1v4 "How strong a case's reference is, strongest first"): Taylor, Whitelaw & Yianneskis (1981) (NASA CR-3367, Table I) |
| [Gates](../GLOSSARY.md#gate "A pass/fail limit on a result, written down before any run.") | 8 checked from the stored results: 8 pass, 0 [misses](../GLOSSARY.md#miss "A gate that a case doesn't meet.") |

<picture><source media="(prefers-color-scheme: dark)" srcset="img/sketch-dark.svg"><img src="img/sketch.svg" width="100%" alt="The geometry, dimensioned"></picture>

<picture><source media="(prefers-color-scheme: dark)" srcset="img/flow_matched_k2-dark.png"><img src="img/flow_matched_k2.png" width="100%" alt="The flow on a plane through the geometry, level matched_k2"></picture>

**Conditions**

| where | what |
|---|---|
| inlet | A uniform velocity of 19.8 mm/s (Re = 790 on the 40 mm side), upstream of the bend as in the rig. |
| wall | No slip; the bend's inner and outer radii are 72 and 112 mm. |
| outlet | Pressure 0, downstream of the bend. |

**[Gates](../GLOSSARY.md#gate "A pass/fail limit on a result, written down before any run.")**, fixed before the first run, and the stored results against them:

| quantity | limit | value | verdict |
|---|---|---|---|
| matched inlet: peak U/V_c on the symmetry plane, theta=60 (k = 1, 2, 3) | converging, as measured | GCI 0.05% | pass |
| matched inlet: peak U/V_c on the symmetry plane, theta=77.5 (k = 1, 2, 3) | converging, as measured | GCI 0.01% | pass |
| matched inlet, theta=30: peak position on the symmetry plane (k = 3) | at the measured gapwise point | g = 0.5 (measured 0.5) | pass |
| matched inlet, theta=60: peak position on the symmetry plane (k = 3) | at the measured gapwise point | g = 0.3 (measured 0.3) | pass |
| matched inlet, theta=77.5: peak position on the symmetry plane (k = 3) | at the measured gapwise point | g = 0.1 (measured 0.1) | pass |
| matched inlet, xh=+0.25: peak position on the symmetry plane (k = 3) | at the measured gapwise point | g = 0.1 (measured 0.1) | pass |
| matched inlet, xh=+0.40: peak position on the symmetry plane (k = 3) | at the measured gapwise point | g = 0.1 (measured 0.1) | pass |
| matched inlet, xh=-0.25: peak position on the symmetry plane (k = 3) | at the measured gapwise point | g = 0.5 (measured 0.5) | pass |

<picture><source media="(prefers-color-scheme: dark)" srcset="figure-dark.png"><img src="figure.png" width="100%" alt="Laminar flow in a 90° square-duct bend, Re 790: the results graph"></picture>

<picture><source media="(prefers-color-scheme: dark)" srcset="img/k1-dark.png"><img src="img/k1.png" width="60%" alt="The mesh, its named groups coloured"></picture>

**Run it** from a clone of the repository, in its top folder: a `pip install` of hexmesh has no `validation` ([the setup](../../README.md#validate-or-volunteer)).

```bash
python3 -m validation run square_bend   # its quickest level, rig_k1; quick, for matched_k1: 13 min* (matched inlet)
```

On Windows: `py -m validation run square_bend`.  Every level: `python3 -m validation show square_bend`.

More: [the words](../GLOSSARY.md) · [every number](RESULTS.md).

## For maintainers: how this case runs

The sheet above is the whole result.  Below: the method, the set-up, and how the case is run and checked.

<!-- sheet:end -->

Developing laminar flow through a strongly curved bend of square section,
against LDV measurements (V3).

It runs as six stages (`mesh.py`, `problem.json`, `openfoam.py`,
`quantities.py`; see [validation/MAINTAINING.md](../MAINTAINING.md#how-a-case-runs)).
The inlet match is a level of its own, `inlet_k2`; its result is stored as
`results.json`'s `inlet`, which the matched levels take.

```bash
python3 -m validation run square_bend --level rig_k1 --runner docker:opencfd/openfoam-default:2406
python3 validation/square_bend/run.py --np 4             # inlet match, then both inlets at k = 1, 2, 3
python3 -m validation.tools.recheck square_bend           # gates, from results.json
```

The runs need OpenFOAM v2406 (Docker `opencfd/openfoam-default:2406` by
default).

## Case

| | |
|---|---|
| Duct | 40 × 40 mm (D_h = 40 mm), bend radii 72 / 112 mm (mean 92 mm, radius ratio 2.3), 90°, 10 D_h downstream to a zero-pressure outlet |
| Flow | V_c = 0.0198 m/s, Re = V_c D_h / ν = 790 (De 368), laminar steady `simpleFoam` (SIMPLEC, `linearUpwind`) |
| Inlets | **matched** (gated): a plug 12.6 D_h before the bend, the distance whose developing profile in a straight duct best matches X_H = −0.50 alone (`match_inlet`, k = 2), so X_H = −0.50 is its calibration station and isn't gated.  **rig** (a reported sensitivity): a plug at the contraction exit, 7.5 D_h before the bend.  `--inlets matched rig` |
| Mesh | hexmesh's H section (`layout="h"`, decision 0036), graded to every wall: `first_cell` D_h/120 at k = 1; 12 cells per side; k = 1, 2, 3 by `refined(k)` |
| Comparison | U/V_c (and V/V_c) at every point of Table I, interpolated linearly in the cell centres' Delaunay tetrahedra; RMS per station; the gapwise peak on the symmetry plane |

The station coordinates: g = (r − r_o)/(r_i − r_o) runs from the outer
wall (0) to the inner (1); z/z½ runs from the symmetry plane.  V is
positive toward the inner wall.

Data: [data/README.md](data/README.md).  Results: [RESULTS.md](RESULTS.md).
<!-- mesh:start -->
## Mesh

<!-- Generated by python3 docs/gallery/build.py --validation square_bend; don't edit between the markers. -->

<picture><source media="(prefers-color-scheme: dark)" srcset="img/k1-dark.png"><img src="img/k1.png" width="60%" alt="square_bend, k1 mesh"></picture>

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/k1_section-dark.png"><img src="img/k1_section.png" width="48%" alt="k = 1: 12 cells per side"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/k2_section-dark.png"><img src="img/k2_section.png" width="48%" alt="k = 2: 24 cells per side"></picture></p>

Inlet cross-sections, left to right: k = 1: 12 cells per side; k = 2: 24 cells per side.

| Mesh | Cells | min SICN | min SJ (where) | max aspect |
|---|---|---|---|---|
| k1 | 18 576 | 0.091 | 0.999 (#1 Bend) | 24.2 |
| k2 | 148 608 | 0.071 | 1.000 (#1 Bend) | 31.7 |

<!-- mesh:end -->

*Background:* [decision 0012](../../docs/decisions/0012-openfoam-validation-cases.md) · [task 0072](../../docs/tasks/0072-validation-laminar-square-bend.md).
