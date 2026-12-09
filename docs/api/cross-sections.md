# Cross-sections

## Cross-section specification

### PipeSpec

```python
PipeSpec(
    *,
    n_arc: int | None = None,
    n_width: int | None = None,
    n_height: int | None = None,
    arc_bump: float = 1.0,
    rot: float = 0.0,
    n_outer: int = 4,
)
```

A builder for a concentric layer stack.

| Parameter | Meaning |
|---|---|
| `n_arc` | cells per 90° arc, shared by all layers (circular cores); **one per network**: every connected fitting has the same |
| `n_width`, `n_height` | cells along the width and the height of a rectangular core, or a circle's two arc counts (`arcs=[n_width, n_height, n_width, n_height]`, below); one per network, as `n_arc` |
| `arc_bump` | angular bump factor (1 = uniform) |
| `rot` | rotation of the O-H corners, in degrees; for a rectangle, of the whole rectangle |
| `n_outer` | structural corners: 4, or 8, the 4-corner face cut along its middle grid lines (the same mesh; sweeps only, see below) |

**`n_outer = 8`** (decision 0005, task 0088) is the 4-corner mesh cut
along its middle grid lines: 8 corners, the centre square in four, each
ring patch in two.  Every node and cell is the `n_outer = 4` mesh's, so
it changes the blocks, not the resolution; each side's cell count must
be even.  It works on every sweep (`Straight`, `Bend`, `Elbow`,
`MiterBend`, `SplinePipe`, `Closure`, `Reducer`, `Transition`), with
circular and O-H rectangular layers.  Junctions (`Tee`, duct taps,
`Wye`) and the H layout need `n_outer = 4`.  `Assembly.corrections`
records the nodes hexmesh sets on these faces (`sub_partition`).

`PipeSpec.KIND` is `"concentric"`: the section kind every spec saves
(decision 0053).  Pipe-in-pipe and multi-core sections (decision 0035
stage B) will be other kinds.

#### `.core(name, *, radius=..., n_radial=..., radial_grading=1.0, first_cell=None)`

The circular core. A `CircleShape(radius, n_arc=…)` can be passed as `shape=`
instead of `radius=`; so can a circle with per-arc counts,
`CircleShape(radius, arcs=[a, b, a, b])` (below). `n_radial` is the cells from the inner square to
the circle, and `radial_grading` the radial progression (above 1 refines toward the
inner side).  `n_radial` is **one per network**, per layer: a connected
fitting can't change it, while `radial_grading` and `first_cell` may change along a
`Reducer` ([guide, *One density per network*](../guide/sections.md#one-density-per-network)).

`first_cell` replaces `radial_grading` with the largest radial height of a cell at
the circle, the pipe wall. The core ring is thickest at mid-arc, 0.491 R
from the inner arc to the circle
(`hexmesh.core.shape.core_wall_span`), and the progression is solved
there. So no wall cell is larger than `first_cell`, and the cells at the
corners (span 0.4 R) are about 0.81× it. It needs `n_outer` 4 or 8. It raises
`ValueError` if no progression fits (for example `first_cell` ≥ the span),
and `TypeError` together with `radial_grading`.

**`first_cell` under refinement** (O-H and H alike): `first_cell` is exact
at the level where it is given.  It is resolved there, to `radial_grading` on an O-H
layer and to `wall_bump` on an H core, and the spec stores the resolved
grading.  `refined(k)` and `refine_spec_dict` keep it nested: an O-H
`radial_grading` → `radial_grading ** (1/k)`, which splits each one-sided cell into k of the
same growth, and an H core's `wall_bump` as stored.  The refined levels'
wall cell is the nested first cell, not `first_cell / k`.  Pass
`first_cell=` again on a refined spec to pin the wall cell at that level
instead.

#### `.shell(name, *, dR=None, n_radial, radial_grading=1.0, outer=None, first_cell=None)`

A layer on top of the previous one, from that layer's outline to its own
(decision 0026). Give exactly one of:

- `dR`: the previous outline grown by `dR` (a circle's radius + `dR`; a
  rectangle's `half_w` and `half_h` + `dR`, sharp corners kept);
- `outer`: a new outline, `CircleShape(radius, n_arc=…)` or
  `RectShape(half_w, half_h, n_width=…, n_height=…)`.

So a circle can sit in a rectangle, a rectangle in a circle, and a
rectangle in a rectangle, in any order and number of layers:

```python
from hexmesh import PipeSpec
from hexmesh.core.shape import CircleShape, RectShape

# cable in a square filler in a round sheath
(PipeSpec(n_arc=4).core("copper", radius=0.01, n_radial=3)
 .shell("filler", outer=RectShape(0.016, 0.016, n_width=4, n_height=4), n_radial=2)
 .shell("sheath", outer=CircleShape(0.028, n_arc=4), n_radial=2))

# a duct with a wall and lagging (an H core, walls graded)
(PipeSpec(n_arc=4).core("air", shape=RectShape(0.1, 0.05, n_width=4, n_height=4), radial_grading=1.2)
 .shell("wall", dR=0.002, n_radial=2).shell("lagging", dR=0.03, n_radial=3))
```

- **Ring.** Each shell is four blocks, one per side. Its corner lines
  leave the previous layer's corners away from the centre and end at the
  new outline: radially on a circle, at the corner in that quadrant on a
  rectangle. A circle in a flat rectangle has skewed corner lines; a
  rectangle in a circle splits it into unequal arcs.
- **Counts.** In a stack of rectangles every outline takes the core's
  `(n_width, n_height)`, which may differ: a 2:1 duct with lagging can be
  8 × 4 throughout (decision 0041). Once a circle is in the stack, every
  outline has the same count on every side (`n_arc = n_width = n_height`),
  since a circle carries one count. Any stack with a rectangle has
  `n_outer` 4 or 8. `ValueError` (`rect_stack_counts_unequal`) names the
  layer.  A circle with per-arc counts lifts that tie: see below.

#### Per-arc counts: `CircleShape(radius, arcs=[…])`

`arcs` gives each quadrant arc its own count, corner *k* → *k* + 1,
NE→NW first, instead of `n_arc` (decision 0041, task 0147).  It is saved
as a list.

- **What meshes today:** opposite arcs equal, `arcs=[a, b, a, b]`, on
  `n_outer = 4`.  That circle has `a` cells along its top and bottom
  arcs and `b` along its sides, so it meets a rectangle with
  `n_width = a`, `n_height = b`, in a stack or through a `Transition`.
  The field takes any four counts; the O-H and H layouts reject other
  patterns (`arc_counts_not_opposite`), and `n_outer = 8` too
  (`arc_counts_need_n_outer_4`).
- **The spec's counts:** such a circle sets the spec's `n_width` and
  `n_height`, as a rectangle does; give the `PipeSpec` no `n_arc`
  (`shape_counts_mismatch`).  Every outline in its stack has the same
  count on every side (`counts_mismatch` names the layer).  Four equal
  counts are the same circle as `n_arc`.
- **Density:** the arcs are density, like a duct's `n_width`/`n_height`
  (one per network): the face's signature is that of an O-H rectangle
  with the same counts, and `refined(k)` multiplies every arc by k and
  nests (decision 0041).  A topology `pattern` comes with general arcs.
- **Fittings opt in:** `Straight`, `Bend`, `Reducer` and `Transition`
  take it.  Every other fitting, the junctions included, raises
  `AssemblyError` (`arcs_unsupported`), naming the fitting.
- `CircleShape(radius, n_arc=…, arcs=…)` raises `arcs_with_n_arc`; arcs
  that aren't four whole counts, `arcs_invalid`.

```python
from hexmesh.core.shape import CircleShape, RectShape

# a round pipe into a 2:1 duct: 8 cells along the long sides, 4 along the short
pipe = PipeSpec().core("air", shape=CircleShape(0.05, arcs=[8, 4, 8, 4]), n_radial=3)
duct = PipeSpec(n_width=8, n_height=4).core("air", shape=RectShape(0.08, 0.04, n_width=8, n_height=4), n_radial=3,
                                          layout="oh")
```
- **Containment.** Each outline lies inside the next all round, by at
  least `limits.OUTLINE_MIN_GAP` (10⁻³) of the outer one's largest
  extent. `validate()` names the layer, the gap and its direction.
- **Symmetry period.** That of the least symmetric outline: a circle in a
  2:1 rectangle has period 180°.
- **`first_cell`** sets the radial height of the cell at the layer's outer
  boundary in place of `radial_grading`. For a circle grown by `dR` it is exact all
  round. Otherwise it is solved on the ring's longest radial, so no wall
  cell is larger: the corner lines (`√2·dR` for a rectangle grown by `dR`),
  or, for a shell that changes shape, the longest line between
  corresponding points of the two outlines
  (`hexmesh.core.shape.longest_radial`). The solver is
  `hexmesh.core.grading.progression_for_first_cell(thickness, n_cells, h)`.

`.square_shell()` is gone: use `.shell(name, outer=RectShape(...))`.
Spec files that contain one still load, as that ring.

#### `.core(name, *, half_w=..., half_h=..., first_cell=None, radial_grading=None)` — rectangular duct

A rectangular core of width `2·half_w` along the frame's `right` and height
`2·half_h` along `up` (needs `PipeSpec(n_width=…, n_height=…)`, or a
`RectShape`). **Since 0.4.0 it is an H face by default:** one Cartesian
patch with graded walls (below; decision 0036, task 0087). On the O-H
face the friction factor doesn't converge with refinement, and a
Cartesian grid of the same cells converges at second order
([RESEARCH §7.11](../RESEARCH.md)). `layout="oh"` with `n_radial=` keeps the
five-patch O-H face; `n_radial=` alone is a `ValueError` naming both fixes.
Circles stay O-H.

- **Symmetry period** (DESIGN §6.1, `spec.period_deg`): 90° for a square
  (`half_w == half_h` and `n_width == n_height`), 180° for any other
  rectangle. Corners match, and loop twist is absorbed, modulo that
  period; a mismatch of exactly half of it is ambiguous and rejected.
- **"Easy way" and "hard way" bends.** `up` sets which side is the
  height; a bend's `roll` sets its plane. `roll=0` bends toward `up`,
  across the height: the easy way for a wide, flat duct. `roll=90` bends
  across the width: the hard way. The centreline radius must exceed the
  duct's half-extent in the bend plane (`half_h` for roll 0, `half_w` for
  roll 90). Splines and closures, whose bend plane varies, are checked
  against the half-diagonal.
- **Fittings.** `Straight`, `Bend`, `MiterBend`, `SplinePipe`,
  `Closure`, `Reducer` (to another size), `Transition` (to a circle,
  or to another rectangle) and `Tee` as a duct tap (a rectangular or
  round branch, or a full-width tap; tasks 0057, 0070, under `Tee`).
  `Elbow` (ASME pipe schedules) and `Wye` reject ducts.
- **Diameters.** `extend_open_ends` measures a duct in hydraulic
  diameters, 4A / P_w = `4·half_w·half_h / (half_w + half_h)`.
- **Cells.** H: `n_width·n_height` per section. O-H:
  `n_width·n_height + 2·(n_width + n_height)·n_radial`.

#### `.core(name, *, half_w=..., half_h=..., n_radial=..., radial_grading=1.0, layout="oh")` — O-H duct

The rectangle with the circle's five-patch O-H layout: a centre
rectangle and a ring of uniform thickness, `0.4·min(half_w, half_h)`, so
every corner radial runs at 45° to the walls. `n_radial` is the cells across
the ring. `first_cell` is not supported (`TypeError`). The default
before 0.4.0; it stays for comparison and for saved descriptions.

#### `.core(name, *, half_w=..., half_h=..., layout="h", first_cell=None, radial_grading=None, wall_bump=None)` — H duct

The rectangle as one Cartesian patch of `n_width × n_height` cells
(decision 0036; tasks 0084, 0087): the default, so `layout="h"` is
optional. An H core has no ring, so no `n_radial` (`ValueError` naming both
fixes). Its sides are graded toward both walls by a two-sided `Bump`,
given by one of (none: uniform):

- `first_cell`: the end cell on every side, at all four walls;
- `radial_grading`: the wall growth ratio, the second cell from a wall over the
  first, on every side;
- `wall_bump=(c_w, c_h)`: the coefficients themselves, for the `n_width`
  and `n_height` sides (< 1 refines toward the walls).

`first_cell` and `radial_grading` resolve to `wall_bump` when the spec is built,
one coefficient per side, and `to_dict` stores that, so a refined series
nests.

An H port joins an O-H port only through a `Switch` (or a `Transition`
with an H end, which embeds one; task 0085).  Joined directly, the
assembly rejects the pair before GMSH as switch class 1, a pillow, and
names `Switch`.

**Shells** (task 0086). `.shell()` works on an H core as on a rectangular
O-H one, with any outline (decision 0026). The first shell's ring starts
at the core's four corners, so its corner lines lie in the shell and the
core stays one Cartesian patch (decision 0036, option B). Every ring's
sides take the core's wall grading, so the lines across a thin wall stay
straight. In a shell that changes shape (a rectangle in a circle) the
copied grading raises the ring's non-orthogonality: with a 4:1 core
graded to a first cell of h/200 inside a circle, the predicted 84° is
rejected before GMSH (the 0047 tiers).

**Fittings on an H core.** Every fitting that takes a rectangular port
takes an H one: the sweeps, `Switch`, `Transition` (one H end; a
rectangle to a rectangle with H at both ends is a `Reducer`, which
changes `half_w` and `half_h` on H faces) and `Tee` as a duct tap
(below). `Wye` takes circles only.

Cells: `n_width·n_height + 2·(n_width + n_height)·Σ n_radial` over the shells, per
section.

`spec.to_dict()` / `PipeSpec.from_dict(d)` serialise a spec.  `radial_grading` is
stored as resolved, so a spec built with `first_cell=` reloads with the
same grading.  The core's `layout` is written; a description without it
(written before 0.4.0) loads as `"oh"` and reproduces its mesh.
`from_dict` also reads a description written by hand: the core takes
every keyword of `core()` (`first_cell`, `radius`, `half_w`, `half_h`
…) and a shell every keyword of `shell()`.  It is strict (task 0221): a
key that isn't known, or a required one missing (`core`, a core's
`name`, a shell's `type` and `name`, a shape's `type`), raises
`SpecError` with code `spec_key_invalid`.  The error gives the key in
`value`, where it is in `where["field"]` (`core.first_cel`), and the
keys allowed there in `limit`.

`spec.with_radii(radii, radial_gradings=None)` gives the same circular stack
with core radius `radii[0]` and shell thicknesses `radii[1:]` (and,
if given, radial gradings `radial_gradings`, core first).  Every count, name and
the topology stay.  Stacks of `dR` shells only; extra shells beyond
`radii` are dropped.

The assembly supports any stack of circle and rectangle outlines through
the sweep fittings (`Straight`, `Bend`, `MiterBend`, `SplinePipe`,
`Closure`, `Reducer`); bend radii are checked against the outermost
outline. `Elbow`, `Tee`, `Wye` and drum nozzles need every outline
circular.
