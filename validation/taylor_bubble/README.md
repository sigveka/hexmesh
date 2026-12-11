# Taylor bubble rising in stagnant liquid

<!-- sheet:start -->

> **The question.** Does a gas slug rising through a closed vertical tube of viscous liquid, meshed by hexmesh and solved with interFoam, reproduce the measured rise speed and liquid film thickness?

| | |
|---|---|
| Verdict | **in progress**: not judged yet; film thickness within 3 % of the measured at k = 2; rise speed 8–10 % slow, beside Viana's correlation |
| Reference | [V3](../GLOSSARY.md#v1v4 "How strong a case's reference is, strongest first"): PIV and shadowgraphy in stagnant glycerol–water: U_B and the film thickness; the Froude-number correlation for U_B, shown beside (secondary) |
| [Gates](../GLOSSARY.md#gate "A pass/fail limit on a result, written down before any run.") | 6 checked from the stored results: 4 pass, 2 [misses](../GLOSSARY.md#miss "A gate that a case doesn't meet.") |

<img src="img/sketch.svg" width="100%" alt="The geometry, dimensioned">

**Conditions**

| where | what |
|---|---|
| tube | Vertical, D = 32 mm, 20 D long, filled with a glycerol–water mixture (μ = 0.043 to 1.5 Pa s); gravity down the axis. |
| wall | No slip on every patch: the tube is closed at both ends (its end patches are named inlet and outlet). |
| bubble | Air, starting as a 5 D cylinder with a hemispherical cap, 1 D above the bottom, leaving the measured film. |

**[Gates](../GLOSSARY.md#gate "A pass/fail limit on a result, written down before any run.")**, fixed before the first run, and the stored results against them:

| quantity | limit | value | verdict |
|---|---|---|---|
| mu0200: U_B (mu0200_k2) | within 5% of the measured | 0.1698 m/s, -9.7% | **miss** |
| mu0200: δ (mu0200_k2) | within 10% of the measured | 3.72 mm, -3.1% | pass |
| mu0200: axisymmetry (mu0200_k2) | α = 0.5 radius spread below one radial cell | 0.22 cells | pass |
| mu0043: U_B (mu0043_k2) | within 5% of the measured | 0.1810 m/s, -8.1% | **miss** |
| mu0043: δ (mu0043_k2) | within 10% of the measured | 2.40 mm, +0.0% | pass |
| mu0043: axisymmetry (mu0043_k2) | α = 0.5 radius spread below one radial cell | 0.22 cells | pass |

<img src="gates.svg" width="100%" alt="Each gate: the share of its band the stored result uses">

<img src="figure.png" width="100%" alt="Taylor bubble rising in stagnant liquid: the results graph">

**Run it** from a clone of the repository, in its top folder: a `pip install` of hexmesh has no `validation` ([the setup](../../README.md#validate-or-volunteer); on Windows write `py` for `python3`).

More: [the words](../GLOSSARY.md) · [every number](RESULTS.md).

<!-- sheet:end -->

A long air bubble rising through a closed vertical tube of glycerol–water
mixture, meshed by hexmesh as one straight tube and solved with interFoam
(VOF).  It is compared with Nogueira et al.'s (2004) measured rise speed
U_B and film thickness δ, with Viana et al.'s (2003) correlation beside
them (task 0079).

It runs as six stages (`mesh.py`, `problem.json`, `openfoam.py`,
`quantities.py`; see [validation/README.md](../README.md#how-a-case-runs)).
To measure a kept level again, rerun its extract and evaluate stages.

```bash
python3 -m validation run taylor_bubble --level mu0043_k1 --runner docker:opencfd/openfoam-default:2406
python3 validation/taylor_bubble/run.py --levels mu0043_k1 --np 4      # one level, about 45 min
python3 validation/taylor_bubble/run.py --np 4 --json out.json         # k = 1 and 2 (about 22 h)
```

Runs OpenFOAM v2406 in Docker (`opencfd/openfoam-default:2406`) by
default; `--openfoam` or `HEXMESH_OPENFOAM` choose another runner.  Cases
go to `validation/taylor_bubble/work/<level>/` (git-ignored), or to
`--work DIR`.

**Status: in progress** ([RESULTS.md](RESULTS.md)): at k = 2 the film
thickness is within 3.1 % of the measured value in both gated cases.
The rise speed is 8–10 % slow, against a 5 % gate, and it moves away
from the measured value under refinement.  Viana's correlation is also
slow against the measurement, by 4.6–8.9 %.

**For volunteers, later: `mu0200_k3` and `mu0043_k3`.**  The gates
apply at k = 3 (8.19 M cells), with a GCI over k = 1, 2, 3.  Each level
is a transient run of about 16 000–18 000 time steps, estimated at
180–200 h and 18 GB on 4 cores.  Before they are offered, the run must
be able to resume after a stop: it writes its fields only at the end.

## Case

| | |
|---|---|
| Geometry | A vertical tube, D = 32 mm (Nogueira's), 20 D long, closed at both ends; gravity along −z |
| Liquids | Glycerol–water, Nogueira's Table 1: μ = 0.200 and 0.043 Pa s (gated), 1.5 and 0.109 (reported); ρ from the same table; σ estimated from the glycerol fraction (`mesh.sigma`; σ ± 10 % moves U_B by under 0.5 %) |
| Gas | Air, ρ = 1.2 kg/m³, ν = 1.5e-5 m²/s |
| Bubble | Starts as a 5 D cylinder with a hemispherical nose, 1 D above the bottom, leaving the measured film; it rises from rest |
| Boundary conditions | Every patch a no-slip wall.  The tube's end patches keep the names `inlet` and `outlet`, but no flow crosses them; p_rgh `fixedFluxPressure`, α `zeroGradient` |
| Mesh | One straight tube, OH section, the wall cell 0.2 mm and 400 axial layers at k = 1 (n_arc 8, n_radial 8); `Assembly.refined(k)`: 128 000 / 1 024 000 / 8 192 000 cells at k = 1 / 2 / 3, 5–6 / 10–12 / 20–24 radial cells across the film |
| Solver | `interFoam`, laminar, Euler, MULES with cAlpha 1, maxCo = maxAlphaCo = 0.2, 3 PIMPLE correctors.  It runs to 0.6 s (μ = 0.043, 0.109, 0.200) or 1.0 s (μ = 1.5); the bubble reaches its steady rise in 0.3–0.5 s |

<!-- mesh:start -->
<!-- mesh:end -->

## Reference

- Nogueira, Riethmuller, Campos & Pinto (2004): PIV and shadowgraphy of
  Taylor bubbles in stagnant glycerol–water in a 32 mm tube; U_B and δ
  per mixture [nogueira_and_riethmuller_etal_2004].
- Viana, Pardo, Yánez, Trallero & Joseph (2003): a correlation for the
  Froude number Fr = U_B / √(gD) over Eötvös and the buoyancy Reynolds
  number [viana_and_pardo_etal_2003], in `correlation.py`.

## Post-processing (Python, from the ASCII case files)

- **Nose and U_B:** the highest α = 0.5 crossing on the axis, sampled
  every 0.005 s.  U_B is its speed fitted over the last 2 D of travel,
  steady when the speeds over the window's two halves differ by less
  than 0.5 %.
- **δ:** per axial layer of cells, the gas area gives the bubble's
  equivalent radius r_b, and δ = R − r_b.  The developed film is the
  layers where δ is within 5 % of its least value below the nose (the
  *film at* column of RESULTS.md); δ is their median.
- **Axisymmetry:** in the same layers, the α = 0.5 radius in each
  angular sector of cells (one per cell around the tube); the spread is
  max − min over the sectors, its median over the layers, in radial
  cells.
