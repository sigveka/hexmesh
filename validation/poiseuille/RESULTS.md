# Results: laminar Hagen–Poiseuille

**Status: accepted** (task 0020, gates of decisions 0015 and 0063).  The first run
was blocked by sagging walls in `Straight` (history below); task 0025
fixed them.

<!-- graphs:start -->
## Graphs

<!-- Drawn from results.json by python3 -m validation.tools.plots; don't edit between the markers. -->

<picture><source media="(prefers-color-scheme: dark)" srcset="figure-dark.png"><img src="figure.png" width="100%" alt="Δp and u_max errors fall with refinement; u_max at second order, Δp below it."></picture>

Δp and u_max errors fall with refinement; u_max at second order, Δp below it.

<!-- graphs:end -->

## At the realised flow (decision 0063, task 0200)

Since 2026-12-02 the gates compare each level with Poiseuille on radius R
at the flow that level carried (measured on the outlet), not at the
stated velocity: a solver is judged on the problem it solved, whatever
its inlet carries.  Our inlet imposes Ū on the meshed section, which is
short of πR² by the polygon's area, so our flow is short by as much
(Q − Q_stated below).  The values are the stored levels'; the flows come
from a rerun of each level on 2026-12-02 that reproduced the stored Δp
and u_max within 6e-8.

| Level | Cells | min SJ | max non-orth. (°) | max skewness | Iterations | mass balance |
|---|---|---|---|---|---|---|
| coarse | 5184 | 0.793 | 23.5 | 0.422 | 125 | 1.2e-11 |
| medium | 41472 | 0.752 | 33.2 | 0.484 | 333 | 1.1e-10 |
| fine | 331776 | 0.730 | 38.9 | 0.515 | 1092 | 6.9e-11 |

Signed errors; *realised* (gated, decision 0063) = Poiseuille on radius R at the flow the run carried; *intended* = the exact solution at the stated velocity; *mesh* = Poiseuille for the equivalent circle of the meshed section (area A, measured Q).

| Level | Q − Q_stated | Re | A − πR² | Δp (m²/s²) | e(Δp), realised | e(Δp), intended | e(Δp), mesh | u_max (m/s) | e(u_max), realised | e(u_max), intended | e(u_max), mesh |
|---|---|---|---|---|---|---|---|---|---|---|---|
| coarse | -1.138% | 98.86 | -1.138% | 8.036058e-05 | +1.607% | +0.451% | -0.693% | 9.906548e-03 | +0.206% | -0.935% | -0.935% |
| medium | -0.285% | 99.71 | -0.285% | 8.016547e-05 | +0.494% | +0.207% | -0.079% | 9.974559e-03 | +0.031% | -0.254% | -0.254% |
| fine | -0.071% | 99.93 | -0.071% | 8.008353e-05 | +0.176% | +0.104% | +0.033% | 9.992713e-03 | -0.001% | -0.073% | -0.073% |

Richardson extrapolation of Δp/Δp_q and u_max/u_max,q (exact 1), ratio 2:

| Quantity | status | observed order | extrapolated − exact (realised flow) | GCI fine |
|---|---|---|---|---|
| dp | converging | 1.81 | +0.049% | 0.158% |
| u_max | converging | 2.43 | -0.009% | 0.009% |

Gates: extrapolated Δp and u_max within 0.1 % at the realised flow
(+0.049 %, −0.009 %): **pass**.  Fine |error| < 1 % (0.176 %, 0.001 %):
**pass**.  Monotonic decrease: **pass**.  u_max order 2.43 ≥ 1.5:
**pass**.  Δp's order, reported only, is 1.81 here against 1.25 at the
stated velocity: there, the polygon's flow shortfall and the
discretisation error were of opposite sign.  The decision computed the
same table from the stored values (+1.606, +0.493, +0.175 %, extrapolated
+0.048 %); the 0.001 % differences are the stored values' rounding.

## With exact walls (after task 0025)

Run 2026-10-26: hexmesh 4ba565b, gmsh 4.12.1, OpenFOAM v1912.
Exact: Δp = 8.000000e-05 m²/s², u_max = 1.000000e-02 m/s.

| Level | Cells | min SJ | max non-orth. (°) | max skewness | Iterations | mass balance |
|---|---|---|---|---|---|---|
| coarse | 5184 | 0.793 | 23.5 | 0.422 | 125 | 1.2e-11 |
| medium | 41472 | 0.752 | 33.2 | 0.484 | 333 | 1.1e-10 |
| fine | 331776 | 0.730 | 38.9 | 0.515 | 1092 | 6.9e-11 |

Signed errors; *circle* = exact solution, *mesh* = Poiseuille for the equivalent circle of the meshed section (area A, measured Q).

| Level | A − πR² | Δp (m²/s²) | e(Δp), circle | e(Δp), mesh | u_max (m/s) | e(u_max), circle | e(u_max), mesh |
|---|---|---|---|---|---|---|---|
| coarse | -1.138% | 8.036058e-05 | +0.451% | -0.693% | 9.906548e-03 | -0.935% | -0.935% |
| medium | -0.285% | 8.016547e-05 | +0.207% | -0.079% | 9.974559e-03 | -0.254% | -0.254% |
| fine | -0.071% | 8.008353e-05 | +0.104% | +0.033% | 9.992713e-03 | -0.073% | -0.073% |

Richardson extrapolation [celik_and_ghia_etal_2008], ratio 2:

| Quantity | observed order | extrapolated | extrapolated − exact | GCI fine | oscillatory |
|---|---|---|---|---|---|
| dp | 1.25 | 8.002422e-05 | +0.030% | 0.093% | False |
| u_max | 1.91 | 9.999323e-03 | -0.007% | 0.083% | False |

Gates (decision 0015): extrapolated Δp and u_max within 0.1 % of exact
(+0.030 %, −0.007 %): **pass**.  Fine |error| < 1 % (0.104 %, 0.073 %):
**pass**.  Monotonic decrease: **pass**.  u_max order 1.91 ≥ 1.5:
**pass**.  Δp order 1.25 is reported only: against the meshed section's
own circle the Δp error changes sign (−0.69 → −0.08 → +0.03 %), the
polygon's area deficit competing with discretisation error.

### Non-orthogonality trend (checkMesh only, 2 D pipe, 4 axial layers)

| n_arc | n_radial | cells | Mesh OK | max non-orth. (°) | max skewness |
|---|---|---|---|---|---|
| 6 | 3 | 432 | True | 23.5 | 0.422 |
| 12 | 6 | 1728 | True | 33.2 | 0.484 |
| 24 | 12 | 6912 | True | 38.9 | 0.515 |
| 48 | 24 | 27648 | True | 41.9 | 0.530 |
| 96 | 48 | 110592 | True | 43.4 | 0.538 |

Growth per doubling: +9.8°, +5.6°, +3.0°, +1.5°.  It levels off,
approaching the ~45° limit of the O-H core's 135° corner kink.

## History: before task 0025 (sagged plate walls)

Versions: hexmesh `82147f4`, gmsh 4.12.1, OpenFOAM v1912
(Ubuntu `openfoam` 1912.200626-2build3).  Run 2026-10-26.  Judged by the
original criteria (absolute errors, error-ratio orders).

| Level | Cells | min SJ | max non-orth. (°) | max skewness | Iterations | Δp (m²/s²) | e(Δp) | u_max (m/s) | e(u_max) | mass balance |
|---|---|---|---|---|---|---|---|---|---|---|
| coarse | 5184 | 0.793 | 23.3 | 0.430 | 107 | 8.207188e-05 | 2.590% | 1.001405e-02 | 0.141% | 1.8e-12 |
| medium | 41472 | 0.752 | 32.9 | 0.479 | 327 | 8.210301e-05 | 2.629% | 1.009291e-02 | 0.929% | 1.3e-11 |
| fine | 331776 | 0.730 | 38.3 | 0.508 | 941 | 8.207951e-05 | 2.599% | 1.011352e-02 | 1.135% | 8.3e-11 |

Observed order: Δp -0.02, 0.02; u_max -2.72, -0.29.

Supporting values:

| Level | inlet flow vs Ū·πR² | max profile error / u_max | mean of 4 faces nearest axis | exact profile at those faces vs u_max |
|---|---|---|---|---|
| coarse | 1.138% | 2.47% | 9.863683e-03 | 1.46% |
| medium | 0.285% | 1.94% | 1.005468e-02 | 0.37% |
| fine | 0.071% | 1.98% | 1.010392e-02 | 0.09% |

What passes:
- "Mesh OK" at all levels;
- predicted cells = `gmshToFoam` cells;
- patches `fluid_inlet`, `fluid_outlet`, `fluid_wall`, with the wall retyped;
- mass balance to 1e-10.

What fails:
- the **Δp error stays at +2.6 %** at every level;
- the **u_max error grows** (0.14 → 0.93 → 1.14 %).

**Cause: the wall inside a `Straight` is not the cylinder.**
- Interface faces are exact.  But a `Straight`'s outer side surfaces are
  OCC plate fillings, and its interior wall nodes land on them, up to
  **1.08 % of R** inside the circle.
- The sag is the same at every level: it is the surface's shape, not
  resolution.
- For the medium and fine meshes, the sagged cross-section predicts the
  measured Δp (Poiseuille at fixed Q, Δp ∝ 1/A²) within 0.1 %:
  1.0262 vs 1.0263, and 1.0246 vs 1.0260.

### Diagnostic: exact walls (prototype of task 0025)

The same run, with the `Straight` side surfaces built as ruled B-spline
fillings (`sweep._ruled`, patched in at run time).  All wall nodes are
then on the cylinder to 4e-16 R.

| Level | Cells | min SJ | max non-orth. (°) | max skewness | Iterations | Δp (m²/s²) | e(Δp) | u_max (m/s) | e(u_max) | mass balance |
|---|---|---|---|---|---|---|---|---|---|---|
| coarse | 5184 | 0.793 | 23.5 | 0.422 | 125 | 8.036058e-05 | 0.451% | 9.906548e-03 | 0.935% | 1.2e-11 |
| medium | 41472 | 0.752 | 33.2 | 0.484 | 333 | 8.016547e-05 | 0.207% | 9.974559e-03 | 0.254% | 1.1e-10 |
| fine | 331776 | 0.730 | 38.9 | 0.515 | 1092 | 8.008353e-05 | 0.104% | 9.992713e-03 | 0.073% | 6.9e-11 |

Observed order: Δp 1.12, 0.99; u_max 1.88, 1.80.

| Level | inlet flow vs Ū·πR² | max profile error / u_max | mean of 4 faces nearest axis | exact profile at those faces vs u_max |
|---|---|---|---|---|
| coarse | 1.138% | 1.50% | 9.759179e-03 | 1.47% |
| medium | 0.285% | 0.42% | 9.937181e-03 | 0.37% |
| fine | 0.071% | 0.14% | 9.983340e-03 | 0.09% |

With exact walls:
- the errors fall monotonically;
- both fine-level errors are below 1 %;
- u_max converges at about second order.

But **Δp converges at about first order** (below the 1.5 threshold).

Max non-orthogonality and skewness *grow* with refinement (23 → 33 →
39°, 0.42 → 0.52), so the O-grid core corners were the first suspect.

**Settled by decision 0015:** the first-order Δp comes from the reference,
not the O-H section.  The meshed section is an inscribed polygon whose
area deficit adds a second-order error of the opposite sign.  Richardson
extrapolation and the meshed-section reference (above) show convergence.
The `n_arc` sweep shows non-orthogonality levelling off near 45°.

## Cross-check on OpenFOAM v2406

Decision 0012's toolchain amendment (task 0035): the coarse level re-run
end to end on v2406 (`opencfd/openfoam-default:2406` in Docker,
conversion included), 2026-10-31.  **The results agree with v1912** to
the digits reported: Δp 8.036058e-05 and u_max 9.906548e-03, the same to every digit in the tables above; mesh 5 184 cells, non-orthogonality 23.5°.  The v1912 results above stay the
recorded ones.
