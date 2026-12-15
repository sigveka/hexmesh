# Womersley flow (pulsatile laminar pipe flow)

<!-- sheet:start -->

> **The question.** Does pulsating laminar flow in a straight pipe meshed by hexmesh follow the exact Womersley solution through the cycle?

| | |
|---|---|
| Verdict | **accepted**: passed its gates; profile error at most 0.31 % of u_c at every phase |
| Reference | [V1](../GLOSSARY.md#v1v4 "How strong a case's reference is, strongest first"): exact: Womersley profile and pressure gradient, the inlet of Varghese, Frankel & Fischer (2007) eq. 2.1 ($\alpha = 7.5$, $A = 0.667$, $\mathrm{Re} = 600$); inlet waveform and phases $t/T = 0.09 + k/6$ (secondary) |
| [Gates](../GLOSSARY.md#gate "A pass/fail limit on a result, written down before any run.") | 8 checked from the stored results: 8 pass, 0 [misses](../GLOSSARY.md#miss "A gate that a case doesn't meet.") |

<picture><source media="(prefers-color-scheme: dark)" srcset="img/sketch-dark.svg"><img src="img/sketch.svg" width="100%" alt="The geometry, dimensioned"></picture>

**Conditions**

| where | what |
|---|---|
| inlet | The exact Womersley velocity profile, pulsating in time (Womersley number 7.5; the oscillating part 0.667 times the steady part). |
| wall | No slip. |
| outlet | Pressure 0. |
| fluid | Run period after period until each period repeats the one before. |

**[Gates](../GLOSSARY.md#gate "A pass/fail limit on a result, written down before any run.")**, fixed before the first run, and the stored results against them:

| quantity | limit | value | verdict |
|---|---|---|---|
| max profile error, every phase (finest) | ≤ 1 % of u_c | 0.31% | pass |
| centreline error at peak (u_c), extrapolated | within 0.3 % | -3.0e-05 | pass |
| pressure-gradient amplitude, extrapolated | within 0.3 % | -0.005% | pass |
| pressure-gradient amplitude (finest) | within 1 % | +0.020% | pass |
| pressure-gradient phase (finest) | within 2° | 0.022° | pass |
| time step (k2): centreline | time error < space error | 2.8e-05 vs 1.42e-03 | pass |
| time step (k2): amplitude | time error < space error | 5.60e-05 vs 8.08e-04 | pass |
| periodicity | change < 0.1 % between periods | ≤ 6.7e-04; periods 3, 3, 2, 2 | pass |

<picture><source media="(prefers-color-scheme: dark)" srcset="gates-dark.svg"><img src="gates.svg" width="100%" alt="Each gate: the share of its band the stored result uses"></picture>

<picture><source media="(prefers-color-scheme: dark)" srcset="figure-dark.png"><img src="figure.png" width="100%" alt="Womersley flow (pulsatile laminar pipe flow): the results graph"></picture>

<picture><source media="(prefers-color-scheme: dark)" srcset="img/k1-dark.png"><img src="img/k1.png" width="60%" alt="The mesh, its named groups coloured"></picture>

**Run it** from a clone of the repository, in its top folder: a `pip install` of hexmesh has no `validation` ([the setup](../../README.md#validate-or-volunteer)).

```bash
python3 -m validation run womersley   # its quickest level, k1: about 2 min
```

On Windows: `py -m validation run womersley`.  Every level: `python3 -m validation show womersley`.

More: [the words](../GLOSSARY.md) · [every number](RESULTS.md).

## For maintainers: how this case runs

The sheet above is the whole result.  Below: the method, the set-up, and how the case is run and checked.

<!-- sheet:end -->

Fully developed pulsatile flow in a straight pipe meshed by hexmesh,
against the exact solution (Womersley 1955), at three refinement levels
and one halved time step.  The first
time-dependent case: it checks the transient solver path and the
time-varying, spatially varying inlet that the pulsatile stenosis (task
0068) needs.

It runs as six stages (`mesh.py`, `problem.json`, `openfoam.py`,
`quantities.py`; see [validation/MAINTAINING.md](../MAINTAINING.md#how-a-case-runs)).
A level with Δt halved, `<level>-dt2`, starts from its base level's
directory, so run the base level first and keep it.

```bash
python3 -m validation run womersley --level k1 --runner docker:opencfd/openfoam-default:2406
python3 validation/womersley/run.py --levels k1               # coarsest level (~2 min)
python3 validation/womersley/run.py --np 4 --dt-halved k2 --json out.json  # all (~6 h)
python3 -m pytest -m openfoam tests/validation_suite/test_validation.py -k womersley       # coarsest level
```

Needs Docker and the `opencfd/openfoam-default:2406` image (decision
0012's toolchain; `--openfoam native` for a local installation).  Cases
go to `validation/womersley/work/<level>/` (git-ignored), or to
`--work DIR`.

## Case

| | |
|---|---|
| Pipe | D = 1, length 10 D, flow along +x; interfaces at 4 D, 5 D and 6 D, so the pressure planes (4 D, 6 D) and the profile plane (5 D) lie on mesh faces |
| Flow | the stenosis paper's inlet ([`varghese_and_frankel_etal_2007b`] eq. 2.1): u/u_c = (1 − (r/R)²) + A·Im{[1 − J₀(i^{3/2} α r/R)/J₀(i^{3/2} α)] e^{iωt}}, α = 7.5, A = 0.667, Re = u_c D/ν = 600 with u_c = 1, so ν = 1/600, ω = 0.375, T = 16.755 |
| Exact pressure gradient | −∂p/∂x = 4νu_c/R² + ω u_c A cos ωt (kinematic): the Poiseuille part, and from the momentum equation with u's oscillatory part u_c A Im{F(r) e^{iωt}}, Im{iω u_c A e^{iωt}} |
| Boundary conditions | inlet `timeVaryingMappedFixedValue`, `mapMethod nearest`, the exact profile at the inlet face centres written by Python into `constant/boundaryData/fluid_inlet/` at **every solver time step** (so the BC's linear time interpolation is exact at each step); p `zeroGradient`.  Outlet p = 0, U `zeroGradient`; wall `noSlip` |
| Initial state | the exact profile at t₀ = 0.09 T (the first phase) in every cell, p = 0 |
| Levels | `n_arc` 8 / 16 / 32, `n_radial` 4 / 8 / 16 graded toward the wall (`radial_grading` 0.85^(1/k)), 40 / 80 / 160 axial layers (uniform); 240 / 480 / 960 time steps per period (Co ≈ 0.47); k2 also at 960 (Δt halved, warm-started from its periodic state) |
| Solver | `pimpleFoam`, laminar, `backward` (second order) in time, `Gauss limitedLinearV 1` for convection; 3 pressure correctors, 1 non-orthogonal corrector, no relaxation, absolute tolerances 1e-10 (p) and 1e-12 (U) |
| Periodicity | one period per run, restarted from the last; done when the centreline velocity and the pressure gradient at the six phases change by less than 0.1 % (of u_c, and of the gradient amplitude) between consecutive periods |

## Measurement

At each of 48 samples per period (fields written every T/48 from t₀, so
the six phases t/T = 0.09 + k/6 of the stenosis data are samples):

- **Profile** on the mid plane's faces (face value = mean of the two
  cells; the axial spacing is uniform).  The max and area-weighted RMS
  error against the exact profile at the face centres, as % of u_c.
- **Centreline velocity:** the mean of the four faces nearest the axis,
  against the exact profile at the same four points.
- **Pressure gradient:** the area-mean pressures of the 4 D and 6 D
  planes.  Over the last period, a least-squares fit c₀ + c₁ cos ωt + s₁
  sin ωt gives its amplitude and phase against the exact ones.
- **Inlet check:** the applied inlet face values in every written field
  against the formula.

Peak and minimum are the samples of the last period with the largest and
smallest exact centreline velocity.  Richardson extrapolation (decision
0015, [`celik_and_ghia_etal_2008`]) over the three levels for the
centreline velocity at peak and the pressure-gradient amplitude.

<!-- mesh:start -->
## Mesh

<!-- Generated by python3 docs/gallery/build.py --validation womersley; don't edit between the markers. -->

<picture><source media="(prefers-color-scheme: dark)" srcset="img/k1-dark.png"><img src="img/k1.png" width="60%" alt="womersley, k1 mesh"></picture>

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/k1_section-dark.png"><img src="img/k1_section.png" width="32%" alt="k1: n_arc 8, n_radial 4, 40 axial layers"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/k2_section-dark.png"><img src="img/k2_section.png" width="32%" alt="k2: n_arc 16, n_radial 8, 80 axial layers"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/k4_section-dark.png"><img src="img/k4_section.png" width="32%" alt="k4: n_arc 32, n_radial 16, 160 axial layers"></picture></p>

Inlet cross-sections, left to right: k1: n_arc 8, n_radial 4, 40 axial layers; k2: n_arc 16, n_radial 8, 80 axial layers; k4: n_arc 32, n_radial 16, 160 axial layers.

| Mesh | Cells | min SICN | min SJ (where) | max aspect |
|---|---|---|---|---|
| k1 | 7 680 | 0.339 | 0.773 (#0 Straight) | 6.5 |
| k2 | 61 440 | 0.325 | 0.741 (#0 Straight) | 6.8 |
| k4 | 491 520 | 0.318 | 0.724 (#0 Straight) | 6.9 |

<!-- mesh:end -->

## Results

See [RESULTS.md](RESULTS.md).

*Background:* [decision 0012](../../docs/decisions/0012-openfoam-validation-cases.md) · [task 0067](../../docs/tasks/0067-validation-womersley.md).
