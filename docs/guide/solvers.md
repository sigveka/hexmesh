# Into a solver

The physical groups hexmesh writes and how they are named, gaps between layers, the OpenFOAM writer and the other solvers' formats.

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

## Physical groups

<picture><source media="(prefers-color-scheme: dark)" srcset="../gallery/img/insulated_tee_patches-dark.png"><img src="../gallery/img/insulated_tee_patches.png" alt="The README&#x27;s insulated tee with its patch names: at each of its three open ends, inlet, main_end and branch_end, one patch per layer (fluid_inlet, steel_inlet, insulation_inlet and so on), and insulation_wall on the outside."></picture>

For a layer named `"fluid"`:

| Physical group | Content |
|---|---|
| `fluid` | all fluid volumes |
| `fluid_inlet` | the inlet face (`Assembly(..., inlet_name=...)`) |
| `fluid_outlet` | the only other open end, when there is just one |
| `fluid_<name>` | an open end named with `add(..., names=[...])`; unnamed extra ends are `fluid_port<N>` |
| `interface_fluid_pipe_wall` | conformal interface to the next layer (inner, then outer material) |
| `pipe_wall_wall` | outer wall, named after the layer that is outermost there |
| `insulation_end` | end faces of a layer that stops or starts inside a fitting |
| `pipe_wall_wall_<fitting>` | with `mesh(walls_by_fitting=True)`: the outer wall of one fitting, in place of `pipe_wall_wall` (likewise `insulation_end_<fitting>`). `<fitting>` is its `add(..., label=...)` or `<Type><index>` (`Bend3`) |

Every boundary face belongs to exactly one group. A closed loop has no
inlet or outlet groups.

### Insulation gaps

Outer layers can stop and start inside a `Straight` or `Bend`, e.g. at a
flange or a support.  `stack_changes` lists `(i, spec)` pairs: from axial
cell `i` on, the stack is `spec`.

```python
bare = PipeSpec(n_arc=4).core("fluid", radius=0.1, n_radial=3).shell("pipe_wall", dR=0.01, n_radial=2)
insulated = PipeSpec(n_arc=4).core("fluid", radius=0.1, n_radial=3) \
    .shell("pipe_wall", dR=0.01, n_radial=2).shell("insulation", dR=0.03, n_radial=2)

asm = Assembly(insulated)
asm.add(Straight(1.0, n_layers=10, stack_changes=((3, bare), (7, insulated))))
```

Cells 3–6 are bare.  Only outermost layers may stop or start, the
others keep everything (to change those, use a `Reducer`), and a change
sits inside the [fitting](glossary.md#fitting "One piece of a network: a Straight, Bend, Tee, Wye, Reducer …"), never at a [port](glossary.md#port "A fitting's inlet or one of its outlets").  The ending layer's annulus
becomes the `insulation_end` patch.  The rules in full:
[the API reference, *Layer termination*](../api/fittings.md#fittings).

### OpenFOAM

[Your first simulation](first-simulation.md) takes a mesh all the way
to a converged run, with every case file shown.

```python
asm.write_openfoam("pipe.msh")    # MSH 2.2 ASCII, for gmshToFoam
```

Writing the same assembly again (a `.msh` beside it, another `scale=`)
reuses the mesh; meshing it with another `dim` or `order` needs a new
`Session`.

```bash
gmshToFoam pipe.msh
splitMeshRegions -cellZonesOnly -overwrite   # multi-material (CHT) only
```

Each material becomes a cellZone, and after the split a [region](glossary.md#region "One material's cells as a mesh of its own, after splitMeshRegions")
with `mappedWall` [interfaces](glossary.md#material-interface "The face two touching materials share, conformal; a mappedWall pair after splitMeshRegions") to its neighbours.
- **Use `-cellZonesOnly`, not `-cellZones`.**  A material may be in
  pieces, such as insulation stopped either side of a bare valve.
  `-cellZones` then makes each piece its own region, named `domain2`,
  `domain3`… instead of after the material
  ([details](../integrations/openfoam.md#a-material-in-pieces-splitmeshregions--cellzones-names-each-piece-v2406-2026-12-06-task-0218)).
- **`write_openfoam` leaves the `interface_*` groups out** of the file by
  default: the split rebuilds every interface as a `mappedWall` pair
  itself.  `interfaces=True` keeps them as faceZones.

`gmshToFoam` writes every patch as type `patch`.  `write_openfoam` also
writes `pipe.roles.json`, the role of each group taken from the network
(wall, [open end](glossary.md#open-end "A port no fitting continues from: an inlet or outlet of the network"), interface, volume), and one call retypes the walls:

```python
from hexmesh.io.writers.openfoam_boundary import apply_boundary_roles_to_regions
apply_boundary_roles_to_regions("case", "pipe.roles.json")   # every region, or the unsplit mesh
```

Open ends stay `patch`, and the split's `mappedWall` interfaces are left
alone.  Verified with OpenFOAM v1912 and v2406; details in
[the OpenFOAM notes](../integrations/openfoam.md).

**`-keepOrientation` for junctions.**  `gmshToFoam`'s orientation test
(v1912 and v2406) can turn a valid, strongly warped hex inside out: it
happened to 6 hexes of a 90° wye.  `checkMesh` then fails.  When every
hex is right-handed, which a positive worst [scaled Jacobian](glossary.md#scaled-jacobian "A cell's worst corner, 1 for a right angle, 0 or less folded") shows, skip
the test:

```python
sj = asm.check_quality("scaled_jacobian").worst          # in the session, after meshing
from hexmesh.study import openfoam as of
of.would_invert("pipe.msh")      # how many hexes the test would flip; no gmsh needed
of.convert("case", "pipe.msh", keep_orientation=sj > 0)  # gmshToFoam -keepOrientation, then the roles
```

The validation cases all convert this way.
`convert(…, split_regions=True)` also runs the split, with
`-cellZonesOnly`.  `set_runner`, `convert`, `check_mesh`, `foam` and
`would_invert` are promised for 1.0
([the API reference](../api/study-runner.md#study-runner-hexmeshstudy)).  A non-positive
scaled Jacobian means the mesh itself has an inverted corner, which
neither choice fixes: the mesh needs changing.

**Buoyant and [CHT](glossary.md#cht "Conjugate heat transfer: heat solved through fluid and solids together") solvers need OpenFOAM v2406 or later.**
Every hexmesh mesh with an [O-H](glossary.md#o-h-face "The cross-section's layout: an O-grid ring round a Cartesian square") face is non-orthogonal at its
corners (20°–40°).

| | v1912 | v2406 |
|---|---|---|
| buoyant and compressible solvers (`buoyantSimpleFoam`, `chtMultiRegion*Foam`) | diverge on any non-orthogonal mesh, even the shipped `buoyantCavity` tutorial with its box sheared by 1° | run |
| incompressible solvers (`simpleFoam`, `pimpleFoam`) and solid conduction | work | work |

`hexmesh.study.openfoam` can run OpenFOAM in a container
(`set_runner("docker:opencfd/openfoam-default:2406")` or
`HEXMESH_OPENFOAM`).

**Fixed-value walls that aren't square to the grid are first order next to the wall.**
- **Why:** OpenFOAM's `fixedValue` boundary gradient has no
  non-orthogonal correction.  Wherever the wall faces are non-orthogonal
  (reducers, transitions, junctions; O-H corners), the error next to the
  wall converges at about first order, at any refinement.
- **Measured on a reducer:** an order of 1.7–1.8 with an exact wall
  flux, but 1.3 down to 0.95 with a fixed value, falling as the wall
  slopes more.
- **What helps:** gentler slopes.  Refinement alone lowers the error,
  but not its order.

*Background:* [task 0108](../tasks/0108-gmshtofoam-inversion-audit.md) · [research notes §7.14](../RESEARCH.md#714-manufactured-solutions-what-limits-the-order-at-fittings-task-0074)

### Second order

Second-order elements (`mesh(order=2)`, `write(…, order=2)`, `hexmesh build --order 2`) are verified with
FEniCSx on straights, bends
and tees, Hex27; not for wyes and equal tees (rejected), second-order
OpenFOAM output, or flow.

*Background:* [task 0077](../tasks/0077-validation-fenicsx-second-order.md) · [research notes §7.15](../RESEARCH.md)

### Other solvers (experimental)

`write()` hands the file name to gmsh, so its other writers follow the
extension:

```python
asm.write("pipe.unv")     # I-DEAS universal: code_saturne, and ANSYS-type tools
asm.write("pipe.su2")     # SU2
asm.write("pipe.cgns")    # CGNS, where gmsh has it (the pip wheel 4.15 does)
```

These formats are **experimental**.  Each is checked by an export
check:

| Format | In CI | Locally |
|---|---|---|
| `.unv` | a format test: parses the file, checks the group names, the hex cells and their count | code_saturne reads it and solves (`validation/exports/code_saturne/`) |
| `.su2` | the same | SU2 reads it and solves (`validation/exports/su2/`) |
| `.cgns` | the format test, only where gmsh is built with CGNS | — |
| `.msh` 2.2, `order=2` | a format test: Hex27 and Quad9, the group names and counts | Nek5000 reads it through `gmsh2nek` and solves at N = 3–9 (`validation/exports/nek/`) |

- **Not checked:** Fluent, STAR-CCM+ and other commercial tools (no
  licence here).
- SU2 has no cell zones, so a layered mesh's materials arrive as one
  volume.
- **Nek5000** takes the second-order mesh as gmsh MSH 2.2, Hex27, which
  its `gmsh2nek` turns into a `.re2`: in a `Session`,
  `gmsh.option.setNumber("Mesh.MshFileVersion", 2.2)`, then
  `asm.write("pipe.msh", order=2)`.  The curved edges reach Nek.  The
  steps and Nek's own quirks: `validation/exports/nek/README.md` and
  `docs/integrations/nek.md`.

**Fluent's `.msh` is not gmsh's.**  Fluent's own mesh files use the
same extension in a different format: a gmsh `.msh` does not open in
Fluent.  Give Fluent the `.unv` (or `.cgns`) instead.

*Background:* [decision 0057](../decisions/0057-two-kinds-validation-and-export-checks.md)

---

**Next:** [Reading plant data](plant-data.md) · [Back to the guide](../GUIDE.md)
