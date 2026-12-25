# Fittings

## Overview

| Fitting | What it is | In the gallery |
|---|---|---|
| [`Straight`](#straight) | a straight run of pipe | <picture><source media="(prefers-color-scheme: dark)" srcset="../gallery/img/insulated_pipe-dark.png"><img src="../gallery/img/insulated_pipe.png" width="160" alt="insulated_pipe"></picture> |
| [`Bend`](#bend) | a smooth turn of a given radius and angle | <picture><source media="(prefers-color-scheme: dark)" srcset="../gallery/img/smooth_bend-dark.png"><img src="../gallery/img/smooth_bend.png" width="160" alt="smooth_bend"></picture> |
| [`Elbow`](#elbow) | a standard bend: long (1.5 D) or short (1 D) radius | <picture><source media="(prefers-color-scheme: dark)" srcset="../gallery/img/pipe_network-dark.png"><img src="../gallery/img/pipe_network.png" width="160" alt="pipe_network"></picture> |
| [`MiterBend`](#miterbend) | a turn in straight pieces, cut at planar joints | <picture><source media="(prefers-color-scheme: dark)" srcset="../gallery/img/miter_bend-dark.png"><img src="../gallery/img/miter_bend.png" width="160" alt="miter_bend"></picture> |
| [`Reducer`](#reducer) | a change of radius: a cone or a profile | <picture><source media="(prefers-color-scheme: dark)" srcset="../gallery/img/reducer_network-dark.png"><img src="../gallery/img/reducer_network.png" width="160" alt="reducer_network"></picture> |
| [`Transition`](#transition) | a change of section shape: a circle to a rectangle, or a rectangle to another | <picture><source media="(prefers-color-scheme: dark)" srcset="../gallery/img/duct_transition-dark.png"><img src="../gallery/img/duct_transition.png" width="160" alt="duct_transition"></picture> |
| [`Switch`](#switch) | a change of a rectangular duct's section between the O-H and H layouts | <picture><source media="(prefers-color-scheme: dark)" srcset="../gallery/img/duct_switch-dark.png"><img src="../gallery/img/duct_switch.png" width="160" alt="duct_switch"></picture> |
| [`SplinePipe`](#splinepipe) | a pipe along a smooth curve through points | <picture><source media="(prefers-color-scheme: dark)" srcset="../gallery/img/spline_pipe-dark.png"><img src="../gallery/img/spline_pipe.png" width="160" alt="spline_pipe"></picture> |
| [`Tee`](#tee) | a branch off a main: a run and a branch outlet | <picture><source media="(prefers-color-scheme: dark)" srcset="../gallery/img/tee-dark.png"><img src="../gallery/img/tee.png" width="160" alt="tee"></picture> |
| [`Wye`](#wye) | a split into two equal daughters, left and right | <picture><source media="(prefers-color-scheme: dark)" srcset="../gallery/img/wye-dark.png"><img src="../gallery/img/wye.png" width="160" alt="wye"></picture> |
| [`Closure`](#closure) | a smooth run between two existing open ends: it closes a loop | <picture><source media="(prefers-color-scheme: dark)" srcset="../gallery/img/loop-dark.png"><img src="../gallery/img/loop.png" width="160" alt="loop"></picture> |

A fitting fills between interfaces the assembly built; it never builds
its own interface faces.

`hexmesh.interchange` has network-model parts with some of the same names
(`Straight`, `Bend`, `Reducer`, `Transition`).  A part is what an
importer read; the builder turns it into the fitting of the same name
([Readers and interchange](interchange.md)).

Writing a fitting of your own: [For a fitting's author](#for-a-fittings-author), at the end.

The examples on this page start from:

```python
from hexmesh import (Assembly, Bend, Closure, Elbow, MiterBend, PipeSpec, Profile,
                     Reducer, SplinePipe, Straight, Switch, Tee, Transition, Wye)
from hexmesh.core.shape import RectShape

pipe = PipeSpec(n_arc=8).core("fluid", radius=0.05, n_radial=4)
```

### Axial grading

`axial_grading` is the ratio of consecutive axial cell lengths, inlet →
outlet (GMSH's "Progression" law).  Above 1 refines toward the inlet,
below 1 toward the outlet.  The cell count doesn't change.

| Fitting | Grading |
|---|---|
| `Straight` | grades its axial curves |
| `Bend`, `Elbow`, `Reducer`, `Transition` | spaces its stations (one per layer) by the same law |
| `SplinePipe`, `Closure` | spaces its stations by the law, in arc length plus turning angle |
| `MiterBend`, `Tee`, `Wye` | not graded |

### Layer termination

`Straight` and `Bend` take `stack_changes=((i, spec), …)`: from axial
cell `i` on (`0 < i < n_layers`), the stack is `spec`.

- Each change adds or removes whole outermost layers.  The remaining
  layers keep their names, radii, `n_radial` and grading.  `validate()`
  checks this before GMSH and names the fitting and the layer.
- The station face at a change is built with the fuller stack.  The
  ending layer's annulus there becomes `{layer}_end`.
- `ports()` returns the last stack for the outlet.
- `cell_count()` counts each layer only in the cells where it is present.
- In a `Straight`, a change adds an internal station.  The axial
  progression continues across it, so the nodes are those of the
  unsplit run.

### Switch classes

Each fitting declares `strategies`: the switch classes
(`hexmesh.assembly.signature`) it can bridge between its inlet and each
outlet.  A frozenset applies to every port pair; a tuple gives one per
outlet.

| Fitting | Declares |
|---|---|
| `Straight`, `Bend` | `{0, 1}` (layer termination) |
| `Reducer` | `{0, 2}` (grading only) |
| every other fitting | `{0}` |

- `signature(spec)` is the hashable connectivity signature:
  - per layer: name, layout (`oh_core`, `h_core` or `annulus`),
    `n_radial` and `radial_grading`;
  - per section: `n_outer`, the symmetry period, `n_arc` and `arc_bump`.

  Radii and `rot` are geometry, not connectivity, so they are left out.
- `classify(a, b)` sorts a pair into a class and lists what differs:

  | Class | Meaning | Bridged by |
  |---|---|---|
  | 0 | equal | any fitting |
  | 1 | whole outermost layers on one side only | layer termination |
  | 2 | same layers, different counts or grading | grading only: a sweep that interpolates grading per station (`Reducer`); counts: nothing (one density per network) |
  | 3 | anything else | nothing (no fitting changes the section topology) |

- A class-2 pair whose only differences are per-layer `radial_grading`
  is marked `grading_only`, as class 1 is marked `ends="wall"`.
  Declaring class 2 bridges those pairs only; a count or `arc_bump`
  difference is still rejected.

  > Reducer: outlet spec differs from the inlet in core n_radial (3 vs 5); core
  > radial_grading (1.0 vs 1.2). That is switch class 2 beyond radial grading (counts
  > or arc_bump): a change of cell count, which no fitting makes: a network has
  > one n_arc and one n_radial per layer; Reducer changes radial grading (radial_grading)
  > only

`Assembly.validate` rejects an undeclared class before GMSH, naming the
fitting, the field and the class:

> Reducer: outlet spec differs from the inlet in n_arc (4 vs 8). That is
> switch class 2 beyond radial grading (counts or arc_bump): a change of cell
> count, which no fitting makes: a network has one n_arc and one n_radial per
> layer; Reducer changes radial grading (radial_grading) only

Its hint: "keep n_arc and each layer's n_radial (and arc_bump) as the
inlet's: hexmesh meshes a network at one density; radial grading
(radial_grading, first_cell) may change along a Reducer
(docs/guide/sections.md, 'One density per network')".

**Background:** layer termination, decision [0006](../decisions/0006-layer-stack-changes-in-sweeps.md) and task [0018](../tasks/0018-layer-termination-in-sweep.md); switch
classes, [DESIGN A4](../../DESIGN.md); grading-only pairs, decision [0016](../decisions/0016-class-1-granularity-and-grading-changes.md); one density per
network, the [guide](../guide/sections.md).

### Straight

A straight run, optionally twisted about its axis.

```python
Straight(
    length: float, *,
    n_layers: int | None = None,
    axial_grading: float = 1.0,
    stack_changes: Sequence[tuple[int, PipeSpec]] = (),
    twist: float = 0.0,
)
```

```python
asm = Assembly(pipe)
asm.add(Straight(0.5, n_layers=20, twist=45))
```

**Parameters**

| Name | Type | Default | Meaning |
|---|---|---|---|
| `length` | `float` | required | the run's length |
| `n_layers` | `int \| None` | `None` | axial cells; `None` resolves from the assembly's `axial_cell` |
| `axial_grading` | `float` | `1.0` | see [Axial grading](#axial-grading) |
| `stack_changes` | `Sequence[tuple[int, PipeSpec]]` | `()` | see [Layer termination](#layer-termination) |
| `twist` | `float` | `0.0` | degrees, either sign, any size: rolls the section about the axis, linearly from inlet to outlet |

**Returns:** the outlet `Interface`, whose `up` is the inlet's rolled by
`twist`.

**Raises**

| Code | When |
|---|---|
| `twist_per_layer_above_maximum` | the roll per layer is above `STRAIGHT_TWIST_MAX` |

**Limits**

| Check | Warns above | Raises above | Names |
|---|---|---|---|
| roll per layer, `twist / n_layers` (the longest layer's when graded) | `limits.STRAIGHT_TWIST_WARN`, 15° | `STRAIGHT_TWIST_MAX`, 30° | the `n_layers` that passes |
| wall shear, atan(R · twist / length) | `PREDICTED_SJ_*`, `OUTLINE_NONORTH_*` tiers | the same | the length, or the twist, that passes |

For a circle the wall-shear tiers come to about:

| Twist per outer radius of length | Tier |
|---|---|
| about 170° | warns |
| about 350° | raises |

**Details**

- A twisted run places a station at every axial layer, so every node
  lies on an exact station face and the walls are exact without
  projection.  It works with shells, ducts (both layouts), grading and
  `stack_changes`.
- A layer's side faces warp by about its roll.  `n_layers=None`
  resolves to at least the count that passes the warning tier.
- Wall shear depends on the twist per length; more layers don't change
  it.  It lowers the corner SJ and raises the non-orthogonality.
  `validate()` predicts both before GMSH
  (`section_quality.twist_quality`, equal to the meshed values to 1e-9)
  and applies the tiers where the section alone passes them.
- **Junctions at any roll.**  A `Tee` or `Wye` whose `toward=` falls
  between its allowed rolls (more than 1° from a multiple of the
  section's period) twists the `Straight` that ends at its inlet by the
  rest.  That straight must be untwisted, so the stored network stays
  explicit: the straight's `twist` and the junction's `roll`.  Otherwise
  `add()` raises `toward_off_allowed`, with a hint that gives a straight
  that works: `add Straight(L, n_layers=n) before the Tee; hexmesh twists
  it by 37° to reach toward`.  That is the shortest length, at least the
  outer radius, whose twist per length passes the wall-shear warn tiers,
  and the fewest layers that roll at most `STRAIGHT_TWIST_WARN` each.  A
  straight with too few layers names the `n_layers` it needs.

**Background:** decision [0031](../decisions/0031-general-branch-junctions.md); tasks [0062](../tasks/0062-straight-twist.md), [0129](../tasks/0129-spline-and-roll-error-hints.md).

### Bend

A circular-arc bend.

<picture><source media="(prefers-color-scheme: dark)" srcset="../gallery/img/api_bends-dark.png"><img src="../gallery/img/api_bends.png" alt="Six drawings, from the side unless noted.  Bend(radius, angle): the centreline is an arc of the given radius about a centre point, turning through the angle.  Bend with roll=90, looking downstream: roll=0 turns up, roll=90 turns right.  Elbow(90, &quot;long&quot;) has a radius of 1.5 D, Elbow(90, &quot;short&quot;) 1 D.  MiterBend with n_cuts=1 turns at one planar cut, a sharp corner; with n_cuts=3 at three cuts, in straight pieces along the arc."></picture>

```python
Bend(
    radius: float,
    angle: float, *,
    n_layers: int | None = None,
    roll: float = 0.0,
    axial_grading: float = 1.0,
    stack_changes: Sequence[tuple[int, PipeSpec]] = (),
    toward: Vec3Like | None = None,
)
```

```python
asm = Assembly(pipe)
asm.add(Bend(0.2, 90, n_layers=12, roll=90))
```

**Parameters**

| Name | Type | Default | Meaning |
|---|---|---|---|
| `radius` | `float` | required | the centreline radius; must exceed the outer radius (a duct's half-extent in the bend plane) |
| `angle` | `float` | required | degrees, in (0°, 360°) |
| `n_layers` | `int \| None` | `None` | axial cells, one station each; `None` resolves from the assembly's `axial_cell` |
| `roll` | `float` | `0.0` | rotates the bend plane about the pipe axis: 0 bends toward `up`, 90 toward `right` |
| `axial_grading` | `float` | `1.0` | see [Axial grading](#axial-grading) |
| `stack_changes` | `Sequence[tuple[int, PipeSpec]]` | `()` | ends or starts outer layers inside the bend, as in a `Straight` ([Layer termination](#layer-termination)) |
| `toward` | `Vec3Like \| None` | `None` | an absolute direction `(x, y, z)` to turn toward, instead of `roll` |

**Returns:** the outlet `Interface`.

**Limits**

| Check | Limit |
|---|---|
| `toward` from the inlet axis | at least 1° (`limits.TOWARD_MIN_ANGLE`) |

**Details**

- One station per axial layer, joined by exact arcs.
- `roll` is relative to an `up` that changes after every fitting;
  `toward` is absolute.  `add()` turns its component across the inlet
  into `roll`.  It needs a positive `angle`.  Giving both `roll` and
  `toward` is an error.  The same holds for `Elbow` and `MiterBend`.

### Elbow

A `Bend` whose radius follows the pipe, by the ASME B16.9 schedules.
Drawn, long and short, in [`Bend`'s figure](#bend).

```python
Elbow(
    angle: float = 90.0,
    schedule: str = "long", *,
    n_layers: int | None = 8,
    roll: float = 0.0,
    axial_grading: float = 1.0,
    toward: Vec3Like | None = None,
)
```

```python
asm = Assembly(pipe)
asm.add(Elbow(45, "short"))
```

**Parameters**

| Name | Type | Default | Meaning |
|---|---|---|---|
| `angle` | `float` | `90.0` | degrees, as `Bend`'s |
| `schedule` | `str` | `"long"` | the radius: `"long"` 1.5 D, `"short"` 1 D, D the outer diameter of the inlet spec |
| `n_layers` | `int \| None` | `8` | as `Bend`'s |
| `roll` | `float` | `0.0` | as `Bend`'s |
| `axial_grading` | `float` | `1.0` | see [Axial grading](#axial-grading) |
| `toward` | `Vec3Like \| None` | `None` | as `Bend`'s |

**Returns:** the outlet `Interface`.

### MiterBend

A segmented bend: straight pieces joined at planar cuts.  Drawn, with
one cut and three, in [`Bend`'s figure](#bend).

```python
MiterBend(
    radius: float,
    angle: float, *,
    n_cuts: int = 1,
    n_layers: int | None = 2,
    roll: float = 0.0,
    toward: Vec3Like | None = None,
)
```

```python
asm = Assembly(pipe)
asm.add(MiterBend(0.2, 90, n_cuts=3))
```

**Parameters**

| Name | Type | Default | Meaning |
|---|---|---|---|
| `radius` | `float` | required | the radius of the `Bend` whose tangent polygon is the centreline |
| `angle` | `float` | required | degrees, as `Bend`'s |
| `n_cuts` | `int` | `1` | the number of planar cuts; each turns `angle / n_cuts` |
| `n_layers` | `int \| None` | `2` | axial cells per end leg; an inner segment has `2·n_layers` |
| `roll` | `float` | `0.0` | as `Bend`'s |
| `toward` | `Vec3Like \| None` | `None` | as `Bend`'s |

**Returns:** the outlet `Interface`, at the ports of
`Bend(radius, angle, roll=roll)`.

**Limits**

| Check | Limit |
|---|---|
| turn per cut, `angle / n_cuts` | 1° to 90° |

Measured quality:

| Turn per cut | min SICN |
|---|---|
| up to 60° | the straight pipe's |
| 90° (a single cut) | about 0.18 |

**Details**

- The centreline is the tangent polygon of `Bend(radius, angle,
  roll=roll)`, so the ports are identical.  The end legs are
  `radius·tan(cut/2)` long.
- Each cut is the exact ellipse where the two pipes meet.

### Reducer

A concentric cone, or a profile, from the inlet spec to `outlet`.  It
changes sizes and radial grading; a larger outlet makes it an expander.

<picture><source media="(prefers-color-scheme: dark)" srcset="../gallery/img/api_reducer-dark.png"><img src="../gallery/img/api_reducer.png" alt="Four drawings.  Reducer(outlet, length), from the side: a straight cone from the inlet&#x27;s radius to the outlet&#x27;s over length.  Reducer with Profile.cosine(0.25): the radius narrows smoothly to half at the middle and widens back to the inlet&#x27;s.  Transition(outlet, length), from above: a round inlet widens into a rectangular outlet.  The same transition looking downstream: the inlet circle inside the outlet rectangle."></picture>

```python
Reducer(
    outlet: PipeSpec, *,
    length: float,
    n_layers: int | None = None,
    axial_grading: float = 1.0,
    profile: Profile | None = None,
    chord_tol: float = 1e-3,
)
```

A wall-resolved pipe changing diameter: give both sides the same
absolute `first_cell`, and the solved `radial_grading` differs.

```python
wall = lambda r: PipeSpec(n_arc=8).core("fluid", radius=r, n_radial=8, first_cell=1e-3)
asm = Assembly(wall(0.1))
asm.add(Reducer(wall(0.06), length=0.2, n_layers=6))
```

**Parameters**

| Name | Type | Default | Meaning |
|---|---|---|---|
| `outlet` | `PipeSpec` | required | the outlet spec: the inlet's but for sizes and grading |
| `length` | `float` | required | the axial length |
| `n_layers` | `int \| None` | `None` | axial cells, one station each; `None` resolves from the assembly's `axial_cell` |
| `axial_grading` | `float` | `1.0` | see [Axial grading](#axial-grading) |
| `profile` | `Profile \| None` | `None` | a `Profile` in place of the cone (below) |
| `chord_tol` | `float` | `1e-3` | the largest chord distance from a profile, × the inlet radius |

**Returns:** the outlet `Interface`.

**Raises**

| Code | When |
|---|---|
| `profile_type_invalid` | `profile` is a tuple; the hint gives the `Profile` call |

**What may change.**  Radii, half-widths, `dR`, and `radial_grading` per
layer.  Everything else must equal the inlet's, and validation names the
fields that differ:

- the layer names and order;
- each layer's outline shape (a circle stays a circle; `Transition`
  changes shape);
- `n_radial`, counts, `arc_bump`, `n_outer` and `rot`.

**Profiles.**  `profile` replaces the cone by a radius ratio
`r(s) = R(s)/R_in` along the axis, `s` from 0 to 1.  Every radius of the
stack scales by `r(s)`, so `outlet` must be the inlet scaled by `r(1)`.

- A `Profile` is built by one constructor per kind, which checks the
  parameters.
- It is an immutable value, saved as `{"kind": …, <fields>}`.  Each
  field is an attribute (`p.s0`, `p.beta`, `p.divergent`, `p.points`),
  and `p.kind` names the kind.

| `profile` | shape |
|---|---|
| `Profile.cosine(s0)` | smooth constriction (`s0 > 0`) or bulge (`s0 < 0`): `1 − s0·(1 + cos 2π(s − ½))`, `1 − 2·s0` at the middle, back to the inlet radius.  `s0 = 0` is a plain pipe |
| `Profile.venturi(beta, divergent=15)` | classical venturi (ISO 5167-4): 21° convergent to `beta·D`, throat of length `d`, `divergent` 7°–15° back to `D`, then straight.  Lengths follow from `D`; too short a `length` is rejected with the length needed.  Corners are sharp and land on stations |
| `Profile.table([(0, 1), (s, r), …, (1, r_out)])` | a table, interpolated by a monotone cubic (PCHIP): no overshoot |

```python
asm = Assembly(pipe)
asm.add(Reducer(pipe, length=0.2, n_layers=40, profile=Profile.cosine(0.25)))
```

**Limits**

| Check | Limit |
|---|---|
| `Profile.cosine` `s0` | `limits.COSINE_S0_MIN` (−1, a bulge to 3 R) ≤ s0 < `limits.COSINE_S0_MAX` (0.5, a closed throat) |
| a chord's distance from the profile | `chord_tol · R_in`; `validate()` rejects it before GMSH and names the `n_layers` needed |
| `Profile.cosine(0.25)` at the default `chord_tol` | needs 36 layers |

**Details**

- Wall nodes lie exactly on the cone, or on the planes of a rectangle's
  sides.
- Stations interpolate the sizes linearly and each layer's
  `radial_grading` geometrically, `radial_grading_in^(1−u) ·
  radial_grading_out^u`, at the same fractions.
- With a profile there is one station per axial layer, and every wall
  node at a station is exactly on R(s).  Between stations the wall is a
  straight chord.
- Each layer adds a full cross-section of cells, so a fine profile is
  cheap compared with refining `n_arc` (doubling `n_arc` and `n_radial`
  quadruples the cells per layer).

**Background:** graded reducers, decision [0016](../decisions/0016-class-1-granularity-and-grading-changes.md); profiles, decision [0008](../decisions/0008-profiled-sweep.md)
and [RESEARCH §7.3](../RESEARCH.md); new kinds for flow restrictions come as new
constructors (decision [0021](../decisions/0021-future-flow-restrictions.md)).

### Transition

A straight transition that changes outline shapes, in every layer of a
stack at once.  `Reducer` changes sizes, `Transition` shapes.  Drawn,
circle to rectangle, in [`Reducer`'s figure](#reducer).

```python
Transition(
    outlet: PipeSpec, *,
    length: float,
    n_layers: int | None = None,
    axial_grading: float = 1.0,
)
```

```python
duct = PipeSpec(n_arc=8).core("fluid", shape=RectShape(0.06, 0.04, n_width=8, n_height=8),
                              n_radial=4, layout="oh")
asm = Assembly(pipe)
asm.add(Transition(duct, length=0.3, n_layers=12))
```

**Parameters**

| Name | Type | Default | Meaning |
|---|---|---|---|
| `outlet` | `PipeSpec` | required | the outlet spec: the inlet's but for each layer's outline |
| `length` | `float` | required | the axial length |
| `n_layers` | `int \| None` | `None` | axial cells, one station each; `None` resolves from the assembly's `axial_cell` |
| `axial_grading` | `float` | `1.0` | spaces the stations, as for `Straight` |

**Returns:** the outlet `Interface`.

**What may change.**  A circle to a rectangle (either way), or a
rectangle to one of another size or aspect: an insulated round pipe into
an insulated duct, say.  Everything else is equal, so the two faces have
the same connectivity (switch class 0):

- the same layers (names, order, `n_radial`, `radial_grading`);
- the same counts per side in every layer (a circle's `n_arc` equals a
  rectangle's `n_width` and `n_height`);
- `arc_bump` and `rot`.

A layer can't start or end in a transition (use `stack_changes`).
Circles at both ends in every layer is a `Reducer`.

**Details**

- **Stations.**  One per axial layer.  Each layer's station outline is
  the point-by-point blend of its two end outlines at equal arc-length
  fractions; a shell's corner lines blend with them.  So wall and
  interface nodes lie on the station curves, and the end faces are the
  exact end outlines.
- **Nesting.**  Each station's outlines must nest with the containment
  gap of `.shell()`, checked before GMSH at every station and 33
  fractions between; the error names the station and the layer.
  Measured: when the ends nest, the blend has kept every station nested.
- **Corners.**  Corner k meets corner k: a circle's corners at
  45° + k·90° go to the rectangle's corners, with no twist.
- **An H end.**  One end may be an H duct (`layout="h"`) with the other
  end's counts per side, with or without shells.  The transition blends
  to the O-H face of that rectangle (the other end's `n_radial` and
  `radial_grading`, the H end's shells) and embeds a `Switch` in the
  slabs at the H end: the fewest of the `n_layers` that give it the
  switch's shortest length ([`Switch`](#switch)), at equal shares of the
  length.  At least one layer stays for the blend, else a `ValueError`
  names the `n_layers` needed.  The same rectangle at both ends is a
  `Switch`; H at both ends is a `Reducer`.

**Background:** decisions [0009](../decisions/0009-rectangular-sections-and-transitions.md), [0026](../decisions/0026-layer-outlines.md); tasks [0029](../tasks/0029-transition-circle-rectangle.md), [0046](../tasks/0046-multi-layer-transition.md), [0085](../tasks/0085-oh-h-switch-and-transition.md), [0086](../tasks/0086-h-ports-on-duct-junctions-and-shells.md).

### Switch

Changes a rectangular duct between the O-H and H sections, in either
direction: switch class 1, a pillow.

**When to use it.**  When a stretch of duct needs the O-H face
throughout, such as several duct taps close together.  A tap on an H
duct embeds a switch leg at each of its main ports, which spaces the
taps further apart, so switch once before the row and once after it.

Elsewhere `Transition` and the duct taps embed the switches they need.
The gallery's [`duct_switch`](../gallery/FEATURES.md#duct_switch) does
this, with a graded H outlet.

```python
Switch(*,
    length: float,
    n_layers: int | None = None,
    outlet: PipeSpec | None = None,
)
```

```python
asm = Assembly(duct)
asm.add(Switch(length=0.05, n_layers=4))
```

**Parameters**

| Name | Type | Default | Meaning |
|---|---|---|---|
| `length` | `float` | required | the axial length; checked before GMSH (Limits) |
| `n_layers` | `int \| None` | `None` | the core's cells (and the wall's); `None` resolves from `axial_cell` over `length − t` |
| `outlet` | `PipeSpec \| None` | `None` | the outlet spec.  From an O-H inlet it defaults to the ungraded H face; give it to grade the H walls (`first_cell=`, `wall_bump=`).  From an H inlet it is required (it carries `n_radial` and the ring's `radial_grading`) |

**Returns:** the outlet `Interface`.  The rectangle, counts, `arc_bump`,
`rot` and name stay.

**Limits**

t is the ring thickness; Δ the largest shift of a wall node between the
O-H face's sides and the H face's graded ones (0 on an ungraded H face).

| Check | Limit |
|---|---|
| `length` | at least `max(1.25 t, Δ/0.4, t + Δ/1.0)` (`limits.SWITCH_MIN_LENGTH`, `SWITCH_MAX_SHEAR`, `SWITCH_MAX_CORE_SHEAR`); 1.25 t on an ungraded H face.  The error gives Δ, the limits and the shortest length |
| meshed non-orthogonality | warns above `OUTLINE_NONORTH_WARN` (70°); `AssemblyError` above `OUTLINE_NONORTH_MAX` (80°) |

Min scaled Jacobian by the switch's shear Δ/L, on a graded H face
(`limits.SWITCH_SHEAR_SJ`, measured over 450 switches):

| Shear Δ/L up to | 0.1 | 0.2 | 0.3 | 0.35 | 0.4 |
|---|---|---|---|---|---|
| min SJ | 0.577 | 0.550 | 0.548 | 0.546 | 0.501 |

Non-orthogonality with steep wall gradings (first cell h/100 to h/200,
a/b 4):

| Length | Ring `n_radial` | Non-orthogonality |
|---|---|---|
| the shortest | 6 | 74° |
| 20 t | 6 | 79.5° |

**Cells:** `n_width·n_height·(n_layers + n_radial) + 2·(n_width +
n_height)·n_radial·n_layers`, and per shell `2·(n_width +
n_height)·n_radial_shell·n_layers`.

**Details**

- **Blocks.**  Six (the capped construction): the ring sheets close as a
  cup across the duct, open toward the O-H port.  A core block runs from
  the O-H face's centre rectangle to a level one ring thickness t before
  the H face, a frustum cap joins it to the whole H face, and four side
  blocks fill the ring.  The H grading starts at that level.
- **Shear.**  On a graded face the side blocks' cells shear by about Δ/L
  and the core block's by Δ/(L − t).
- **Quality.**  On an ungraded H face, min scaled Jacobian 1/√3 = 0.577
  at any aspect ratio, `n_radial` and length, non-orthogonality up to
  about 54°.  On a graded one, `validate()` predicts the bound above at
  the switch's shear, and `mesh()` applies the SJ tiers to the meshed
  cells too, naming the switch.  **Steep wall gradings push the
  non-orthogonality towards 70–80°**, rising with the length and the
  ring's `n_radial`, so `mesh()` also checks it on the outline tiers.
  The same checks run on a `Transition`'s embedded switch and on a
  graded H main's switch legs.
- **Shells.**  The shells run through unchanged: both faces' first shell
  starts at the rectangle's corners.  The outlet's shells must be the
  inlet's; the default H outlet copies them.

**Background:** decision [0036](../decisions/0036-cartesian-rectangular-section.md); tasks [0085](../tasks/0085-oh-h-switch-and-transition.md), [0086](../tasks/0086-h-ports-on-duct-junctions-and-shells.md); [DESIGN A4](../../DESIGN.md).

### SplinePipe

A pipe along a cubic spline through `points`, parametrised by chord
length.

```python
SplinePipe(*,
    points: Sequence[Vec3Like],
    n_layers: int | None = None,
    end_tangent: Vec3Like | None = None,
    axial_grading: float = 1.0,
)
```

```python
asm = Assembly(pipe)
asm.add(SplinePipe(points=[(0, 0, 0), (0.3, 0.05, 0), (0.6, 0.15, 0)], n_layers=30))
```

**Parameters**

| Name | Type | Default | Meaning |
|---|---|---|---|
| `points` | `Sequence[Vec3Like]` | required | the points; `points[0]` must be the inlet position, and the spline leaves along the inlet direction |
| `n_layers` | `int \| None` | `None` | axial cells, one station each; `None` resolves from the assembly's `axial_cell` |
| `end_tangent` | `Vec3Like \| None` | `None` | the direction it ends along; `None`: zero curvature at the end |
| `axial_grading` | `float` | `1.0` | see [Axial grading](#axial-grading) |

**Returns:** the outlet `Interface`; its roll follows from the curve.

**Raises**

| Code | When |
|---|---|
| `bend_radius_below_outer_radius` | the curvature is tighter than the outer radius |

**Limits**

| Check | Limit |
|---|---|
| curvature radius | at least the outer radius |
| turn per layer | at most 30° |

**Details**

- Stations are spread by arc length plus turning angle, with
  rotation-minimising (Bishop) frames.
- The tight-curvature error names the tightest place: its arc length
  from the inlet, its point, and the segment `points[i]`–`points[i+1]`
  it lies in, with `where = {"field": "points", "index": i}`.  The hint
  names the point to move: the segment's end nearer the place, never
  `points[0]`.  In the last segment it names `end_tangent` instead
  (`where = {"field": "end_tangent"}`) when the same points with a free
  end bend wider than the radius there.

**Background:** task [0129](../tasks/0129-spline-and-roll-error-hints.md).

### Tee

A side-branch tee, perpendicular or a lateral, built as a block layout.
On a rectangular main it is a duct tap.

<picture><source media="(prefers-color-scheme: dark)" srcset="../gallery/img/api_tee-dark.png"><img src="../gallery/img/api_tee.png" alt="Four drawings of a tee.  First, from the side: the main runs from the inlet through the junction to the run outlet; run_length is the distance from the inlet to the branch axis, branch_length from the main&#x27;s axis to the branch outlet, and the branch is 2 branch_radius wide.  Second: with angle=60 the branch leans downstream, 60 degrees from the run.  Third, looking downstream: offset moves the branch axis sideways off the main&#x27;s axis, here to the right.  Fourth, looking downstream: roll=0 puts the branch up, roll=90 to the right."></picture>

```python
Tee(*,
    run_length: float | None = None,
    branch_length: float | None = None,
    branch_radius: float | None = None,
    n_run: int = 3,
    n_branch: int = 3,
    n_turn: int = 2,
    roll: float = 0.0,
    toward: Vec3Like | None = None,
    angle: float = 90.0,
    offset: float = 0.0,
    branch: CircleShape | RectShape | None = None,
    face: str | None = None,
    margin: float | None = None,
    dome: float | None = None,
    sheet: float | None = None,
    n_wall: int | None = None,
    n_radial: int | None = None,
    radial_grading: float | None = None,
    branch_first_cell: float | None = None,
    branch_radial_grading: float | None = None,
    branch_shells: None = None,
)
```

```python
asm = Assembly(pipe)
run, branch = asm.add(Tee(branch_radius=0.025, branch_length=0.2, angle=60))
```

**Parameters**

*Every tee*

| Name | Type | Default | Meaning |
|---|---|---|---|
| `run_length` | `float \| None` | `None` | the run outlet is `2·run_length` downstream of the inlet; unset, `add()` takes the shortest run that clears the branch and keeps the predicted quality in its tier (*Details*, *Run length*) |
| `branch_length` | `float \| None` | required (checked when the `Tee` is made) | the branch outlet's distance from the main axis, along the branch axis |
| `branch_radius` | `float \| None` | required for a pipe branch, unless `branch` is given (checked when the `Tee` is made) | the branch's radius r (for a duct tap, the pipe shorthand of `branch`) |
| `n_run` | `int` | `3` | axial layers of the runs |
| `n_branch` | `int` | `3` | axial layers of the branch |
| `n_turn` | `int` | `2` | axial layers of the turning blocks |
| `roll` | `float` | `0.0` | the branch direction about the main axis: 0 `up`, 90 `right`; a multiple of the section's period |
| `toward` | `Vec3Like \| None` | `None` | a branch direction `(x, y, z)` instead of `roll`; `add()` picks the nearest allowed roll |

*Laterals and offset set-ons*

| Name | Type | Default | Meaning |
|---|---|---|---|
| `angle` | `float` | `90.0` | degrees from the run's downstream direction to the branch axis, in (0, 90]: 90 a tee, 45 a 45° lateral leaning downstream |
| `offset` | `float` | `0.0` | moves the branch axis off the main axis by h, along the main's `right` after the roll: an offset set-on |

*Duct taps: a `Tee` on a rectangular main*

| Name | Type | Default | Meaning |
|---|---|---|---|
| `branch` | `CircleShape \| RectShape \| None` | `None` | a duct tap's branch: `RectShape(half_w, half_h, n_width=…, n_height=…)` or `CircleShape(radius, n_arc=…)` |
| `face` | `str \| None` | `None` | a duct tap's face: `"wide"` (the default) or `"narrow"` |
| `margin` | `float \| None` | `None` | how far each port's station sits beyond the hole, in ring thicknesses t of the main's O-grid (tried: 0.5, 1, 2, 3); unset, `add()` picks the value with the best predicted scaled Jacobian |
| `dome` | `float \| None` | `None` | how deep the branch's column reaches into the main's core, as a fraction of the core's depth (tried: 0.2 to 0.85); unset, chosen as `margin` is |
| `sheet` | `float \| None` | `None` | the thickness of the branch's ring layer continued round the bottom of that column, as a fraction of its depth (tried: 0.2 to 0.5); unset, chosen as `margin` is |
| `n_wall` | `int \| None` | `None` | cells from a station to the hole, along the main; unset, cells about as long as the branch's |

*On an H main*

| Name | Type | Default | Meaning |
|---|---|---|---|
| `n_radial` | `int \| None` | `None` | on an H main only: the junction ring's cells |
| `radial_grading` | `float \| None` | `None` | on an H main only: the junction ring's grading |

*The branch port's wall*

| Name | Type | Default | Meaning |
|---|---|---|---|
| `branch_first_cell` | `float \| None` | `None` | the branch port's own wall cell, as `PipeSpec.core`'s `first_cell` |
| `branch_radial_grading` | `float \| None` | `None` | the branch port's own core grading |

*Reserved*

| Name | Type | Default | Meaning |
|---|---|---|---|
| `branch_shells` | `None` | `None` | reserved for a branch with wall and insulation layers of its own, planned for 1.x; today the branch takes the main's shells, so pass nothing ([limitations](../guide/limitations.md)) |

**Returns:** `TeeOutlets(run, branch)`; `port_names = ("run",
"branch")`.  The run outlet keeps the inlet's `up`.  The branch port's
`up` is the branch axis's normal in the branch plane.

**Raises**

| Code | When |
|---|---|
| `tee_offset_out_of_range` | `offset` beyond its limits; any offset on an equal tee |
| `offset_on_duct_tap` | an `offset` on a duct tap |
| `grading_args_conflict` | both `branch_first_cell` and `branch_radial_grading` |
| `branch_grading_unsupported` | branch grading on an equal tee or a duct tap |
| `branch_shells_reserved` | `branch_shells` other than `None` |
| `junction_shells_not_circular` | a shell that isn't circular |
| `predicted_nonorth_above_maximum` | predicted non-orthogonality above `OUTLINE_NONORTH_MAX` |
| `meshed_nonorth_above_maximum` | meshed non-orthogonality above `OUTLINE_NONORTH_MAX` (`meshed_nonorth_high` warns) |
| `equal_lateral_angle_below_min` | an equal tee at an angle other than 90° |
| `run_length_too_short`, `branch_length_too_short` | an equal tee's run or branch shorter than the cube needs |
| `second_order_unsupported` | `mesh(order=2)` on an equal tee |

**Limits**

| Check | Limit |
|---|---|
| layers | circular, `rot = 0` |
| branch ratio r/R | at most `limits.TEE_MAX_RATIO` (0.95), hint "an equal tee, or a branch radius ≤ 0.95 R"; r = R is an equal tee |
| `run_length` | more than `branch_radius + T` (T the total shell thickness); a lateral, the outer hole's reach downstream |
| `branch_length` | more than the turning station's height, `R + T + (branch_radius + T)/2`; a lateral, its distance along the branch axis that clears the main by that much on the acute side |
| `toward` | within 1° of an allowed roll (`limits.JUNCTION_TOWARD_TOL`), else the straight before twists (Details) |
| `\|offset\| + branch_radius` | less than R (the branch stays inside the main's wall) |
| `\|offset\|` | at most `limits.TEE_MAX_OFFSET_RATIO` × `branch_radius` (1.0) |
| predicted min corner SJ | raises below `limits.PREDICTED_SJ_MIN` (0.1); warns below `limits.PREDICTED_SJ_WARN` (0.3) |
| non-orthogonality, predicted and meshed | warns above `limits.OUTLINE_NONORTH_WARN` (70°); raises above `OUTLINE_NONORTH_MAX` (80°) |

Laterals: the smallest r/R that reaches each tier, at a long run.  The
meshed SJ equals the prediction at these edges (to 1e-3).

| `angle` | 90° | 60° | 45° | 35° | 30° |
|---|---|---|---|---|---|
| passes `PREDICTED_SJ_MIN` | 0.20 | 0.29 | 0.50 | 0.875 | none (0.074 at r/R 0.9) |
| reaches `PREDICTED_SJ_WARN` | 0.57 | 0.88 | none below about 57° | none | none |

Offset taps at 90°: predicted min SJ from h/R 0 to 0.4.

| r/R | at h/R 0 | at h/R 0.4 |
|---|---|---|
| 0.5 | 0.258 | 0.209 |
| 0.3 | 0.150 | 0.136 |

Predicted against meshed non-orthogonality, over the conformance kit's
junctions and a sweep of tees and laterals (85 cases):

| Measure | Value |
|---|---|
| median error | 0.2° |
| cases within 2° | 71 |
| optimistic, at r/R ≥ 0.6 | up to 3.7° (a 45° lateral at r/R 0.9: meshed 66.9°, predicted 63.2°) |
| pessimistic, 90° tees at r/R 0.9 with shells | up to 15° |
| tees at r/R about 0.3 | 72–77° at every angle: they warn |

**Details**

- **Orientation.**  `roll` must be a multiple of the section's period
  (90° for a circle), so the junction's corners land on the inlet face's:
  45° is rejected, naming 90°.  With `toward`, its component across the
  run sets the roll, and `angle` the lean.  A direction between the
  allowed rolls twists the untwisted `Straight` before the tee by the
  rest ([`Straight`](#straight)), or is rejected naming the twist needed.
- **Laterals.**  The axis passes through the T-point.  The saddle is the
  exact cylinder–cylinder intersection, so the hole reaches farther
  downstream (the acute side) than upstream, and the room checks are
  measured there.  The worst cell sits at the acute crotch, and quality
  falls with the angle: **laterals below about 57° always warn, and 30°
  laterals are rejected at every ratio**.  A lateral's rejection or
  warning names the smallest r/R that reaches the tier at its angle
  (`Tee.smallest_ratio`).  A branch leaning upstream is the same lateral
  with the run reversed.  On a duct tap `angle` makes a shoe tap.
- **Offset taps.**  The saddle is the exact intersection of the offset
  cylinders, and the hole's reach (run-length checks, a lateral's acute
  side) is measured on it.  Past h = r the branch no longer covers the
  main's top line and the face fills fail erratically (measured from
  h/r 1.38).  Quality falls slowly with h.  A tangential set-on
  (h = R − r) is outside both limits.
- **Run length.**  `run_length=None` resolves in `add()` to
  `branch_radius + T + R/2`, or to the shortest run whose predicted
  quality reaches the warning tier, whichever is longer.  For a lateral
  it is the hole's downstream reach + R/2; where no run reaches the
  warning tier, the shortest that passes the minimum.  The number is
  stored, so `to_dict()` stays explicit.
- **Predicted quality.**  `validate()` computes the layout's min corner
  scaled Jacobian before GMSH (`Tee.predicted_sj`) and records a warning
  in `Assembly.warnings`.  Both messages give the shortest `run_length`
  that reaches the tier (`Tee.shortest_run`), or say that none does: the
  junction core's quality is set by the branch ratio, about 0.26 at
  r/R 0.5 at any run.  **Tees with r/R below about 0.57 always warn.**
- **Predicted non-orthogonality.**  OpenFOAM's definition, from the
  block layout before GMSH: the cells transfinite interpolation makes
  from the block edges' curves, divisions and grading.  The message names
  the block (e.g. "the turn block on the branch's downstream side") and
  what lowers it.  The same check runs on duct taps and wyes.  Because of
  its known error, `mesh()` also checks every junction's meshed
  non-orthogonality on the same tiers, as for switches; it says nothing
  new where the prediction already warned on that tier.  An unchanged
  junction's prediction is cached by value, so repeated `validate()`
  calls are cheap.
- **Branch grading.**  By default the branch copies the main's core
  `n_radial` and `radial_grading`, so its wall cell scales with r/R
  (about half the main's at r/R 0.5).  `branch_first_cell` resolves in
  `add()` to `branch_radial_grading`, which `to_dict()` stores and
  `refined(k)` takes the k-th root of, so the levels nest.  The turning
  station keeps the main's grading and the branch run blends to the
  port's over its `n_branch` layers (the wall cell changes linearly along
  it); the branch port's spec carries the new grading, so the next
  fitting matches it.  Counts and shells don't change, and neither do
  the tee's worst cells (min SJ and non-orthogonality equal at r/R 0.3,
  0.5 and 0.8, branch wall cell 0.5× to 2×, `n_branch` 3 and 6: the
  junction core sets them).  Pipe tees with a smaller branch only; on an
  equal tee or a duct tap, a grading-only `Reducer` after the branch does
  it (with a geometric change of `radial_grading` along its length
  instead of the linear blend).  The agent's density table sets every
  grading, so `advise` drops `branch_radial_grading`.
- **Shells.**  Any stack of circular shells runs through the junction.
  The branch copies the main's shells: same names, thicknesses,
  `n_radial` and `radial_grading`.  `branch_shells=` is reserved for a
  branch with shells of its own.  Circular shells and the copied branch
  are stated 1.0 limits.  Each interface group
  (`interface_fluid_steel` …) and the outer wall continue from the main
  through the junction into the branch.  Wall and shell-boundary nodes
  lie on their offset cylinders to rounding: the faces are plates through
  cylinder points (3e-4 of the radius), and `mesh()` projects the nodes
  the rest of the way.
- **Above the ratio limit**, the saddle's curved sides pull the meshed
  quality below the prediction (0.30 against 0.57 at r/R 0.99).

**Background:** decisions [0028](../decisions/0028-multi-layer-junctions.md), [0029](../decisions/0029-wall-exactness-by-node-projection.md), [0031](../decisions/0031-general-branch-junctions.md), [0051](../decisions/0051-design-9-remaining-rows.md); tasks [0051](../tasks/0051-exact-junction-walls.md), [0052](../tasks/0052-multi-layer-tee.md),
[0060](../tasks/0060-tee-angle-laterals.md), [0061](../tasks/0061-tee-offset-taps.md), [0062](../tasks/0062-straight-twist.md), [0104](../tasks/0104-junction-nonorthogonality-prediction.md), [0131](../tasks/0131-branch-radial-grading.md), [0145](../tasks/0145-ci-green-on-gmsh-4-15.md); [RESEARCH §3.1](../RESEARCH.md);
`benchmarks/junction_nonorth.py`; [DESIGN §7.1](../../DESIGN.md).

#### Equal tees

A branch radius equal to the main's (within `limits.EQUAL_TEE_RTOL`)
builds the oriented junction cube: a centre hex, a five-block column to
each pipe, and one projected block on each other side; every element
comes from gmsh's transfinite meshing.

| Check | Limit |
|---|---|
| `angle` | 90° only (`limits.EQUAL_LATERAL_ANGLE_MIN`): equal laterals fold as `n_arc` rises |
| `offset` | 0 |
| `run_length=None` resolves to | 1.27 R bare, 1.58 R under insulation 0.25 R thick |
| `n_arc` | above `limits.EQUAL_TEE_N_ARC_CLEAN` (48), `validate()` warns (`fitting_quality_warning`) before gmsh, naming the measured value, or that it is unmeasured above `n_arc` 64 |

Measured on a 0.1 m pipe, single layer (shelled: the same scaled
Jacobian, within 0.4 % R of crease and 2° of non-orthogonality):

| `n_arc` | min scaled Jacobian | max non-orthogonality | crease miss |
|---|---|---|---|
| 8 | 0.511 | 46° | 3.7 % R |
| 16 | 0.399 | 47° | 2.0 % R |
| 32 | 0.330 | 52° | 1.1 % R |
| 48 | 0.305 | 58° | 0.7 % R |
| 64 | 0.293 | 66° | 0.5 % R |

- The meshed min corner SJ is checked at `mesh()`.
- The quality falls as `n_arc` rises: projection moves the side blocks'
  wall nodes up to 0.18 R whatever the cell size.
- The crease where branch and main meet crosses the cube's faces beside
  the branch, so its chord error falls only as fast as the cells shrink.
- `n_arc` 64 needs about 5 GB of memory.

**Background:** decision [0043](../decisions/0043-wye-layout-redesign.md) (amendment 2026-11-10); task [0122](../tasks/0122-equal-tee-oriented-cube.md).

#### Duct taps

On a rectangular main the tee is a duct tap, with `branch=` a
`RectShape` or a `CircleShape` (`branch_radius` is the pipe shorthand;
on a pipe, `branch=CircleShape` is the same as it).

| Check | Limit |
|---|---|
| main | single-layer ducts, `rot = 0`, `n_outer = 4` |
| `branch_length` | beyond the face |
| a pillowed tap's reach across | at most `limits.DUCT_TAP_MAX_RATIO` (0.93) of the face's half-width; a rectangular tap exactly as wide as the face is a full-width tap; in between is rejected with the largest tap that fits |
| a narrow-face tap | on a duct of aspect ≥ `limits.DUCT_TAP_NARROW_ASPECT_WARN` (3) warns and suggests the wide face (min SJ about 0.13, non-orthogonality up to 82°) |
| a round tap's prediction | overestimates by up to 0.13: it only rejects (below 0.1), and `mesh()` applies both tiers to the meshed cells, naming the fitting (one warning, not two) |
| `toward`, `offset` | rejected |

- **Face and side.**  `roll` 0 puts the tap on the +`up` face (the wide
  face of a duct wider than deep) or the +`right` face (narrow), 180 on
  the opposite one.
- **Branch frame.**
  - The branch keeps the main's counts per side (a class-0 port), so its
    section must have the main's `(n_width, n_height)`, or for a round
    tap the main must have equal counts and `n_arc` match them.
  - On an up/down face the branch's `up` is the main's axis, so its
    `half_w`/`n_width` run across (along the main's `right`) and
    `half_h` along the main.
  - On a right/left face its `up` is the main's `up`, so `half_w` runs
    along the main and `half_h` across.
- **Tunables.**  `margin`, `dome`, `sheet` and `n_wall` are resolved by
  `add()` to the best predicted quality and stored, so `to_dict()` stays
  explicit; give them to override.  `run_length=None` resolves to the
  tap's reach along the main plus 4 ring thicknesses.

**Full-width taps.**  The pipe tee's layout with straight edges: the
hole's corners lie on the duct's creases and every wall is a plane.

- No tunables (`margin` … `n_wall` are rejected); `n_turn` is the
  turning blocks' layers.
- `run_length=None` resolves to the tap's half-length along the main
  plus half the duct's smaller half-extent.
- `branch_length` must exceed the turning station: the face plus half
  the branch's smaller half-extent.

The predicted SJ (meshed = predicted) depends only on the tap's length
along the main, p, relative to the duct's ring thickness
t = (1 − OH_RATIO)·min(half_w, half_h):

| p | 0.5 t | 0.75 t | 1.5 t | 2.25 t | 3.75 t and beyond |
|---|---|---|---|---|---|
| predicted SJ | 0.12 | 0.20 | 0.40 | 0.55 | 0.58 (1/√3) |

Neither `run_length`, `n_arc` nor the aspect changes it, so its tier
messages suggest a longer tap.

**Shoe taps.**  `angle` α in (0, 90] leans the branch downstream, its
axis through the main's axis point as a lateral's.  Every tap kind takes
it: rectangular, round, full-width, either face, an H main.

- The hole is the branch section cut by the face: stretched by 1/sin α
  along the main and centred b·cot α downstream, where b is the face's
  distance from the axis (an exact ellipse for a round branch).
- There is no option to place the hole itself: place the junction point
  accordingly.
- Inside the main the layout is the perpendicular one on that hole; the
  branch run leans, so every wall stays exact (planes, and the cylinder,
  to 1e-15).

The room checks measure the hole's acute end:

- `branch_length` must exceed (b + p·cos α)/sin α, p being the branch's
  reach along the main; for a full-width tap, half its smaller
  half-extent more (the turning station);
- `run_length` must exceed the hole's far end along the main plus the
  station margin.  `run_length=None` resolves it.

Measured on a 2:1 duct, wide face, reach 0.3 and 0.6 of the face
(`validation/tools/duct_shoe.py`); the tier messages name a larger
angle:

| Tap | 90° | 45° | 30° |
|---|---|---|---|
| pillowed, rectangular and round | 0.37–0.43 | ≥ 0.34 | 0.22 (the branch run's acute edge; warns) |
| full-width | | 0.22–0.29 | 0.13–0.16 (warns) |

**On an H main.**  The junction's blocks stay O-H: the main's rectangle
pillowed into an O-H face with a ring of `n_radial` cells, and a
`Switch` leg at each H port, the main's two and a rectangular branch's (a
round branch stays O-H).

- **Legs.**  Each leg is the switch's shortest ([`Switch`](#switch)),
  with `n_run` layers (`n_branch` for the branch), and comes out of
  `run_length` and `branch_length`: a room error from the junction
  inside names the legs.
- **The ring** is derived from the H face: `n_radial` is the number of H
  cells whose midpoint lies within a ring thickness of the wall on the
  smaller side (at least 1), and `radial_grading` puts the ring's wall
  cell at the H face's.  `Tee(n_radial=, radial_grading=)` overrides
  them, on an H main only.
- Both are stored resolved, so `to_dict()` is explicit and `refined(k)`
  gives `n_radial·k`, `radial_grading^(1/k)`.  A quality warning names
  the ring.
- On a graded H main, `mesh()` checks the switch legs' meshed SJ and
  non-orthogonality ([`Switch`](#switch)); a round tap's SJ check takes
  the whole tee.

**Background:** decisions [0031](../decisions/0031-general-branch-junctions.md) (stage 4), [0033](../decisions/0033-duct-tap-topology.md); tasks [0057](../tasks/0057-duct-tee-rectangular-tap.md), [0063](../tasks/0063-duct-shoe-taps.md), [0070](../tasks/0070-duct-tap-merge-into-tee.md),
[0086](../tasks/0086-h-ports-on-duct-junctions-and-shells.md).

### Wye

A symmetric Y-junction, built as a block layout around a hub (a
prototype).

<picture><source media="(prefers-color-scheme: dark)" srcset="../gallery/img/api_wye-dark.png"><img src="../gallery/img/api_wye.png" alt="Two drawings of a wye.  From above: the inlet runs run_length to the hub, where it splits into two equal daughters, left and right, angle apart (60 degrees, 30 each side of the inlet&#x27;s axis), each branch_length long; left is on the inlet&#x27;s left, at the top.  Looking downstream: roll=0 puts left on the left and right on the right; roll=90 turns them a quarter turn, left up and right down."></picture>

```python
Wye(*,
    angle: float,
    run_length: float,
    branch_length: float,
    n_run: int | None = None,
    n_branch: int | None = None,
    n_split: int | None = None,
    roll: float = 0.0,
    toward: Vec3Like | None = None,
)
```

```python
asm = Assembly(pipe)
left, right = asm.add(Wye(angle=60, run_length=0.1, branch_length=0.2))
```

**Parameters**

| Name | Type | Default | Meaning |
|---|---|---|---|
| `angle` | `float` | required | degrees between the daughters, each at ±`angle`/2 |
| `run_length` | `float` | required | the bifurcation point's distance downstream of the inlet |
| `branch_length` | `float` | required | each outlet's distance from the bifurcation point |
| `n_run` | `int \| None` | `None` | axial layers of the inlet's straight run; unset, `add()` picks the fewest whose cells are no longer than the angular cell at the wall, (π/2)·R / `n_arc` |
| `n_branch` | `int \| None` | `None` | axial layers of each daughter's straight run; unset, chosen as `n_run` is |
| `n_split` | `int \| None` | `None` | axial layers of each daughter's turning block; unset, chosen as `n_run` is and capped at 6 (`limits.WYE_N_SPLIT_MAX`): its cells degrade as it grows |
| `roll` | `float` | `0.0` | rolls the daughters' plane, the inlet's (normal, `right`) plane; a multiple of the period, as for `Tee` |
| `toward` | `Vec3Like \| None` | `None` | the direction the `right` daughter turns toward, snapped as for `Tee` |

**Returns:** `[left, right]`, both with the inlet's spec; `port_names =
("left", "right")`.  `right` turns toward the rolled `right`; each outlet
keeps the rolled `up`.

**Limits**

| Check | Limit |
|---|---|
| sections | circular core and shells, `rot = 0`, `n_outer = 4` |
| `angle` | 30° to 120° |
| `run_length` | more than R·(tan(angle/2) + 0.1); the message gives the number |
| `branch_length` | more than R·(cot(angle/2) + 1); the message gives the number |
| resolved `n_split` | at most `limits.WYE_N_SPLIT_MAX` (6) |
| with shells, `angle` | at least 40° (`limits.WYE_SHELL_MIN_ANGLE`) |
| with shells, total shell thickness T | at most R · min(0.65 tan(angle/2), 0.55) (`WYE_SHELL_TAN_FACTOR`, `WYE_SHELL_MAX`) |
| predicted min corner SJ | warns below `PREDICTED_SJ_MIN` (0.1): single-layer wyes at 30° and 35° |
| predicted non-orthogonality | warns above `OUTLINE_NONORTH_WARN`: every wye does, at 72–82°, in the ring at the crotch, highest at narrow angles |

There is no reject tier for the wye, for either measure, predicted or
meshed.

Shell thickness, allowed and measured (past the measured limit the
daughters' shells fold).  A pipe wall (T ≈ 0.04 R) is well inside.

| `angle` | 45° | 60° | 90° | 120° |
|---|---|---|---|---|
| allowed T | 0.27 R | 0.38 R | 0.55 R | 0.55 R |
| measured limit | 0.28 R | 0.40 R | 0.59 R | 0.84 R |

Shell cells' min corner SJ: 0.11–0.13 at 40°, 0.04 at 30°.

Wall chord error at the crease:

| `n_arc` | 4 | 8 | 16 |
|---|---|---|---|
| chord error | about 3 % R | 1 % R | 0.3 % R |

**Details**

- **Layers.**  A count left `None` resolves to the fewest layers that
  keep every edge it divides, the hub cap's arcs included, no longer
  than the angular cell at the wall, (π/2)·R / `n_arc` (or `axial_cell`
  if shorter).  More turning layers degrade the turning blocks and fold
  120° wyes, hence the cap on `n_split`; so the knee arcs stay coarser
  than the angular cell, about 2–3× at `n_arc` 8.  An explicit count
  above the cap is allowed, and a fold is caught by `mesh()`'s inversion
  check, which names the wye.  `refined(k)` holds `n_split` at the cap
  too.
- **Limits of the cap.**  Default wyes are reliable to about `n_radial`
  6; at 120° with `n_radial` 12 only `n_split` 3 is safe (4 folds).  So
  `refined(k)` of a wye may fold beyond k = 2; `mesh()` raises
  `AssemblyError` naming the wye.  The wall error at the knee, 3–6 % of R
  away from the creases, doesn't fall with `n_arc` (the knee arcs stay at
  6 layers), so grid studies over wyes stop at k = 2.
- **Shells.**  Each shell boundary is the wall's level set at R + T_l,
  built and projected like the wall.  Checked before gmsh.
- **Wall.**  The union of the inlet and daughter tubes, with a sharp
  crotch crease.  `mesh()` projects the junction's wall nodes onto it, so
  they lie on it to rounding; the faces between them are chords.  The
  hub's spherical cap is resolved by `n_run`, not `n_arc`: chords there
  stay about 10 % of R.
- **Quality.**  Measured, not gated.  The worst cells, min scaled
  Jacobian 0.06–0.16 depending on the angle, sit next to the hub's back
  corners.  Projection leaves them within 0.04.

**Background:** decisions [0017](../decisions/0017-wye-junction-prototype.md), [0029](../decisions/0029-wall-exactness-by-node-projection.md); tasks [0030](../tasks/0030-wye-prototype.md) (the quality numbers),
[0051](../tasks/0051-exact-junction-walls.md), [0053](../tasks/0053-multi-layer-wye.md), [0056](../tasks/0056-projection-limits-and-wye-axial-counts.md).

### Closure

A cubic Hermite centreline between two existing interfaces, for
`Assembly.close()` only.

```python
Closure(*,
    n_layers: int | None = None,
    tension: float = 1.0,
    axial_grading: float = 1.0,
)
```

```python
asm = Assembly(pipe, axial_cell=0.02)
a = asm.add(Straight(0.4))
b = asm.add(a, Bend(0.2, 180, n_layers=16))
end = asm.add(b, Straight(0.4))
asm.close(end, asm.inlet, Closure(n_layers=24))
```

**Parameters**

| Name | Type | Default | Meaning |
|---|---|---|---|
| `n_layers` | `int \| None` | `None` | axial cells; `None` resolves from the assembly's `axial_cell` |
| `tension` | `float` | `1.0` | scales the end tangents |
| `axial_grading` | `float` | `1.0` | see [Axial grading](#axial-grading) |

**Limits**

| Check | Limit |
|---|---|
| curvature radius | at least the outer radius |
| turn per layer | at most 30° |
| roll mismatch | exactly half the period is ambiguous and rejected |

**Details**

The curve leaves and arrives along the two interfaces' normals.  The
roll mismatch is taken modulo the cross-section's symmetry period (90°
for a circle or a square, 180° for a rectangle) and spread along the run.

## For a fitting's author

Each fitting also has three pure-Python methods, which `Assembly` calls;
a network's user doesn't.

| Method | Gives |
|---|---|
| `ports(inlet, spec)` | where its outlets go |
| `validate(frames, spec)` | its geometry checks |
| `cell_count(frames, spec)` | its exact cell count |
