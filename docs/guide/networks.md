# Building networks

Every fitting, how fittings join into a network and branch, inlet and outlet runs, starting at a drum nozzle, and saving a network to a file.

## Fittings

| Fitting | Use |
|---|---|
| `Straight(length, n_layers)` | A straight run.  `stack_changes=` ends or starts outer layers inside it ([Insulation gaps](solvers.md#insulation-gaps)) |
| `Bend(radius, angle, n_layers)` | A circular-arc bend, toward `up` by default; `roll=` (degrees) turns its plane about the axis, or `toward=(x, y, z)` names the direction.  Takes `stack_changes=` too |
| `Elbow(angle=90, schedule="long")` | A butt-weld elbow: a `Bend` of radius 1.5 D (`"long"`) or 1 D (`"short"`), D the outer diameter |
| `MiterBend(radius, angle, n_cuts=1)` | A segmented bend of straight pieces, with `Bend(radius, angle)`'s ports |
| `Reducer(outlet, length, n_layers)` | A concentric cone to another radius.  Radii and radial grading may change; `n_arc`, `n_radial` and the layer stack may not |
| `Transition(outlet, length, n_layers)` | Circle ↔ rectangle, or rectangle ↔ rectangle, in every layer; equal counts per side |
| `Switch(length)` | A duct's O-H section ↔ its H section; the rectangle stays |
| `SplinePipe(points, n_layers)` | A pipe along a cubic spline; `points[0]` is the inlet |
| `Tee(run_length, branch_length, branch_radius)` | A side-branch tee; returns `(main, branch)`.  The branch points along `up`, rolled by a multiple of 90°, or `toward` a direction |
| `Wye(angle, run_length, branch_length)` | A symmetric Y-junction; returns `(left, right)` |
| `Closure(n_layers)` | A smooth run between two existing interfaces, for loops (`close()`) |

Every parameter, range and error is in [API.md, *Fittings*](../../API.md#fittings).
Every angle is in degrees, `PipeSpec(rot=…)` included.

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

# close(source, target, fitting) joins two open interfaces, e.g. a loop:
# asm.close(asm.interfaces[-1], asm.inlet, Closure(n_layers=24))
```

Validation runs before anything is built.  It rejects, naming the
[fitting](glossary.md#fitting "One piece of a network: a Straight, Bend, Tee, Wye, Reducer …"):
- mismatched cross-sections at an [interface](glossary.md#interface "The face two fittings share at a port, built once");
- bends tighter than the pipe;
- miter cuts outside 1–90°;
- reducers that change more than radii;
- closures that would kink;
- an assembly over `validate(max_cells=...)`.

**Equal tees.**  A `Tee` whose `branch_radius` equals the main's builds
its junction around a cube square to all three pipes.
- Leave `run_length` out and it resolves what the cube needs (1.27 R
  each side of the centre for a bare pipe).
- It is square, centred and first order only.
- Its quality falls as [`n_arc`](glossary.md#n_arc "Cells per quarter of the circumference, the same in every layer") rises: the min [scaled Jacobian](glossary.md#scaled-jacobian "A cell's worst corner, 1 for a right angle, 0 or less folded") is 0.511 at `n_arc` 8
  and 0.305 at 48, still above the 0.3 warning tier.  Above 48,
  `validate()` warns before meshing ([API.md, `Tee`](../../API.md#fittings),
  with the measured table).
- Equal laterals aren't built yet; a branch up to `TEE_MAX_RATIO` (0.95)
  R leans at any angle the tee allows.

## Inlet and outlet runs

CFD boundary conditions want straight pipe before and after the region of
interest.  Add it in diameters, before building:

```python
asm.extend_open_ends(upstream=5, downstream=10)   # 5 D before, 10 D after each outlet
```

The diameter is that of each end's flow core (for a duct, the hydraulic
diameter 4A / P).  The patch names (`fluid_inlet`, `fluid_outlet`, named
ends) stay the same.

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
inside the [shell](glossary.md#core-and-shell "The layers around the core, inner first: a pipe wall, insulation") or head, nozzles that are too large, and footprints that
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
