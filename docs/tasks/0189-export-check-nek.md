# 0189 — Export check: Hex27 in Nek5000 or NekRS (the ladder's step 5)

- **Status:** done
- **Decision:** [0058](../decisions/0058-diagnosis-ladder-and-user-hints.md)
  rule 2; [0057](../decisions/0057-two-kinds-validation-and-export-checks.md)
  rule 2 (export checks); [0034](../decisions/0034-secondary-solvers.md)
  (the Nek proposal)
- **Depends on:** 0182 (the export-check framework).
- **Blocks:** 1.0 (decision 0058 rule 4), unless the stop rule fires.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  A higher-order code is the ladder's last step: it separates
discretisation error.  Nek5000 and NekRS are spectral-element codes on
curved all-hex meshes.  They take hexmesh's second-order export.  This
task makes that path work and checks it, as an export check.

**Do.**
1. **The consumer:** Nek5000 (CPU, Fortran/MPI) or NekRS (OCCA; its
   CPU/serial backend), whichever builds and runs here more simply.
   Pin it in a container or a scripted build.  Record the version, the
   build and how to reproduce in a new `docs/integrations/nek.md`.
2. **The conversion:** `write(..., order=2)` to `.msh`, then `gmsh2nek`
   (Nek's tool) to `.re2`.
   - Record what `gmsh2nek` needs: the msh version, Hex20 or Hex27,
     boundary groups to sideset IDs, and periodic pairs.
   - Say whether the curved edges survive (the `.re2`'s curvature
     section).
3. **The format test (CI, no solver):** if `.re2` can be produced
   without Nek installed, parse its header: element count against
   `cell_count()`, and boundary IDs per group.  Otherwise test what
   reaches `gmsh2nek` (Hex27 and groups), through the 0182 helper.
4. **The solve:** laminar Poiseuille in a straight pipe and in the
   bend (the Dean case's laminar point, if `validation/square_bend` or
   the helical driver gives a reference; otherwise the straight only).
   - Polynomial order N = 5–7, at two or three meshes or orders.
   - Compare against the exact Δp and u_max, and report the
     convergence in N (spectral) and in h.
   - This checks the curved geometry: with straight-sided elements, the
     error would plateau at the geometry error.  Show both if cheap
     (Hex8 against Hex27).
5. **`validation/exports/nek/`**: `case.json` (`kind: export`), run.py,
   README and RESULTS.md.  Status `passes` or `fails`.
6. **Stop rule:** if a pinned build of either code that runs Poiseuille
   costs more than about a day, stop.  Write what failed under
   *Questions for design*: the user decides whether it stays before 1.0.
7. Docs: list the Nek path with its status where 0181 lists `.unv`.
   CHANGELOG.

**Accept.**
- A pinned Nek that imports a hexmesh mesh with its boundaries.
- Poiseuille at the exact answer, with spectral convergence shown, and
  the curved geometry's effect shown.
- The status is set, or the stop rule's report.

**Out of scope.**  RANS or LES in Nek (that's the ladder's step 5 for a
case, after this tool exists); GPU runs.

## Agent notes

- **Consumer (step 1):** Nek5000 v19.0, the latest release.  It builds
  on the CPU with Ubuntu 24.04's gfortran and MPICH in a container
  pinned by digest and tarball SHA-256, with four build fixes
  (`docs/integrations/nek.md`).  NekRS wasn't needed.  About two hours
  from first download to a run, well inside the stop rule.
- **Step 4 refined: the start-up of Poiseuille flow, not steady
  Poiseuille.**  Steady Poiseuille is a quadratic in r.  Any polynomial
  order N ≥ 2 holds it exactly, so it can show neither spectral
  convergence in N nor a geometry floor except through the section's
  area.  The start-up from rest under a constant body force
  (Szymański 1932) is a Bessel series, not a polynomial.  Its u_c(t)
  and U_b(t) at t = 2 (ν = 0.01, R = 0.5, f = 8ν/R², so the steady flow
  has U_b = 1) are exact references that N must converge to.  The pipe
  is periodic (gmsh2nek's periodic pair), so there is no inlet
  development and the flow is the 1-D problem exactly.  Δp is the body
  force here, so the task's Δp becomes U_b at the given forcing.  An
  earlier inflow prototype (L = 5, steady) gave dp/dx +0.19 % and
  u_max +0.07 % at N = 5: the steady case passes but tells little.
- **The bend (step 4):** not done.  No laminar bend reference in the
  repository is exact or cheap enough at Nek's cost.  The straight
  pipe shows the curved geometry's effect directly (curved against
  straight-sided edges on one mesh).
- **The Hex8 comparison (step 4):** the same `.re2`, with every edge's
  curvature blanked in `usrdat` (`userParam01 = 1`).  The geometry is
  then the Hex8 mesh's.  One mesh, two geometries, no second export.
- **Format test (step 3):** `.re2` needs Nek's `gmsh2nek`, so the CI
  test checks what reaches it: MSH 2.2, Hex27 and Quad9, the groups by
  name (`read_msh22` in `tests/io_formats/test_export_formats.py`).

## Questions for design

## Outcome

**Passes** (2026-12-14, at hexmesh bfc7187, gmsh 4.12.1,
`hexmesh-nek5000:19.0`).  The stop rule didn't fire: the pinned build
took about two hours.

- **Import:** at both meshes (a1, 60 elements; a2, 480), gmsh2nek's
  Hex27 count and Nek's elements equal `cell_count()`, all
  right-handed.  The three groups arrive by name and tag, every
  periodic face maps, and no Jacobian vanishes.  The curved edges reach
  Nek as midside `m` curves; the face and centre nodes are dropped.
- **Gate:** the start-up of Poiseuille at t = 2, finest Hex27 level
  (a2, N = 9): u_c −3.31 × 10⁻⁶, U_b −6.29 × 10⁻⁵, against 10⁻³.
- **Spectral convergence:** on each fixed mesh, |u_c(N) − u_c(9)|
  falls 1.45 (a1) and 1.54 (a2) decades per order from N = 3 to 6, then
  levels at 10⁻⁹–10⁻¹¹ (the solvers' tolerance).  With straight edges
  it falls 0.8–0.9 decades from N = 5 to 7: the wall polygon's corners
  make the solution singular.
- **The curved geometry's effect:** against the exact series the
  error is the geometry's from N = 4 on.  From a1 to a2 it falls at
  order 3.98 (area), 3.97 (u_c) and 3.98 (U_b) with the Hex27's edges,
  and 1.97, 2.25 and 1.99 with straight ones.  On the same mesh, curved
  edges make U_b's error 130× (a1) to 530× (a2) smaller.
- **Files:** `validation/exports/nek/` (Dockerfile, `run.py`,
  `pipe.usr`, `SIZE`, `case.json`, README, RESULTS.md,
  `results.json`, `figure.png`, `img/`); `docs/integrations/nek.md`.
  The schema has a `nek5000` toolchain key.  `nek_poiseuille` is listed
  in `recheck`, `plots` and `tools/local_check.py` (its quick level is
  `curved_a1_N3`, about a minute).  The solvers guide lists the Nek path.
  `tests/io_formats/test_export_formats.py` has `read_msh22` and two
  tests (MSH 2.2 Hex27 and Quad9 by group; the reader refuses MSH 4.1).
- **Cost:** 20 levels, 4.5 hours of solves, two at a time; a2 at N = 9
  takes an hour alone.  Each level compiles its own executable (Nek's
  `SIZE`).
- **Surprises:**
  - `gmsh2nek` needs MSH 2.2: hexmesh's default MSH 4.1 is refused.
    The option must be set inside a `Session`.
  - A periodic direction needs at least three elements.
  - Ubuntu's MPICH injects `-flto`, which broke the medium-model link.
  - Steady Poiseuille can't test N (it's a quadratic).
- **Follow-ups (proposed):**
  - A `hexmesh` option, or a guide recipe, for MSH 2.2 at `order=2`
    (today: `gmsh.option` in a `Session`).
  - The bend in Nek (step 4's optional part) once a laminar bend
    reference is cheap enough.
  - A Δt halving, not run here: the auto-mode classifier blocked a
    second detached run.  RESULTS.md says Δt wasn't varied.

