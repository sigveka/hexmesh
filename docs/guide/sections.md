# Cross-sections and resolution

What a cross-section is made of (a fluid core and its shells), circular and rectangular sections, and how the density parameters set the cell count.  Doubling every density parameter gives **8× the cells** in 3-D, not 2×.

## Cross-section specification

<picture><source media="(prefers-color-scheme: dark)" srcset="../gallery/img/insulated_tee_section_annotated-dark.png"><img src="../gallery/img/insulated_tee_section_annotated.png" alt="The README&#x27;s insulated tee in cross-section.  The fluid core is a 6 by 6 cell H square (n_arc by n_arc) inside an O ring of 5 cells across (its n_radial).  Around it, the steel shell is 2 cells across and the insulation shell 3.  One arc of the outer circle, between two of the four structural corners, has n_arc = 6 cells."></picture>

*The README's insulated tee: `PipeSpec(n_arc=6)`, the fluid's
`n_radial=5`, steel 2, insulation 3.  Drawn from the mesh by
`docs/gallery/section_figure.py`.*

A `PipeSpec` is a fluid core and the [shells](glossary.md#core-and-shell "The layers around the core, inner first: a pipe wall, insulation") around it, inside out:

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

| Parameter | Sets |
|---|---|
| `n_arc` | cells along each 90° arc, shared by every layer |
| `n_radial` | cells across each layer |
| `radial_grading` | the radial progression; above 1 refines toward the layer's inner side |
| `first_cell=` | the radial height of the cell at a layer's outer wall, in place of `radial_grading` |
| `arc_bump` | an angular bump (`PipeSpec(arc_bump=…)`) |

`first_cell` is a geometric height, not y⁺, which also depends on the
flow.  In a shell it is exact all the way round; in the core it is the
largest wall cell, and the corner cells are about 0.81× it.  Every
parameter, with its limits, is in
[the API reference, *Cross-section specification*](../api/cross-sections.md#cross-section-specification).

```python
PipeSpec(n_arc=6).core("fluid", radius=0.05, n_radial=12, first_cell=2e-4)
```

**Lengths are in metres.**  `hexmesh.units` has constants for other
units (`m`, `cm`, `mm`, `um`, `inch`, `ft`):

```python
from hexmesh.units import cm, inch
PipeSpec(n_arc=8).core("blood", radius=1.325 * cm, n_radial=6)
PipeSpec(n_arc=6).core("fluid", radius=2 * inch, n_radial=4)
```

Don't work in a unit of your own (millimetres written as metres):
hexmesh isn't quite scale-free.
- Build a small part (below about 1:30 of a 0.1 m pipe) at a reference
  size, and scale it as it is written.
- `write_openfoam(path, scale=1e-3)` writes the full-size mesh × 1e-3
  exactly.  Building it small would move junction nodes by up to 0.6 %
  ([Current limitations](limitations.md)).

Each layer becomes its own physical volume.  Neighbouring layers meet at
[conformal](glossary.md#conformal "Neighbouring cells share whole faces and nodes") [material interfaces](glossary.md#material-interface "The face two touching materials share, conformal; a mappedWall pair after splitMeshRegions"), which is what conjugate heat transfer
needs.  A circular core is a 5-patch [O-H](glossary.md#o-h-face "The cross-section's layout: an O-grid ring round a Cartesian square") cross-section, whose centre
square avoids the singular pole of a pure O-grid (the figure above).

`PipeSpec(n_outer=8)` cuts the same mesh along its middle grid lines
into 8 corners.  It changes the blocks, not the resolution, and junctions
need the default 4 ([the API reference](../api/cross-sections.md#cross-section-specification)).

*Background:* [task 0139](../tasks/0139-relative-plate-tolerance.md)

### Rectangular ducts

```python
# 2:1 duct, 0.2 wide (along the frame's right) by 0.1 high (along up),
# walls graded to a first cell of 1 mm
PipeSpec(n_width=16, n_height=8).core("air", half_w=0.1, half_h=0.05, first_cell=0.001)
```

- **The H face.**  Since 0.4.0 a duct is one Cartesian patch by default:
  `n_width` cells along the width and `n_height` along the height,
  graded toward the walls by `first_cell=` or `radial_grading=`.  The
  O-H face converges badly on a rectangle; a Cartesian grid of the same
  cells converges at second order.
  `layout="oh"` with `n_radial=` keeps the O-H face.
- **Fittings.**  Ducts run through the sweeps (`Straight`, `Bend`,
  `MiterBend`, `SplinePipe`, `Closure`, `Reducer`), with or without
  shells, and take duct taps (`Tee(branch=…)`).  `Elbow` and `Wye` take
  circles only.
- **Shells** may have any outline, so a duct can carry a wall and
  lagging, and a pipe can sit in a rectangular block
  (`.shell(name, outer=RectShape(...))`).
- **Bends.**  `up` decides which side is the height.  `roll=0` bends
  across the height, the **easy way** for a wide, flat duct; `roll=90`
  bends across the width, the **hard way**.  A 2:1 duct matches itself
  only turned by 180°, so loops close modulo 180°.
- **Duct to pipe.**
  - `Transition` joins a duct to a circular pipe, or to a duct of
    another size, when the counts per side match (a circle's
    [`n_arc`](glossary.md#n_arc "Cells per quarter of the circumference, the same in every layer") equals the duct's `n_width` and `n_height`).
  - It changes every layer of a stack together, so an insulated pipe can
    become an insulated duct.
  - Between an O-H and an H duct of the same size, put a `Switch` (a
    `Transition` ending on an H duct embeds one).
- **Shoe taps.**  A duct tap whose branch leans downstream,
  `Tee(branch=…, angle=45)`, has its axis through the junction point on
  the duct's centreline.  So **the hole sits b·cot α downstream of that
  point**, where b is the tapped face's distance from the centreline.  On a
  0.1 m-high duct's wide face that is 0.05 m at 45°, 0.087 m at 30°.

The details (counts in a stack, the H face's grading, duct taps) are in
[the API reference, *Cross-section specification*](../api/cross-sections.md#cross-section-specification)
and [`Tee`](../api/fittings.md#fittings).

**A round pipe into a duct with unequal counts.**  A circle with one
count per arc, `arcs=[a, b, a, b]`, meets a duct with `n_width = a` and
`n_height = b`:

```python
pipe = PipeSpec().core("air", shape=CircleShape(0.06, arcs=[8, 4, 8, 4]), n_radial=3)
duct = PipeSpec(n_width=8, n_height=4).core("air", half_w=0.1, half_h=0.05)
asm = Assembly(pipe, direction=[1, 0, 0], up=[0, 0, 1])
asm.add(Straight(0.3, n_layers=6))
asm.add(Transition(duct, length=0.3, n_layers=6))     # ends on the H duct
asm.add(Straight(0.3, n_layers=6))
```

The pipe's cells are then uneven around it: 8 per arc on top and bottom,
4 at the sides.  `Straight`, `Bend`, `Reducer` and `Transition` take such
a circle; the other [fittings](glossary.md#fitting "One piece of a network: a Straight, Bend, Tee, Wye, Reducer …") reject it by name (`arcs_unsupported`).

*Background:* [task 0147](../tasks/0147-per-arc-counts-on-circles.md) · [research notes §7.11](../RESEARCH.md)

## Resolution and cell count

| Parameter | Controls | Set on |
|---|---|---|
| `n_arc` | cells per 90° arc (around the pipe) | `PipeSpec` |
| `n_radial` | cells across each layer | `.core()` / `.shell()` |
| `n_layers` | cells along the axis, per fitting | each fitting, or from `Assembly(axial_cell=…)` |

The mesh is structured, so its size is known exactly before meshing. A
cross-section has `n_arc² + 4·n_arc·Σn_radial` cells, multiplied by each
fitting's axial layers:

```python
asm.validate(max_cells=2_000_000)   # raises AssemblyError over budget
asm.cell_count()                    # total, without GMSH
asm.cell_counts()                   # per fitting
```

> **Refinement is cubic.** Doubling `n_arc`, every [`n_radial`](glossary.md#n_radial "Cells across one layer") and every [`n_layers`](glossary.md#n_layers "Cells along a fitting's axis")
> doubles the nodes in each direction, which gives **8× the cells** in 3-D. If
> you come from unstructured meshing, expect this rather than a linear increase.

### One density per network

`n_arc` and each layer's `n_radial` are fixed for a whole connected
network.  Every interface joins two faces with the same nodes, so a
tee's branch, a reducer's outlet and every fitting downstream carry the
inlet's counts.
- For rectangular ducts, `n_width` and `n_height` play the role of
  `n_arc`.
- What can differ is **radial grading**: a `Reducer` may change
  `radial_grading` or `first_cell` along its length.  That is how a
  smaller pipe gets its own wall cell.

The cost is cell size around the pipe.  A ring of `n_arc` cells per 90°
on a pipe of radius R has cells about π R / (2 · n_arc) wide at the wall.
At `n_arc` 8:

| Pipe | Radius | Cell width around the wall |
|---|---|---|
| 300 mm header | 0.15 m | 29.5 mm |
| 50 mm branch | 0.025 m | 4.9 mm |

The ratio is always the ratio of the radii.  What to do:
- **choose `n_arc` for the smallest pipe that matters**, and accept finer
  cells than needed around the large ones (cells grow as `n_arc²` in the
  core);
- **grade the walls** (`first_cell=`, and a grading-only `Reducer` after a
  branch) to set each pipe's wall cell;
- **mesh a much larger vessel separately** and couple it to the network
  in the solver (OpenFOAM's AMI, for example).

A `Reducer` whose outlet asks for other counts is rejected, with this
section as its hint.  Density changes are kept for later, as an
additive feature.

**A branch with its own wall cell.**  A tee's branch copies the main's
`n_radial` and grading, so its wall cell scales with r/R (the branch radius over the main's).  A `first_cell`
on the main is about halved on a branch at r/R 0.5.  A pipe tee takes
the branch's own:

```python
run, branch = asm.add(Tee(branch_length=0.1, branch_radius=0.025,
                          branch_first_cell=5e-4))
```

The branch run blends the wall cell linearly, from the main's at the
junction to `branch_first_cell` at the branch [port](glossary.md#port "A fitting's inlet or one of its outlets").
- An equal tee or a duct tap rejects the field.
- There, or for a change along a length, add a grading-only `Reducer`
  after the branch: the same radius, a spec with its own `first_cell`.
  It moves the grading along its length, and everything downstream uses
  the new spec:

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

*Background:* [decision 0003](../decisions/0003-drum-body-and-shell-nozzles.md) · [task 0131](../tasks/0131-branch-radial-grading.md)

### Along the axis

**A target cell length** in place of `n_layers` on every fitting: each
sweep fitting added without `n_layers` gets `ceil(L / axial_cell)`
layers (`L`: its centreline length), or more where it needs more to be
valid.  An explicit `n_layers` wins; `Elbow` and `MiterBend` have
defaults, so pass them `n_layers=None`.  `Tee` and `Wye` keep their own
counts ([the API reference, `Assembly`](../api/network.md#assembly)).

```python
asm = Assembly(pipe, direction=[1, 0, 0], up=[0, 0, 1], axial_cell=0.05)
asm.add(Straight(0.5))                         # 10 layers
asm.add(Bend(radius=0.3, angle=90))            # 0.471 / 0.05 → 10 layers
```

**Axial grading** is the ratio of consecutive axial cell lengths, inlet
to outlet: above 1, finest at the inlet (after a tee, say); below 1,
finest at the outlet.  The cell count is unchanged.  `MiterBend`, `Tee`
and `Wye` aren't graded ([the API reference, *Fittings*](../api/fittings.md#fittings)).

```python
asm.add(Straight(1.0, n_layers=20, axial_grading=1.1))   # first cell at the inlet
asm.add(Bend(radius=0.3, angle=90, n_layers=12, axial_grading=0.9))
```

### Convergence studies

`asm.refined(k)` returns a copy at k× the resolution in every direction.
`n_arc`, every `n_radial` and every axial count are multiplied by k.
Every grading ratio is replaced by its k-th root, so each coarse cell
splits into k cells of the same growth.  It has **k³× the cells**; the original is unchanged.

```python
levels = [asm, asm.refined(2), asm.refined(4)]   # 1×, 8×, 64× the cells
```

A spec built with `first_cell=` keeps its resolved progression, so the
refined first cell is smaller.  With wall functions that changes the
model at each level: see [From our validation](what-to-watch.md#from-our-validation-what-to-watch).

## How hexmesh meshes

Where the wall nodes come from, and what hexmesh changes in gmsh's mesh.

**The worst cell's fitting:** group the quality report by fitting, with
a shape metric:

```python
report = asm.check_quality("scaled_jacobian", threshold=0.6, by="fitting")
print(report.worst_region.name)    # e.g. "#3 Tee"
```

Accuracy comes from placing nodes on exact curves, not from OCC surfaces:
- bends, miter bends, reducers and spline pipes place one station per
  axial layer, so every wall node lies on an exact station curve;
- miter cuts are the exact ellipse where the two pipes meet;
- tee and wye wall nodes are projected onto the analytic wall after
  surface meshing.
  The OCC surfaces underneath stay approximate, and the faces between
  the nodes are chords: about 1 % of the radius at the wye's crotch
  crease at `n_arc` 8;
- the one known exception: a multi-layer `Straight`'s interior wall
  nodes lie on a filled surface, up to 0.7 % of the radius off (an open
  follow-up).

**What hexmesh changes in gmsh's mesh.**  gmsh creates every element
and places every node.  hexmesh then moves wall nodes at junctions onto
the exact pipe walls, and reports each move.  At `order=2` it also
places the high-order wall nodes there, and a bend's on its arcs.

After `mesh()`, three places list, per fitting, how many nodes moved and
the largest move (in metres, wall radii and cell edge lengths), or
"none": `asm.corrections`, the quality report
(`print(asm.check_quality())`) and the `hexmesh build` result:

| Fitting | Typical moves |
|---|---|
| straight; bend at first order | none |
| bend at `order=2` | its high-order nodes onto the arcs: up to 3 % of the radius (90° bend of radius 3 R, 6 cells along it) |
| tee | wall nodes by a small fraction of a cell |
| wye | the crotch by a few cells' worth |

A move of more than one wall radius also warns.

*Background:* [decision 0029](../decisions/0029-wall-exactness-by-node-projection.md) · [task 0051](../tasks/0051-exact-junction-walls.md) · [task 0012](../tasks/0012-miter-bend-and-elbow.md) · [decision 0046](../decisions/0046-gmsh-meshes-hexmesh-corrects.md)

---

**Next:** [Into a solver](solvers.md) · [Back to the guide](../GUIDE.md)
