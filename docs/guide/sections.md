# Cross-sections and resolution

What a cross-section is made of (a fluid core and its shells), circular and rectangular sections, and how the density parameters set the cell count.  Doubling every density parameter gives **8× the cells** in 3-D, not 2×.

## Cross-section specification

**Lengths are in metres.**  For a source in other units, multiply by a
constant from `hexmesh.units` (`m`, `cm`, `mm`, `um`, `inch`, `ft`):

```python
from hexmesh.units import cm, inch
PipeSpec(n_arc=8).core("blood", radius=1.325 * cm, n_radial=6)
PipeSpec(n_arc=6).core("fluid", radius=2 * inch, n_radial=4)
```

Don't work in a unit of your own (millimetres written as metres):
hexmesh isn't quite scale-free (see [Current limitations](limitations.md)).  For a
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
([RESEARCH §7.11](../RESEARCH.md)).  For the O-H face (a centre rectangle and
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
model at each level: see [From our validation](what-to-watch.md#from-our-validation-what-to-watch).

---

**Next:** [Into a solver](solvers.md) · [Back to the guide](../GUIDE.md)
