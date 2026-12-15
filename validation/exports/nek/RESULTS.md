# Results: Nek5000, the second-order export checked end to end

**Status: passes** (an export check, decision 0057; task 0189).
Nek5000 v19.0 reads every element, boundary and periodic face of
hexmesh's Hex27 mesh through `gmsh2nek`, with its curved edges.  The
start-up of Poiseuille flow at t = 2 is within 3.3 × 10⁻⁶ (u_c) and
6.3 × 10⁻⁵ (U_b) of the exact series on the finer mesh.  On each fixed
mesh the error falls spectrally in the polynomial order N.  The
remaining error is the geometry's: order 4 in h with the Hex27's curved
edges, order 2 with straight ones.  Run on 2026-12-14 with
`hexmesh-nek5000:19.0` (Docker, built from the pinned release tarball)
and gmsh 4.12.1, at hexmesh bfc7187: 20 levels, 4.5 hours of solves in
all, two at a time.  The numbers below are recomputed from
`results.json` by `python3 -m validation.tools.recheck nek_poiseuille`.

<!-- graphs:start -->
## Graphs

<!-- Drawn from results.json by python3 -m validation.tools.plots; don't edit between the markers. -->

<picture><source media="(prefers-color-scheme: dark)" srcset="figure-dark.png"><img src="figure.png" width="100%" alt="The centreline velocity's error against the polynomial order N: on the mesh's own geometry, and against the exact series."></picture>

The centreline velocity's error against the polynomial order N: on the mesh's own geometry, and against the exact series.

<!-- graphs:end -->

## Import

| mesh | cells (`cell_count()`) | gmsh2nek Hex27 | Nek elements, right-handed | boundaries (tag) | periodic pair | Jacobian |
|---|---|---|---|---|---|---|
| a1 | 60 | 60 | 60 | `fluid_inlet` 2, `fluid_outlet` 3, `fluid_wall` 4 | every face mapped | positive |
| a2 | 480 | 480 | 480 | the same | every face mapped | positive |

The inlet and outlet groups are the periodic pair; the wall's tag
becomes Nek's `W` in `usrdat`.

## Gate: u_c and U_b within 0.1 % at the finest Hex27 level

Exact at t = 2: u_c = 0.6289519, U_b = 0.3945717 (Szymański, 200 terms).

| mesh | section area | u_c error, N = 3 | N = 4 to 9 | U_b error, N = 3 | N = 4 to 9 |
|---|---|---|---|---|---|
| a1, curved | −7.78 × 10⁻⁴ | +1.05 × 10⁻⁴ | −5.2 × 10⁻⁵ | −9.80 × 10⁻⁴ | −9.94 × 10⁻⁴ |
| a2, curved | −4.93 × 10⁻⁵ | −1.6 × 10⁻⁶ | **−3.31 × 10⁻⁶** | −6.23 × 10⁻⁵ | **−6.29 × 10⁻⁵** |
| a1, straight | −9.97 × 10⁻² | | −8.80 × 10⁻³ (N = 5–9) | | −1.33 × 10⁻¹ |
| a2, straight | −2.55 × 10⁻² | | −1.85 × 10⁻³ (N = 5–9) | | −3.36 × 10⁻² |

**The error against the exact series is the geometry's.**  From N = 4
on it doesn't change with N: it is set by how well the mesh's section
holds the circle.  From a1 to a2 (h halved), the curved meshes' area
error, u_c error and U_b error fall at order **3.98, 3.97 and 3.98**,
as quadratic arcs give; the straight-sided ones' at 1.97, 2.25 and
1.99.  At the same mesh, the curved edges make U_b's error 130× (a1)
to 530× (a2) smaller.  U_b's error is about 1.3 times the area's.
The steady flow would give 2 (at a given force the flow grows as R⁴,
the area as R²); at t = 2 the profile is still flatter than the steady
parabola, so U_b is less sensitive to R.

## Spectral convergence on a fixed geometry

Each N against N = 9 on the same mesh: the discretisation error with
the geometry held, |u_c(N) − u_c(9)| / u_c(9).

| mesh | N = 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|
| a1, curved | 1.6 × 10⁻⁴ | 2.4 × 10⁻⁶ | 1.1 × 10⁻⁷ | 7.0 × 10⁻⁹ | 2.4 × 10⁻⁹ | 8.2 × 10⁻¹⁰ |
| a2, curved | 1.7 × 10⁻⁶ | 8.9 × 10⁻⁹ | 1.4 × 10⁻¹⁰ | 4.1 × 10⁻¹¹ | 2.1 × 10⁻¹¹ | 3.6 × 10⁻¹² |
| a1, straight | | | 3.4 × 10⁻⁶ | | 4.1 × 10⁻⁷ | |
| a2, straight | | | 6.3 × 10⁻⁷ | | 1.1 × 10⁻⁷ | |

With the curved edges u_c falls **1.45 decades per order** (a1) and
1.54 (a2) from N = 3 to 6: spectral.  Beyond N = 6 it levels at
10⁻⁹–10⁻¹¹, the solvers' tolerance (10⁻¹¹) and the time step's error.
With straight edges it falls only 0.8–0.9 decades from N = 5 to 7,
where the curved meshes fell 3.2 (a1) and 4.1 (a2) decades from N = 3
to 5.  The polygon's corners on the wall make the solution singular
there, so it is no longer smooth in each element, and convergence in N
is slow.  U_b's
differences (`results.json`, `spectral`) fall the same way to 10⁻⁷,
then more slowly.

**The time step:** BDF3 with Δt = 10⁻³; its error at t = 2 is of order
Δt³ times the flow's third time derivative, far below the geometry's
floor.  Δt wasn't varied.

## Cost

One process per level, two levels at a time on a shared machine, each
time including Nek's compile.  a1 takes 1 (N = 3) to 7 minutes (N = 9);
a2 2.5 minutes to an hour.  Nek's static arrays are sized from `SIZE`,
so each level compiles its own executable.
