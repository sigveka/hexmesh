# Building networks

Every fitting, how fittings join into a network and branch, inlet and outlet runs, starting at a drum nozzle, and saving a network to a file.

## Fittings

| Fitting | Use |
|---|---|
| `Straight(length, n_layers, axial_grading=1, stack_changes=())` | Straight run. `stack_changes` ends or starts outer layers inside it (see [Insulation gaps](solvers.md#insulation-gaps)) |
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

---

**Next:** [Cross-sections and resolution](sections.md) · [Back to the guide](../GUIDE.md)
