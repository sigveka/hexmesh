# OpenFOAM

## Role

**Consumer.**  hexmesh writes a gmsh mesh, and OpenFOAM converts it with
`gmshToFoam`.  For multi-material (CHT) meshes, `splitMeshRegions` then
splits it into one region per material.

Possible future **peer** use: coupling hexmesh output to separately meshed
regions (snappyHexMesh drums, density breaks) through AMI.  This is
decision 0003, option C (proposed).

## Versions

| OpenFOAM | Source | Status |
|---|---|---|
| v1912 (ESI/openfoam.com line), build patch 200626 | Debian `openfoam` 1912.200626-2build3 | Installed; hexmesh output converts, splits and passes `checkMesh` (task 0005, 2026-10-25, gmsh 4.12.1) |
| v2406 (ESI line), build `_be01ca78-20240625` | Docker image `opencfd/openfoam-default:2406` | Default for new validation cases (decision 0012, toolchain), through `hexmesh.study.openfoam`'s runner (task 0067, 2026-10-30) |

**Docker runner** (`set_runner("docker:opencfd/openfoam-default:2406")`
or `HEXMESH_OPENFOAM`; task 0067, 2026-10-30, Docker image above):
- each command runs in a fresh container, `--user $(id -u):$(id -g)`,
  `HOME=/tmp`, the case (and for `convert`, the mesh's directory)
  mounted at its own path; the image's environment is
  `/usr/lib/openfoam/openfoam2406/etc/bashrc`.  Files come out owned by
  the user.  *Verified*.
- **Same mesh as v1912:** `gmshToFoam` + `apply_boundary_roles` +
  `checkMesh` on a 6-`nang` pipe: 864 cells, max non-orthogonality
  23.4527°, max skewness 0.422244 in both.  *Verified*.
- **Shared machine:** solver processes in a container appear in the
  host's `/proc` (`other_runs()` lists them).  *Verified* with a
  `pimpleFoam`-named process in the container.
- **`gmshToFoam` needs `system/controlDict`** in v2406 as in v1912;
  write the dictionaries before converting.

The utilities need the OpenFOAM environment:

```bash
source /usr/share/openfoam/etc/bashrc
gmshToFoam -help
```

Without it, `gmshToFoam` aborts: `Could not find mandatory etc entry
'controlDict'`.  *Verified* 2026-10-24.

The ESI (openfoam.com, vYYMM) and Foundation (openfoam.org, version
numbers) lines differ in utilities and options.  Record which line every
finding applies to.

## Features used

Write the mesh with `Assembly.write_openfoam("case.msh")`: MSH 2.2 ASCII,
without the material-interface groups by default, plus the role manifest
`case.roles.json` (task 0023).

**Single material:**

```bash
source /usr/share/openfoam/etc/bashrc
gmshToFoam -case case case.msh
python3 -c "from hexmesh.io.writers.openfoam_boundary import apply_boundary_roles; \
            apply_boundary_roles('case', 'case.roles.json')"
checkMesh -case case
```

**Multi-material (CHT):**

```bash
gmshToFoam -case case case.msh
splitMeshRegions -case case -cellZones -overwrite
python3 -c "from hexmesh.io.writers.openfoam_boundary import apply_boundary_roles_to_regions; \
            apply_boundary_roles_to_regions('case', 'case.roles.json')"
checkMesh -case case -region fluid      # and each other material
```

The retyping step is plain Python; it edits only the typing lines of
`constant[/<region>]/polyMesh/boundary`.  *Verified* on v1912, 2026-10-26,
in `tests/io_formats/test_openfoam_boundary.py` (tee, with and without per-fitting
walls; three-material pipe after the split).

All *verified* on v1912, 2026-10-25, on `examples/insulated_pipe`
(fluid / steel / insulation) and `examples/tee`, and in the test
`tests/io_formats/test_openfoam_output.py::test_openfoam_cht_split`.
`splitMeshRegions` needs a `system/fvSchemes` with real scheme entries
(it reads `divSchemes`); an empty dictionary aborts it.

- **cellZones:** each physical volume becomes a cellZone named after its
  material (`fluid`, `steel`, `insulation`).  *Verified.*
- **Patches** come from the physical surfaces on the boundary:
  - open interfaces as `{layer}_{patch}` (`fluid_inlet`,
    `steel_outlet`, …);
  - the outer wall as `{outer}_wall`.

  `gmshToFoam` writes all of them as type `patch`.
  `apply_boundary_roles` retypes the walls (role `wall` in the manifest)
  to the form OpenFOAM's own tools write: `type wall;` followed by
  `inGroups 1(wall);`, with keywords padded to 16 columns (checked
  against `blockMesh` on the `pipeCyclic` tutorial, v1912).  It also sets
  `gmshToFoam`'s `physicalType` line to `wall`.  `foamDictionary
  constant/polyMesh/boundary -entry entry0/<patch>/type -value` reads a
  patch's type: v1912 reads the boundary list as `entry0`.
- **CHT interfaces:** after the split, each material interface is a
  `mappedWall` pair with equal face counts, `fluid_to_steel` ↔
  `steel_to_fluid` and `steel_to_insulation` ↔ `insulation_to_steel`.
  *Verified.*  The outer `insulation_wall` stays a `patch`.
- **A spatially varying source and boundary value without compiling**
  (v2406 in Docker, `opencfd/openfoam-default:2406`, 2026-11-05, task
  0074).  *Verified* on `laplacianFoam`, by the manufactured-solution
  harness `validation/mms/run.py`.
  - **Source:** a `scalarSemiImplicitSource` in `constant/fvOptions`,
    with the 2206+ `sources` syntax and an `exprField`:
    `sources { T { explicit { type exprField; expression
    "1.5*sin(4.2*pos().x()+0.3)*…"; } implicit none; } }`.  It is
    evaluated at the cell centres; `volumeMode specific` gives a rate
    per volume.  The header documents it
    (`src/fvOptions/sources/general/semiImplicitSource/SemiImplicitSource.H`
    in the image).
  - **Boundary:** `type uniformFixedValue; uniformValue { type
    expression; expression "…pos()…"; }`, evaluated at the face
    centres, on a `".*"` patch entry.
  - `exprFixedValue` works too, but its key is `valueExpr`, not
    `expression` (FATAL IO "Entry 'valueExpr' not found").  It also
    prints "DEPRECATED after version 2212" for each patch.  The two
    gave identical results on the same case.
  - The image has `wmake` and `g++`, so coded sources should compile.
    They weren't needed.
- **A periodic pipe from hexmesh's open ends** (v2406 in Docker,
  2026-11-06, task 0049).  *Verified*: `createPatch -overwrite` with two
  `cyclic` entries, `transform translational`, `separationVector (L 0 0)`
  on the patch built from `fluid_inlet` and `(-L 0 0)` on the one from
  `fluid_outlet`, pairs them; the faces match because hexmesh's two ends
  have identical node layouts.  `meanVelocityForce` (`fields (U); Ubar
  (U_b 0 0);`, `selectionMode all`) drives the bulk velocity and prints
  `pressure gradient = …` every step, which gives τ_w exactly by the
  momentum balance.  A laminar Re 100 check gave f within 0.1 % of 64/Re.
  `pRefCell 0; pRefValue 0;` are needed (no fixed-value p patch).
  `SIMPLE solution converged in N iterations` is v2406's convergence line.

## Known quirks

- **`nutkWallFunction` under-predicts f by about 7 % in fully developed
  pipe flow at y⁺ ≈ 45** (v2406 in Docker, `kOmegaSST`, 2026-11-06,
  task 0049).  *Verified* in `validation/turbulent_pipe` (periodic
  pipe, wall cell 100 viscous units high, centre at y⁺ 46–48).  With
  OpenFOAM's standard set (`kqRWallFunction`, `omegaWallFunction`,
  `nutkWallFunction`), f is −7.26 / −7.08 / −7.22 % from McKeon et al.
  at Re_b 19 000 / 37 700 / 10⁵.  `nutUWallFunction` gives −5.3 / −6.5 /
  −7.3 %.  **`nutUSpaldingWallFunction` gives −0.37 / −2.04 / −3.27 %,
  and is the validated wall-function variant.**  Ring resolution (nrad
  3–12) and nang (12–48) changed f by ≤ 0.3 %, so it isn't the mesh.
  U_c/U_b is 6.4–7.6 % low with all three; the wall-resolved model is
  4 % low too (SST's wake).

- **`gmshToFoam` turns valid warped hexes inside out** (v2406 in
  Docker, 2026-11-06, task 0074).  Its `correctOrientation`
  (`applications/utilities/mesh/conversion/gmshToFoam/gmshToFoam.C`
  in the image) inverts a hex if, for any face, the vector from the
  face's *first vertex* to the cell centre is on the wrong side of the
  face's area normal.  On a strongly warped junction hex that test fails
  for a right-handed cell.  Evidence: the MMS 90° wye at k = 4
  (221 184 hexes): `Inverting hex` ×6.  The 6 had a corner scaled
  Jacobian ≥ 0.13 and a positive pyramid-decomposed volume in the
  written `.msh`, but after the flip `checkMesh` failed 5 checks:
  2 negative volumes, 16 open cells, non-orthogonality 125°, 34 wrongly
  oriented faces.  `laplacianFoam` then stopped on a floating-point
  exception.  The gmsh mesh itself was closed and conformal (no
  coincident nodes, no face in more than two hexes, boundary openness
  1e-16).  **Fix:** `gmshToFoam -keepOrientation`, valid when every hex
  is known right-handed (positive worst scaled Jacobian):
  `hexmesh.study.openfoam.convert(..., keep_orientation=True)`.  It is
  opt-in there.  `hexmesh.study.openfoam.foam_would_invert` re-implements
  the test, and `would_invert(msh)` counts on a written `.msh` (task
  0108; it reproduces the wye's 6).
  - **v1912 has the same test** (2026-11-08, task 0108):
    `correctOrientation` in v1912's `gmshToFoam.C`
    (gitlab.com/openfoam/core/openfoam, tag OpenFOAM-v1912) is
    line-for-line v2406's: the cell centre is the vertex average, and
    `points[f[0]] - cc` is dotted with `f.areaNormal(points)` for each
    face.  It runs unless `-keepOrientation`, in both the MSH 2 and MSH 4
    readers.
  - **The validation drivers now pass `-keepOrientation`** when the worst
    scaled Jacobian is positive (task 0108).  On a mesh the test wouldn't
    flip, that gives the same `polyMesh`: the MMS tee at k = 1 (v2406,
    Docker), converted both ways, gave identical `points`, `faces`,
    `owner`, `neighbour`, `boundary`, zones and `sets/`.

- **`gmshToFoam` skips a `$Comments` section** (v1912 native and v2406
  in Docker, MSH 2.2 ASCII, 2026-11-02, design session).
  - The log says "Skipping tag $Comments at line N".
  - The `polyMesh` (points, faces, owner, neighbour, boundary) is
    byte-identical to the one from the same file without the section,
    per version.  Same whether the block follows `$MeshFormat` or ends
    the file.
  - It finds sections by lines starting with `$`; keep every content
    line of such a block from starting with `$` (assumed, not tested).
- **`gmshToFoam` crashes on a missing input file** instead of saying it
  is missing (v1912 native, v2406 in Docker, 2026-11-02, task 0091).
  - v1912 segfaults after "Create time" (exit 139).  v2406 aborts with
    "Cannot dereference nullptr at index -1 in range [0,0)" and a stack
    trace.
  - With the Docker runner, a `.msh` outside the case directory is
    missing unless its directory is mounted: pass `mounts=[msh.parent]`
    to `foam()`, as `convert()` does.  Read the crash above as "file not
    found" first.

All v1912, gmsh 4.12.1, 2026-10-25.

- **MSH 4.1 is read too.**  `gmshToFoam` v1912 reads MSH 4.1 ASCII as well
  as 2.2.  For both the tee and the insulated pipe, the cells, patches,
  face counts and `checkMesh` output were identical.  hexmesh still writes
  2.2, which every OpenFOAM line reads.
- **"Found N undefined faces … adding to default patch defaultFaces"** is
  harmless.  `gmshToFoam` first assigns every boundary face to
  `defaultFaces`, then moves them to the named patches.  For the tee,
  N = 1608 = the total boundary faces.  The empty `defaultFaces` patch is
  then dropped, and `checkMesh` lists only the named patches.
- **Internal physical surfaces** (material interfaces) become:
  - an **empty `patch`**, 0 faces, with the group's name;
  - a **faceZone**, here 864 faces;
  - one warning per face: "Not using gmsh face … since zero vertex is not
    on boundary of polyMesh".
- **Name clash with `splitMeshRegions`.**  hexmesh names its interface
  groups `<a>_to_<b>`, which is exactly the name `splitMeshRegions` gives
  its interface patches.  When those empty patches exist, the split reuses
  them instead of adding `mappedWall` pairs.  For the insulated pipe, the
  log shows the fluid/steel interface mapped to patches 6
  (`fluid_to_steel`) and 7 (`steel_to_insulation`), and the
  steel/insulation interface to 7 and 8 (`insulation_wall`).  The result:
  - `steel_to_insulation` held 1728 faces (both steel interfaces);
  - `insulation_wall` held the wall and the interface together;
  - every patch had type `patch`.

  Each region still passed `checkMesh`, so only the patch list shows the
  error.  `write_openfoam` therefore leaves these groups out by default
  (`interfaces=True` keeps them).
- **`simpleFoam` doesn't converge on the steady laminar stenosis jet; it
  isn't the mesh or the convection scheme** (v1912, design session
  2026-10-29, task 0032).  Medium level (122 688 cells, Re 500, cosine
  stenosis s0 = 0.25), 1500 SIMPLE iterations on 4 cores, relaxation
  p 0.3 / U 0.7:
  - `div(phi,U)` = `bounded Gauss limitedLinearV 1`, `linearUpwind
    grad(U)` and `linear`: all plateau within about 100 iterations (p
    residual 0.35–0.47), with reattachment 4.7–5.5 D against the DNS
    database's 11.0 D.  Not limiter chatter.
  - An independent `blockMesh` O-grid with the same topology, counts and
    axial stations (1420 blocks; non-orthogonality 31.0°, skewness 0.69)
    plateaus the same way (p 0.39–0.42, reattachment 5.2 D).  Not the
    hexmesh mesh or its `gmshToFoam` route.
  - The coding session (task 0032) found that SIMPLE, SIMPLEC and heavier
    relaxation all plateau, and that SIMPLE started on the converged
    steady state leaves it.  Transient `pimpleFoam` reaches the steady
    state.
  - Reading: SIMPLE's iteration is unstable around this steady solution
    (a confined jet near its instability threshold), an algorithmic
    limit, not a defect.  Not reported upstream.  To take it further:
    a current OpenFOAM release, then a CFD Online question if it
    persists.
  - Scripts: the design session's scratchpad (`simple_check/`).
  - **What works: `pimpleFoam` from rest to a steady state** (coding
    session, 2026-10-30, task 0032; `validation/stenosis/run.py`).
    Euler, `adjustTimeStep` at `maxCo` 0.8, `nOuterCorrectors` 1,
    `nCorrectors` 2, no relaxation, the Poiseuille case's solvers for
    `p|pFinal` and `U|UFinal`.  Run in 5-time-unit chunks (restart with
    `startFrom latestTime`), steady when the quantities of interest
    change < 0.1 % over a chunk.  Steady by t = 10–15 D/U at every
    level; 760 s (123k cells), 5647 s (414k), 17 705 s (982k) on 4 cores.
  - **Not the v1912 defect (2026-10-30):** on OpenFOAM v2406 (Docker,
    `opencfd/openfoam-default:2406`), the same k2 case files and
    SIMPLE settings, 3000 iterations on 4 cores, behave as on v1912.
    From the converged `pimpleFoam` state the residuals climb from
    Ux 1.8e-6 to 1.5e-2 by iteration 200 (v1912: 1.2e-8 to 1.5e-2), then
    plateau at p ≈ 0.4; from rest, plateau at p ≈ 0.38.  So SIMPLE's
    instability here is algorithmic, as read above, not the build's
    non-orthogonality defect (task 0035).
  - **`purgeWrite` counts one run's writes only:** with chunked restarts
    each run writes once, so nothing is purged, in the case or in the
    `processor*` directories.  The driver deletes old times itself.
- **`checkMesh` thresholds** (v1912, design session 2026-10-28, task
  0047).  On a circle-in-3:1-rectangle ring (max non-orthogonality
  81.3°): "*Number of severely non-orthogonal (> 70 degrees) faces:
  256", then "Non-orthogonality check OK" and "Mesh OK".  So 70° is a
  warning count only; the check fails above 90°.  Max skewness 1.39 to
  2.36 on the task's rings was reported "OK".  Needs the OpenFOAM
  environment (`source /usr/share/openfoam/etc/bashrc`); without it,
  every utility fails with "Could not find mandatory etc entry
  'controlDict'".
- **Non-orthogonality is reproducible in Python** (2026-10-28, task
  0047).  `checkMesh`'s "Mesh non-orthogonality Max" is the angle
  between an interior face's area vector and the owner → neighbour
  centre line, with OpenFOAM's `primitiveMesh` construction:
  - faces: triangle fans about the point average, centre weighted by
    triangle area;
  - cells: pyramids from the face-centre average, centre weighted by
    pyramid volume.

  `benchmarks/outline_quality.py` does this and matched `checkMesh` to
  four decimals: 80.2544° and 54.1026° on two ring meshes.  Plain vertex
  averages for the centres gave 52.15° for the second, 2° low on
  trapezoidal cells.
  - `checkMesh` also needs `system/fvSchemes` and `system/fvSolution` to
    exist ("cannot find file …/fvSchemes"), not only `controlDict`.
    Minimal entries are enough.
- **Orientation:** `checkMesh` reports "Mesh OK" for hexmesh hexes both
  without and with `gmshToFoam -keepOrientation`, so the option is not
  needed.
- **Function objects abort on this build.**  Any entry under
  `functions` in `controlDict`, and `postProcess -func …`, stops with
  `FOAM FATAL IO ERROR: error in IOstream "sha1" for operation
  Foam::Ostream& Foam::operator<<(Ostream&, const word&)`.
  - Stack (`FOAM_ABORT=1`): `primitiveEntry::write` ←
    `dictionary::digest()` ← `functionObjectList::read()`.  So it fails
    while hashing the function's dictionary, before any function runs.
  - It fails for every type tried: `surfaceFieldValue` (patch and
    faceZone), `sets`, and pipeCyclic's own `timeInfo`.  An empty
    `functions {}` runs.
  - Not caused by the case: `writePrecision` and `runTimeModifiable`
    make no difference.
  - Solvers and mesh utilities are unaffected: `simpleFoam`, `topoSet`,
    `checkMesh`, `gmshToFoam` and `splitMeshRegions`.
  - **Workaround:** post-process in Python from the ASCII case files
    (`validation/poiseuille/run.py`).  `topoSet` (`boxToFace` +
    `setToFaceZone`) still makes face zones to sample on.
  - Probably the distribution's rebuild (`2build3`, GCC 13.3, Ubuntu
    24.04) of the 2020 sources: the SHA1 stream state fails.  Not checked
    against an upstream build.
  - *Verified* 2026-10-26 (task 0020), `openfoam` 1912.200626-2build3.
  - **Not on v2406** (Docker `opencfd/openfoam-default:2406`): a
    `fieldAverage` of p under `functions` (`libs (fieldFunctionObjects)`,
    `base time`, `timeStart`) runs with `pimpleFoam` and writes `pMean` at
    each write time, averaged from `timeStart`.  The same controlDict
    fails as above on the native 1912 build.  *Verified* 2026-11-18
    (task 0162).  `hexmesh.study.openfoam`'s runner defaults to native,
    so a script calling it directly must `set_runner` first; the
    drivers do, from `--openfoam`.
- **`pFinal` with `relTol 0` can stall at its iteration limit** (v2406,
  Docker; task 0162, 2026-11-18).  `pimpleFoam`, GAMG with
  `GaussSeidel`, `tolerance 1e-7`, on the junction case at k = 2 (526 k
  cells, 3 processes): the last p solve of every step stopped at a
  residual near 1.3e-6 after 1000 iterations, 48 s a step.  With
  `relTol 0.01` on `pFinal` (and `tolerance 1e-6`) a step took about 200
  GAMG iterations in all, 41 s: GAMG costs about 0.2 s an iteration
  there.  An absolute tolerance below where GAMG levels off isn't met;
  give `pFinal` a relTol, or a tolerance it reaches.
- **Tutorial `pipeCyclic` does not run as shipped here.**  Its coded
  swirl inlet fails with `Unknown variable 'WM_OPTIONS'` (no build
  environment).  Its dictionaries are still a sound base: task 0020 uses
  its `fvSchemes`, `fvSolution` and `controlDict` without the coded BC.
  *Verified* 2026-10-26.
- **`laplacianFoam` reads `constant/fvOptions`; `scalarSemiImplicitSource`
  works.**  A uniform heat source on T needs no coded source:
  `type scalarSemiImplicitSource; selectionMode all; volumeMode specific;
  injectionRateSuSp { T (Su 0); }`, coefficients at the top level of the
  entry (no `…Coeffs` subdictionary needed).  The log shows "Creating
  finite volume options from "constant/fvOptions"" and the selected cell
  count and volume.  Steady runs: `ddtSchemes steadyState`; each time step
  repeats the `SIMPLE` non-orthogonal correctors from the last T, and
  `SIMPLE { residualControl { T 1e-11; } }` stops at the first converged
  step.  Three correctors in one step leave an initial residual of 1e-4 on
  a 24° non-orthogonal O-H rod; 10 correctors and up to 3 steps reach
  1e-15.  *Verified* 2026-10-27 (task 0033), `openfoam`
  1912.200626-2build3.
- **`chtMultiRegionSimpleFoam` with solid regions only runs; the recipe**
  (task 0034, *verified* 2026-10-28, `openfoam` 1912.200626-2build3).
  `validation/layered_conduction/run.py` is the working case.
  - **Mesh:** `gmshToFoam`, then `splitMeshRegions -cellZones -overwrite`
    (it needs `system/fvSchemes` with a `divSchemes` entry, else "Entry
    'divSchemes' not found"), then `apply_boundary_roles_to_regions`.
    The interfaces come out as `mappedWall` pairs `<a>_to_<b>` /
    `<b>_to_<a>` with equal face counts.
  - **`constant/regionProperties`:** `regions ( fluid () solid (rod steel
    insulation) );`.
  - **`constant/g`** must exist even with no fluid region ("cannot find
    file …/constant/g").  `value (0 0 0);` is enough.
  - **Per region:**
    - `constant/<r>/thermophysicalProperties`: `heSolidThermo`,
      `pureMixture`, `constIso`, `hConst`, `rhoConst`,
      `sensibleEnthalpy`.
    - `system/<r>/fvSchemes`, and `system/<r>/fvSolution` with a solver
      for `h` and `SIMPLE { nNonOrthogonalCorrectors …; }`.
    - `0/<r>/T` and `0/<r>/p` (`calculated`).
    - The top-level `system/fvSolution` needs only `SIMPLE {}`.
  - **Heat source:** `system/<r>/fvOptions`, `scalarSemiImplicitSource`
    on **`h`** (`injectionRateSuSp { h (q‴ 0); }`, `volumeMode
    specific`, in W/m³).
  - **Interfaces:** `compressible::turbulentTemperatureCoupledBaffleMixed;
    Tnbr T; kappaMethod solidThermo;`.
  - **Outer convection:** `externalWallHeatFluxTemperature; mode
    coefficient; Ta constant T∞; h uniform h; kappaMethod solidThermo;`.
  - **`residualControl` is ignored for solid regions**, both in
    `system/<r>/fvSolution` and in the top-level `SIMPLE`.  The solver
    runs to `endTime` and never prints "converged", so judge convergence
    from the log's initial residuals.
  - **The segregated coupling converges slowly with a large conductivity
    ratio.**
    - Rod 20, steel 50, insulation 0.05 W/m K: the largest initial
      residual of `h` falls about 100× per 10 000 iterations.
    - It is below 1e-10 at iteration 47 076 (456 cells) and 91 960
      (1 824 cells): the count doubles per refinement level.
    - The energy balance then closes to 1e-11.
  - **Patch values of a mixed condition:** the field file's
    `valueFraction` comes before `value`, so a reader must match the
    keyword `value` exactly (`hexmesh.study.openfoam.read_patch_values`).

- **No Scotch: `decomposePar` with `method scotch` fails** (v1912 Ubuntu
  package, 2026-10-29, task 0032).  The library linked is
  `dummyScotchDecomp`: "FOAM exiting … scotchDecomp::decompose …
  dummyScotchDecomp.C at line 112".  `method simple` works
  (`simpleCoeffs { n (N 1 1); delta 0.001; }`, slabs along a pipe's x
  axis), and needs no graph partitioner.
  - **v2406's Scotch works** (`opencfd/openfoam-default:2406` Docker
    image, 2026-11-03, task 0090): the cavity tutorial, `method scotch`,
    2 subdomains, decomposes into 200 + 200 cells.  hexmesh still uses
    `simple` along the mesh's longest axis (`study.openfoam.run_solver`),
    which works in both builds.

- **v1912's buoyant solvers fail on any non-orthogonal mesh** (Ubuntu
  package `1912.200626-2build3`, gmsh 4.12.1, found 2026-10-29, cause
  isolated 2026-10-30, task 0035).  Not a hexmesh problem: the shipped
  `buoyantCavity` tutorial with its box sheared by 1° crashes too.
  OpenFOAM v2406 (the `opencfd/openfoam-default:2406` Docker image)
  runs all of it.  Incompressible `simpleFoam`/`pimpleFoam` on the same
  meshes are fine (tasks 0020, 0032).
  - **Symptom:** `buoyantSimpleFoam`, `chtMultiRegionSimpleFoam` (fluid
    region) and the transient `buoyantPimpleFoam` (Co 0.5) all blow up
    within 5 iterations or steps: continuity error grows 50–1000× per
    pressure correction, transverse velocity appears first in the inlet
    cells near the O-H core corners (r ≈ 0.46–0.53 R), then h, and the
    run aborts with "Negative initial temperature T0".
  - **Converges, same dictionaries and fields:** a `blockMesh` square
    duct (64 × 10 × 10, orthogonal), 300 iterations to continuity 1.6e-9;
    and the shipped `buoyantSimpleFoam/buoyantCavity` tutorial unchanged.
  - **Diverges:** every hexmesh mesh tried, via `gmshToFoam` +
    `apply_boundary_roles`: the circular O-H pipe (cell aspect 12 or
    1.6), and a hexmesh square duct (`RectShape`, planar faces, non-orth.
    ≈ 23°).
  - **Ruled out** (each changed alone, still diverges): `rhoConst` vs
    `perfectGas`; p level 0 vs 1e5; water-like vs air-like fluid at the
    same Re; g = 0 vs −9.81; `momentumPredictor` on/off; relaxation
    (0.3/0.3, 0.7/0.3, the tutorials'); upwind vs limitedLinear;
    `fixedFluxPressure` vs `zeroGradient` p_rgh; velocity vs pressure
    inlet; GAMG vs PCG; cell/face/point zones removed; `renumberMesh`;
    developed vs zero initial velocity.
  - **Mesh checks pass:** `checkMesh -allGeometry -allTopology` OK; every
    internal face points owner → neighbour and every boundary face
    outward; `fvc::reconstruct`'s Σ Sf⊗Sf/|Sf| has condition ≤ 6 and
    reconstructs a uniform field to 1e-17.
  - **The cause, 2026-10-30** (fluid-only pipe, the heated-pipe
    driver's fluid dictionaries, rhoConst, Re 100, g = 0, 300
    iterations):
    - `nNonOrthogonalCorrectors` 1 or 2, `snGrad` `limited corrected
      0.33` or `uncorrected`: still diverges (4–5 iterations).
    - A `blockMesh` O-grid with hexmesh's topology and counts
      (`validation/tools/blockmesh_ogrid.py`, non-orth. 18°): diverges.
      So it isn't hexmesh or `gmshToFoam`.
    - A `blockMesh` square duct whose section is sheared by 1°, 3°, 6°,
      12°, 23° or 35°: diverges at every angle.  Unsheared: converges.
      So it isn't the O-H topology or the size of the angle: any
      non-orthogonality at all.
    - **The shipped `buoyantCavity` tutorial, its box sheared by 1°**
      (non-orth. 1°), otherwise unchanged: floating-point exception at
      iteration 6.  Unsheared: 100 iterations, fine.
    - **OpenFOAM v2406** (`opencfd/openfoam-default:2406`, 1.5 GB):
      v2406's own `buoyantCavity` sheared 1°, and our hexmesh O-H pipe
      and 23° duct with the v1912 case files unchanged, all converge
      (300 iterations, continuity 1.4e-6 and 2.1e-6).
  - **So:** a defect of this v1912 build's buoyant/compressible pressure
    equation on non-orthogonal meshes, fixed (or absent) in v2406.
    Whether it's v1912 itself or the Ubuntu build isn't known.  Every
    hexmesh mesh is non-orthogonal (O-H corners), so CHT with a fluid
    region needs another OpenFOAM build.
  - Scripts: the coding session's scratchpad, `0035d/` (`make.py`,
    `cht2406.py`).
- **v2406 `buoyantPimpleFoam` with the `Boussinesq` equation of state
  diverges in 3 steps unless `dpdt no;`** (`opencfd/openfoam-default:2406`,
  task 0120, 2026-12-12).  The Vattenfall tee: water, `heRhoThermo`,
  `hConst`, `Boussinesq`, 288 k cells, the run started from the bulk
  velocity at Δt ≈ 1e-5 s.
  - **Symptom:** the `h` residual is about 1 at every step, continuity
    error grows 10⁴× at step 3, the Courant number jumps from 0.03 to 80,
    and the solver dies in GAMG (`sigFpe`, `Foam::divide`).
  - **Ruled out:** WALE (laminar diverges the same), gravity (g = 0
    diverges the same), the mesh and inflow (incompressible `pimpleFoam`,
    same mesh, fields and schemes: runs).
  - **Fix:** `dpdt no;` at the top of `thermophysicalProperties`: the
    same case then runs step for step with `pimpleFoam`, and to 1 s at
    Courant 0.8.  The energy equation's ∂p/∂t takes the start's pressure
    transients at Δt ≈ 1e-5 s.  A Boussinesq liquid has no pressure work,
    so the term should be off anyway.
  - **v1912** (native) blows up at step 2 in the same case: the
    non-orthogonal-mesh defect above.
- **v2406 `postProcess -dict <file>` doesn't load fields for a `sets`
  function object: give `-fields '(…)'`** (task 0120, 2026-12-12).
  Without it the log says "Cannot find registered field matching 2(U T)"
  and nothing is written, with exit status 0.  With `-fields '(U T)'`,
  each set is written as `postProcessing/sample/<time>/<set>_<fields>.csv`,
  with the header `x,y,z,T,U_0,U_1,U_2`: the scalars first, then the
  vectors by component.  Set names may contain a dot (`h_1.6`).
- **`faceZones` format differs, v1912 vs v2406** (task 0067, 2026-10-30).
  v1912 writes each zone name on its own line; v2406 opens the list on the
  first name (`(planeA`) and adds a `meta { names … }` header entry.
  `read_zone` accepts both.  *Verified* on both versions' `topoSet`
  output.
- **A time- and space-varying inlet without coded BCs works:
  `timeVaryingMappedFixedValue`** (v2406, task 0067, 2026-10-30).
  Python writes `constant/boundaryData/<patch>/points` (the inlet face
  centres) and `…/<time>/U` (one vector per point), with `mapMethod
  nearest`.  Written at **every solver time step**, the BC's linear
  interpolation in time is exact at each step, and the applied face values
  match the formula to 2e-10.  Used with `timeFormat fixed;
  timePrecision 9` and the boundaryData times written at the same 9
  digits.  It works in parallel after a plain `decomposePar`, with no
  extra steps (same 2e-10).  *Verified* (Womersley, k1–k4, serial and 4
  processes).
- **A restart takes `deltaT` from `<time>/uniform/time`, not from
  `controlDict`** (v2406, task 0067, 2026-10-30).  To restart at a
  different Δt (a time-step study warm-started from a periodic state),
  rewrite `deltaT` there.  `backward` then starts with the old-time
  fields (`U_0`) at the old step (`deltaT0`), which it handles.
  *Verified:* `steps_per_period` 960 from a 480-step state; Co 0.23.
- **`chtMultiRegionSimpleFoam` (v2406) ignored the regions'
  `residualControl` here** (task 0035, 2026-10-31).  With
  `residualControl { p_rgh 1e-6; U 1e-5; h 1e-9; }` in
  `system/fluid/fvSolution` `SIMPLE` and `{ h 1e-9; }` in each solid's,
  it was still running at iteration 11 258, with every first initial
  residual below its limit (largest Uy 1.7e-6, p_rgh 2.3e-7, h ≤ 1.5e-11).
  The global `system/fvSolution` had `SIMPLE {}`.  Where this solver reads
  its convergence controls was not investigated.  The heated-pipe driver
  runs in chunks of 500 iterations and stops on the measured quantities
  instead.
- **`simpleFoam` can stall above `residualControl` on a steady field**
  (v2406, task 0085, 2026-11-04).  This was the laminar rect duct with a
  `Switch` (47 376 cells, max skewness 1.52, 2 processes), with
  `residualControl { p 1e-6; U 1e-7; }`.  It ran to `endTime` 20 000.
  - From iteration 1000 on, the initial residuals stayed the same to 9
    digits: Ux 2.61e-7, Uy 2.96e-5, Uz 3.64e-5, p 7.32e-6.
  - Fields written every 2500 iterations gave the same plane pressures,
    f·Re and profiles to every reported digit.
  - So the solution is steady and the residuals sit on a floor.  That is
    probably because the transverse velocities are near zero, but this
    was not investigated.
  - The plain O-H and H ducts of the same series converge in 180–250
    iterations.  Judge such runs by their measured quantities between
    written times, not by `converged`.
- **A Docker container outlives its client.**  Killing the `docker run`
  client's parent (e.g. a driver stopped by `timeout`) leaves the
  container running, and its output goes nowhere.  `foam()` names each
  container (`hexmesh-<pid>-<n>`), and stops it when the caller is
  interrupted, including SIGTERM.  `tests/io_formats/test_openfoam_runner.py`
  checks this.  *Verified* 2026-10-31.
- **Open MPI counts physical cores, not threads.**  `mpirun -np 6` in
  the v2406 image on this machine (4 cores, 8 threads) stops with "not
  enough slots".  Use `-np` ≤ cores (or `--oversubscribe`).  *Verified*
  2026-10-30.  `study.openfoam.run_solver` rejects `n_proc` above
  `physical_cores()` before running anything (task 0090).
- **`decomposePar -latestTime` decomposes only that time** (v2406 in
  Docker, 2026-11-03, task 0090).  A case whose `controlDict` has
  `startFrom startTime` (OpenFOAM's default) then fails in parallel:
  "cannot find file "…/processor0/0/p"".  The solver wants the start
  time, which wasn't decomposed.  `run_solver` decomposes the time the
  solver starts from (`start_time_option`: `-latestTime`, or `-time
  <t>`).
- **Serial and parallel agree to the written precision** (v2406 in
  Docker, 2026-11-03, task 0090): cavity tutorial, `icoFoam` to t = 0.5,
  `simple` slabs on 2 and 4 processes.  The largest differences from
  serial are 1e-6 in U (the last digit at `writePrecision 6`; |U|max =
  0.85) and 1–2e-5 in p.
- **Speed-up of `run_solver` on this machine** (v2406 in Docker, 4
  physical cores / 8 threads, nothing else running; 2026-11-03, task
  0090).  `validation/rect_duct/run.py --ratios 1 --levels 4 --meshes oh
  --np N`: the O-H a/b = 1, k = 4 level, 138 240 cells, `simpleFoam` to
  `residualControl`, `simple` slabs along the duct.

  | `--np` | solver time | iterations | per iteration | speed-up (solve) | speed-up (per iteration) | driver wall time |
  |-------:|------------:|-----------:|--------------:|-----------------:|-------------------------:|-----------------:|
  | 1 | 184.2 s | 494 | 0.373 s | 1 | 1 | 260 s |
  | 2 | 106.5 s | 581 | 0.183 s | 1.73 | 2.03 | 185 s |
  | 4 | 63.6 s | 476 | 0.134 s | 2.90 | 2.79 | 141 s |

  - The iteration count changes with the decomposition: round-off moves
    the step where `residualControl` trips.  The results don't: f·Re
    57.569252 at all three (4e-9 relative), u_c to 1.4e-12.
  - About 76 s of the driver's wall time is serial (meshing,
    `gmshToFoam`, `checkMesh`, post-processing): wall minus solver time
    is 75.8, 78.5 and 77.4 s.  So decomposing and reconstructing add
    1.6–2.7 s.
  - The driver comparison on the other cases, serial against 2
    processes (task 0090's Outcome): every reported quantity within
    3e-5 relative.

- **`gmshToFoam` reads first-order elements only** (v1912 native and
  v2406 Docker; design session, 2026-10-31).
  - **Evidence:** the smooth-bend example raised to order 2 with gmsh
    4.12.1 `setOrder(2)`, written as MSH 2.2:
    - Hex27 / Quad9 file: "Unhandled element 10" (Quad9) for every face
      element, then FATAL "No cells read … (hex=5, prism=6, pyramid=7,
      tet=4)";
    - Hex20 / Quad8 file (`Mesh.SecondOrderIncomplete`): "Unhandled
      element 16" (Quad8), then the same error.
  - **Expected:** finite volume uses straight-edged polyhedra.  Curved
    walls enter OpenFOAM only through node positions.  Export order 1
    for OpenFOAM; second-order meshes are for other solvers (decision
    0034).


- **`residualControl` on `U` never triggers when the exact transverse
  velocity is zero** (v2406 in Docker, `simpleFoam`, task 0071,
  2026-11-02; recorded by the design session from the task's Outcome).
  - Setup: fully developed duct flow with the exact profile as inlet and
    initial field.
  - On the O-H a/b = 2, k = 1 level, `Ux` and `p` settled (initial
    residuals 2.6e-7, 3.5e-5), but `Uy` and `Uz` stayed near 1e-3.  Their
    normalisation is by a field that is ~0 everywhere.
  - So `residualControl { U 1e-7; }` (any vector limit) ran to the
    20 000-iteration cap.
  - For cases whose exact solution has zero components, gate convergence
    on `p` and the axial component, or on the measured quantities
    between output times (as the heated-pipe driver does), not on `U`.

- **`purgeWrite` forgets the times of earlier solver runs** (v2406 in
  Docker, `simpleFoam`, task 0075, 2026-11-07).
  - Setup: a solve in chunks.  Each chunk is a separate `simpleFoam`
    run, with `startFrom latestTime`, `writeInterval 20`, `purgeWrite 1`
    and `endTime` raised by 20 per chunk.
  - After three chunks, all of `20/`, `40/` and `60/` were still there.
    `purgeWrite` counts only the times its own run wrote.
  - A driver that resumes in chunks must delete old times itself.  The
    helical-pipe driver keeps `0` and the latest (`_purge`).
  - The restart itself is clean: each chunk prints "Reading/calculating
    face flux field phi", reading the written `phi`, and the time
    continues (`Time = 21` after 20).

- **No non-orthogonal correction at a boundary patch, under any
  condition** (v2406 in Docker, source read in the image; task 0109,
  2026-11-09).
  - `basicFvGeometryScheme::nonOrthCorrectionVectors` sets the correction
    vectors of every non-coupled patch to zero.  Only coupled patches get
    them.
  - `fvPatch::delta()` is the normal part of C_f − C_n, so a
    `fixedValue` wall's snGrad is (T_b − T_c)/(n·d).  The cell centre's
    tangential offset is ignored, and the gradient error, about
    tan θ · ∂T/∂t, doesn't shrink with refinement.
  - No boundary condition can switch the correction on.  Measured
    effect: the MMS reducer's order falls from 1.27 to 0.95 as its median
    wall non-orthogonality rises from 3° to 15°
    (`validation/mms/RESULTS.md`).
- **`uniformFixedGradient` takes a patch expression with `normal()`**
  (v2406, task 0109, 2026-11-09).
  - Example: `uniformGradient { type expression; expression "normal() &
    vector(…)"; }`, which imposes an exact normal gradient.
  - With `".*"` and `".*_wall"` both in `boundaryField`, the later
    pattern wins for the wall: the solved time's `T` shows `body_wall` as
    `uniformFixedGradient`.
  - It restores the MMS reducer's order to 1.7–1.85 at every slope.

- **`interpolationSchemes` doesn't reach the `corrected` laplacian's
  non-orthogonal correction; `gradSchemes` does** (v2406 in Docker,
  `laplacianFoam`; task 0074, 2026-11-07).
  - Evidence: the MMS tee, transition and shelled tee with `default
    skewCorrected linear` give the baseline's L2 to 13 digits (tee k = 4:
    0.0025386356057860 vs …1351).  The edited `fvSchemes` was the one
    run.
  - Cause, in `src/finiteVolume/lnInclude/correctedSnGrad.C`: the
    correction interpolates the cell gradient with a hard-coded
    `linear<…>(mesh).dotInterpolate`.  Only the gradient comes from
    `gradSchemes`, as `grad(T)`.
  - So a skew-aware *gradient* (`pointCellsLeastSquares`) changes the
    result: in the same cases, the order in the fitting rose from about 1
    to 1.24–1.49.

- **A refined duct tap stalls `laplacianFoam`'s explicit non-orthogonal
  correction** (v2406 in Docker, `laplacianFoam`, steady, `Gauss linear
  corrected`, 10 correctors per step; task 0074, 2026-11-06; a stopgap
  note for users, design answer to Q2, 2026-11-07).
  - The meshes are the MMS duct taps (`validation/mms/`, rectangular and
    round branch on a 2R × R duct).  They pass `checkMesh`:
    non-orthogonality 62–64°, worst scaled Jacobian 0.42.
  - The correction contracts by about 0.92 per corrector at k = 2, and
    grows by 1.04 at k = 3, where the residual grows 1.43× per step.
  - **Tried, without effect beyond k = 2:**
    - `limited corrected 0.5`: worse at k = 1 (L2 0.0425 against 0.0351)
      and no convergence at k = 2;
    - a pseudo-transient (Euler, Δt 1e-3) at k = 2: the identical
      solution (L2 equal to 12 digits), and barely more damping.
  - **Stopgap:** solve a duct tap at k ≤ 2 of the MMS case's density,
    where the standard settings converge in a few steps.  Watch the
    initial residual across steps; a value that stops falling is this
    case, not a slow start.  Whether the tap's cell aspect is a fitting
    defect is task 0074's Q2.  Its measurement is in that task.

- **Twisted hexes pass `checkMesh -allGeometry`** (v2406 in Docker,
  2026-11-09, task 0062).  The case was a `Straight(twist=…)`, nang 8,
  nrad 3, 4 layers, at 10–30° roll per layer and layer lengths 0.25 R
  and R.
  - Every case: "Mesh OK", no failed checks, and `would_invert` 0 (so
    `-keepOrientation` changes nothing here).
  - Face flatness min/avg: 0.996/0.998 at 10° and 0.25 R; 0.989/0.996 at
    15°; 0.974/0.993 at 20°; 0.912/0.980 at 30° (0.978 at 30° and R).
    checkMesh flags faces below 0.8.
  - Its max non-orthogonality equals hexmesh's prediction
    (`section_quality.twist_quality`) to 0.02°: 62.78° at 30° and
    0.25 R.
  - `-allGeometry` needs `system/fvSchemes` and `system/fvSolution`
    (an empty `fvSolution` will do), which plain `checkMesh` doesn't.

- **`mpirun` refuses to run as root, which a Windows host's container
  is** (`opencfd/openfoam-default:2406`, Rancher Desktop 29.9.3-rd
  with moby, Windows 11, 2026-11-18, task 0173).
  - On Windows the Docker runner passes no `--user` (no `os.getuid`),
    so the container runs as root.
  - `mpirun -np 16 simpleFoam -parallel` then stops at once: "mpirun has
    detected an attempt to run as root … You can override this
    protection by … OMPI_ALLOW_RUN_AS_ROOT=1 … and
    OMPI_ALLOW_RUN_AS_ROOT_CONFIRM=1".
  - Serial commands (`gmshToFoam`, `checkMesh`, `decomposePar`) run as
    root without complaint, so only parallel solves fail.  Linux hosts
    pass `--user uid:gid` and never see it.
  - `docker_argv` now sets both variables whenever it passes no
    `--user`.  The container is a throwaway one, with only the case
    mounted.
  - Evidence: the volunteer run of `helical_pipe re3000_n24` at
    `--np 16` failed at the first `mpirun`.  After the change it runs,
    and `tests/io_formats/test_openfoam_runner.py -m openfoam` passes on Windows
    (including the `mpirun -np 2` solver test).

- **Parallel runs leave Linux symlinks that Windows can't open**
  (v2406 in Docker, Rancher Desktop on Windows 11, 2026-11-18, task
  0173).
  - After `mpirun … simpleFoam -parallel`, each
    `processorN/<time>/uniform` is a symlink to `../../<time>/uniform`.
  - On a Windows host's bind mount it lands as reparse tag `0xa000001d`
    (`IO_REPARSE_TAG_LX_SYMLINK`, a WSL symlink).  Windows Python
    neither follows it nor treats it as a link.
  - `shutil.rmtree(processorN)` fails with `[WinError 1920] The file
    cannot be accessed by the system`.  The helical run crashed at its
    second 50-step chunk.
  - Reconstructed time directories have no links.
  - `run_solver` now removes `processor*` inside the runner
    (`rm -rf processor*`, log `log.<solver>.clean`).  Host code must
    not walk or delete processor directories that a container wrote.

- **`ddtCorr` is a PIMPLE switch, on by default, and it moves a
  steady answer** (v2406 in Docker, 2026-11-22, task 0190).
  - pimpleFoam adds `fvc::ddtCorr` to the face flux only when
    `pimple.ddtCorr()` is true.  It is read from the `PIMPLE`
    dictionary, `ddtCorr` (`getOrDefault("ddtCorr", true)` in
    `pimpleControl.C`).  It is not an `fvSchemes` entry.
  - simpleFoam's `pEqn.H` never calls it, and `steadyStateDdtScheme`'s
    `fvcDdtPhiCorr` returns zero.  So SIMPLE and SIMPLEC have no
    ddtCorr to switch off.
  - Its effect on a converged steady state (`turbulent_bend`, level 1,
    59 200 cells; K the bend's loss coefficient):
    - pimpleFoam time-accurate (Co 1): 0.2201 on, 0.2127 off (−3.4 %);
    - pimpleFoam with `localEuler` (Co 5): 0.2257 on, 0.2225 off;
    - simpleFoam gives 0.2223 with SIMPLE and 0.2269 with SIMPLEC.
  - So ddtCorr doesn't explain the spread between the algorithms; with it
    off the spread is wider (0.2127-0.2269).  On a coarse mesh the face
    flux's momentum interpolation moves K by several percent.  Use one
    algorithm, with one ddtCorr setting, at every level of a study.

- **A restart from an adjustable-time-step write can miss its own time
  directory** (v2406 in Docker, 2026-11-22, task 0190).
  - pimpleFoam with `adjustTimeStep yes`, `writeControl timeStep` and
    `timePrecision 10` wrote the time `1.5065849792`: 11 significant
    digits, as OpenFOAM widens a name when it needs to.
  - Restarted with `startFrom latestTime` (after `decomposePar -force
    -latestTime`), it formats the time it read at `timePrecision` and
    looks for `processor*/1.506584979/p`, which doesn't exist:
    `FOAM FATAL ERROR: cannot find file ".../processor2/1.506584979/p"`.
  - Writes that land on a round `endTime` don't show it.
  - Fix: `timePrecision 17`.  A double then names itself exactly, and
    the name reads back the same.

- **Ubuntu's `openfoam` package puts its programs on PATH without a
  version in the environment** (apt `openfoam` 1912.200626-2build3,
  Ubuntu, 2026-11-29, task 0203).  *Verified* on the desktop:
  - `gmshToFoam`, `simpleFoam` and the rest are in `/usr/bin`, so the
    `path` runner is found first (`pick_runner`'s order: PATH, the
    native bashrc, Apptainer, Docker);
  - but `$WM_PROJECT_VERSION` is unset until
    `/usr/share/openfoam/etc/bashrc` is sourced, so the `path` runner
    reports no version, and `require_version("v2406")` fails at
    `prepare` with "runner 'path' has no OpenFOAM".  The `native` runner
    (that bashrc) reports `v1912`.
  - `python3 -m validation doctor` now asks the bashrc when `path` has no
    version, and says which OpenFOAM it found and why it isn't used.
    `run`, without `--runner`, falls back to Docker with the card's
    image when the found runner's version isn't the card's.  An
    explicit `--runner` or `HEXMESH_OPENFOAM` is never replaced.

### `postProcess -dict` loads no field unless told (v2406, 2026-12-03, task 0199)

`postProcess -time 0 -dict system/slice`, with a `surfaces` function
object sampling `(U p)` on a `cuttingPlane`, logs `Cannot find
registered field matching 2(U p)` as a warning, exits 0 and writes a
slice with points and polygons only.  With `-fields '(U p)'` the slice
carries both as cell data.  Evidence: the cavity tutorial in
`opencfd/openfoam-default:2406`, the `.vtp`'s DataArrays without and
with the option.  The tee's `write_slice` had no `-fields` until this
date; a slice it wrote before has no flow in it.  The writer's VTK is
XML PolyData, inline base64 with UInt64 headers, uncompressed
(`validation/tools/slices.py` reads it and keeps a zlib copy).

### `checkMesh`'s skewness counts boundary faces, and past 4 the mesh "fails" (v1912 and v2406, 2026-12-25, design session)

- **Interior faces:** with owner and neighbour centres C_o, C_n,
  d = C_n − C_o, face centre F and area vector S, the skewness vector
  is sv = (F − C_o) − [S·(F − C_o) / S·d] d: the face centre's distance
  from where the centre line crosses the face plane.  It is divided by
  the larger of 0.2 |d| and the largest extent of the face's points
  from F along sv.
- **Boundary faces:** with n = S/|S| and Cpf = F − C_o, sv is the part
  of Cpf along the face (Cpf − n (n·Cpf)), divided by the larger of
  0.4 |n·Cpf| and the face's extent along sv.  So a cell whose centre
  sits sideways from its wall face scores high.
- Face and cell centres as for non-orthogonality (task 0047's
  `primitiveMesh` construction, below).  The cell's estimated centre,
  the apex of its pyramids, is the mean of its **face centres**: with the
  vertex mean, the wye and the equal tee below give 4.37445 and 2.40836,
  off in the fourth digit (task 0275, 2026-12-26;
  `quality_hex.cell_centres`).
- **Past 4:** "\*\*\*Max skewness = 4.37494, 12 highly skew faces
  detected which may impair the quality of the results", then "Failed 1
  mesh checks."  Non-orthogonality up to 90° only warns.
- *Verified:* a Python reproduction (RESEARCH §7.21) matched `checkMesh`
  to the printed digits:
  - 4.37494 on a 40° shelled wye, all 12 faces on the boundary (the
    crotch's outer wall);
  - 2.40837 on an equal tee (interior faces).
  v1912 (Debian) and v2406 (Docker) printed the same numbers for the
  wye.

### `gmshToFoam` numbers two same-layout meshes alike (v2406, 2026-12-25, task 0266)

Two hexmesh variants with one topology key (decision 0025) convert to
the same cell and face order.  Each pair was converted as the study's
case stage converts them (`-keepOrientation`, the worst scaled Jacobian
being positive):

- a straight, a bend and a straight, with an insulating shell, the bend
  at 60° and at 90°;
- the same at 90°, the bend radius 0.30 m and 0.45 m;
- a tee with straights on its three ports, the branch length 0.15 m
  and 0.20 m, the run length 0.10 m and 0.12 m.

In every pair `constant/polyMesh/owner`, `neighbour`, `faces` and
`boundary` were identical after the header, and `points` differed.  So
one variant's fields can start another's case cell for cell
(`hexmesh.study.openfoam.warm_start`).  The warm start still checks
the four files each time, because the conversion flag must match too:
a variant converted without `-keepOrientation` may have flipped cells.

The warm-start run (simpleFoam, laminar 90° bend, 14 208 cells) was on
v1912 native, and its meshes compared alike there too.

## Gaps in hexmesh's OpenFOAM support

- **`hexmesh/io/writers/openfoam.py` (`write_openfoam_case`)** — noted
  2026-10-25:
  - It targets **multi-region CHT** cases (`chtMultiRegionFoam`,
    `regionProperties`, per-region `fvSchemes`/`fvSolution`).  There is
    no single-region path (e.g. `simpleFoam` for the Poiseuille case,
    task 0020).
  - Its module docstring still says it builds the case "from a Network's
    regions": `Network` is the legacy API deleted by decision 0004.
  - No test calls it.
  - It writes no `0/` boundary-condition files.  Wall patch types are
    now set by `apply_boundary_roles` (task 0023), which it doesn't
    call.
  Task 0020 records what a single-region case needs.  A follow-up task
  should come from that outcome.
  - **Removed** 2026-12-13 (decision 0068, task 0236 part A, release
    0.9.0): the module is gone.  Write the case as *Your first
    simulation* shows (`docs/guide/first-simulation.md`).

## A material in pieces: `splitMeshRegions -cellZones` names each piece (v2406, 2026-12-06, task 0218)

`splitMeshRegions -cellZones` splits by connected pieces, then matches
each piece to a cellZone.  A material whose cells fall into separate
pieces gets one region per piece, named `domain<N>` instead of after the
material.  An example is insulation stopped at a bare valve on both
sides.
- **Evidence:** the shipped PCF sample line (`pcf_line.pcf`, three sizes,
  `insulation=True`; 35,712 cells), `gmshToFoam -keepOrientation` then
  `splitMeshRegions -cellZones -overwrite`, OpenFOAM v2406 in Docker
  (`opencfd/openfoam-default:2406`).  This gives four regions: `fluid`,
  `steel`, `domain2` and `domain3` (`steel_to_domain2`,
  `steel_to_domain3`).  The `insulation` cellZone is one zone, but in two
  pieces.  The mesh's MSH version doesn't matter: the same from
  `write_openfoam`'s MSH 2.2 and `hexmesh build`'s MSH 4.1.
- **`splitMeshRegions -cellZonesOnly -overwrite`** gives one region per
  cellZone, whatever its pieces: `fluid`, `insulation`, `steel`
  (checked the same way).
- **Consequence for hexmesh:** `hexmesh.study.openfoam.convert(…,
  split_regions=True)` ran `-cellZones`, and
  `apply_boundary_roles_to_regions` looks regions up by material name,
  so an insulated line with a bare component got misnamed regions.
  **Fixed in task 0222** (2026-12-06): `convert` runs `-cellZonesOnly`,
  and the guide's solvers chapter shows it.  The test
  `test_a_material_in_pieces_keeps_its_name` (`-m openfoam`, v2406)
  converts the PCF sample and fails with `-cellZones`.  No validation
  case has a material in pieces, so none changes.

## EBRSM (elliptic-blending Reynolds stresses) in a periodic duct (v2406, 2026-12-08, task 0180)

- **Which versions have it:** `RASModel EBRSM` is in v2406
  (`opencfd/openfoam-default:2406`), with a plane-channel verification
  tutorial (`verificationAndValidation/turbulenceModels/planeChannel`).
  The native OpenFOAM on the development machine (v1912) answers
  "Unknown RASModel type EBRSM": it came in v2006.  A script that calls
  the stage functions without `set_runner(V2406)` runs native, so set
  the runner first.
- **The tutorial, unchanged** (EBRSM, 1-D channel, h = 1, Re_τ 395's
  U_b): 20 000 SIMPLE iterations give a pressure gradient of 0.958, Re_τ
  387 (−2 %).
- **The tutorial at Re_τ 180** (only ν changed, to the DNS channel's Re_b,h
  2800): pressure gradient 1.124, Re_τ 169 (Cf −12 %).
- **In a 3-D duct the tutorial's relaxation diverges:** AR 1, Re_b 2500,
  40 × 40 cells, wall cell y⁺ 0.5, cyclic ends with `meanVelocityForce`.
  With the tutorial's settings (SIMPLEC, relaxation U 0.7, ε/f 0.5,
  R 0.4), the driving gradient ran away after about 40 iterations,
  from uniform fields and after `setTurbulenceFields` alike, and also
  with plain SIMPLE and p relaxed 0.3.  Relaxing U 0.5, k/ε/f 0.3 and
  R 0.2 (p 0.3) converges (`validation/kth_duct/openfoam.py`).
- **No unique converged state in the duct.**  With that relaxation:
  - from `setTurbulenceFields` (uRef = U_b), k = 1 met `residualControl`
    in 10 948 iterations at a gradient of 0.248: Cf 43 % above the
    DNS's, U_c/U_b 1.18 (DNS 1.32);
  - from uniform fields (5 % intensity), k = 1 ran the 30 000 iterations
    without meeting it: Cf +5.8 %, but U_c/U_b 1.74 (near laminar),
    secondary peak 0.0194 (DNS 0.0195); the gradient still drifted 1e-5
    per 50 iterations;
  - from uniform fields, k = 2 (80 × 80, y⁺ 0.22, 4 processes, 1 h):
    Cf +32 %, U_c/U_b 1.49, secondary peak 0.0099, not converged either.
  - k-ω SST on the k = 1 mesh: Cf +3.6 %, U_c/U_b 1.33.
  So in this set-up EBRSM's answer depends on the start and the level,
  and no level converged from the uniform start.  Task 0180 asks design
  how set A goes on (Q1).

## interFoam: a rising Taylor bubble in a closed tube (v2406, 2026-12-10, task 0079)

- **Set-up** (`validation/taylor_bubble/openfoam.py`): v2406's
  `interFoam/laminar/damBreak` dictionaries; laminar; gravity along −z;
  every patch a no-slip wall (`fixedFluxPressure` for `p_rgh`), so
  `pRefCell 0`, `pRefValue 0`.  PIMPLE with `momentumPredictor no`, one
  outer and three pressure correctors.  α: MULES, `cAlpha 1`,
  `nAlphaCorr 2`, `nAlphaSubCycles 1`, `MULESCorr yes`.  p_rgh: GAMG.
  `maxCo` = `maxAlphaCo` = 0.2, `maxDeltaT` 1e-3.
- **No `setFields`:** the initial `alpha.liquid` is written by Python
  from the cell centres, which `hexmesh.study.openfoam.cell_geometry`
  computes as OpenFOAM does (from `constant/polyMesh`).  A cell is gas
  when its centre is inside the bubble (a cylinder with a hemispherical
  cap), so the interface starts one cell sharp.
- **The time step is set by the wall cells:** with a 0.2 mm radial wall
  cell, Δt falls from 0.45 ms to 0.12–0.15 ms (μ = 0.043) once the film
  runs down past the bubble's tail into the wake; μ = 0.200 ends at
  0.19–0.21 ms.  maxAlphaCo and maxCo bind together.
- **Cost at k = 1** (128 000 cells, 4 processes; `method simple`, four
  slabs along the tube's axis): 0.5–0.55 s per step; 0.6 s of physical
  time is 2 900–4 800 steps, 27–42 min.
- **Conservation:** the liquid volume drifts by under 4e-7 over a run.
- Nothing version-specific found: the damBreak dictionaries ran
  unchanged apart from the patches and the Courant limits.

## Open questions

Settled in task 0005 (2026-10-25): the MSH version (2.2 and 4.1 both
read), cellZones (yes, by material), internal surfaces (empty patch plus
faceZone; see Known quirks), and orientation (no `-keepOrientation`
needed).

- **AMI coupling** between a hexmesh pipe and a separately meshed region
  (decision 0003): untested.
