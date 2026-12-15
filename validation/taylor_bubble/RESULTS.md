# Results: Taylor bubble rising in stagnant liquid

**Status: missed** (task 0079, decision 0073).  At k = 2, the finest
level run, the film thickness passes its gate in both gated cases and
the rise speed misses its gate in both, 8–10 % slow.  The rise speed
moves away from the measured value from k = 1 to 2, so the case is
recorded `missed` before a k = 3 (0073 rule 1).  The gates are as the
task set them, not tuned to the result.

Run 2026-12-09/11: hexmesh 646bfdc, gmsh 4.12.1, OpenFOAM v2406
(`opencfd/openfoam-default:2406` in Docker), interFoam on 4 MPI
processes (`decomposePar` method simple, four slabs along the axis).
The levels' run stage was made by the task's trial script, with
mesh and case inputs byte-identical to the driver's.  The driver's own
extract and evaluate stages computed the stored values (task 0079,
*Agent notes*).
Reference: Nogueira et al. (2006) [nogueira_and_riethmuller_etal_2006],
Table 1, measured U_B and δ in stagnant glycerol–water, D = 32 mm (the
conference version, 2004 [nogueira_and_riethmuller_etal_2004], has the
same values).  Viana et al.'s (2003) correlation
[viana_and_pardo_etal_2003] is shown beside it, as a reported
comparison.

<!-- graphs:start -->
## Graphs

<!-- Drawn from results.json by python3 -m validation.tools.plots; don't edit between the markers. -->

<picture><source media="(prefers-color-scheme: dark)" srcset="figure-dark.png"><img src="figure.png" width="100%" alt="The rise speed's and the film thickness's difference from the measured per level, for the two gated viscosities."></picture>

The rise speed's and the film thickness's difference from the measured per level, for the two gated viscosities.

<!-- graphs:end -->

## Levels

`Assembly.refined(k)` of a 20 D straight tube, n_arc 8 at k = 1.  The
bubble starts as a 5 D cylinder with a hemispherical nose, 1 D above the
bottom, leaving the measured film.  Both ends are walls (the patches keep
the names inlet and outlet).

| Level | Cells | film cells | steps | wall time (s) | U_B (m/s) | vs measured | Viana vs measured | δ (mm) | vs measured | film at (D) | spread (cells) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| mu0200_k1 | 128 000 | 6 | 3378 | 1865 | 0.1707 | −9.2 % | −8.9 % | 3.73 | −3.0 % | 4.58–8.17 | 0.23 |
| mu0200_k2 | 1 024 000 | 12 | 7803 | 36 178 | 0.1698 | −9.7 % | −8.9 % | 3.72 | −3.1 % | 4.31–8.26 | 0.22 |
| mu0043_k1 | 128 000 | 5 | 4131 | 2633 | 0.1835 | −6.9 % | −4.6 % | 2.45 | +2.3 % | 5.42–7.52 | 0.13 |
| mu0043_k2 | 1 024 000 | 10 | 8027 | 38 392 | 0.1810 | −8.1 % | −4.6 % | 2.40 | +0.0 % | 4.59–7.49 | 0.22 |
| mu0109_k1 | 128 000 | 5 | 3548 | 1796 | 0.1784 | −9.4 % | −7.7 % | 3.17 | −3.2 % | 5.22–8.12 | 0.09 |
| mu1500_k1 | 128 000 | 6 | 2223 | 1119 | 0.0748 | −37.6 % | −39.7 % | 5.23 | +1.8 % | 3.77–7.42 | 0.07 |

- **Film cells:** radial cells across the measured δ.  **Film at:** the
  developed-film window behind the nose, in D, where δ is averaged.
- **Wall time:** the solver's own, from the start, on 4 cores.
  `results.json`'s `wall_s` is the solver's ClockTime, a few seconds
  more.  Meshing and setup add 1–2 min at k = 1 and 6–8 min at k = 2;
  peak memory is 2.3 GB at k = 2.
- **Steady:** the speeds over the two halves of the last 2 D of travel
  differ by less than 0.5 %, at every level except μ = 1.5 Pa s.  There the speed still creeps up
  about 1 % by t = 1 s (reported, not gated).
- **Liquid volume:** drifts by less than 4e-6 of the total at every level.
- **Mesh:** min scaled Jacobian 0.773 (k = 1) and 0.741 (k = 2).

## Gates (the finest level run, k = 2)

| Case | Quantity | Gate | Value | Verdict |
|---|---|---|---|---|
| μ = 0.200 Pa s | U_B | within 5 % of the measured | 0.1698 m/s, −9.7 % | **miss** |
| μ = 0.200 Pa s | δ | within 10 % of the measured | 3.72 mm, −3.1 % | pass |
| μ = 0.200 Pa s | axisymmetry | spread below one radial cell | 0.22 cells | pass |
| μ = 0.043 Pa s | U_B | within 5 % of the measured | 0.1810 m/s, −8.1 % | **miss** |
| μ = 0.043 Pa s | δ | within 10 % of the measured | 2.40 mm, +0.0 % | pass |
| μ = 0.043 Pa s | axisymmetry | spread below one radial cell | 0.22 cells | pass |

The misses, as `recheck` names them: `mu0200: U_B (mu0200_k2)` and
`mu0043: U_B (mu0043_k2)`.

**Why no k = 3 and no GCI.**  k = 3 (8.19 M cells) would take about
200 h and 18 GB on 4 cores per case, as a volunteer level.  Both gated
cases already miss U_B at k = 1 and k = 2, and the value moves away
under refinement: from k = 1 to 2, U_B falls by 0.5 % (μ = 0.200) and
1.4 % (μ = 0.043).  Decision 0073 records such a case `missed` without
the volunteer level, and no k = 3 card is offered.  A GCI needs three
levels, so the k = 1 → 2 change stands in for it.

**The reference doesn't resolve the gate** (decision 0073).  Nogueira et
al.'s Table 1 (2006) gives U_B = 0.197 m/s for every stagnant run from
μ = 0.002 to 0.111 Pa s, while Viana's correlation falls by about 5 %
over that range.  The paper gives no uncertainty for U_B.  So a 5 % gate
on these values asks for more than the measurement shows.  The gate
stays as set (decision 0015: no re-gating), and the miss is recorded
with this finding.  A per-run U_B with an uncertainty would reopen the
case.

**Against Viana's correlation** (reported, not gated): at k = 2, U_B is
−0.9 % (μ = 0.200) and −3.7 % (μ = 0.043) of the correlation.  At
μ = 0.043 it moved from −2.4 % at k = 1, so the simulation agrees with
the correlation without converging onto it.

## Findings

- **U_B is slow, and further from the measured value at k = 2.**  From
  k = 1 to 2, U_B falls by 0.5 % (μ = 0.200) and 1.4 % (μ = 0.043).  The
  film, where the liquid drains past the bubble, is resolved by 10–12
  cells at k = 2, and its thickness agrees with the measurement.  Viana's
  correlation is also below the measured U_B, by 4.6–8.9 %.  So the
  simulation and the correlation agree with each other better than
  either agrees with the measurement.  The case doesn't explain the
  measurement's higher speed.
- **μ = 1.5 Pa s sides with Viana.**  The simulation is 37.6 % slow
  against the measured value and 3.4 % fast against Viana's correlation,
  which is itself 39.7 % slow.
- **The bubble's length and σ** (task 0079, *Agent notes*; k = 1,
  μ = 0.043): a 7 D bubble leaves U_B unchanged (0.18348 m/s) and moves
  δ by 1.6 %.  σ ± 10 % moves U_B by under 0.5 %, and its difference from
  Viana's correlation (at that σ) by under 0.02 points.  The property
  that is least certain doesn't explain the slow U_B.
