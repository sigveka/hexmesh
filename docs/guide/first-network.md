# Your first network

A first network from the cross-section to the `.msh` file in one script, then what happens inside, and why hexmesh meshes in hexahedra only.  Read it first.

```mermaid
flowchart LR
  accTitle: The README's insulated tee as a graph
  accDescr: Five fittings joined at interfaces. The open end inlet feeds a Straight, then the Tee. The Tee's run goes on through a Straight to the open end main_end; its branch through a Bend and a Straight to the open end branch_end. Each open end becomes a patch per layer, such as fluid_main_end.
  inlet((inlet)) --- s0[Straight]
  s0 ---|interface| tee[Tee]
  tee ---|run| s2[Straight]
  s2 --- main((main_end))
  tee ---|branch| bend[Bend]
  bend ---|interface| s4[Straight]
  s4 --- branch((branch_end))
```

- **A network is a graph of [fittings](glossary.md#fitting "One piece of a network: a Straight, Bend, Tee, Wye, Reducer …"):** straights, bends, elbows, miter
  bends, reducers, duct transitions, spline pipes, tees, wyes, loop
  closures.
- **hexmesh places and checks it in pure Python,** then meshes it in
  hexahedra only.  Neighbouring fittings share one face, so the mesh is
  [conformal](glossary.md#conformal "Neighbouring cells share whole faces and nodes") by construction.

## Quick start

```python
from hexmesh import Assembly, Bend, PipeSpec, Session, Straight

# 1. Cross-section: fluid core + pipe wall
pipe = (
    PipeSpec(n_arc=6)
    .core("fluid", radius=0.1, n_radial=5)
    .shell("pipe_wall", dR=0.01, n_radial=2)
)

# 2. Assembly: inlet at the origin, flowing along +x
with Session("elbow"):
    asm = Assembly(pipe, direction=[1, 0, 0], up=[0, 0, 1])
    asm.add(Straight(0.5, n_layers=10))
    asm.add(Bend(radius=0.3, angle=90, n_layers=12))
    asm.add(Straight(0.5, n_layers=10))

    asm.validate()                 # pure Python: raises before any geometry is built
    print(asm.cell_count())        # 6528, exact, before meshing
    asm.write("elbow.msh")         # build faces, fill, groups, mesh, write
    print(asm.check_quality())     # per-material minSICN report
```

Which fitting holds the worst cell: [How hexmesh meshes](sections.md#how-hexmesh-meshes).

### Without a Session: `to_mesh()`

A script that only builds and writes needs no `Session`.  `to_mesh()`
meshes a copy and returns a `Mesh` (its arrays, its quality, `write`);
the assembly stays unmeshed, to mesh again with other options.

```python
asm = Assembly(pipe, direction=[1, 0, 0], up=[0, 0, 1])
asm.add(Straight(0.5, n_layers=10))
asm.add(Bend(radius=0.3, angle=90, n_layers=12))
asm.add(Straight(0.5, n_layers=10))

with asm.to_mesh() as mesh:            # no Session
    print(mesh.cell_count, mesh.check_quality().ok)
    mesh.write("elbow.msh")
    corners = mesh.nodes[mesh.cells["hex8"]]      # (cells, 8, 3)
```

- `asm.write("elbow.msh")` outside a `Session` does the same in one call.
- Many assemblies at once, in processes: [Running studies](studies.md#many-assemblies-at-once-by-hand).

## How it works

A fixed pipeline; the rules are in [DESIGN.md](../../DESIGN.md).

```mermaid
flowchart LR
  accTitle: hexmesh's pipeline
  accDescr: Seven steps in a fixed order. Intent, Place and Validate run in pure Python, with no geometry. Faces, Fill, Groups and Mesh run in gmsh: every interface face is built once, each fitting fills between its faces, the physical groups come from the graph, and transfinite meshing merges nothing.
  subgraph py [pure Python]
    direction LR
    intent[Intent] --> place[Place] --> validate[Validate]
  end
  subgraph g [gmsh]
    direction LR
    faces[Faces] --> fill[Fill] --> groups[Groups] --> mesh[Mesh]
  end
  validate --> faces
```

| Step | What | GMSH? |
|---|---|---|
| Intent | `add()` / `close()` record fittings and the interfaces between them | no |
| Place | each fitting computes its outlet frames from its inlet frame | no |
| Validate | port types, fitting geometry, cell budget | no |
| Faces | every interface face is built exactly once | yes |
| Fill | each fitting fills hex blocks between its existing port faces, in any order | yes |
| Groups | physical groups derived from the graph | yes |
| Mesh | transfinite meshing; nothing is merged | yes |

<a id="what-hexmesh-changes-in-gmshs-mesh"></a><a id="second-order"></a>
More: [How hexmesh meshes](sections.md#how-hexmesh-meshes) (where the
wall nodes come from, and what hexmesh changes in gmsh's mesh), and
[second order](solvers.md#second-order).

## Look at it

| Tool | How |
|---|---|
| gmsh | `gmsh elbow.msh`; Tools → Clipping to see inside, Tools → Visibility for single patches |
| ParaView | the OpenFOAM case, once converted ([Your first simulation](first-simulation.md)) |

## Why structured hex?

| | Structured hex, against tetrahedra |
|---|---|
| **Accuracy** | cells aligned with the flow: less numerical diffusion |
| **Efficiency** | roughly 5–10× fewer cells for the same axial resolution |
| **Solvers** | boundary conditions and wall functions work directly |

---

**Next:** [Your first simulation](first-simulation.md) · [Building networks](networks.md) · [Back to the guide](../GUIDE.md)
