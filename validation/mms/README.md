# Manufactured solutions: conduction on every fitting

<!-- sheet:start -->

> **The question.** Does the error of a heat-conduction solution fall at the expected rate on the mesh of every hexmesh fitting, when the exact answer is a chosen smooth field?

| | |
|---|---|
| Verdict | **accepted**: passed its gates; L2 error falls on all 16 fittings; 5 converge at the straight's order, the rest reported |
| Reference | [V1](../GLOSSARY.md#v1v4 "How strong a case's reference is, strongest first"): manufactured: $T_m = \sin(a x + 0.3)\,\sin(b y + 0.7)\,\sin(c z + 1.1)$, source $S = (a^2 + b^2 + c^2)\,T_m$ |
| [Gates](../GLOSSARY.md#gate "A pass/fail limit on a result, written down before any run.") | 32 checked from the stored results: 32 pass, 0 [misses](../GLOSSARY.md#miss "A gate that a case doesn't meet.") |

**Conditions**

| where | what |
|---|---|
| every boundary | The temperature of the chosen exact field, face by face (a variant puts the exact heat flux on the walls instead). |
| inside | A heat source made so that the chosen field is the exact solution. |

**[Gates](../GLOSSARY.md#gate "A pass/fail limit on a result, written down before any run.")**, fixed before the first run, and the stored results against them:

| quantity | limit | value | verdict |
|---|---|---|---|
| straight: L2 error of T (k = 1, 2, 4) | falls with refinement | 0.0134, 0.00351, 0.00116 | pass |
| bend: L2 error of T (k = 1, 2, 4) | falls with refinement | 0.0139, 0.00368, 0.00103 | pass |
| miter: L2 error of T (k = 1, 2, 4) | falls with refinement | 0.00971, 0.00259, 0.000948 | pass |
| spline: L2 error of T (k = 1, 2, 4) | falls with refinement | 0.0246, 0.00717, 0.00193 | pass |
| reducer: L2 error of T (k = 1, 2, 4) | falls with refinement | 0.0133, 0.00442, 0.00181 | pass |
| transition: L2 error of T (k = 1, 2, 4) | falls with refinement | 0.0284, 0.0113, 0.00524 | pass |
| tee: L2 error of T (k = 1, 2, 4) | falls with refinement | 0.0135, 0.00482, 0.00201 | pass |
| tee_shells: L2 error of T (k = 1, 2, 4) | falls with refinement | 0.0148, 0.00519, 0.00216 | pass |
| stack_change: L2 error of T (k = 1, 2, 4) | falls with refinement | 0.0166, 0.00421, 0.0012 | pass |
| wye60: L2 error of T (k = 1, 2, 4) | falls with refinement | 0.0126, 0.00588, 0.00393 | pass |
| wye90: L2 error of T (k = 1, 2, 4) | falls with refinement | 0.0117, 0.00536, 0.00344 | pass |
| wye60_shell: L2 error of T (k = 1, 2, 4) | falls with refinement | 0.0119, 0.00545, 0.00389 | pass |
| wye90_shell: L2 error of T (k = 1, 2, 4) | falls with refinement | 0.0114, 0.00523, 0.00354 | pass |
| duct_tap_rect: L2 error of T (k = 1, 2) | falls with refinement | 0.0351, 0.0153 | pass |
| duct_tap_round: L2 error of T (k = 1, 2) | falls with refinement | 0.0353, 0.0152 | pass |
| duct: L2 error of T (k = 1, 2, 4) | falls with refinement | 0.0391, 0.00966, 0.00244 | pass |
| transition_loc: L2 error of T (k = 1, 2, 4) | falls with refinement | 0.0284, 0.0113, 0.00524 | pass |
| transition_lsq: L2 error of T (k = 1, 2, 4) | falls with refinement | 0.0287, 0.0101, 0.00384 | pass |
| transition_skew: L2 error of T (k = 1, 2, 4) | falls with refinement | 0.0284, 0.0113, 0.00524 | pass |
| tee_loc: L2 error of T (k = 1, 2, 4) | falls with refinement | 0.0135, 0.00482, 0.00201 | pass |
| tee_lsq: L2 error of T (k = 1, 2, 4) | falls with refinement | 0.0135, 0.00444, 0.00155 | pass |
| tee_skew: L2 error of T (k = 1, 2, 4) | falls with refinement | 0.0135, 0.00482, 0.00201 | pass |
| tee_shells_loc: L2 error of T (k = 1, 2, 4) | falls with refinement | 0.0148, 0.00519, 0.00216 | pass |
| tee_shells_lsq: L2 error of T (k = 1, 2, 4) | falls with refinement | 0.015, 0.00461, 0.00147 | pass |
| tee_shells_skew: L2 error of T (k = 1, 2, 4) | falls with refinement | 0.0148, 0.00519, 0.00216 | pass |
| miter_loc: L2 error of T (k = 1, 2, 4) | falls with refinement | 0.00971, 0.00259, 0.000948 | pass |
| miter_lsq: L2 error of T (k = 1, 2, 4) | falls with refinement | 0.0105, 0.0029, 0.000849 | pass |
| miter_skew: L2 error of T (k = 1, 2, 4) | falls with refinement | 0.00971, 0.00259, 0.000948 | pass |
| reducer_loc: L2 error of T (k = 1, 2, 4) | falls with refinement | 0.0133, 0.00442, 0.00181 | pass |
| reducer_lsq: L2 error of T (k = 1, 2, 4) | falls with refinement | 0.0136, 0.00443, 0.00165 | pass |
| reducer_skew: L2 error of T (k = 1, 2, 4) | falls with refinement | 0.0133, 0.00442, 0.00181 | pass |
| straight_lsq: L2 error of T (k = 1, 2, 4) | falls with refinement | 0.014, 0.00378, 0.00106 | pass |

<picture><source media="(prefers-color-scheme: dark)" srcset="figure-dark.png"><img src="figure.png" width="100%" alt="Manufactured solutions for conduction on every fitting: the results graph"></picture>

<picture><source media="(prefers-color-scheme: dark)" srcset="img/straight-dark.png"><img src="img/straight.png" width="60%" alt="The mesh, its named groups coloured"></picture>

**Run it** from a clone of the repository, in its top folder: a `pip install` of hexmesh has no `validation` ([the setup](../../README.md#validate-or-volunteer)).

```bash
python3 -m validation run mms   # its quickest level, duct_k1: about 7 min* (16 fittings)
```

On Windows: `py -m validation run mms`.  Every level: `python3 -m validation show mms`.

More: [the words](../GLOSSARY.md) · [every number](RESULTS.md).

## For maintainers: how this case runs

The sheet above is the whole result.  Below: the method, the set-up, and how the case is run and checked.

<!-- sheet:end -->

Steady conduction with a manufactured exact field, on the mesh of each
fitting (V1).  The harness has no physics to
model: it measures how the discretisation error falls on hexmesh's meshes,
fitting by fitting.

It runs as six stages (`mesh.py`, `problem.json`, `openfoam.py`,
`quantities.py`; see [validation/MAINTAINING.md](../MAINTAINING.md#how-a-case-runs)).
Levels are named `<case>_k<k>`.

```bash
python3 -m validation run mms --level tee_k2 --runner docker:opencfd/openfoam-default:2406
python3 validation/mms/run.py                          # 16 cases × k = 1, 2, 4
python3 validation/mms/run.py --cases tee bend --levels 1 2 --np 4
python3 -m validation.tools.recheck mms                # the table, from results.json
```

The runs need OpenFOAM v2406 (Docker `opencfd/openfoam-default:2406`, the
default runner; `--openfoam native` for a local v2406).  Case directories
go to `validation/mms/work/` (git-ignored), or to `--work DIR`.  Each is
deleted once its level's results are stored.

## Method

| | |
|---|---|
| Exact field | T_m = sin(a x + 0.3) sin(b y + 0.7) sin(c z + 1.1).  a, b, c give 1.5 wavelengths along each extent of the k = 1 mesh's bounding box, but no wavelength shorter than the main diameter |
| Equation | ∇·(D_T ∇T) + S = 0, D_T = 1, S = (a² + b² + c²) T_m |
| Source | `scalarSemiImplicitSource` with an `exprField` source (`constant/fvOptions`), evaluated at the cell centres |
| Boundaries | T = T_m on every patch (`uniformFixedValue` with an `expression` Function1, at face centres) |
| Layers | one conductivity everywhere: layers, shells and stack changes are mesh topology here |
| Solver | `laplacianFoam`, `steadyState`, `Gauss linear corrected`, 10 non-orthogonal correctors per step, `residualControl` T 1e-11 |
| Conversion | `gmshToFoam -keepOrientation` when every hex is right-handed (`docs/integrations/openfoam.md`) |
| Levels | `refined(k)`, k = 1, 2, 4 (8× the cells per level) |
| Error | T − T_m at the cell centres, recomputed as OpenFOAM does.  Volume-weighted L2 and max, overall, in the fitting under test (*focus*) and per fitting.  Cells are matched to fittings by the nearest gmsh hex centroid |

## Cases (`R` = 0.05 m)

`straight`, `bend` (3 R, 90°), `miter` (3 cuts), `spline` (3-D),
`reducer` (a cosine constriction to 0.6 R), `transition` (circle → 2.4 ×
1.6 R rectangle), `tee` and `tee_shells` (r/R 0.5; with two shells),
`stack_change` (a shell ending inside a straight), `wye60`, `wye90`,
`wye60_shell`, `wye90_shell`, `duct_tap_rect` and `duct_tap_round` (on a
4 R × 2 R duct), and `duct` (a straight duct).  The `*_lim` cases are a
diagnostic: the duct taps with `limited corrected 0.5`.

Results: [RESULTS.md](RESULTS.md).
<!-- mesh:start -->
## Mesh

<!-- Generated by python3 docs/gallery/build.py --validation mms; don't edit between the markers. -->

<picture><source media="(prefers-color-scheme: dark)" srcset="img/straight-dark.png"><img src="img/straight.png" width="100%" alt="mms, straight mesh"></picture>

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/straight_section-dark.png"><img src="img/straight_section.png" width="6%" alt="straight, k = 1"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/bend_section-dark.png"><img src="img/bend_section.png" width="6%" alt="bend, k = 1"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/miter_section-dark.png"><img src="img/miter_section.png" width="6%" alt="miter, k = 1"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/spline_section-dark.png"><img src="img/spline_section.png" width="6%" alt="spline, k = 1"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/reducer_section-dark.png"><img src="img/reducer_section.png" width="6%" alt="reducer, k = 1"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/transition_section-dark.png"><img src="img/transition_section.png" width="6%" alt="transition, k = 1"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/tee_section-dark.png"><img src="img/tee_section.png" width="6%" alt="tee, k = 1"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/tee_shells_section-dark.png"><img src="img/tee_shells_section.png" width="6%" alt="tee_shells, k = 1"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/stack_change_section-dark.png"><img src="img/stack_change_section.png" width="6%" alt="stack_change, k = 1"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/wye60_section-dark.png"><img src="img/wye60_section.png" width="6%" alt="wye60, k = 1"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/wye90_section-dark.png"><img src="img/wye90_section.png" width="6%" alt="wye90, k = 1"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/wye60_shell_section-dark.png"><img src="img/wye60_shell_section.png" width="6%" alt="wye60_shell, k = 1"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/wye90_shell_section-dark.png"><img src="img/wye90_shell_section.png" width="6%" alt="wye90_shell, k = 1"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/duct_tap_rect_section-dark.png"><img src="img/duct_tap_rect_section.png" width="6%" alt="duct_tap_rect, k = 1"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/duct_tap_round_section-dark.png"><img src="img/duct_tap_round_section.png" width="6%" alt="duct_tap_round, k = 1"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/duct_section-dark.png"><img src="img/duct_section.png" width="6%" alt="duct, k = 1"></picture></p>

Inlet cross-sections, left to right: straight, k = 1; bend, k = 1; miter, k = 1; spline, k = 1; reducer, k = 1; transition, k = 1; tee, k = 1; tee_shells, k = 1; stack_change, k = 1; wye60, k = 1; wye90, k = 1; wye60_shell, k = 1; wye90_shell, k = 1; duct_tap_rect, k = 1; duct_tap_round, k = 1; duct, k = 1.

| Mesh | Cells | min SICN | min SJ (where) | max aspect |
|---|---|---|---|---|
| straight | 864 | 0.238 | 0.793 (#0 Straight) | 7.5 |
| bend | 1 296 | 0.238 | 0.790 (#1 Bend) | 7.5 |
| miter | 1 728 | 0.238 | 0.766 (#1 MiterBend) | 7.5 |
| spline | 1 944 | 0.219 | 0.791 (#1 SplinePipe) | 8.3 |
| reducer | 1 296 | 0.096 | 0.751 (#1 Reducer) | 14.8 |
| transition | 1 044 | 0.238 | 0.577 (#1 Transition) | 7.5 |
| tee | 2 376 | 0.121 | 0.258 (#1 Tee) | 15.0 |
| tee_shells | 4 440 | 0.121 | 0.258 (#1 Tee) | 15.0 |
| stack_change | 1 440 | 0.238 | 0.793 (#0 Straight) | 10.0 |
| wye60 | 3 996 | 0.170 | 0.156 (#1 Wye) | 7.5 |
| wye90 | 4 428 | 0.195 | 0.164 (#1 Wye) | 7.5 |
| wye60_shell | 5 748 | 0.170 | 0.156 (#1 Wye) | 10.0 |
| wye90_shell | 6 372 | 0.195 | 0.164 (#1 Wye) | 10.0 |
| duct_tap_rect | 7 936 | 0.146 | 0.424 (#1 Tee) | 12.0 |
| duct_tap_round | 9 472 | 0.107 | 0.433 (#1 Tee) | 15.3 |
| duct | 576 | 0.623 | 1.000 (#0 Straight) | 3.0 |

<!-- mesh:end -->

*Background:* [decision 0012](../../docs/decisions/0012-openfoam-validation-cases.md) · [task 0074](../../docs/tasks/0074-validation-mms-conduction.md).
