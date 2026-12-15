# Equal-diameter 90° tee: loss coefficients (k-ω SST)

<!-- sheet:start -->

> **The question.** Do the loss coefficients of an equal 90° tee meshed by hexmesh, with the k-ω SST model, match measured values for the flow dividing into the run and the branch?

| | |
|---|---|
| Verdict | **missed**: missed a gate; ξ_MGb 0.459 against 0.437 measured (gate 0.025); ξ_PG 0.605 against 0.50 missed (gate 0.03), at every level; whether the gap is the model and set-up or the mesh is open: y+ fell with each level, and the finer levels with the wall cell held fixed are not yet run |
| Reference | [V3](../GLOSSARY.md#v1v4 "How strong a case's reference is, strongest first"): [Štigler, Klas & Šperka (2014)](https://doi.org/10.1051/epjconf/20146702110) |
| [Gates](../GLOSSARY.md#gate "A pass/fail limit on a result, written down before any run.") | 6 checked from the stored results: 5 pass, 1 [miss](../GLOSSARY.md#miss "A gate that a case doesn't meet.") |

**Note.** At the finest level (k = 3) one quantity passes and one misses.  ξ_MGb passes: 0.459 against 0.437 measured, inside its gate of 0.025.  ξ_PG misses: 0.605 against 0.50, 0.105 off, against a gate of 0.03.  The pass is narrow: ξ_MGb's extrapolated value, 0.468, would be 0.006 outside its band, and it moves away from the measurement as the mesh is refined.  Only one of the gates' 20 flow points is stored, the dividing flow (Div a) at q = 0.6; the other splits and the combining flow are still to run.

<picture><source media="(prefers-color-scheme: dark)" srcset="img/sketch-dark.svg"><img src="img/sketch.svg" width="100%" alt="The geometry, dimensioned"></picture>

<picture><source media="(prefers-color-scheme: dark)" srcset="img/flow_fixed_div_a_q0.6_k1-dark.png"><img src="img/flow_fixed_div_a_q0.6_k1.png" width="100%" alt="The flow on a plane through the geometry, level fixed_div_a_q0.6_k1"></picture>

**Conditions**

| where | what |
|---|---|
| inlet (port a) | The total flow at a uniform 1 m/s, Re 10⁵, 5 % turbulence intensity. |
| run outlet (b) | Pressure 0. |
| branch outlet (c) | A fixed flow rate, the fraction q of the total (q = 0.6 in every stored level). |
| wall | No slip, with wall functions; each port a straight pipe 25 D long. |

**[Gates](../GLOSSARY.md#gate "A pass/fail limit on a result, written down before any run.")**, fixed before the first run, and the stored results against them:

| quantity | limit | value | verdict |
|---|---|---|---|
| Div a xi_PG q 0.6 (k = 3) | within 0.030 of 0.500 | 0.605 | **miss** |
| Div a xi_MGb q 0.6 (k = 3) | within 0.025 of 0.437 | 0.459 | pass |
| fixed wall k = 1: precursor f against McKeon | within 5% | +1.91% | pass |
| realised Re (div_a_q0.6_k3) | within 1% of 100000 | 100000 (+0.00%) | pass |
| Div a q 0.6 xi_PG (k = 1, 2, 3) | converging | — | pass |
| Div a q 0.6 xi_MGb (k = 1, 2, 3) | converging | — | pass |

<picture><source media="(prefers-color-scheme: dark)" srcset="gates-dark.svg"><img src="gates.svg" width="100%" alt="Each gate: the share of its band the stored result uses"></picture>

<picture><source media="(prefers-color-scheme: dark)" srcset="figure-dark.png"><img src="figure.png" width="100%" alt="Equal-diameter 90° tee: loss coefficients, k-ω SST: the results graph"></picture>

<picture><source media="(prefers-color-scheme: dark)" srcset="img/tee-dark.png"><img src="img/tee.png" width="60%" alt="The mesh, its named groups coloured"></picture>

**Run it** from a clone of the repository, in its top folder: a `pip install` of hexmesh has no `validation` ([the setup](../../README.md#validate-or-volunteer)).

```bash
python3 -m validation run junction_loss   # its quickest level, fixed_div_a_q0.6_k1: about 20 min
```

On Windows: `py -m validation run junction_loss`.  Every level: `python3 -m validation show junction_loss`.

More: [the words](../GLOSSARY.md) · [every number](RESULTS.md) · run it in your own solver: `python3 -m validation bundle junction_loss`.

## For maintainers: how this case runs

The sheet above is the whole result.  Below: the method, the set-up, and how the case is run and checked.

<!-- sheet:end -->

The geometry coefficients of an equal 90° tee against the measurements of
Štigler, Klas & Šperka (2014) (V3).

**Status: missed.**  At Div a, q = 0.6, the one point run, ξ_MGb passes
its gate and ξ_PG misses it: 0.605, 0.105 from the measured 0.50,
against a gate of 0.03.  The
three mesh levels change ξ_PG at order 1.9 (GCI 0.012), but they split
the wall cell too, so y⁺ fell as 1/k and each level used its wall
function in a different layer.  So it is open whether the gap is the
model and set-up's or the mesh's.  The levels that answer it, with the
wall cell fixed, need more computer than the project has: level 1 is
stored, level 2 and the diagnosis come after 1.0.  The paper's own CFD
(realizable k-ε, 2.3 M cells, transient) gave 0.48; ours with that model,
steady, gives 0.575 with Spalding's wall function and 0.567 with
`nutkWallFunction`.  Results and the reasons in [RESULTS.md](RESULTS.md).

```bash
python3 validation/junction_loss/run.py --points div_a:0.6 --levels 1 2 3 --np 3
python3 validation/junction_loss/run.py --points div_a:0.6 --levels 2 --model rke --np 3   # their model, not gated
python3 validation/junction_loss/run.py --points div_a:0.6 --levels 2 --model rke --wall nutk --np 3   # and their wall treatment's nearest
python3 validation/junction_loss/run.py --points div_a:0.6 --levels 1 2 --family fixed_wall --time-accurate --np 4   # task 0186's gates
python3 -m validation run junction_loss --level fixed_div_a_q0.6_k1 --np 4   # one level, beside the stored one
python3 -m validation.tools.recheck junction_loss       # gates, from results.json
```

Each level runs as the six stages of the other cases (mesh, setup, run,
extract, evaluate, plot): `run.py`'s docstring lists what each writes.  A
time-accurate level resumes from its last chunk when run again, and
`--max-hours` caps its solver's clock time.

The runs need OpenFOAM v2406 (Docker `opencfd/openfoam-default:2406` by
default).  At `--np 3` a point takes about 33 min at k = 1, 4 h at k = 2
and 14 h at k = 3.

## Case

| | |
|---|---|
| Network | an equal `Tee` (D = 0.1 m), each branch a `Straight` 25 D from the tee, as in the paper's CFD.  Sharp intersection (the default) |
| Branches | the paper's `a` is the inlet port (`fluid_inlet`), `b` the run outlet (`fluid_b`), `c` the branch (`fluid_c`) |
| Configurations | Div a: in at a, out at b and c, q = Q_c / Q_a.  Com a, Div c and Com c are levels of the driver too, but not run |
| Flow | the branch with the total flow at U = 1 m/s, Re 10⁵ (the paper gives none).  One pressure outlet (p = 0), the others at fixed flow rates.  Uniform inlets, 5 % intensity, as in the paper's CFD |
| Model | `kOmegaSST`, steady `simpleFoam`, Spalding's wall function (`nutUSpaldingWallFunction`) with the wall cell at y⁺ ≈ 30 at k = 1: task 0049's gated wall-function set-up |
| Levels | `refined(k)`, k = 1, 2, 3: 65 792, 526 336 and 1 776 384 cells.  Each runs 8000 iterations; the coefficients are the mean over the last 2400 (12 samples), because the steady solve oscillates with a period of about 1200 |
| Comparison (not gated) | realizable k-ε (`--model rke`) at k = 2, the paper's model, steady, with Spalding's wall function and with `nutkWallFunction` (`--wall nutk`) |

<!-- mesh:start -->
## Mesh

<!-- Generated by python3 docs/gallery/build.py --validation junction_loss; don't edit between the markers. -->

<picture><source media="(prefers-color-scheme: dark)" srcset="img/tee-dark.png"><img src="img/tee.png" width="100%" alt="junction_loss, tee mesh"></picture>

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/tee_section-dark.png"><img src="img/tee_section.png" width="96%" alt="the 90° tee, k = 2"></picture></p>

Inlet cross-sections, left to right: the 90° tee, k = 2.

| Mesh | Cells | min SICN | min SJ (where) | max aspect |
|---|---|---|---|---|
| tee | 526 336 | 0.028 | 0.398 (#1 Tee) | 103.6 |

<!-- mesh:end -->

## Coefficients

ξ_PG (their eq. 15) and ξ_MGb (eq. 16, p_a = 0).  Each branch's static
pressure is area-averaged per axial cell layer at stations 10–18 D from
the junction centre.  It is carried back to the centre along the
solution's own friction gradient (a line through the stations), as the
paper does for its CFD (§3).  The experiment's way, McKeon's developed gradient in
place of a measured one, is stored beside it (`*_mckeon`) and never
gated.

## Gates (fixed before the first run; `case.json`)

Each value within u_measured + T of the measurement.  T is the largest
miss of the paper's own CFD for that configuration and coefficient over
the five q: for Div a, T = 0.02 (ξ_PG) and 0.015 (ξ_MGb).  That is: as close to the experiment as their CFD.  And mesh
convergence by Richardson at q = 0.6.

## Data

- `reference/stigler_2014.csv`: 60 values digitised from the paper's
  figures (CC-BY 2.0), with their reading uncertainty and the paper's
  CFD at the same q; method in `reference/README.md`.
- `results.json`: every level's coefficients, spreads, slope profile and
  checkMesh numbers.  The four levels were run before the compared value
  became the own gradient (2026-11-17); their keys were mapped
  (`keys_mapped` in each level).

*Background:* [decision 0042](../../docs/decisions/0042-road-to-1-0.md) · [decision 0012](../../docs/decisions/0012-openfoam-validation-cases.md) · [task 0162](../../docs/tasks/0162-validation-junction-flow-stigler.md) · [task 0186](../../docs/tasks/0186-tee-fixed-wall-cell.md).
