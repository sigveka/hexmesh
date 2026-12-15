# Layered conduction validation

<!-- sheet:start -->

> **The question.** Does heat conducted through a rod, a steel shell and an insulation layer, meshed as one hexmesh layer stack, cross the material interfaces as the exact solution says?

| | |
|---|---|
| Verdict | **accepted**: passed its gates; temperatures extrapolated within 0.001 %; second order in every region |
| Reference | [V1](../GLOSSARY.md#v1v4 "How strong a case's reference is, strongest first"): exact: piecewise radial conduction through rod, steel and insulation |
| [Gates](../GLOSSARY.md#gate "A pass/fail limit on a result, written down before any run.") | 12 checked from the stored results: 12 pass, 0 [misses](../GLOSSARY.md#miss "A gate that a case doesn't meet.") |

<picture><source media="(prefers-color-scheme: dark)" srcset="img/sketch-dark.svg"><img src="img/sketch.svg" width="100%" alt="The geometry, dimensioned"></picture>

**Conditions**

| where | what |
|---|---|
| outer surface | Either held at 300 K, or cooled by convection to 300 K air (h = 20 W/(m² K)): two variants. |
| between layers | Temperature and heat flux continuous across each interface. |
| ends | No heat flows through them. |
| materials | Rod 20, steel 50, insulation 0.05 W/(m K); 1 MW/m³ generated in the rod. |

**[Gates](../GLOSSARY.md#gate "A pass/fail limit on a result, written down before any run.")**, fixed before the first run, and the stored results against them:

| quantity | limit | value | verdict |
|---|---|---|---|
| Mesh OK, every region (fixed) | every level | — | pass |
| energy balance (fixed) | ≤ 1e-08 | ≤ 5.1e-12 | pass |
| t0 (fixed), extrapolated | within 0.1 % of the rise | -0.00067% | pass |
| t1 (fixed), extrapolated | within 0.1 % of the rise | -0.00057% | pass |
| t2 (fixed), extrapolated | within 0.1 % of the rise | -0.00050% | pass |
| L2 order per region (fixed) | ≈ 2 (± 0.2) | rod 2.01, 2.00; steel 2.01, 2.00; insulation 1.99, 1.99 | pass |
| Mesh OK, every region (convection) | every level | — | pass |
| energy balance (convection) | ≤ 1e-08 | ≤ 1.2e-09 | pass |
| t0 (convection), extrapolated | within 0.1 % of the rise | -0.00049% | pass |
| t1 (convection), extrapolated | within 0.1 % of the rise | -0.00045% | pass |
| t2 (convection), extrapolated | within 0.1 % of the rise | -0.00040% | pass |
| L2 order per region (convection) | ≈ 2 (± 0.2) | rod 2.00, 2.00; steel 2.01, 2.00; insulation 1.99, 2.00 | pass |

<picture><source media="(prefers-color-scheme: dark)" srcset="gates-dark.svg"><img src="gates.svg" width="100%" alt="Each gate: the share of its band the stored result uses"></picture>

<picture><source media="(prefers-color-scheme: dark)" srcset="figure-dark.png"><img src="figure.png" width="100%" alt="Conduction through a heated multi-layer cylinder: the results graph"></picture>

<picture><source media="(prefers-color-scheme: dark)" srcset="img/k1-dark.png"><img src="img/k1.png" width="60%" alt="The mesh, its named groups coloured"></picture>

**Run it** from a clone of the repository, in its top folder: a `pip install` of hexmesh has no `validation` ([the setup](../../README.md#validate-or-volunteer)).

```bash
python3 -m validation run layered_conduction   # its quickest level, fixed-1: about 1 min per variant
```

On Windows: `py -m validation run layered_conduction`.  Every level: `python3 -m validation show layered_conduction`.

More: [the words](../GLOSSARY.md) · [every number](RESULTS.md).

## For maintainers: how this case runs

The sheet above is the whole result.  Below: the method, the set-up, and how the case is run and checked.

<!-- sheet:end -->

Steady conduction through a heated rod in a steel shell and an insulation
shell, three solid regions coupled at their interfaces, against the exact
solution.  It checks hexmesh's multi-material
output in a coupled solve:
- the layer stack and exact layer thicknesses;
- material interfaces through `splitMeshRegions` → `mappedWall`;
- the role manifest.

It has no flow, so interface coupling is tested on its own.

It runs as six stages (`mesh.py`, `problem.json`, `openfoam.py`,
`quantities.py`; see [validation/MAINTAINING.md](../MAINTAINING.md#how-a-case-runs)).

```bash
python3 -m validation run layered_conduction --level fixed-1  # one level's stages, vs stored
python3 validation/layered_conduction/run.py                  # both variants, 3 levels (~45 min)
python3 validation/layered_conduction/run.py --levels 1       # coarsest level (~1 min per variant)
python3 validation/layered_conduction/run.py --json out.json  # results as JSON
python3 -m pytest -m openfoam tests/validation_suite/test_validation.py -k layered   # coarsest level
```

Needs OpenFOAM v1912 (`/usr/share/openfoam/etc/bashrc`).  Cases go to
`validation/layered_conduction/work/<variant>-<k>/` (git-ignored), or to
`--work DIR`.

## Case

| | |
|---|---|
| Geometry | rod r₁ = 10 mm, steel to r₂ = 12 mm, insulation to r₃ = 20 mm; length 4 mm, 2 axial layers (axially uniform) |
| Materials | k = 20 / 50 / 0.05 W/(m K): they differ strongly, so a coupling error shows |
| Source | q‴ = 10⁶ W/m³ in the rod (`fvOptions` `scalarSemiImplicitSource` on `h`, `volumeMode specific`) |
| Variants | *fixed*: outer surface at T₃ = 300 K; *convection*: h = 20 W/(m² K) to T∞ = 300 K (`externalWallHeatFluxTemperature`, `mode coefficient`) |
| Exact | q′ = q‴ π r₁²; shells T(r) = T_out,i + q′/(2π kᵢ) ln(r_out,i / r); core T(r) = T(r₁) + q‴ (r₁² − r²)/(4 k₁); convection T₃ = T∞ + q′/(2π r₃ h) |
| Levels | `n_arc` 6 / 12 / 24, every `n_radial` scaled: the coarse stack (`n_radial` 3 / 2 / 3) refined by `Assembly.refined(k)`, k = 1, 2, 4, with the axial count put back to 2 |
| Solver | `chtMultiRegionSimpleFoam`, three solid regions, no fluid; interfaces `compressible::turbulentTemperatureCoupledBaffleMixed` (`kappaMethod solidThermo`); ends zeroGradient |

The recipe and this build's quirks are in `docs/integrations/openfoam.md`:
- `constant/g` is needed;
- `residualControl` is ignored for solid regions;
- the coupling converges slowly.

So each level runs a fixed 75 000 · k iterations.  It counts as converged
when the largest initial residual of `h`, over the regions, is below
1e-10 at the last step.

<!-- mesh:start -->
## Mesh

<!-- Generated by python3 docs/gallery/build.py --validation layered_conduction; don't edit between the markers. -->

<picture><source media="(prefers-color-scheme: dark)" srcset="img/k1-dark.png"><img src="img/k1.png" width="60%" alt="layered_conduction, k1 mesh"></picture>

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/k1_section-dark.png"><img src="img/k1_section.png" width="32%" alt="k = 1: n_arc 6, n_radial 3 / 2 / 3"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/k2_section-dark.png"><img src="img/k2_section.png" width="32%" alt="k = 2: n_arc 12, n_radial 6 / 4 / 6"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/k4_section-dark.png"><img src="img/k4_section.png" width="32%" alt="k = 4: n_arc 24, n_radial 12 / 8 / 12"></picture></p>

Inlet cross-sections, left to right: k = 1: n_arc 6, n_radial 3 / 2 / 3; k = 2: n_arc 12, n_radial 6 / 4 / 6; k = 4: n_arc 24, n_radial 12 / 8 / 12.

| Mesh | Cells | min SICN | min SJ (where) | max aspect |
|---|---|---|---|---|
| k1 | 456 | 0.666 | 0.793 (#0 Straight) | 3.0 |
| k2 | 1 824 | 0.505 | 0.752 (#0 Straight) | 4.0 |
| k4 | 7 296 | 0.271 | 0.730 (#0 Straight) | 8.0 |

<!-- mesh:end -->

## Post-processing (Python, from the ASCII case files; `hexmesh.study.openfoam`)

- **Interface and outer temperatures:** area-averaged face values of the
  `mappedWall` patches (`rod_to_steel`, `steel_to_insulation`) and of
  `insulation_wall`.
- **Centre temperature:** T = c₀ + c₂ r² fitted to the rod cells within
  r₁/3.
- **Energy balance:** the heat leaving the rod, the steel and the
  insulation through their outer patches, k (T_cell − T_face)/d · A,
  against q‴ · V_rod (meshed volume).
- **L2 error per region:** volume-weighted, relative to the total rise
  T₀ − 300 K.
- **mappedWall pairs:** face counts equal on both sides of each interface.
- **Richardson extrapolation** and observed orders
  [`celik_and_ghia_etal_2008`] (decision 0015).

Results: [RESULTS.md](RESULTS.md).

*Background:* [decision 0012](../../docs/decisions/0012-openfoam-validation-cases.md) · [task 0034](../../docs/tasks/0034-validation-layered-conduction.md).
