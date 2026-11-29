# Your first network

A first network from the cross-section to the `.msh` file in one script, then what happens inside, and why hexmesh meshes in hexahedra only.  Read it first.

Describe a network as a graph of fittings: straight runs, bends, elbows, miter
bends, reducers, duct transitions, spline pipes, tees, wyes and loop closures.
hexmesh places and checks it in pure Python, then builds a conformal
hexahedral mesh for OpenFOAM or any other finite-volume solver.

```
Straight → Bend → Straight → Tee → Straight
                              └──→ Elbow → Straight
```

All cells are hexahedra: no tetrahedra, no pyramids, no hanging nodes, and no
node merging. Neighbouring fittings share one face, so the mesh is conformal by
construction.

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

To find the fitting that holds the worst cell, group by fitting and use
a shape metric:

```python
report = asm.check_quality("scaled_jacobian", threshold=0.6, by="fitting")
print(report.worst_region.name)    # e.g. "#3 Tee"
```

To inspect a mesh, run `gmsh elbow.msh`. Use Tools → Clipping to see inside,
and Tools → Visibility to show individual patches.

### Without a Session: `to_mesh()`

A script that only builds and writes needs no `Session`.
`asm.to_mesh()` meshes a copy of the assembly and returns a `Mesh`: its
arrays, its quality, and `write` / `write_openfoam`.  The assembly stays
unmeshed, so the same one can be meshed again with other options.

```python
asm = Assembly(pipe, direction=[1, 0, 0], up=[0, 0, 1])
asm.add(Straight(0.5, n_layers=10))
asm.add(Bend(radius=0.3, angle=90, n_layers=12))
asm.add(Straight(0.5, n_layers=10))

with asm.to_mesh() as mesh:            # no Session
    print(mesh.cell_count, mesh.check_quality().ok)
    mesh.write("elbow.msh")
    corners = mesh.nodes[mesh.cells["hex8"]]      # (cells, 8, 3)
with asm.to_mesh(order=2) as mesh:     # the same assembly, second order
    mesh.write("elbow_o2.msh")
```

`asm.write("elbow.msh")` outside a `Session` does the same in one call.
`mesh()`, `check_quality()` and the pipeline steps still need a
`Session`.

gmsh isn't thread-safe, so neither is `to_mesh`.  To mesh many
assemblies at once, use processes, one build per worker; a `Mesh` stays
in its process, so return what it wrote, or its arrays:

```python
from concurrent.futures import ProcessPoolExecutor

def mesh_one(radius):
    asm = Assembly(pipe, direction=[1, 0, 0], up=[0, 0, 1])
    asm.add(Bend(radius=radius, angle=90, n_layers=12))
    with asm.to_mesh() as mesh:
        mesh.write(f"bend_{radius}.msh")
        return radius, mesh.cell_count, mesh.check_quality("scaled_jacobian").ok

if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=4) as pool:
        for radius, cells, ok in pool.map(mesh_one, [0.15, 0.2, 0.3]):
            print(radius, cells, ok)
```

For many variants with a manifest, `hexmesh.study` ([Running studies](studies.md)) does this
for you.

## How it works

hexmesh follows a fixed pipeline. The full rules are in [DESIGN.md](../../DESIGN.md).

| Step | What | GMSH? |
|---|---|---|
| Intent | `add()` / `close()` record fittings and the interfaces between them | no |
| Place | each fitting computes its outlet frames from its inlet frame | no |
| Validate | port types, fitting geometry, cell budget | no |
| Faces | every interface face is built exactly once | yes |
| Fill | each fitting fills hex blocks between its existing port faces, in any order | yes |
| Groups | physical groups derived from the graph | yes |
| Mesh | transfinite meshing; nothing is merged | yes |

Accuracy comes from placing nodes on exact curves, not from OCC surfaces:
- bends, miter bends, reducers and spline pipes place one station per
  axial layer, so every wall node lies on an exact station curve;
- miter cuts are the exact ellipse where the two pipes meet;
- tee and wye wall nodes are projected onto the analytic wall after
  surface meshing ([decision 0029](../decisions/0029-wall-exactness-by-node-projection.md)).
  The OCC surfaces underneath stay approximate, and the faces between
  the nodes are chords: about 1 % of the radius at the wye's crotch
  crease at `n_arc` 8 ([task 0051](../tasks/0051-exact-junction-walls.md));
- the one known exception: a multi-layer `Straight`'s interior wall
  nodes lie on a filled surface, up to 0.7 % of the radius off (an open
  follow-up, [task 0012](../tasks/0012-miter-bend-and-elbow.md#outcome)).

**What hexmesh changes in gmsh's mesh.**  gmsh creates every element
and places every node.  hexmesh then moves wall nodes at junctions onto
the exact pipe walls (at `order=2` it also places the high-order wall
nodes there, and a bend's on its arcs), and reports each move.  After
`mesh()`, `asm.corrections`, the quality report
(`print(asm.check_quality())`) and the `hexmesh build` result list, per
fitting, how many nodes moved and the largest move (in metres, wall
radii and cell edge lengths), or "none":

| Fitting | Typical moves |
|---|---|
| straight; bend at first order | none |
| bend at `order=2` | its high-order nodes onto the arcs: up to 3 % of the radius (90° bend of radius 3 R, 6 cells along it) |
| tee | wall nodes by a small fraction of a cell |
| wye | the crotch by a few cells' worth |

A move of more than one wall radius also warns
([decision 0046](../decisions/0046-gmsh-meshes-hexmesh-corrects.md)).

**Second order** (`mesh(order=2)`, `write(…, order=2)`) is verified with
FEniCSx (task 0077, [RESEARCH §7.15](../RESEARCH.md)) on straights, bends
and tees, Hex27; not for wyes and equal tees (rejected), second-order
OpenFOAM output, or flow.

## Why structured hex?

- **Accuracy.** Cells aligned with the flow reduce numerical diffusion compared
  with tetrahedral meshes.
- **Efficiency.** For the same axial resolution you need roughly 5–10× fewer
  cells.
- **Solver compatibility.** Boundary conditions and wall functions work
  directly on pure-hex meshes.

---

**Next:** [Building networks](networks.md) · [Back to the guide](../GUIDE.md)
