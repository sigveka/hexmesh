# Your first simulation

From the quick start's elbow to a converged OpenFOAM run and a picture in ParaView: the mesh, the seven case files in full, the run, and how to tell it worked.

The flow is water through the elbow at Re = 1000: laminar, steady, solved
with `simpleFoam`.  It is small (4992 cells) and converges in seconds, so
every step is quick to repeat.

<picture><source media="(prefers-color-scheme: dark)" srcset="../gallery/img/first_simulation_result-dark.png"><img src="../gallery/img/first_simulation_result.png" alt="The result: the speed on the plane the elbow turns in, from slow (dark) to fast (yellow).  The flow enters uniform at the left; past the bend the fastest fluid sits towards the outer wall and stays there up the outlet straight."></picture>

*Where this page ends: the converged speed, drawn from a run of the page's
own steps by `docs/gallery/guide_figures.py`.*

**What you need:**
- hexmesh, installed as in [Installation](install.md);
- OpenFOAM, either installed or in Docker.  hexmesh runs its commands
  for you, in Docker with `docker pull opencfd/openfoam-default:2406`
  (about 1.5 GB of disk on its first pull; 1.52 GB measured 2026-12-14).
  Any OpenFOAM version runs this case; buoyant and conjugate heat
  transfer solvers need v2406 or later ([solvers](solvers.md#openfoam));
- [ParaView](https://www.paraview.org/download/) to look at the result.

Work in an empty folder.  The steps write `elbow.msh` and the case
folder `elbow/` there.

## 1. Mesh the elbow's fluid

The quick start's elbow, fluid only: a pipe 0.2 m across, 0.5 m
straight, a 90° bend of radius 0.3 m, 0.5 m straight.

```python
from hexmesh import Assembly, Bend, PipeSpec, Session, Straight

pipe = PipeSpec(n_arc=6).core("fluid", radius=0.1, n_radial=5)

with Session("elbow"):
    asm = Assembly(pipe, direction=[1, 0, 0], up=[0, 0, 1])
    asm.add(Straight(0.5, n_layers=10))
    asm.add(Bend(radius=0.3, angle=90, n_layers=12))
    asm.add(Straight(0.5, n_layers=10))
    print(asm.cell_count())                            # 4992
    asm.write_openfoam("elbow.msh")                    # and elbow.roles.json
    print(asm.check_quality("scaled_jacobian").worst)  # 0.79: every hex right-handed
```

The flow enters along +x at the origin and leaves upwards (+z) at
x = 0.8 m.  `write_openfoam` names the boundary groups by their role:
`fluid_inlet` (the first [open end](glossary.md#open-end "A port no fitting continues from: an inlet or outlet of the network")), `fluid_outlet` (the last) and
`fluid_wall`.  The case files below use these names.

## 2. The case files

An OpenFOAM case is a folder with three subfolders: `0/` (the fields at
the start, and their boundary values), `constant/` (the mesh and the
fluid's properties) and `system/` (time stepping, schemes and solvers).
Create these seven files under `elbow/`, as shown.  They are the whole
case; the mesh is added in step 3.

**Or copy them:** the same seven files are in the repository, in
[`docs/guide/first-simulation/elbow/`](https://github.com/sigveka/hexmesh/tree/main/docs/guide/first-simulation/elbow).
In your empty folder, this fetches them:

```bash
for f in system/controlDict system/fvSchemes system/fvSolution \
         constant/transportProperties constant/turbulenceProperties 0/U 0/p; do
  curl -fsSL --create-dirs -o "elbow/$f" \
    "https://raw.githubusercontent.com/sigveka/hexmesh/main/docs/guide/first-simulation/elbow/$f"
done
```

From a clone of the repository: `cp -r docs/guide/first-simulation/elbow .`
in place of the loop.

**`elbow/system/controlDict`**: run `simpleFoam` for at most 2000
iterations.  It stops earlier, once converged (see `fvSolution`).

```cpp
FoamFile { version 2.0; format ascii; class dictionary; object controlDict; }

application     simpleFoam;
startFrom       startTime;
startTime       0;
stopAt          endTime;
endTime         2000;
deltaT          1;
writeControl    timeStep;
writeInterval   2000;
```

**`elbow/system/fvSchemes`**: steady, second order; `linearUpwind` for
the convection of U.  `Gauss linear` gradients suit the elbow; for a
mesh with tees, miters or wyes, see
[Junction cells want a least-squares gradient](what-to-watch.md#junction-cells-want-a-least-squares-gradient).

```cpp
FoamFile { version 2.0; format ascii; class dictionary; object fvSchemes; }

ddtSchemes      { default steadyState; }
gradSchemes     { default Gauss linear; }
divSchemes
{
    default         none;
    div(phi,U)      bounded Gauss linearUpwind grad(U);
    div((nuEff*dev2(T(grad(U))))) Gauss linear;
}
laplacianSchemes { default Gauss linear corrected; }
interpolationSchemes { default linear; }
snGradSchemes   { default corrected; }
```

**`elbow/system/fvSolution`**: the linear solvers, and the SIMPLE
algorithm with under-relaxation.  `residualControl` ends the run when
the pressure and velocity residuals fall below these values.

```cpp
FoamFile { version 2.0; format ascii; class dictionary; object fvSolution; }

solvers
{
    p { solver GAMG; smoother GaussSeidel; tolerance 1e-7; relTol 0.05; }
    U { solver smoothSolver; smoother symGaussSeidel; tolerance 1e-8; relTol 0.1; }
}
SIMPLE
{
    nNonOrthogonalCorrectors 0;
    residualControl { p 1e-5; U 1e-6; }
}
relaxationFactors
{
    fields    { p 0.3; }
    equations { U 0.7; }
}
```

**`elbow/constant/transportProperties`**: water's kinematic viscosity,
in m²/s.

```cpp
FoamFile { version 2.0; format ascii; class dictionary; object transportProperties; }

transportModel  Newtonian;
nu              1e-06;
```

**`elbow/constant/turbulenceProperties`**: laminar, no turbulence model.

```cpp
FoamFile { version 2.0; format ascii; class dictionary; object turbulenceProperties; }

simulationType  laminar;
```

**`elbow/0/U`**: velocity.  A uniform 0.005 m/s along +x at the inlet,
so Re = U D / ν = 0.005 × 0.2 / 10⁻⁶ = 1000; the outlet takes what
arrives; no slip at the wall.

```cpp
FoamFile { version 2.0; format ascii; class volVectorField; object U; }

dimensions      [0 1 -1 0 0 0 0];
internalField   uniform (0 0 0);
boundaryField
{
    fluid_inlet  { type fixedValue; value uniform (0.005 0 0); }
    fluid_outlet { type zeroGradient; }
    fluid_wall   { type noSlip; }
}
```

**`elbow/0/p`**: pressure, divided by the density (simpleFoam's
kinematic pressure, m²/s²); zero at the outlet.

```cpp
FoamFile { version 2.0; format ascii; class volScalarField; object p; }

dimensions      [0 2 -2 0 0 0 0];
internalField   uniform 0;
boundaryField
{
    fluid_inlet  { type zeroGradient; }
    fluid_outlet { type fixedValue; value uniform 0; }
    fluid_wall   { type zeroGradient; }
}
```

## 3. Convert the mesh and run

```mermaid
flowchart LR
  accTitle: From an assembly to a simulation
  accDescr: write_openfoam writes the mesh as MSH 2.2 and its roles file. gmshToFoam converts the mesh into the case. For several materials, splitMeshRegions -cellZonesOnly splits it into one region per material. The roles retype the walls. Then the solver runs, and ParaView shows the result.
  asm[Assembly] -->|write_openfoam| msh[.msh + .roles.json]
  msh --> g2f[gmshToFoam]
  g2f -->|several materials| split[splitMeshRegions -cellZonesOnly]
  g2f --> roles[walls retyped from the roles]
  split --> roles
  roles --> solver[solver]
  solver --> pv[ParaView]
```

`hexmesh.study.openfoam` runs OpenFOAM's commands for you: in Docker, or
from an installed OpenFOAM with `set_runner("native")` (details in
[the API reference, *OpenFOAM helpers*](../api/study-runner.md#study-runner-hexmeshstudy)).

```python
from hexmesh.study import openfoam as of

of.set_runner("docker:opencfd/openfoam-default:2406")
of.convert("elbow", "elbow.msh", keep_orientation=True)  # gmshToFoam, then the wall's type
print(of.check_mesh("elbow")["mesh_ok"])                 # True: checkMesh says "Mesh OK."
log = of.foam("simpleFoam", "elbow", log="log.simpleFoam")
print([line for line in log.splitlines() if "converged in" in line])
```

`convert` runs `gmshToFoam` and then sets `fluid_wall`'s type to `wall`
from `elbow.roles.json` (`gmshToFoam` makes every patch a plain
`patch`).  `keep_orientation=True` is right because the worst scaled
Jacobian is positive ([solvers](solvers.md#openfoam)).

With OpenFOAM installed, the same steps by hand are
`gmshToFoam -keepOrientation elbow.msh -case elbow`, then the wall type
(`changeDictionary`, or edit `elbow/constant/polyMesh/boundary`), then
`checkMesh -case elbow` and `simpleFoam -case elbow`.

**What a converged run looks like.**
- The last line printed is `SIMPLE solution converged in 95 iterations`:
  every residual fell below `residualControl`'s value.  The run stopped
  and wrote its fields to `elbow/95/`.
- The residuals are in `elbow/log.simpleFoam`, on each iteration's
  `Solving for Ux`, `Uy`, `Uz` and `p` lines (`Initial residual`).
- A run that reaches `endTime` (2000) without that line hasn't
  converged: look at those residuals, and at
  [what to watch](what-to-watch.md).

## 4. Look at the result

```bash
touch elbow/elbow.foam          # an empty file ParaView opens the case by
paraview elbow/elbow.foam
```

In ParaView:
1. Apply, then pick the last time (95) in the toolbar.
2. Filters → Slice, normal (0, 1, 0): the plane the elbow turns in.
3. Colour by `U` (Magnitude).

Past the bend the fastest fluid sits towards the outside, and it stays
there along the whole outlet straight: the bend's secondary flow carries
it outwards.  Colour by `p` to see
the pressure fall from inlet to outlet, highest on the bend's outer
wall.  `paraFoam -case elbow` opens the same case with an installed
OpenFOAM.

## Several materials: conjugate heat transfer

A mesh with walls and insulation, such as the README's insulated tee,
has one cellZone per material.  `convert(…, split_regions=True)` splits
it into [regions](glossary.md#region "One material's cells as a mesh of its own, after splitMeshRegions") (`fluid`, `steel`, `insulation`) with coupled [interfaces](glossary.md#material-interface "The face two touching materials share, conformal; a mappedWall pair after splitMeshRegions"),
and retypes each region's walls.  `chtMultiRegionFoam` (v2406 or later)
then needs per region:
- the fields in `0/<region>/`;
- the properties in `constant/<region>/`;
- schemes and solvers in `system/<region>/`;
- and `constant/regionProperties` naming the fluid and solid regions.

The [heated pipe validation case](../../validation/heated_pipe/README.md)
is a complete worked example: its `openfoam.py` writes every file, for a
fluid in a two-layer wall.

## Next

[What to watch](what-to-watch.md) before a validation-grade run: wall
functions, y⁺ and grading.  [Solvers](solvers.md) for other solvers'
formats.

---

**Next:** [Building networks](networks.md) · [Parameter studies](studies.md) · [Back to the guide](../GUIDE.md)

Stuck? Ask in [Discussions](https://github.com/sigveka/hexmesh/discussions/categories/q-a); a network that won't mesh: [an issue](https://github.com/sigveka/hexmesh/issues/new/choose).
