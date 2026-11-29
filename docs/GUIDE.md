# hexmesh user guide

The full guide: every fitting, the cross-section API, physical groups,
OpenFOAM output, studies and readers.  The project overview is the
[README](../README.md).

Structured all-hex meshes for CFD pipe networks, built on [GMSH](https://gmsh.info/).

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

---

## Why structured hex?

- **Accuracy.** Cells aligned with the flow reduce numerical diffusion compared
  with tetrahedral meshes.
- **Efficiency.** For the same axial resolution you need roughly 5–10× fewer
  cells.
- **Solver compatibility.** Boundary conditions and wall functions work
  directly on pure-hex meshes.

---

## Installation

```bash
pip install -e .                  # from a checkout; brings gmsh, numpy, scipy
pip install -e ".[dev]"           # + pytest, for the test suite
pip install -e ".[bathymetry]"    # + rasterio, xarray, fiona, shapely: GeoTIFF / NetCDF
                                  #   surfaces and shapefile / GeoPackage routes
pip install -e ".[gallery]"       # + vtk, Pillow, jsonschema: docs/gallery/build.py
pip install hexmesh               # once it is on PyPI (not yet)
```

Python ≥ 3.11.  Tested with gmsh 4.12.1, the reference the gallery and
the validation cases were made with, and with the gmsh a clean install
from PyPI gets (4.15.2 on 2026-11-11); CI runs both (task 0145).  The
two ship different OpenCASCADE versions (7.6.3, 7.8.1).  Tee, lateral
and wye meshes agree between them to about 1e-4 of the network's size;
duct taps differ by up to 0.8 % of it.  The quality checks hold on
both.  An existing gmsh installation (e.g. from
your system's package manager) is used as is.  `hexmesh.__version__`
gives the version; `hexmesh doctor` checks the installation, and
`hexmesh study` runs studies (`python3 -m hexmesh.study` in a checkout
that isn't installed).

---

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

For many variants with a manifest, `hexmesh.study` (below) does this
for you.

---

## The `hexmesh` command

Installing hexmesh gives you the `hexmesh` command
(`python3 -m hexmesh.agent.cli` in a checkout that isn't installed).
With no arguments it says what it does and what to try first.  A
network is a saved description (`Assembly.save`, `.json`), a PCF file
with `--spec`, or `example`, the small network shipped in the package:

```bash
hexmesh estimate example                 # the exact cell count, per fitting
hexmesh preview example --out view.png   # a drawing (needs matplotlib)
hexmesh check net.json                   # errors and warnings, each with its fix
hexmesh describe net.json                # fittings, open ends, junctions, size
hexmesh advise net.json --inputs inputs.json --out table.json
hexmesh apply net.json --table table.json --out net-resolved.json
hexmesh build net.json --out mesh.msh    # the only command that runs gmsh
hexmesh doctor                           # Python, gmsh, the extras, temp space
hexmesh study run study.json             # a parameter study (below)
```

Each prints Markdown: tables and lists that read in a terminal and
paste into an editor, an issue or an email as they are; `> out.md`
writes a clean file.  Colour appears only on a terminal, and never with
`NO_COLOR` set.  Progress and errors go to stderr.  Each command ends
with a **Next:** block, the commands that follow from its result.  An
error says what went wrong and how to fix it; `--debug` adds the
traceback.  `hexmesh <command> --help` gives a command's arguments and
examples.

For scripts and agents, `--json` (or `HEXMESH_OUTPUT=json` for a whole
session) prints one JSON envelope instead, `{command, ok, result,
version}`; `hexmesh manifest` describes every command's result.
`hexmesh validate` is the old name of `check`, and `hexmesh-study` of
`hexmesh study`; both keep working.  The commands, their results and
exit codes are listed in [API.md](../API.md#resolution-advice-hexmeshagentadvise-apply-and-the-hexmesh-cli).

The validation cases aren't part of the command: in a checkout, see
`python3 -m validation`.

---

## How it works

hexmesh follows a fixed pipeline. The full rules are in [DESIGN.md](../DESIGN.md).

| Step | What | GMSH? |
|---|---|---|
| Intent | `add()` / `close()` record fittings and the interfaces between them | no |
| Place | each fitting computes its outlet frames from its inlet frame | no |
| Validate | port types, fitting geometry, cell budget | no |
| Faces | every interface face is built exactly once | yes |
| Fill | each fitting fills hex blocks between its existing port faces, in any order | yes |
| Groups | physical groups derived from the graph | yes |
| Mesh | transfinite meshing; nothing is merged | yes |

Accuracy comes from placing nodes on exact curves, not from OCC surfaces.
Bends, miter bends, reducers and spline pipes place one station per axial layer,
so every wall node lies on an exact station curve. Miter cuts are the exact
ellipse where the two pipes meet. Tee and wye wall nodes are projected onto
the analytic wall after surface meshing
([decision 0029](decisions/0029-wall-exactness-by-node-projection.md));
the OCC surfaces underneath stay approximate, and the faces between the nodes
are chords: at the wye's crotch crease about 1 % of the radius at `n_arc` 8
([task 0051](tasks/0051-exact-junction-walls.md)). There is one known
exception: the interior wall nodes of a multi-layer `Straight` lie on a filled
surface, up to 0.7 % of the radius off. This is an open follow-up
([task 0012](tasks/0012-miter-bend-and-elbow.md#outcome)).

**What hexmesh changes in gmsh's mesh.**  gmsh meshes: it creates every
element and places every node first.  hexmesh then moves wall nodes at
junctions onto the exact pipe walls (and, at `order=2`, places the
high-order wall nodes there and a bend's high-order nodes on its arcs),
and reports each move.  After `mesh()`, `asm.corrections`, the quality
report (`print(asm.check_quality())`) and the `hexmesh build` result
list, for every fitting, how many nodes were moved and the largest move,
in metres, in wall radii and in cell edge lengths, or "none".  A
straight says "none", and so does a bend at first order; a bend at
`order=2` places its high-order nodes on the arcs (up to 3 % of the
radius in a 90° bend of radius 3 R with 6 cells along it); a tee
typically moves its wall nodes by a small fraction of a cell; a wye's
crotch by a few cells' worth.  A move of more than one wall radius also
warns ([decision 0046](decisions/0046-gmsh-meshes-hexmesh-corrects.md)).

**Second order** (`mesh(order=2)`, `write(…, order=2)`) is verified with
FEniCSx (task 0077, [RESEARCH §7.15](RESEARCH.md)) on straights, bends
and tees, Hex27; not for wyes and equal tees (rejected), second-order
OpenFOAM output, or flow.

---

## Fittings

| Fitting | Use |
|---|---|
| `Straight(length, n_layers, axial_grading=1, stack_changes=())` | Straight run. `stack_changes` ends or starts outer layers inside it (see *Insulation gaps*) |
| `Bend(radius, angle, n_layers, roll=0, axial_grading=1, stack_changes=(), toward=None)` | Circular-arc bend. `roll` (degrees) turns the bend plane about the pipe axis; 0 bends toward `up`. Or `toward=(x, y, z)`: the absolute direction to turn toward |
| `Elbow(angle=90, schedule="long", n_layers=8, roll=0, axial_grading=1, toward=None)` | Butt-weld elbow: a `Bend` with radius 1.5 D (`"long"`) or 1 D (`"short"`), D = outer diameter |
| `MiterBend(radius, angle, n_cuts=1, n_layers=2, roll=0, toward=None)` | Segmented bend of straight pieces. Same ports as `Bend(radius, angle)`; each cut turns ≤ 90° |
| `Reducer(outlet, length, n_layers, axial_grading=1)` | Concentric cone to another radius (reducer or expander). Radii and radial grading (`radial_grading`, `first_cell`) may change; `n_arc`, `n_radial` and the layer stack may not |
| `Transition(outlet, length, n_layers, axial_grading=1)` | Circle ↔ rectangle, or rectangle ↔ rectangle, in every layer; equal counts per side |
| `Switch(length, n_layers=None, outlet=None)` | A duct's O-H section ↔ its H (Cartesian) section, either way; the rectangle stays |
| `SplinePipe(points, n_layers, end_tangent=None, axial_grading=1)` | Pipe along a cubic spline; `points[0]` is the inlet position |
| `Tee(run_length, branch_length, branch_radius, n_run=3, n_branch=3, n_turn=2, roll=0, toward=None)` | Perpendicular side-branch tee, block layout; returns `(main, branch)`. The branch points along `up`, rolled by a multiple of 90°, or `toward` a direction |
| `Wye(angle, run_length, branch_length, n_run=None, n_branch=None, n_split=None, roll=0, toward=None)` | Symmetric Y-junction, block layout; returns `(left, right)`. Unset layer counts follow the angular cell (`n_split` capped at 6). `roll` (a multiple of 90°) turns its plane |
| `Closure(n_layers, tension=1.0, axial_grading=1)` | Smooth run between two existing interfaces, used with `close()` for loops |

### Building a network

```python
asm = Assembly(pipe, direction=[1, 0, 0], up=[0, 0, 1])

# add(fitting) continues from the tail
asm.add(Straight(0.4, n_layers=8))

# multi-outlet fittings return a named tuple of their outlets, which
# unpacks (or read ports.run, ports.branch); toward= points the branch in
# an absolute direction (here sideways, +y)
main, branch = asm.add(Tee(run_length=0.2, branch_length=0.25, branch_radius=0.06,
                           toward=(0, 1, 0)))

# add(interface, fitting) branches from any interface and returns its outlet
bend = asm.add(main, Bend(radius=0.3, angle=90, n_layers=12, toward=(0, -1, 0)))

# names= names the outlets (a list, or a dict by port name: a tee has
# "run" and "branch"); open ends become patches such as "fluid_main_end"
asm.add(bend, Straight(0.3, n_layers=6), names=["main_end"])
asm.add(branch, Straight(0.3, n_layers=6), names={"outlet": "branch_end"})

# every angle is in degrees, including PipeSpec(rot=...)

# close(source, target, fitting) joins two open interfaces, e.g. a loop:
# asm.close(asm.interfaces[-1], asm.inlet, Closure(n_layers=24))
```

Validation runs before anything is built. It rejects, with a message naming the
fitting:
- mismatched cross-sections at an interface;
- bends tighter than the pipe;
- miter cuts outside 1–90°;
- reducers that change more than radii;
- closures that would kink;
- an assembly over `validate(max_cells=...)`.

**Equal tees.**  A `Tee` whose `branch_radius` equals the main's builds
its junction around a cube square to all three pipes: a centre hex, a
column of five blocks to each pipe, and one block on each of the other
sides, its outer face projected onto the wall.  Leave `run_length` out
and it resolves what the cube needs (1.27 R each side of the centre for
a bare pipe).  It is square and centred only, and first order only.
Where branch and main meet, the crease crosses the cube's faces beside
the branch, so its chord error falls only as fast as the cells shrink.
Measured on a 0.1 m pipe, single layer (shelled: the same scaled
Jacobian, within 0.4 % R of crease and 2° of non-orthogonality):

| `n_arc` | min scaled Jacobian | max non-orthogonality | crease miss |
|---|---|---|---|
| 8 | 0.511 | 46° | 3.7 % R |
| 16 | 0.399 | 47° | 2.0 % R |
| 32 | 0.330 | 52° | 1.1 % R |
| 48 | 0.305 | 58° | 0.7 % R |
| 64 | 0.293 | 66° | 0.5 % R |

The quality falls as `n_arc` rises (projection moves the side blocks'
wall nodes up to 0.18 R whatever the cell size): it stays above the 0.3
warning tier to `n_arc` 48 (`limits.EQUAL_TEE_N_ARC_CLEAN`), and above
that `validate()` warns before meshing.  Nothing finer than `n_arc` 64
has been measured (it needs about 5 GB of memory there).  Equal laterals aren't built yet; a branch
radius up to `TEE_MAX_RATIO` (0.95) R leans at any angle the tee allows.

---

## Cross-section specification

**Lengths are in metres.**  For a source in other units, multiply by a
constant from `hexmesh.units` (`m`, `cm`, `mm`, `um`, `inch`, `ft`):

```python
from hexmesh.units import cm, inch
PipeSpec(n_arc=8).core("blood", radius=1.325 * cm, n_radial=6)
PipeSpec(n_arc=6).core("fluid", radius=2 * inch, n_radial=4)
```

Don't work in a unit of your own (millimetres written as metres):
hexmesh isn't quite scale-free (see *Current limitations*).  For a
small part (below about 1:30 of a 0.1 m pipe), build it at a reference
size and scale it as it is written: `write_openfoam(path, scale=1e-3)`
writes the full-size mesh × 1e-3 exactly, where building it small would
move junction nodes by up to 0.6 % (task 0139).

```python
from hexmesh import PipeSpec

# Bare pipe (fluid only)
PipeSpec(n_arc=6).core("fluid", radius=0.05, n_radial=4)

# Fluid + pipe wall
PipeSpec(n_arc=6).core("fluid", radius=0.05, n_radial=4).shell("pipe_wall", dR=0.005, n_radial=2)

# Fluid + wall + insulation, refined toward the wall
(PipeSpec(n_arc=6)
 .core("fluid", radius=0.05, n_radial=4)
 .shell("steel", dR=0.005, n_radial=2)
 .shell("insulation", dR=0.03, n_radial=4, radial_grading=1.2))
```

- `n_arc` sets the cells along each 90° arc of the cross-section. It is shared by
  every layer.
- `n_radial` sets the cells across each layer.
- `radial_grading` is the radial progression. Values above 1 refine toward the inner side
  of the layer.
- `PipeSpec(arc_bump=...)` sets an angular bump.
- `first_cell=` sets the radial height of the cell at a layer's outer wall,
  in place of `radial_grading`:

  ```python
  PipeSpec(n_arc=6).core("fluid", radius=0.05, n_radial=12, first_cell=2e-4)
  ```

  This is a geometric height, not y⁺, which also depends on the flow.
  In a shell the height is exact all the way round. In the core it is the
  largest wall cell: it is reached at mid-arc, where the core is thickest,
  and the cells at the four corners are about 0.81× it.

Each layer becomes its own physical volume, and neighbouring layers meet at
conformal material interfaces, which is what conjugate heat transfer needs.
A circular core (and a rectangular one with `layout="oh"`) is a 5-patch O-H cross-section:

```
      N
   NW / \ NE
  ───/───\───
 W | c_sq | E    ← centre square patch
  ───\───/───
   SW \ / SE
      S
```

The centre square avoids the singular pole a pure O-grid would have.

`PipeSpec(n_outer=8)` gives the same mesh cut along its middle grid
lines: 8 corners, the centre square in four, each ring patch in two.
Every node and cell is the `n_outer = 4` mesh's, so it changes the
blocks, not the resolution.  Each side's cell count must be even.  It
works on every sweep (`Straight`, `Bend`, `Elbow`, `MiterBend`,
`SplinePipe`, `Closure`, `Reducer`, `Transition`), with circular and
O-H rectangular layers.  Junctions (`Tee`, duct taps, `Wye`) and the H
layout need `n_outer = 4`.  `Assembly.corrections` records the nodes
hexmesh sets on these faces (`sub_partition`).

### Rectangular ducts

```python
# 2:1 duct, 0.2 wide (along the frame's right) by 0.1 high (along up),
# walls graded to a first cell of 1 mm
PipeSpec(n_width=16, n_height=8).core("air", half_w=0.1, half_h=0.05, first_cell=0.001)
```

**Since 0.4.0 a duct is one Cartesian patch (the H face) by default**:
`n_width` cells along the width and `n_height` along the height, graded
toward the walls by `first_cell=` or `radial_grading=` (the second cell from a wall
over the first).  The O-H face converges badly on a rectangle, and a
Cartesian grid of the same cells converges at second order
([RESEARCH §7.11](RESEARCH.md)).  For the O-H face (a centre rectangle and
a ring of uniform thickness), pass `layout="oh"` with `n_radial=`; `n_radial=`
alone is an error that names both fixes.  Descriptions saved before 0.4.0
still load as O-H.

Ducts run through `Straight`, `Bend`, `MiterBend`, `SplinePipe`,
`Closure` and `Reducer`, with or without shells.  Duct taps on an H duct
keep O-H blocks inside and add a `Switch` leg at each H port.

A **shoe tap** is a duct tap whose branch leans downstream:
`Tee(branch=…, angle=45)`.  Its axis passes through the junction point
on the duct's centreline, as a pipe lateral's does, so **the hole sits
b·cot α downstream of that point**, b being the tapped face's distance
from the centreline.  Take a 0.2 × 0.1 m duct tapped on its wide face,
so b = 0.05 m:

```python
duct = PipeSpec(n_width=8, n_height=8).core("air", shape=RectShape(0.1, 0.05, n_width=8, n_height=8),
                                          n_radial=3, layout="oh")
asm = Assembly(duct, direction=[1, 0, 0], up=[0, 0, 1])
asm.add(Straight(0.5, n_layers=10))
main, branch = asm.add(Tee(branch=CircleShape(radius=0.03, n_arc=8), angle=45,
                           branch_length=0.2))
```

At 45° the hole's centre is 0.05 m past the junction point; at 30°,
0.087 m.  Its length along the duct stretches by 1/sin α (an ellipse for
a round branch).  Place the junction point accordingly; there is no
option yet to place the hole itself.  Below about 45° the quality tiers
warn and name a larger angle (API.md, duct taps).  Shells may have any
outline, so a duct can carry a wall and lagging, and a pipe can sit in a
rectangular block (`.shell(name, outer=RectShape(...))`, API.md); a stack
with a rectangle has the same count on every side.
`Transition` joins a duct to a circular pipe, or to a duct of another size,
when the counts per side match: a circle's `n_arc` equals the duct's
`n_width` and `n_height`.  It changes every layer of a stack together, so an
insulated pipe can become an insulated duct.  A transition may also end
on an H duct (the default); it then embeds a `Switch`.  Between an O-H and an H duct of the same size, put a `Switch`.

**A round pipe into a duct with unequal counts.**  A circle given one
count per arc, `arcs=[a, b, a, b]`, meets a duct with `n_width = a` and
`n_height = b` (task 0147): `a` cells along the circle's top and bottom
arcs, `b` along its sides.

```python
pipe = PipeSpec().core("air", shape=CircleShape(0.06, arcs=[8, 4, 8, 4]), n_radial=3)
duct = PipeSpec(n_width=8, n_height=4).core("air", half_w=0.1, half_h=0.05)
asm = Assembly(pipe, direction=[1, 0, 0], up=[0, 0, 1])
asm.add(Straight(0.3, n_layers=6))
asm.add(Transition(duct, length=0.3, n_layers=6))     # ends on the H duct
asm.add(Straight(0.3, n_layers=6))
```

The pipe's cells are then uneven around it: each 90° arc has 8 cells on
top and bottom, 4 at the sides.  `Straight`, `Bend`, `Reducer` and `Transition` take
such a circle; other fittings, the junctions among them, reject it by
name (`arcs_unsupported`).  `refined(k)` multiplies every arc.

`up` decides which side is the height, and a bend's `roll` decides its
plane. `Bend(..., roll=0)` turns toward `up`, across the height: the
**easy way** for a wide, flat duct. `roll=90` turns across the width: the
**hard way**. Its radius is checked against the half-width instead of
the half-height. A 2:1 duct only matches itself turned by 180°, not 90°,
so loops close modulo 180°.

---

## Resolution and cell count

| Parameter | Controls | Set on |
|---|---|---|
| `n_arc` | cells per 90° arc (around the pipe) | `PipeSpec` |
| `n_radial` | cells across each layer | `.core()` / `.shell()` |
| `n_layers` | cells along the axis, per fitting | each fitting, or from `Assembly(axial_cell=…)` |

The mesh is structured, so its size is known exactly before meshing. A
cross-section has `n_arc² + 4·n_arc·Σn_radial` cells, multiplied by each fitting's
axial layers:

```python
asm.validate(max_cells=2_000_000)   # raises AssemblyError over budget
asm.cell_count()                    # total, without GMSH
asm.cell_counts()                   # per fitting
```

### One density per network

`n_arc` and each layer's `n_radial` are fixed for a whole connected network.
Every interface joins two faces with the same nodes, so a tee's branch, a
reducer's outlet and every fitting downstream carry the inlet's counts.
What can differ is **radial grading**: a `Reducer` may change `radial_grading` or
`first_cell` along its length, which is how a smaller pipe gets its own
wall cell.  (For rectangular ducts, `n_width` and `n_height` play the role
of `n_arc`.)

The cost is cell size around the pipe.  A ring of `n_arc` cells per 90°
on a pipe of radius R has cells about π R / (2 · n_arc) wide at the wall.
At `n_arc` 8:

| Pipe | Radius | Cell width around the wall |
|---|---|---|
| 300 mm header | 0.15 m | 29.5 mm |
| 50 mm branch | 0.025 m | 4.9 mm |

The header's cells are 6× wider around than the branch's, and the ratio
is always the ratio of the radii.  What to do:
- **choose `n_arc` for the smallest pipe that matters**, and accept finer
  cells than needed around the large ones (cells grow as `n_arc²` in the
  core);
- **grade the walls** (`first_cell=`, and a grading-only `Reducer` after a
  branch) to set each pipe's wall cell;
- **mesh a much larger vessel separately** and couple it to the network
  in the solver (OpenFOAM's AMI, for example).

hexmesh doesn't change `n_arc` or `n_radial` inside a network: a `Reducer`
whose outlet asks for other counts is rejected, with this section as its
hint.  Decision 0003 keeps density changes as a later, additive feature.

**A branch with its own wall cell.**  A tee's branch copies the main's
`n_radial` and grading, so its wall cell scales with r/R: a `first_cell` set
on the main is about halved on a branch at r/R 0.5.  To give the branch
its own, add a grading-only `Reducer` right after it: the same radius,
the branch's spec with its own `first_cell`.

```python
main = PipeSpec(n_arc=8).core("fluid", radius=0.05, n_radial=10, first_cell=5e-4)
asm = Assembly(main, direction=[1, 0, 0], up=[0, 0, 1])
asm.add(Straight(0.3, n_layers=6))
run, branch = asm.add(Tee(branch_length=0.1, branch_radius=0.025))
small = PipeSpec(n_arc=8).core("fluid", radius=0.025, n_radial=10, first_cell=5e-4)
out = asm.add(branch, Reducer(small, length=0.1, n_layers=4))   # same radius: grading only
asm.add(out, Straight(0.3, n_layers=6))
asm.add(run, Straight(0.3, n_layers=6))
```

The `Reducer` moves the grading from the tee's to `small`'s along its
length; everything downstream uses `small`.

Since task 0131 a pipe tee does this itself, without the extra fitting:

```python
run, branch = asm.add(Tee(branch_length=0.1, branch_radius=0.025,
                          branch_first_cell=5e-4))
```

The branch's grading is reached at the branch port: the branch run
blends the wall cell linearly from the main's at the junction to
`branch_first_cell`.  For a geometric change instead, use the
grading-only `Reducer` above.  An equal tee or a duct tap rejects the
field: use the `Reducer` there.

**Axial cell size.** Instead of `n_layers` on every fitting, give the
assembly a target axial cell length and leave `n_layers` out: each sweep
fitting gets `ceil(L / axial_cell)` layers, `L` its centreline length, or
more if it needs more to be valid (a spline's 30° turn per layer, a
profiled reducer's chord tolerance, a bend's < 180° per layer). The
resolved count is stored in the fitting and in the saved file. An
explicit `n_layers` always wins; `Elbow` and `MiterBend` have defaults
(8 and 2), so pass `n_layers=None` to them. `Tee` and `Wye` keep their own
counts.

```python
asm = Assembly(pipe, direction=[1, 0, 0], up=[0, 0, 1], axial_cell=0.05)
asm.add(Straight(0.5))                         # 10 layers
asm.add(Bend(radius=0.3, angle=90))            # 0.471 / 0.05 → 10 layers
```

**Axial grading.** `axial_grading` is the ratio of consecutive axial cell
lengths along a fitting, inlet to outlet. Above 1, cells are finest at the
inlet (for example after a tee); below 1, finest at the outlet. It doesn't
change the cell count. `MiterBend` and `Tee` are not graded yet.

```python
asm.add(Straight(1.0, n_layers=20, axial_grading=1.1))   # first cell at the inlet
asm.add(Bend(radius=0.3, angle=90, n_layers=12, axial_grading=0.9))
```

> **Refinement is cubic.** Doubling `n_arc`, every `n_radial` and every `n_layers`
> doubles the nodes in each direction, which gives **8× the cells** in 3-D. If
> you come from unstructured meshing, expect this rather than a linear increase.

**Convergence studies.** `asm.refined(k)` returns a copy at k× the
resolution in every direction: `n_arc`, every `n_radial` and every axial count
× k, and every grading ratio replaced by its k-th root, so each coarse cell
splits into k cells of the same growth. It has **k³× the cells**, and the
original is unchanged.

```python
levels = [asm, asm.refined(2), asm.refined(4)]   # 1×, 8×, 64× the cells
```

A spec built with `first_cell=` keeps its resolved progression, so the
refined first cell is smaller.  With wall functions that changes the
model at each level: see [From our validation](#from-our-validation-what-to-watch).

---

## From our validation: what to watch

hexmesh's validation cases ([validation/](../validation/)) found these
traps.  Each one is something a user would meet too.

**Wall functions and `refined(k)`.**  *Symptom:* a convergence study
with wall functions that won't converge, or converges to the wrong
friction.  *Cause:* `refined(k)` splits every cell, the wall cell too,
so the first-cell y⁺ falls as 1/k and each level runs a different
near-wall model.  In the bend case y⁺ went 23, 11.6, 7.8 at k = 1, 2, 3,
and the pipe friction drifted from McKeon by +0.6 %, +6.1 %, +9.0 %.
*What to do:* build each level yourself with the same `first_cell=`,
and `n_arc`, `n_radial` and the axial counts × k.  Held that way, the
bend's y⁺ stayed at 23.2 and 23.3 and its friction within +0.8 %
([turbulent_bend](../validation/turbulent_bend/RESULTS.md)).

```python
def level(k, first=1e-3):
    spec = PipeSpec(n_arc=8 * k).core("fluid", radius=0.05, n_radial=1 + 7 * k,
                                     first_cell=first)
    asm = Assembly(spec, direction=[1, 0, 0], up=[0, 0, 1])
    asm.add(Straight(1.0, n_layers=20 * k))
    return asm
```

The levels don't nest, so use the representative cell size
h = (V/N)^(1/3) for the GCI.

**Keep the wall cell out of the buffer layer.**  With Spalding's wall
function and k-ω SST, the bend's precursor read the pipe friction high
whenever the first cell's centre sat at y⁺ 8–12: +9.0 % at 7.8, +6.1 %
at 11.6, +5.9 % at 12.0, against +0.55 % at 23.2.  *What to do:* size
`first_cell=` so the centre is at y⁺ ≳ 20 (a cell about 50 viscous
units high), or resolve the wall (y⁺ ≲ 1) with a low-Reynolds
treatment ([turbulent_bend](../validation/turbulent_bend/RESULTS.md)).

**A steady solver that stalls isn't proof of unsteady flow.**
*Symptom:* `simpleFoam` never meets `residualControl`; its residuals sit
on a plateau, and the quantity you want (here the bend's loss
coefficient K) depends on the start and the relaxation (0.227–0.271).
SIMPLEC did the same.  *How to tell:* run `pimpleFoam` time-accurately
from the stalled state.  On the bend at 450 k cells it settled to a
steady flow (K constant to 1e-6 over a flow-through), so the plateau
was the solver's.  *What to do:* keep `pimpleFoam` running to that
steady state; it cost about 5 h on 4 processes here, and much more on
a finer mesh ([turbulent_bend](../validation/turbulent_bend/RESULTS.md)).

**Different steady algorithms, different answers on a coarse mesh.**
On one 59 k-cell bend mesh, four algorithms each converged, to K
0.2201 (`pimpleFoam`, time-accurate), 0.2223 (SIMPLE), 0.2257 (local
time-stepping) and 0.2269 (SIMPLEC): a 3 % spread, with ddtCorr on (the
default).  Switching pimpleFoam's `ddtCorr` off moved K by 3.4 % on its
own and widened the spread, so it isn't the cause.  *What to do:* in a
convergence study, use one algorithm and one `ddtCorr` setting at every
level, and count the spread as a solver-side uncertainty.

**About order 1 next to sloped walls, in OpenFOAM.**  *Symptom:* a
convergence study at a tee, reducer, transition or miter shows order
about 1, not 2.  *Cause:* OpenFOAM's `fixedValue` wall gradient has no
non-orthogonal correction, so it is first order next to a sloped or
kinked wall at any refinement.  On the same meshes, code_saturne holds
order 1.85–2.0 (tee: OpenFOAM 1.03, code_saturne 1.97).  *What to do:*
expect it; it isn't the mesh
([code_saturne's MMS](../validation/exports/code_saturne/RESULTS.md)).

**Wyes don't fully refine.**  `refined(k)` caps a wye's `n_split`
(`refined`'s docstring), so the split region keeps its cells and a
study's order there stays low: 0.27–0.51 at k 2 → 4, in both codes
([mms](../validation/mms/RESULTS.md)).

**`potentialFoam` in thin wall cells.**  *Symptom:* `simpleFoam` blows
up in its first steps.  *Cause:* on a fine bend mesh with thin wall cells,
`potentialFoam` gave velocities of 2.7 × 10⁴ m/s there.  *What to do:*
start from rest (U = 0 inside, the profile at the inlet), which worked.

**A decomposed periodic precursor that never stops.**  *Symptom:* a
fully developed pipe on several processes runs to its last iteration.
*Cause:* the cross-flow velocity components, zero on average, floored
their residuals at 2–5 × 10⁻⁷ on 4 processes, above a `residualControl`
of 10⁻⁷.  *What to do:* run the small precursor on one process (it
converged in 3245 steps), or leave Uy and Uz out of `residualControl`.

---

## Physical groups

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

Cells 3–6 are bare.  The rules:
- only outermost layers may stop or start;
- the remaining layers keep their names, radii, `n_radial` and grading (to
  change those, use a `Reducer`);
- changes sit inside the fitting (`0 < i < n_layers`), never at a port.

The outlet port carries the last stack.  The cell count counts each layer
only where it is present.

### OpenFOAM

```python
asm.write_openfoam("pipe.msh")    # MSH 2.2 ASCII, for gmshToFoam
```

Writing the same assembly again (a `.msh` beside it, another `scale=`)
reuses the mesh; meshing it with another `dim` or `order` needs a new
`Session`.

```bash
gmshToFoam pipe.msh
splitMeshRegions -cellZones -overwrite   # multi-material (CHT) only
```

Each material becomes a cellZone, and after the split a region with
`mappedWall` interfaces to its neighbours.  `write_openfoam` leaves the
`interface_*` groups out of the file by default, because the split
rebuilds every interface as a `mappedWall` pair itself;
`interfaces=True` keeps them as faceZones.

`gmshToFoam` writes every patch as type `patch`.  `write_openfoam` also
writes `pipe.roles.json`, the role of each group taken from the network
(wall, open end, interface, volume), and one call retypes the walls:

```python
from hexmesh.io.writers.openfoam_boundary import apply_boundary_roles_to_regions
apply_boundary_roles_to_regions("case", "pipe.roles.json")   # every region, or the unsplit mesh
```

Open ends stay `patch`, and the split's `mappedWall` interfaces are left
alone.  Verified with OpenFOAM v1912 and v2406; details in
[docs/integrations/openfoam.md](integrations/openfoam.md).

**`-keepOrientation` for junctions.**  `gmshToFoam`'s orientation test
(v1912 and v2406) can turn a valid, strongly warped hex inside out: it
happened to 6 hexes of a 90° wye.  `checkMesh` then fails.  When every
hex is right-handed, which a positive worst scaled Jacobian shows, skip
the test:

```python
sj = asm.check_quality("scaled_jacobian").worst          # in the session, after meshing
from hexmesh.study import openfoam as of
of.would_invert("pipe.msh")      # how many hexes the test would flip; no gmsh needed
of.convert("case", "pipe.msh", keep_orientation=sj > 0)  # gmshToFoam -keepOrientation, then the roles
```

The validation cases all convert this way (task 0108).  A non-positive
scaled Jacobian means the mesh itself has an inverted corner, which
neither choice fixes: the mesh needs changing.

**Buoyant and CHT solvers need OpenFOAM v2406 or later.**  Every hexmesh
mesh with an O-H face is non-orthogonal at its corners (20°–40°).  The v1912 build's
buoyant and compressible solvers (`buoyantSimpleFoam`,
`chtMultiRegion*Foam`) diverge on any non-orthogonal mesh: even the
shipped `buoyantCavity` tutorial with its box sheared by 1° fails.  v2406
runs the same cases.  Incompressible solvers (`simpleFoam`, `pimpleFoam`)
and solid conduction work on both.  `hexmesh.study.openfoam` can run
OpenFOAM in a container (`set_runner("docker:opencfd/openfoam-default:2406")`
or `HEXMESH_OPENFOAM`).

**Fixed-value walls that aren't square to the grid are first order next
to the wall.**  OpenFOAM's `fixedValue` boundary gradient has no
non-orthogonal correction, so wherever the wall faces are non-orthogonal
(reducers, transitions, junctions; O-H corners) the error next to the
wall converges at about first order, at any refinement.  Measured on a
reducer: an order of 1.7–1.8 with an exact wall flux, but 1.3 down to
0.95 with a fixed value, falling as the wall slopes more
([RESEARCH §7.14](RESEARCH.md#714-manufactured-solutions-what-limits-the-order-at-fittings-task-0074)).
Gentler slopes help; refinement alone lowers the error but not its
order.

### Other solvers (experimental)

`write()` hands the file name to gmsh, so its other writers follow the
extension:

```python
asm.write("pipe.unv")     # I-DEAS universal: code_saturne, and ANSYS-type tools
asm.write("pipe.su2")     # SU2
asm.write("pipe.cgns")    # CGNS, where gmsh has it (the pip wheel 4.15 does)
```

These formats are **experimental**.  Each is checked by an export check
(decision 0057): a format test in CI parses the file and checks the
group names, the hex cells and their count, and locally a consumer reads
the file and solves on it: code_saturne for `.unv`
(`validation/exports/code_saturne/`) and SU2 for `.su2`
(`validation/exports/su2/`).  `.cgns` has only the format test, and
only where gmsh is built with CGNS.  **Not checked:** Fluent, STAR-CCM+
and other commercial tools (no licence here).  SU2 has no cell zones, so
a layered mesh's materials arrive as one volume.

**Fluent's `.msh` is not gmsh's.**  Fluent's own mesh files use the
same extension in a different format: a gmsh `.msh` does not open in
Fluent.  Give Fluent the `.unv` (or `.cgns`) instead.

---

## Inlet and outlet runs

CFD boundary conditions want straight pipe before and after the region of
interest.  Add it in diameters, before building:

```python
asm.extend_open_ends(upstream=5, downstream=10)   # 5 D before, 10 D after each outlet
```

The diameter is that of each end's flow core (for a duct, the hydraulic
diameter 4A / P).  The patch names
(`fluid_inlet`, `fluid_outlet`, named ends) stay the same.

## Starting at a drum nozzle

Declare the drum and its nozzles once, and the nozzle poses follow:

```python
from hexmesh import Drum, Nozzle, OnShell, OnHead

drum = Drum("D101", diameter=2.0, length=6.0, axis=[1, 0, 0], up=[0, 0, 1],
            nozzles=[Nozzle("N1", spec=pipe, location=OnShell(axial=1.5, angle=0, projection=1.4)),
                     Nozzle("N2", spec=pipe, location=OnHead("second", offset=0.0, angle=0, projection=0.8))])
asm = Assembly.from_nozzle(drum, "N1")   # inlet patch fluid_D101_N1
asm.add(Straight(0.5, n_layers=10))
```

`drum.validate()` (run by `from_nozzle`) rejects nozzles whose face is
inside the shell or head, nozzles that are too large, and footprints that
overlap.  The drum itself is not meshed.

## Saving a network

An assembly can be saved as a JSON description of how it was built, and
loaded again, with no GMSH involved:

```python
asm.save("network.json")
asm = Assembly.load("network.json")   # same interfaces, same mesh
```

The file lists the inlet, then every fitting in order with its parameters.
Edit a parameter there and everything downstream moves with it, which
suits parametric studies.  Lengths are in your unit, unconverted.

## Running studies

`hexmesh.study` turns one study file into many variants.  It checks them
all in seconds without GMSH, meshes them in parallel processes, and
records everything in one manifest.

```json
{
  "template": {"python": "bends:build"},
  "sampling": {"grid": {"radius": [0.15, 0.2, 0.3], "angle": [45, 60, 90]}},
  "budget":   {"max_cells_variant": 100000},
  "output":   "out"
}
```

`bends.py`, next to the study file, has `build(params) -> Assembly`.  A
JSON template instead is a saved network with `"$name"` placeholders.

```bash
hexmesh study run study.json --stage preflight   # check only
hexmesh study run study.json --jobs 4            # then mesh
hexmesh study status study.json
hexmesh study export study.json                  # aligned arrays
```

- **Preflight** builds and validates every variant and counts its cells.
  If any variant fails, it reports which one and why, and meshes nothing
  (`--keep-going` meshes the rest).
- **Mesh** writes `out/variants/<hash>/`, named by a hash of the
  parameters.  A variant that is already meshed is skipped, so a re-run
  after adding rows meshes only the new ones.
- **Manifest:** `out/study.csv` and `out/study.json`, one row per
  variant.
  - Each row records its status, cells, quality, times, errors and a
    **topology key**.
  - Variants with the same key have identical node numbering and hex
    connectivity: geometry-only variants line up node for node.
  - `export` writes one `out/aligned/<key>.npz` per key (coordinates per
    variant, shared connectivity), for surrogate models.
- **Case and run** (optional, `"format": "openfoam"`):
  - a `case` block names an OpenFOAM case template without a mesh;
    each variant gets a copy, with the mesh converted, patches retyped
    and `$name` tokens replaced by its parameters;
  - a `run` block gives a command (e.g. `./Allrun`), `cores_per_job`,
    and a `post(case, params) -> dict` function whose result goes in the
    manifest.
- `--jobs` defaults to 1.  On a shared machine, mind the other runs: the
  run stage refuses while other pytest or OpenFOAM runs are active,
  unless `--force`.

Schema and options: [API.md](../API.md#study-runner-hexmeshstudy).  For a
convergence study with wall functions, read [From our
validation](#from-our-validation-what-to-watch) first.

## Reading plant data

```python
from hexmesh.interchange import read_pcf

net = read_pcf("line.pcf")                       # Isogen PCF; units from its header
asm = net.to_assembly(pipe)                      # or pipe=lambda bore: PipeSpec(...)

net = read_pcf(["unit-a.pcf", "unit-b.pcf"])     # several files, one network
asm = net.to_assembly(pipe, inlet="A_100_end1")  # an open end by name or point
asm = net.to_assembly(pipe, insulation=True)     # insulation where the PCF says
```

The reader follows the PCF reference guide.  Units come from
`UNITS-CO-ORDS` and `UNITS-BORE`.  `bore` is the **nominal** size in
metres (4" → 0.1016 m), not an inside diameter.

`to_assembly` maps the PCF components to fittings:
- pipes, flanges, valves and caps become `Straight`;
- elbows and bends become `Bend`, from their corner point, checked against
  `ANGLE` and `BEND-RADIUS`;
- concentric reducers become `Reducer`;
- `TEE` becomes `Tee`; a set-on, stub-in or olet splits its host pipe
  around a `Tee`; a fabricated Y piece becomes `Wye`;
- welds, couplings and gaskets up to 1/16" long are absorbed into the
  neighbouring straight runs instead of being meshed as slivers.

Branched files are read as a tree, joined by end points across pipelines
and files.  The root is the first open end (preferring a `FLOW`
upstream end) from which every junction is entered through its inlet.
Fittings are labelled from the file (`TEE_1`, `OLET_2`, or the
component's `COMPONENT-IDENTIFIER`) and open ends from the pipeline
(`A_100_end3`), so wall and port patches can be traced back to the
isometric.  Junctions the fittings can't build (crosses, offset or
tangential tees, asymmetric Y pieces) are rejected naming the
component.  An equal tee is read as a `Tee` whose branch is as wide as
the main.  It fits a forged tee's run bare (it needs 1.27 R each side of
the centre; ASME B16.9 gives about 1.84 R) or under insulation 0.25 R
thick (1.58 R), but not under thicker insulation (1.90 R at 0.5 R), where
the file's tee is `run_length_too_short`.  The error's hint says it in the
file's terms: how far the tee's END-POINTs are from its CENTRE-POINT, how
far the junction needs them, or to thin the insulation.

A tee whose branch leans is built as a lateral, `Tee(angle=…)`, with the
angle measured from the file (task 0103); within 1° of square it is a
plain tee.  The range is DESIGN §7.1's.  The smallest branch ratio r/R
that meshes is 0.20 at 90°, 0.29 at 60°, 0.50 at 45° and 0.875 at 35°;
30° doesn't mesh.  Below that the `Tee` rejects it at `validate()`,
naming the angle, the smallest ratio that passes there, and the file's
line.  Laterals below about 57° always warn.  A branch has to lean
downstream of the build, so one leaning the other way is
`tee_branch_angled`: build from the other end (`inlet=`).

With `insulation=True`, components marked `INSULATION ON` get an
`insulation` shell of the pipeline's `INSULATION-THICKNESS`.  Where it
stops or starts (a bare valve or flange), the change sits one cell inside
the neighbouring straight component, which gives `insulation_end` wall
patches.  Junctions carry the insulation through (a bare branch ends it
one cell into its first straight).  Ends at `END-CONNECTION-EQUIPMENT` records are named after the
nozzle (`V_101_N1`) and are never extended by `extend_open_ends`.

A sample ships with the package (task 0114):
`hexmesh.examples.applications.pcf_line.SAMPLE`, one insulated line from a
vessel nozzle through a reducing tee, an elbow, a concentric reducer and
a bare valve.  `python3 -m hexmesh.examples.applications.pcf_line`
meshes it.  From the `hexmesh` commands, `--insulation` does what
`insulation=True` does: `hexmesh estimate line.pcf --spec sizes.json
--insulation`.

It checks every component against its PCF end points and raises
`AssemblyError` naming the component on any gap larger than the snap
tolerance (next section).

### How ends are connected: the snap tolerance

A network model is a set of parts with end points.  When it is built,
two ends **closer than the snap tolerance are the same point**.  That is
the only way parts are joined by position.

**What it does.**
- Ends within it are one point.  Each component is placed from the
  previous component's outlet, so the next one starts exactly there.  A
  gap inside the tolerance is absorbed by the following straight.  It
  runs from the placed outlet to its own end point, so gaps never add
  up.  The largest sideways offset absorbed is in the report
  (`max_offset`).
- A pipe or fitting no longer than the tolerance is dropped.  Welds,
  couplings and gaskets up to `joint_max` (1/16") are joints, absorbed
  into the runs either side (the report lists them).
- A PCF set-on branch (`END-CONNECTION-PIPELINE`) is declared at a point
  where two ports meet within it.

**What it doesn't do.**
- It never adds pipe across a gap.  To join two ends that are apart,
  close the gap yourself: `Assembly.close(a, b, fitting)` adds the fitting
  you choose between two open interfaces.  `model.join(p, q, tol=…)`
  declares that two ports meet; above the snap tolerance the build needs
  the same `tol=` to place them as one point.
- Ends further apart than the tolerance stay apart.  Inside one chain of
  components that is `chain_gap`; between two pieces it is
  `network_disconnected`.  Both errors give the distance and name the
  part and its line in the file.

**The default, and where it comes from.**  0.11" (2.79 mm,
`TOL_FLOOR` in `hexmesh.interchange.model`), or 1e-4 of the model's diagonal if that is
larger.  0.11" is the floor of pcf2iso, a PCF converter.  Plant
isometrics exported in the gap-coupling style leave a 1/16" (1.6 mm)
weld root gap between components that belong together.  The value sits
just above that.  Why 0.11" exactly isn't documented anywhere.  One
*possible* explanation (an inference, not confirmed): a 1/16" gap along
the pipe and up to 1/16" sideways make 0.088", and 0.11" is that with
about 25 % margin ([`docs/integrations/pcf.md`](integrations/pcf.md),
"Where hexmesh's 0.11" comes from").  In plant data it is far below any
pipe length or bore: ½" NPS is 0.84" outside.

**Why it is per reader.**  The value is a fact about PCF files, not about
geometry.  In a lab rig of 4 mm tubing, or a network of 1 mm vessels,
2.79 mm is as large as the pipes.  Distinct ends that close together
would be **merged without an error**, and the mesh would follow a
network that isn't the one you drew.  So each model carries its own
tolerance, `NetworkModel.snap_tolerance` (metres).  The reader that
made the model sets it: `read_pcf` and `read_bathymetry` use 0.11" by
default, and a model built by hand has it too.  Merging two models
keeps the larger of the two, so a PCF file's weld gaps still snap.  If
the two differ, `merge` warns (`snap_tolerance_mismatch`): the model
with the smaller one may now have ends joined that stayed apart before.
Set `merged.snap_tolerance` to the value you want, or pass `tol=` to the
build.  `merged.report["merge"]["snap_tolerance"]` records both values
and the one kept.  A hand-set value isn't in the log, so `replay`
merges, and warns, again.

**When to set it.**
- Small bores: below about ½", set it well under the smallest bore or
  pipe length, but above the gaps your source leaves.
- An exporter with other gaps: set it just above that exporter's gap.
- A model you build by hand from exact coordinates: anything above
  rounding, say 1e-6 m.

**How.**

```python
net = read_pcf("rig.pcf", snap_tolerance=0.2e-3)   # for this file
m = ix.NetworkModel(snap_tolerance=1e-6)           # a model built by hand
m.snap_tolerance = 0.5e-3                          # change it later
asm = ix.build(m, pipe, tol=1e-3)                  # one build only; wins over both
```

`read_pcf` records its value in the model's import log, so
`m.replay(...)` and `m.undo()` keep it.  An older log without it re-reads
with the default.

**How to see what was used.**  After a build, `model.report["tolerance"]`
holds the value (metres) and `model.report["tol_source"]` where it came
from:
- `"reader pcf"`: the model's own, from its reader;
- `"default"`: a model no reader made;
- `"relative"`: 1e-4 of the model's diagonal, larger than the model's;
- `"given"`: `tol=`.

`describe(model)` (`hexmesh.agent`) shows the model's value and source
before you build.

Pipeline routes from `hexmesh.interchange.read_bathymetry` bend at
their vertices without fittings, so build them with
`to_assembly(pipe, kinks="spline")`.

### Cutting, joining and merging networks

The network model (`net.to_model()`) can be broken and put back
together without re-importing:

```python
from hexmesh import interchange as ix

m = ix.read_pcf("line.pcf").to_model()
valve = m.parts["7"]                              # part ids are the file's component index
m.cut_at(valve.ports[1], names=("valve_out", "pump_feed"))
up = ix.build(m, pipe, m.select(from_port=m.parts["0"].ports[0]))
down = ix.build(m, pipe, m.select(from_port=m.parts["8"].ports[0]))
m.join(valve.ports[1], m.parts["8"].ports[0])     # back to the whole line
m.undo()                                          # …or to the cut state again

sheet = ix.NetworkModel.merge(ix.read_pcf("sheet1.pcf").to_model(),
                              ix.read_pcf("sheet2.pcf").to_model(), prefix="s2_")
```

- **select** chooses parts to build: by id, by network, or everything
  reachable from a port (`up_to=` stops at ports or parts).
- **cut** / **cut_at** disconnect ports that meet.  Both sides become
  open ends, named by `names=` or `<network>_<port id>`.
- **join** connects two open ports.  It checks their distance, that they
  face each other and that their sections match, and gives the numbers
  when they don't.
- **merge** unites two models.  Clashing ids are an error unless
  `prefix=` renames the second model's.  `infer=True` connects the ends
  that meet.
- Each cut, join and merge is logged in `m.log`, after the importer's
  entry.  `m.replay(fresh)` re-applies the log to a new import of the
  same file, and `m.undo()` reverts the last operation.

Two sheets of one isometric merge into the same assembly as reading
both files together only if their components carry
`COMPONENT-IDENTIFIER`.  Otherwise each file numbers its labels from 1
(`PIPE_1`, …).

---

## Examples

Every example is a runnable module that writes `<name>.msh` to the
current directory:

```bash
python3 -m hexmesh.examples.fittings.smooth_bend
```

**[The gallery](GALLERY.md)** shows them with images, cell counts and
quality numbers, on three pages: the
**[features](gallery/FEATURES.md)** by family, with the API sections
for their parameters and the validation cases that cover them; the
**[applications](gallery/APPLICATIONS.md)**, with the fittings each
uses; and the **[validation cases](gallery/VALIDATION.md)**.
Regenerate it with `python3 docs/gallery/build.py` (needs `vtk`).

| Family | Examples (`hexmesh.examples.…`) |
|---|---|
| Bends | `fittings.smooth_bend`, `fittings.miter_bend`, `fittings.spline_pipe` |
| Reducers and profiles | `fittings.reducer_network`, `fittings.stenosis` |
| Junctions | `fittings.tee`, `fittings.equal_tee`, `fittings.wye`, `fittings.junction_walls` |
| Sections and transitions | `sections.rect_duct`, `sections.duct_transition` |
| Layers | `sections.insulated_pipe`, `sections.insulated_route`, `sections.layer_outlines`, `sections.lagged_duct`, `sections.insulated_transition`, `sections.insulated_tee`, `sections.insulated_network` |
| Grading and resolution | `sections.graded_bend` |
| Building networks | `fittings.loop`, `networks.pipe_network`, `networks.pipe_rack`, `networks.distribution_tree`, `networks.bifurcation_tree`, `networks.skewed_network` |
| Applications | `applications.drum_nozzle`, `applications.hvac_supply`, `applications.hvac_branched`, `applications.cooling_channels`, `applications.pcf_line`, `applications.idealised_aorta`, `applications.rocket_injector_manifold`, `applications.micromixer`, `applications.subsea_pipeline`, `applications.district_heating` |

---

## Current limitations

- **One density per network:** `n_arc` and every layer's `n_radial` are the
  same in every pipe of a connected network; only radial grading may
  change ([One density per network](#one-density-per-network)).
- **Metres, and not quite scale-free:** hexmesh gives its own geometry
  tolerances relative to each face (task 0139), but the geometry
  kernel keeps a fixed one of its own.  The same network at another
  scale gives the same cells and the same minimum quality.  A tee on a
  0.1 m main builds down to 1:1000 (0.1 mm radius).  The nodes match
  the full-size mesh × the scale exactly at 1:2 and 1:4.  At 1:20 they
  are off by 5e-6 of the network's size, and below about 1:30 by up to
  0.6 % (1:1000), inside the junctions.  The writers' `scale=` avoids
  it: build at a reference size and scale the output.
- **Tee:** branch perpendicular or leaning downstream (a lateral,
  `angle=`, in the range of DESIGN §7.1), centred or offset (`offset=`,
  `|offset| + r < R` and `|offset| ≤ r`), branch radius at most
  `TEE_MAX_RATIO` (0.95) R, or equal to R (an equal tee: square, centred,
  first order only); shells circular, and the branch's copy the main's (no separate
  branch wall thickness).  Both are stated limits for 1.0 (DESIGN §7.1,
  decision 0051); either may be lifted in 1.x.
- **Wye (prototype):** circular shells from 40°, total thickness up to
  0.65 R·tan(angle/2), at most 0.55 R (`API.md`), equal daughters with the inlet's
  spec, coplanar and symmetric, angle 30°–120°. Quality is measured, not
  yet bounded: min scaled Jacobian about 0.1 (decision 0017). The wall
  nodes are exact, but the faces between them miss the wall by about 2 %
  of R at `n_arc` 8 at the inlet/daughter crease (60°–120°) and 2–3 % at
  the crotch of wyes under 45°, both first order in `n_arc`; a layout with
  the creases on block edges is planned (decision 0029, task 0056).
  Default wyes are reliable to about `n_radial` 6; at 120° with `n_radial` 12
  only `n_split` 3 is safe.  Every wye warns of a predicted
  non-orthogonality of 72–82° at the crotch (task 0104).  `refined(k)` of a wye may fold beyond
  k = 2, and `mesh()` says so, naming the wye.  The wall error at the
  knee (3–6 % of R) doesn't converge with `n_arc`, so grid studies over
  wyes stop at k = 2.
- **Rectangular ducts and outlines:** no elbow for ducts.  A duct tee
  (`Tee(branch=…)` on a duct) takes a rectangular or round tap inside the
  face, up to 0.93 of its width, or a rectangular tap as wide as the
  face, on single-layer ducts only.  A full-width tap's quality is set by
  its length along the main (short taps warn, very short ones fail).  Narrow-face taps on deep ducts (3:1)
  mesh poorly (min SJ about 0.13, non-orthogonality to 82°) and warn.
  `validate()` predicts every junction's non-orthogonality on the 70°/80°
  tiers, before GMSH, naming the block; small-ratio tees (r/R about 0.3)
  and narrow-face taps warn (task 0104).  The prediction can be up to
  3.7° optimistic at r/R ≥ 0.6, so `mesh()` checks the meshed value too.  A
  tap costs about 1.6–2.3× the cells of a plain run of the same length.
  A stack with a rectangle and a circle needs equal counts per side, and
  so does a circle ↔ rectangle `Transition`: a circle carries one count.
  A stack of rectangles keeps the core's `n_width` × `n_height`.
- **Layer changes:** insulation can't start or stop inside a fitting yet
  (decision 0006).
- **OpenFOAM version:** buoyant and CHT solvers need v2406 or later on
  hexmesh meshes (see [OpenFOAM](#openfoam)).

Design decisions and planned work: [docs/decisions/](decisions/) and
[docs/tasks/](tasks/).
