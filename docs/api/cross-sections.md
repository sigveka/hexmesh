# Cross-sections

## Cross-section specification

A `PipeSpec` is a concentric layer stack: a core, then shells, each from
the previous outline to its own.  Outlines are circles (`CircleShape`)
and rectangles (`RectShape`), in any order.

The examples on this page start from:

```python
from hexmesh import Assembly, PipeSpec, Transition
from hexmesh.core.shape import CircleShape, RectShape
```

**Which fittings take which sections:**

| Section | Fittings |
|---|---|
| any stack of circle and rectangle outlines | the sweeps: `Straight`, `Bend`, `MiterBend`, `SplinePipe`, `Closure`, `Reducer`; bend radii are checked against the outermost outline |
| every outline circular | also `Elbow`, `Wye`, drum nozzles, and `Tee` as a pipe tee |
| a rectangular core (H or O-H) | the sweeps, `Reducer` (to another size), `Transition` (to a circle, or to another rectangle), `Switch`, and `Tee` as a duct tap (rectangular or round branch, or full-width); `Elbow` (ASME pipe schedules) and `Wye` reject ducts |
| a circle with per-arc counts | `Straight`, `Bend`, `Reducer`, `Transition`; every other fitting, junctions included, raises `arcs_unsupported` naming the fitting |
| `n_outer = 8` | every sweep (`Straight`, `Bend`, `Elbow`, `MiterBend`, `SplinePipe`, `Closure`, `Reducer`, `Transition`), with circular and O-H rectangular layers; junctions and the H layout need `n_outer = 4` |

**Cells per section:**

| Core | Cells |
|---|---|
| H rectangle | `n_width·n_height` |
| O-H rectangle | `n_width·n_height + 2·(n_width + n_height)·n_radial` |
| H rectangle with shells | `n_width·n_height + 2·(n_width + n_height)·Σ n_radial` over the shells |

### PipeSpec

A builder for a concentric layer stack.

<picture><source media="(prefers-color-scheme: dark)" srcset="../gallery/img/insulated_tee_section_annotated-dark.png"><img src="../gallery/img/insulated_tee_section_annotated.png" alt="The README&#x27;s insulated tee in cross-section.  The fluid core is a 6 by 6 cell H square (n_arc by n_arc) inside an O ring of 5 cells across (its n_radial).  Around it, the steel shell is 2 cells across and the insulation shell 3.  One arc of the outer circle, between two of the four structural corners, has n_arc = 6 cells."></picture>

```python
PipeSpec(*,
    n_arc: int | None = None,
    n_width: int | None = None,
    n_height: int | None = None,
    arc_bump: float = 1.0,
    rot: float = 0.0,
    n_outer: int = 4,
)
```

```python
pipe = PipeSpec(n_arc=8).core("fluid", radius=0.05, n_radial=4).shell("steel", dR=0.005, n_radial=2)
```

**Parameters**

*Density: resolution only, scaled by `refined(k)`*

| Name | Type | Default | Meaning |
|---|---|---|---|
| `n_arc` | `int \| None` | `None` | cells per 90° arc, shared by all layers (circular cores); **one per network**: every connected fitting has the same |
| `n_width` | `int \| None` | `None` | cells along the width of a rectangular core, or a circle's first arc count (`arcs=[n_width, n_height, n_width, n_height]`); one per network |
| `n_height` | `int \| None` | `None` | cells along the height, likewise |
| `arc_bump` | `float` | `1.0` | angular bump factor (1 = uniform) |

*Topology: where the conformal interfaces land; fixed for a network*

| Name | Type | Default | Meaning |
|---|---|---|---|
| `rot` | `float` | `0.0` | rotation of the O-H corners, in degrees; for a rectangle, of the whole rectangle |
| `n_outer` | `int` | `4` | structural corners: 4, or 8 (the 4-corner face cut along its middle grid lines) |

**Returns:** an empty stack; `.core()` and `.shell()` add layers and
return the spec.

**Details**

- **`n_outer = 8`** is the 4-corner mesh cut along its middle grid
  lines: 8 corners, the centre square in four, each ring patch in two.
  Every node and cell is the `n_outer = 4` mesh's, so it changes the
  blocks, not the resolution; each side's cell count must be even.
  `Assembly.corrections` records the nodes hexmesh sets on these faces
  (`sub_partition`).
- `PipeSpec.KIND` is `"concentric"`: the section kind every spec saves.
  Pipe-in-pipe and multi-core sections will be other kinds.

**Background:** `n_outer = 8`, decision [0005](../decisions/0005-n-outer-as-sub-partition.md) and task [0088](../tasks/0088-n-outer-sub-partition.md); section
kinds, decisions [0053](../decisions/0053-api-hardening-before-freeze.md) and [0035](../decisions/0035-future-pipe-in-pipe-and-multi-core-sections.md) (stage B).

### PipeSpec.core

The core: a circle, or a rectangle (an H face by default, or O-H).

```python
PipeSpec.core(
    name: str, *,
    shape: Shape | None = None,
    n_radial: int = 0,
    radial_grading: float | None = None,
    radius: float | None = None,
    half_w: float | None = None,
    half_h: float | None = None,
    first_cell: float | None = None,
    layout: str | None = None,
    wall_bump: tuple[float, float] | None = None,
) -> PipeSpec
```

```python
wall = PipeSpec(n_arc=8).core("fluid", radius=0.05, n_radial=8, first_cell=2e-4)
duct = PipeSpec(n_width=8, n_height=4).core("air", half_w=0.1, half_h=0.05, first_cell=1e-3)
oh = PipeSpec(n_width=8, n_height=4).core("air", half_w=0.1, half_h=0.05, n_radial=3, layout="oh")
```

**Parameters**

| Name | Type | Default | Meaning |
|---|---|---|---|
| `name` | `str` | required | the layer's (material's) name |
| `shape` | `Shape \| None` | `None` | a `CircleShape` or `RectShape`, instead of `radius` or `half_w`/`half_h` |
| `n_radial` | `int` | `0` | O-H cores: cells from the inner square (rectangle) to the outline; **one per network**, per layer.  None on an H core |
| `radial_grading` | `float \| None` | `None` | O-H: the radial progression (above 1 refines toward the inner side).  H: the wall growth ratio, the second cell from a wall over the first, on every side |
| `radius` | `float \| None` | `None` | a circular core's radius |
| `half_w` | `float \| None` | `None` | a rectangle's half-width, along the frame's `right` (needs `PipeSpec(n_width=…, n_height=…)`, or a `RectShape`) |
| `half_h` | `float \| None` | `None` | a rectangle's half-height, along `up` |
| `first_cell` | `float \| None` | `None` | the largest radial height of a cell at the wall, in place of `radial_grading` |
| `layout` | `str \| None` | `None` | a rectangle's layout: `"h"` (the default) or `"oh"`; circles are O-H |
| `wall_bump` | `tuple[float, float] \| None` | `None` | an H core's grading coefficients `(c_w, c_h)` for the `n_width` and `n_height` sides (< 1 refines toward the walls) |

**Returns:** the spec.

**Raises**

| Error | When |
|---|---|
| `ValueError` | no progression fits `first_cell` (for example `first_cell` ≥ the span); `n_radial=` on an H core (naming both fixes) |
| `TypeError` | `first_cell` together with `radial_grading`; `first_cell` on an O-H rectangle |

`n_radial` is one per network: a connected fitting can't change it,
while `radial_grading` and `first_cell` may change along a `Reducer`
([guide, *One density per network*](../guide/sections.md#one-density-per-network)).

#### Circular core

`first_cell` is solved where the core ring is thickest, so no wall cell
is larger.  It needs `n_outer` 4 or 8.

| Where | Span from the inner arc to the circle | Wall cell |
|---|---|---|
| mid-arc | 0.491 R (`hexmesh.core.shape.core_wall_span`) | `first_cell` |
| the corners | 0.4 R | about 0.81 × `first_cell` |

#### `first_cell` under refinement

O-H and H alike, `first_cell` is exact at the level where it is given.
It resolves there, to `radial_grading` on an O-H layer and to
`wall_bump` on an H core, and the spec stores the resolved grading.
`refined(k)` and `refine_spec_dict` keep it nested:

| Layer | Under `refined(k)` |
|---|---|
| O-H | `radial_grading` → `radial_grading ** (1/k)`: each one-sided cell splits into k of the same growth |
| H core | `wall_bump` as stored |

The refined levels' wall cell is the nested first cell, not
`first_cell / k`.  Pass `first_cell=` again on a refined spec to pin the
wall cell at that level instead.

#### Rectangular core

A rectangle of width `2·half_w` and height `2·half_h` is an H face by
default: one Cartesian patch with graded walls.  On the O-H face the
friction factor doesn't converge with refinement, and a Cartesian grid
of the same cells converges at second order.  `layout="oh"` with
`n_radial=` keeps the five-patch O-H face.

- **Symmetry period** (`spec.period_deg`): 90° for a square (`half_w ==
  half_h` and `n_width == n_height`), 180° for any other rectangle.
  Corners match, and loop twist is absorbed, modulo that period; a
  mismatch of exactly half of it is ambiguous and rejected.
- **"Easy way" and "hard way" bends.**  `up` sets which side is the
  height; a bend's `roll` sets its plane:

  | `roll` | Bends across | For a wide, flat duct | Radius must exceed |
  |---|---|---|---|
  | 0 (toward `up`) | the height | the easy way | `half_h` |
  | 90 | the width | the hard way | `half_w` |
  | splines and closures (the plane varies) | | | the half-diagonal |

- **Diameters.**  `extend_open_ends` measures a duct in hydraulic
  diameters, 4A / P_w = `4·half_w·half_h / (half_w + half_h)`.

#### H core

One Cartesian patch of `n_width × n_height` cells; `layout="h"` is
optional.  It has no ring, so no `n_radial`.  Its sides are graded
toward both walls by a two-sided `Bump`, given by one of these (none:
uniform):

| Given | Sets |
|---|---|
| `first_cell` | the end cell on every side, at all four walls |
| `radial_grading` | the wall growth ratio on every side |
| `wall_bump` | the coefficients themselves |

`first_cell` and `radial_grading` resolve to `wall_bump` when the spec is
built, one coefficient per side, and `to_dict` stores that, so a refined
series nests.

An H port joins an O-H port only through a `Switch` (or a `Transition`
with an H end, which embeds one).  Joined directly, the assembly rejects
the pair before GMSH as switch class 1, a pillow, and names `Switch`.

Every fitting that takes a rectangular port takes an H one: the sweeps,
`Switch`, `Transition` (one H end; a rectangle to a rectangle with H at
both ends is a `Reducer`, which changes `half_w` and `half_h` on H faces)
and `Tee` as a duct tap.  `Wye` takes circles only.

#### O-H rectangle

The circle's five-patch layout: a centre rectangle and a ring of uniform
thickness, `0.4·min(half_w, half_h)`, so every corner radial runs at 45°
to the walls.  `n_radial` is the cells across the ring.  `first_cell` is
not supported.  It stays for comparison and for saved descriptions.

**Background:** the H face, decision [0036](../decisions/0036-cartesian-rectangular-section.md) (option B) and tasks [0084](../tasks/0084-h-section-layout-and-sweeps.md),
[0085](../tasks/0085-oh-h-switch-and-transition.md), [0087](../tasks/0087-h-default-flip.md), RESEARCH [§7.11](../RESEARCH.md); duct taps, tasks [0057](../tasks/0057-duct-tee-rectangular-tap.md) and [0070](../tasks/0070-duct-tap-merge-into-tee.md); the symmetry period,
[DESIGN §6.1](../../DESIGN.md).

### PipeSpec.shell

A layer on top of the previous one, from that layer's outline to its
own.

```python
PipeSpec.shell(
    name: str, *,
    dR: float | None = None,
    n_radial: int | None = None,
    radial_grading: float | None = None,
    outer: Shape | None = None,
    first_cell: float | None = None,
) -> PipeSpec
```

A circle can sit in a rectangle, a rectangle in a circle, and a
rectangle in a rectangle, in any order and number of layers:

```python
# cable in a square filler in a round sheath
cable = (PipeSpec(n_arc=4).core("copper", radius=0.01, n_radial=3)
         .shell("filler", outer=RectShape(0.016, 0.016, n_width=4, n_height=4), n_radial=2)
         .shell("sheath", outer=CircleShape(0.028, n_arc=4), n_radial=2))

# a duct with a wall and lagging (an H core, walls graded)
lagged = (PipeSpec(n_arc=4).core("air", shape=RectShape(0.1, 0.05, n_width=4, n_height=4),
                                 radial_grading=1.2)
          .shell("wall", dR=0.002, n_radial=2).shell("lagging", dR=0.03, n_radial=3))
```

**Parameters**

| Name | Type | Default | Meaning |
|---|---|---|---|
| `name` |  |  | the layer's (material's) name |
| `dR` |  |  | the previous outline grown by `dR` (a circle's radius + `dR`; a rectangle's `half_w` and `half_h` + `dR`, sharp corners kept); give this or `outer` |
| `n_radial` |  |  | cells across the layer |
| `radial_grading` |  |  | the radial progression |
| `outer` |  |  | a new outline, `CircleShape` or `RectShape`; give this or `dR` |
| `first_cell` |  |  | the radial height of the cell at the layer's outer boundary, in place of `radial_grading` |

**Returns:** the spec.

**Raises**

| Code | When |
|---|---|
| `rect_stack_counts_unequal` (`ValueError`) | the outlines' counts don't fit (below); names the layer |

**Limits**

| Check | Limit |
|---|---|
| containment | each outline inside the next all round, by at least `limits.OUTLINE_MIN_GAP` (10⁻³) of the outer one's largest extent; `validate()` names the layer, the gap and its direction |
| `n_outer` with a rectangle in the stack | 4 or 8 |

**Details**

- **Ring.**  Each shell is four blocks, one per side.  Its corner lines
  leave the previous layer's corners away from the centre and end at the
  new outline: radially on a circle, at the corner in that quadrant on a
  rectangle.  A circle in a flat rectangle has skewed corner lines; a
  rectangle in a circle splits it into unequal arcs.
- **Counts.**  In a stack of rectangles every outline takes the core's
  `(n_width, n_height)`, which may differ: a 2:1 duct with lagging can be
  8 × 4 throughout.  Once a circle is in the stack, every outline has the
  same count on every side (`n_arc = n_width = n_height`), since a circle
  carries one count.  A circle with per-arc counts lifts that tie
  ([`CircleShape`](#circleshape)).
- **Symmetry period.**  That of the least symmetric outline: a circle in
  a 2:1 rectangle has period 180°.
- **`first_cell`.**  For a circle grown by `dR` it is exact all round.
  Otherwise it is solved on the ring's longest radial, so no wall cell is
  larger: the corner lines (`√2·dR` for a rectangle grown by `dR`), or,
  for a shell that changes shape, the longest line between corresponding
  points of the two outlines (`hexmesh.core.shape.longest_radial`).  The
  solver is `hexmesh.core.grading.progression_for_first_cell(thickness,
  n_cells, h)`.
- **On an H core** `.shell()` works as on a rectangular O-H one, with
  any outline.  The first shell's ring starts at the core's four
  corners, so its corner lines lie in the shell and the core stays one
  Cartesian patch.  Every ring's sides take the core's wall grading, so
  the lines across a thin wall stay straight.  In a shell that changes
  shape (a rectangle in a circle) the copied grading raises the ring's
  non-orthogonality: with a 4:1 core graded to a first cell of h/200
  inside a circle, the predicted 84° is rejected before GMSH.
- A saved `square_shell` loads as that ring; to build one, use
  `.shell(name, outer=RectShape(...))`.

**Background:** decisions [0026](../decisions/0026-layer-outlines.md), [0036](../decisions/0036-cartesian-rectangular-section.md) (option B), [0041](../decisions/0041-per-side-counts-on-rectangles.md); task [0086](../tasks/0086-h-ports-on-duct-junctions-and-shells.md); the
non-orthogonality tiers, task [0047](../tasks/0047-skewed-rectangle-quality-limit.md).

### PipeSpec.with_radii

The same circular stack with other radii.

```python
PipeSpec.with_radii(
    radii: list[float],
    radial_gradings: list[float] | None = None,
) -> PipeSpec
```

```python
thicker = pipe.with_radii([0.06, 0.008])
```

**Parameters**

| Name | Type | Default | Meaning |
|---|---|---|---|
| `radii` | `list[float]` | required | the core radius, then the shell thicknesses |
| `radial_gradings` | `list[float] \| None` | `None` | the radial gradings, core first |

**Returns:** a new spec.  Every count, name and the topology stay.
Stacks of `dR` shells only; extra shells beyond `radii` are dropped.

### PipeSpec.to_dict

The spec as a JSON description.

```python
PipeSpec.to_dict() -> JSONObject
```

```python
d = pipe.to_dict()
```

**Parameters:** none.

**Returns:** a dict.  `radial_grading` is stored as resolved, so a spec
built with `first_cell=` reloads with the same grading.  The core's
`layout` is written.

### PipeSpec.from_dict

A spec from its JSON description, or one written by hand.

```python
PipeSpec.from_dict(
    d: JSONObject,
) -> PipeSpec
```

```python
same = PipeSpec.from_dict(d)
```

**Parameters**

| Name | Type | Default | Meaning |
|---|---|---|---|
| `d` | `JSONObject` | required | the description: the core takes every keyword of `core()` (`first_cell`, `radius`, `half_w`, `half_h` …) and a shell every keyword of `shell()` |

**Returns:** the spec.  A description without `layout` loads as `"oh"`
and reproduces its mesh.

**Raises**

| Code | When |
|---|---|
| `spec_key_invalid` (`SpecError`) | a key that isn't known, or a required one missing (`core`, a core's `name`, a shell's `type` and `name`, a shape's `type`).  The key is in `value`, where it is in `where["field"]` (`core.first_cel`), and the keys allowed there in `limit` |

**Background:** strict reading, task [0221](../tasks/0221-cli-openfoam-and-strict-specs.md).

### CircleShape

A circular outline, with one count per arc or one per quadrant.

```python
CircleShape(
    radius: float, *,
    n_arc: int | None = None,
    arcs: tuple[int, ...] | None = None,
)
```

A round pipe into a 2:1 duct: 8 cells along the long sides, 4 along the
short.

```python
round_ = PipeSpec().core("air", shape=CircleShape(0.05, arcs=[8, 4, 8, 4]), n_radial=3)
duct2 = PipeSpec(n_width=8, n_height=4).core(
    "air", shape=RectShape(0.08, 0.04, n_width=8, n_height=4), n_radial=3, layout="oh")
asm = Assembly(round_)
asm.add(Transition(duct2, length=0.2, n_layers=8))
```

**Parameters**

| Name | Type | Default | Meaning |
|---|---|---|---|
| `radius` | `float` | required | the radius |
| `n_arc` | `int \| None` | `None` | cells per 90° arc |
| `arcs` | `tuple[int, ...] \| None` | `None` | each quadrant arc's count, corner *k* → *k* + 1, NE→NW first, instead of `n_arc`; saved as a list |

**Raises**

| Code | When |
|---|---|
| `arcs_with_n_arc` | both `n_arc` and `arcs` |
| `arcs_invalid` | arcs that aren't four whole counts |
| `arc_counts_not_opposite` | the O-H and H layouts: arcs other than `[a, b, a, b]` |
| `arc_counts_need_n_outer_4` | arcs on `n_outer = 8` |
| `shape_counts_mismatch` | a `PipeSpec` with `n_arc` around a circle with arcs |
| `counts_mismatch` | an outline in its stack without the same count on every side; names the layer |
| `arcs_unsupported` (`AssemblyError`) | a fitting other than `Straight`, `Bend`, `Reducer`, `Transition`; names it |

**Details**

- **What meshes:** opposite arcs equal, `arcs=[a, b, a, b]`, on
  `n_outer = 4`.  That circle has `a` cells along its top and bottom arcs
  and `b` along its sides, so it meets a rectangle with `n_width = a`,
  `n_height = b`, in a stack or through a `Transition`.  The field takes
  any four counts; the layouts reject other patterns.
- **The spec's counts:** such a circle sets the spec's `n_width` and
  `n_height`, as a rectangle does; give the `PipeSpec` no `n_arc`.  Four
  equal counts are the same circle as `n_arc`.
- **Density:** the arcs are density, like a duct's `n_width`/`n_height`
  (one per network): the face's signature is that of an O-H rectangle
  with the same counts, and `refined(k)` multiplies every arc by k and
  nests.  A topology `pattern` comes with general arcs.

**Background:** decision [0041](../decisions/0041-per-side-counts-on-rectangles.md); task [0147](../tasks/0147-per-arc-counts-on-circles.md).

### RectShape

A rectangular outline.

```python
RectShape(
    half_w: float,
    half_h: float, *,
    n_width: int,
    n_height: int,
)
```

```python
box = RectShape(0.016, 0.016, n_width=4, n_height=4)
```

**Parameters**

| Name | Type | Default | Meaning |
|---|---|---|---|
| `half_w` | `float` | required | the half-width, along the frame's `right` |
| `half_h` | `float` | required | the half-height, along `up` |
| `n_width` | `int` | required | cells along the width |
| `n_height` | `int` | required | cells along the height |

### Other names

The pieces a `PipeSpec` is made of.  Build sections with `PipeSpec`;
these appear in what it returns and in tracebacks.

| Name | Is |
|---|---|
| `LayerSpec(name, *, dR, n_radial, radial_grading=1.0, outer=None)` | one shell layer of a stack, as `PipeSpec.shell` records it |
| `BundleSpec(pipe, *, nx, ny, shell_name="shell")` | a rectangular tiled array of identical pipe cells |
| `MaterialGraph()` | the materials and the conformal interfaces between them, in stack order |
| `CrossSection` | gmsh's entity tags for one layer of a built section: its patches, outer corners and sides, shape and plane |
| `BoundaryType` | a layer's outer boundary: `CIRCULAR` arcs, onto which a ring can stack, or `SQUARE` lines |
