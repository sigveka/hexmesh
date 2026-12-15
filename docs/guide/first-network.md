# Your first network

A first network from the cross-section to the `.msh` file in one script, then what happens inside, and why hexmesh meshes in hexahedra only.  Read it after [Concepts](concepts.md).

<picture><source media="(prefers-color-scheme: dark)" srcset="../gallery/img/smooth_bend-dark.png"><img src="../gallery/img/smooth_bend.png" alt="The quick start&#x27;s elbow, meshed: a straight run, a 90 degree bend and a second straight run, all hexahedra, the fluid core blue inside an orange wall."></picture>

*What the quick start below makes (the gallery's `smooth_bend`).  The
ideas behind it, in pictures: [Concepts](concepts.md).*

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

A fixed pipeline, pictured in [Concepts](concepts.md#how-it-is-built);
the rules are in [the design](../../DESIGN.md).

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
| **Efficiency** | fewer cells for the same resolution along the flow: a hex can be long in the flow direction and fine across it |
| **Solvers** | boundary conditions and wall functions work directly |

The evidence, and when to use something else: [Why hexmesh?](../WHY.md).

---

**Next:** [Your first simulation](first-simulation.md) · [Building networks](networks.md) · [Back to the guide](../GUIDE.md)

Stuck? Ask in [Discussions](https://github.com/sigveka/hexmesh/discussions/categories/q-a); a network that won't mesh: [an issue](https://github.com/sigveka/hexmesh/issues/new/choose).
