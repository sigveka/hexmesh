# Heated multi-layer pipe with laminar flow (full CHT)

<!-- sheet:start -->

> **The question.** Does laminar flow in a pipe inside a steel shell and an insulation layer, heated from outside, give the exact developed wall temperature and heat transfer?

| | |
|---|---|
| Verdict | **accepted**: passed its gates; Nu extrapolated +0.08 % from 48/11; shell ΔTs within 0.001 % |
| Reference | [V1](../GLOSSARY.md#v1v4 "How strong a case's reference is, strongest first"): exact: fully developed $\mathrm{Nu} = 48/11$ (uniform flux), radial conduction through the shells |
| [Gates](../GLOSSARY.md#gate "A pass/fail limit on a result, written down before any run.") | 5 checked from the stored results: 5 pass, 0 [misses](../GLOSSARY.md#miss "A gate that a case doesn't meet.") |

<picture><source media="(prefers-color-scheme: dark)" srcset="img/sketch-dark.svg"><img src="img/sketch.svg" width="100%" alt="The geometry, dimensioned"></picture>

**Conditions**

| where | what |
|---|---|
| inlet | The developed laminar profile at 5 mm/s mean velocity, water at 300 K. |
| outer surface | A fixed heat flux of 800 W/m² into the insulation. |
| between fluid and steel, steel and insulation | Temperature and heat flux continuous; no slip at the fluid's wall. |
| outlet | Pressure fixed; the temperature leaves with the flow. |
| ends of the solids | No heat flows through them. |
| materials | Water-like fluid (ν = 1.0 × 10⁻⁶ m²/s, k = 4 W/(m K) as the case sets it), steel 50, insulation 0.05 W/(m K). |

**[Gates](../GLOSSARY.md#gate "A pass/fail limit on a result, written down before any run.")**, fixed before the first run, and the stored results against them:

| quantity | limit | value | verdict |
|---|---|---|---|
| Mesh OK per region | every level | yes, yes, yes | pass |
| energy balance | within 0.1 % at every level | ≤ 8.2e-07 | pass |
| nu, extrapolated | within 1.0% of exact | +0.0806% | pass |
| dt_steel, extrapolated | within 0.5% of exact | +0.0014% | pass |
| dt_insulation, extrapolated | within 0.5% of exact | -0.0022% | pass |

<picture><source media="(prefers-color-scheme: dark)" srcset="gates-dark.svg"><img src="gates.svg" width="100%" alt="Each gate: the share of its band the stored result uses"></picture>

<picture><source media="(prefers-color-scheme: dark)" srcset="figure-dark.png"><img src="figure.png" width="100%" alt="Heated multi-layer pipe with laminar flow (full CHT): the results graph"></picture>

<picture><source media="(prefers-color-scheme: dark)" srcset="img/k1-dark.png"><img src="img/k1.png" width="60%" alt="The mesh, its named groups coloured"></picture>

**Run it** from a clone of the repository, in its top folder: a `pip install` of hexmesh has no `validation` ([the setup](../../README.md#validate-or-volunteer)).

```bash
python3 -m validation run heated_pipe   # its quickest level, k1: about 15 min
```

On Windows: `py -m validation run heated_pipe`.  Every level: `python3 -m validation show heated_pipe`.

More: [the words](../GLOSSARY.md) · [every number](RESULTS.md).

## For maintainers: how this case runs

The sheet above is the whole result.  Below: the method, the set-up, and how the case is run and checked.

<!-- sheet:end -->

Poiseuille flow in a fluid core inside a steel shell and an insulation
shell, uniform heat flux into the outer surface, against the exact
developed solution.  The full conjugate
heat-transfer pipeline on a hexmesh mesh: three regions split from one
mesh, coupled `mappedWall` interfaces, walls retyped per region.  Three
independent exact quantities locate an error: the energy balance
(fluid), the Nusselt number (the fluid side of the wall) and the log
profiles (solids).

It runs as six stages (`mesh.py`, `problem.json`, `openfoam.py`,
`quantities.py`; see [validation/MAINTAINING.md](../MAINTAINING.md#how-a-case-runs));
the run stage marches in chunks of 500 iterations until Nu, dT_b/dx and the
solid drops settle.

```bash
python3 -m validation run heated_pipe --level k1 --runner docker:opencfd/openfoam-default:2406
python3 validation/heated_pipe/run.py --levels 1 2 3 --np 4 --json out.json   # ~17 h
python3 validation/heated_pipe/run.py --levels 1                              # ~15 min
```

Needs Docker and the `opencfd/openfoam-default:2406` image, for
conversion and solver alike (`--openfoam`).  **OpenFOAM v1912's buoyant
and CHT solvers diverge on any non-orthogonal mesh** (task 0035,
`docs/integrations/openfoam.md`), and every hexmesh mesh is
non-orthogonal.  Cases go to `validation/heated_pipe/work/k<k>/`
(git-ignored), or to `--work DIR`.

## Case

| | |
|---|---|
| Geometry | fluid r₁ = 10 mm, steel to r₂ = 12 mm, insulation to r₃ = 20 mm; length 30 D (D = 2 r₁) |
| Fluid | ρ 1000, c_p 4000, μ 1e-3, k_f 4 W/(m K) (Pr = 1), Ū = 5e-3 m/s (Re = 100); constant properties, g = 0 |
| Solids | steel k = 50 W/(m K), insulation k = 0.05 W/(m K) (as task 0034) |
| Boundary conditions | inlet: the developed parabolic profile at the inlet face centres, scaled so the discrete flow rate is Ū times the meshed (polygonal) area, T = 300 K; the same profile is the initial field; outlet p_rgh fixed, U and T zero gradient; outer insulation wall `externalWallHeatFluxTemperature`, `mode flux`, q″₃ = 800 W/m²; solid ends adiabatic |
| Exact (developed, uniform flux) | q′ = q″₃ · 2π r₃; dT_b/dx = q′/(ṁ c_p); Nu = hD/k_f = 48/11; ΔT across a shell = q′/(2πk) ln(r_out/r_in) |
| Mesh-exact | the meshed surfaces are polygons: q′_mesh is q″₃ times the meshed outer area per length, and ṁ is measured.  The per-level dT_b/dx and ΔTs are judged against q′_mesh and the measured ṁ (decision 0015); the extrapolated values against the exact ones |
| Levels | `Assembly.refined(k)`, k = 1, 2, 3: `n_arc` 6 / 12 / 18; `n_radial` fluid 3k, steel 2k, insulation 3k; 48k axial layers (32k + 8k + 8k over 20 + 5 + 5 D, uniform) |
| Solver | `chtMultiRegionSimpleFoam` (v2406), laminar fluid (`heRhoThermo`, `rhoConst`, `hConst`), relaxation 0.3 (U, h, p_rgh), solids unrelaxed; run in chunks of 500 iterations until Nu, dT_b/dx and both ΔTs change by less than 1e-6 between chunks |

## Measurement

- **Bulk temperature:** mixing-cup T on the fluid faces of planes at 20 D
  and 25 D (face zones by `topoSet`); dT_b/dx from the two.
- **Wall temperatures:** area-weighted mean over the band 20–25 D of the
  wall faces of each interface and the outer wall.  T is linear in x
  there, so the band mean is the value at 22.5 D.
- **Nu** = q′_mesh/(2π r₁) · D / (k_f (T_w − T_b)), with T_b at 22.5 D.
- **Energy balance:** heat in through the outer wall = enthalpy rise plus
  the axial conduction through the fluid's ends.
- Richardson extrapolation over the three levels at ratios 2 and 3/2
  ([`celik_and_ghia_etal_2008`], non-constant form, as task 0032).

<!-- mesh:start -->
## Mesh

<!-- Generated by python3 docs/gallery/build.py --validation heated_pipe; don't edit between the markers. -->

<picture><source media="(prefers-color-scheme: dark)" srcset="img/k1-dark.png"><img src="img/k1.png" width="60%" alt="heated_pipe, k1 mesh"></picture>

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/k1_section-dark.png"><img src="img/k1_section.png" width="32%" alt="k = 1: n_arc 6, n_radial 3 / 2 / 3, 48 axial layers"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/k2_section-dark.png"><img src="img/k2_section.png" width="32%" alt="k = 2: n_arc 12, n_radial 6 / 4 / 6, 96 axial layers"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/k3_section-dark.png"><img src="img/k3_section.png" width="32%" alt="k = 3: n_arc 18, n_radial 9 / 6 / 9, 144 axial layers"></picture></p>

Inlet cross-sections, left to right: k = 1: n_arc 6, n_radial 3 / 2 / 3, 48 axial layers; k = 2: n_arc 12, n_radial 6 / 4 / 6, 96 axial layers; k = 3: n_arc 18, n_radial 9 / 6 / 9, 144 axial layers.

| Mesh | Cells | min SICN | min SJ (where) | max aspect |
|---|---|---|---|---|
| k1 | 10 944 | 0.192 | 0.793 (#1 Straight) | 12.5 |
| k2 | 87 552 | 0.182 | 0.752 (#1 Straight) | 12.5 |
| k3 | 295 488 | 0.179 | 0.737 (#1 Straight) | 12.5 |

<!-- mesh:end -->

## Results

See [RESULTS.md](RESULTS.md).

*Background:* [decision 0012](../../docs/decisions/0012-openfoam-validation-cases.md) · [task 0035](../../docs/tasks/0035-validation-heated-pipe-cht.md).
