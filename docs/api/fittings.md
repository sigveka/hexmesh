# Fittings

## Overview

`hexmesh.interchange` has network-model parts with the same names
(`Straight`, `Bend`, `Reducer`, `Transition`): a part is what an importer
read, and the builder turns it into the fitting of the same name (see
*Network interchange*).

**Axial grading.** `Straight`, `Bend`, `Elbow`, `Reducer`, `SplinePipe` and
`Closure` take `axial_grading=1.0`: the ratio of consecutive axial cell
lengths, inlet → outlet (GMSH's "Progression" law). Above 1 refines toward
the inlet, below 1 toward the outlet. `Straight` grades its axial curves.
The other fittings place one station per layer, so they space their
stations by the same law (for `SplinePipe` and `Closure`, in arc length
plus turning angle). The cell count is unchanged. `MiterBend`, `Tee` and
`Wye` are not graded; `Transition` spaces its stations like `Reducer`.

Every fitting has three parts:
- `ports(inlet, spec)`: where its outlets go;
- `validate(frames, spec)`: geometry checks;
- `cell_count(frames, spec)`.

All three are pure Python. Fittings never build their own interface faces;
they only fill between the faces the assembly built.

**Layer termination (decision 0006).**  `Straight` and `Bend` take
`stack_changes=((i, spec), …)`: from axial cell `i` on (`0 < i <
n_layers`), the stack is `spec`.  Each change adds or removes whole
outermost layers; the remaining layers must keep their names, radii,
`n_radial` and grading.  `validate()` checks this before GMSH and names the
fitting and the layer.
- The station face at a change is built with the fuller stack.  The
  ending layer's annulus there becomes `{layer}_end`.
- `ports()` returns the last stack for the outlet.
- `cell_count()` counts each layer only in the cells where it is present.
- In a `Straight`, a change adds an internal station.  The axial
  progression continues across it, so the nodes are those of the unsplit
  run.

**Switch classes (`hexmesh.assembly.signature`, DESIGN A4).**  Each
fitting declares `strategies`: the switch classes it can bridge between
its inlet and each outlet.  `Straight` and `Bend` declare `{0, 1}`
(layer termination), `Reducer` declares `{0, 2}` (grading-only, below),
and the other fittings declare `{0}`.  A
frozenset applies to every port pair; a tuple gives one per outlet.

- `signature(spec)` is the hashable connectivity signature:
  - per layer: name, layout (`oh_core`, `h_core` or `annulus`), `n_radial` and `radial_grading`;
  - per section: `n_outer`, the symmetry period, `n_arc` and `arc_bump`.

  Radii and `rot` are geometry, not connectivity, so they are left out.
- `classify(a, b)` sorts a pair into a class and lists what differs:

  | Class | Meaning | Bridged by |
  |---|---|---|
  | 0 | equal | any fitting |
  | 1 | whole outermost layers on one side only | layer termination (task 0018) |
  | 2 | same layers, different counts or grading | grading only: a sweep that interpolates grading per station (`Reducer`); counts: nothing (one density per network; GUIDE) |
  | 3 | anything else | nothing (no fitting changes the section topology) |

  A class-2 pair whose only differences are per-layer radial `radial_grading` is
  marked `grading_only` (decision 0016), as class 1 is marked
  `ends="wall"`.  Declaring class 2 bridges those pairs only; a count or
  `arc_bump` difference is still rejected:

  > Reducer: outlet spec differs from the inlet in core n_radial (3 vs 5); core
  > radial_grading (1.0 vs 1.2). That is switch class 2 beyond radial grading (counts
  > or arc_bump): a change of cell count, which no fitting makes: a network has
  > one n_arc and one n_radial per layer; Reducer changes radial grading (radial_grading)
  > only

  Its hint: "keep n_arc and each layer's n_radial (and arc_bump) as the inlet's:
  hexmesh meshes a network at one density; radial grading (radial_grading,
  first_cell) may change along a Reducer (docs/guide/sections.md, 'One density per
  network')".

`Assembly.validate` rejects an undeclared class before GMSH, naming the
fitting, the field and the class, for example:

> Reducer: outlet spec differs from the inlet in n_arc (4 vs 8). That is
> switch class 2 beyond radial grading (counts or arc_bump): a change of cell
> count, which no fitting makes: a network has one n_arc and one n_radial per
> layer; Reducer changes radial grading (radial_grading) only

### Straight

```python
Straight(
    length: float,
    *,
    n_layers: int | None = None,
    axial_grading: float = 1.0,
    stack_changes: Sequence[tuple[int, PipeSpec]] = (),
    twist: float = 0.0,
)
```

A straight run with `n_layers` axial cells.

`twist` (degrees, either sign, any size) rotates the cross-section about
the axis, linearly from inlet to outlet: the outlet's `up` is the inlet's
rolled by `twist` (decision 0031, task 0062). A twisted run places a
station at every axial layer, so every node lies on an exact station face
and walls are exact without projection. It works with shells, ducts (both
layouts), grading and `stack_changes`. `twist=0` meshes exactly as before.

- **Roll per layer** (`twist / n_layers`, the longest layer's when
  graded). A layer's side faces warp by about its roll. Above
  `limits.STRAIGHT_TWIST_WARN` (15°) it warns; above
  `STRAIGHT_TWIST_MAX` (30°) it raises `twist_per_layer_above_maximum`.
  Both name the `n_layers` that passes. `n_layers=None` resolves to at
  least the count that passes the warning tier.
- **Wall shear** (the twist per length: more layers don't change it).
  The wall cells shear by atan(R · twist / length), which lowers the
  corner SJ and raises the non-orthogonality. `validate()` predicts both
  before GMSH (`section_quality.twist_quality`, equal to the meshed values
  to 1e-9) and applies the usual tiers (`PREDICTED_SJ_*`,
  `OUTLINE_NONORTH_*`) where the section alone passes them. The
  messages name the length, or the twist, that passes. For a circle that
  is about 170° per outer radius of length to warn, and 350° per radius
  to raise.
- **Junctions at any roll.** A `Tee` or `Wye` whose `toward=` falls
  between its allowed rolls (more than 1° from a multiple of the
  section's period) twists the `Straight` that ends at its inlet by the
  rest. The straight must be untwisted, so the stored network stays
  explicit: the straight's `twist` and the junction's `roll`. Otherwise
  `add()` raises `toward_off_allowed`; its hint gives a straight that
  works, `add Straight(L, n_layers=n) before the Tee; hexmesh twists it
  by 37° to reach toward`: the shortest length, at least the outer
  radius, whose twist per length passes the wall-shear warn tiers, and
  the fewest layers that roll at most `STRAIGHT_TWIST_WARN` each (task
  0129).  A straight with too few layers names the `n_layers` it needs.

### Bend

```python
Bend(
    radius: float,
    angle: float,
    *,
    n_layers: int | None = None,
    roll: float = 0.0,
    axial_grading: float = 1.0,
    stack_changes: Sequence[tuple[int, PipeSpec]] = (),
    toward: Vec3Like | None = None,
)
```

A circular-arc bend with centreline `radius` and `angle` in (0°, 360°). It
places one station per axial layer, joined by exact arcs. `roll` rotates the
bend plane about the pipe axis: 0 bends toward `up`, 90 toward `right`.
`radius` must exceed the outer radius (for a duct, its half-extent in the
bend plane).

`toward=(x, y, z)` is an absolute direction to turn toward, instead of
`roll`, which is relative to an `up` that changes after every fitting.
`add()` turns its component across the inlet into `roll`. It must be at
least 1° from the inlet axis (`limits.TOWARD_MIN_ANGLE`), and needs a
positive `angle`; giving both `roll` and `toward` is an error. The same
holds for `Elbow` and `MiterBend`.

`stack_changes` ends or starts outer layers inside the bend, as in a
`Straight` (**Layer termination**, above).

### Elbow

```python
Elbow(
    angle: float = 90.0,
    schedule: str = "long",
    *,
    n_layers: int | None = 8,
    roll: float = 0.0,
    axial_grading: float = 1.0,
    toward: Vec3Like | None = None,
)
```

A `Bend` whose radius follows the pipe: 1.5 D for `"long"` and 1 D for
`"short"` (ASME B16.9), where D is the outer diameter of the inlet spec.

### MiterBend

```python
MiterBend(
    radius: float,
    angle: float,
    *,
    n_cuts: int = 1,
    n_layers: int | None = 2,
    roll: float = 0.0,
    toward: Vec3Like | None = None,
)
```

A segmented bend: straight pieces joined at `n_cuts` planar cuts.

- **Shape.** The centreline is the tangent polygon of `Bend(radius, angle,
  roll=roll)`, so the ports are identical. The end legs are
  `radius·tan(cut/2)` long.
- **Layers.** `n_layers` axial cells per end leg, and `2·n_layers` per inner
  segment.
- **Cuts.** Each cut is the exact ellipse where the two pipes meet, and each
  cut turns `angle / n_cuts`, which must lie in [1°, 90°].
- **Measured quality.** min SICN equals the straight-pipe value up to a 60°
  cut, and is about 0.18 at a single 90° cut.

### Reducer

```python
Reducer(
    outlet: PipeSpec,
    *,
    length: float,
    n_layers: int | None = None,
    axial_grading: float = 1.0,
    profile: Profile | None = None,
    chord_tol: float = 1e-3,
)
```

A concentric cone from the inlet spec to `outlet`; a larger outlet makes it an
expander. **It may change sizes and radial grading** (radii, half-widths,
`dR`, and `radial_grading` per layer). The outlet must equal the inlet in everything
else: the layer names and order, each layer's outline shape (a circle stays
a circle; use `Transition` to change shape), `n_radial`, counts, `arc_bump`,
`n_outer` and `rot`. Validation names the fields that differ. Wall nodes
lie exactly on the cone, or on the planes of a rectangle's sides.

Stations interpolate the sizes linearly and each layer's `radial_grading`
geometrically, `radial_grading_in^(1−u) · radial_grading_out^u`, at the same fractions. So a
wall-resolved pipe can change diameter: give both sides the same absolute
`first_cell`, and the solved `radial_grading` differs (decision 0016):

```python
from hexmesh import Assembly, PipeSpec, Reducer

pipe = lambda r: PipeSpec(n_arc=8).core("fluid", radius=r, n_radial=8, first_cell=1e-3)
asm = Assembly(pipe(0.1))
asm.add(Reducer(pipe(0.06), length=0.2, n_layers=6))
```

**Profiles** (decision 0008).  `profile` replaces the cone by a radius
ratio `r(s) = R(s)/R_in` along the axis, `s` from 0 to 1.  Every radius of
the stack scales by `r(s)`, so `outlet` must be the inlet scaled by `r(1)`.
A profile is a `Profile` (`from hexmesh import Profile`), built by one
constructor per kind, which checks the parameters.  It is an immutable
value, and saves as `{"kind": …, <fields>}`.  A tuple (the form before
0.8) is a `profile_type_invalid` error whose hint gives the call:

| `profile` | shape |
|---|---|
| `Profile.cosine(s0)` | smooth constriction (`s0 > 0`) or bulge (`s0 < 0`): `1 − s0·(1 + cos 2π(s − ½))`, `1 − 2·s0` at the middle, back to the inlet radius (RESEARCH §7.3).  `limits.COSINE_S0_MIN ≤ s0 < limits.COSINE_S0_MAX`, i.e. −1 (a bulge to 3 R) up to 0.5 (a closed throat); `s0 = 0` is a plain pipe |
| `Profile.venturi(beta, divergent=15)` | classical venturi (ISO 5167-4): 21° convergent to `beta·D`, throat of length `d`, `divergent` 7°–15° back to `D`, then straight.  Lengths follow from `D`; too short a `length` is rejected with the length needed.  Corners are sharp and always land on stations |
| `Profile.table([(0, 1), (s, r), …, (1, r_out)])` | a table, interpolated by a monotone cubic (PCHIP): no overshoot |

There is one station per axial layer, and every wall node at a station is
exactly on R(s).  Between stations the wall is a straight chord.
`validate()` rejects a chord further than `chord_tol · R_in` from the
profile, before GMSH, and names the `n_layers` needed:

```python
from hexmesh import Profile

pipe = PipeSpec(n_arc=6).core("fluid", radius=0.05, n_radial=3)
asm = Assembly(pipe)
asm.add(Reducer(pipe, length=0.2, n_layers=40, profile=Profile.cosine(0.25)))
```

Each field is an attribute (`p.s0`, `p.beta`, `p.divergent`,
`p.points`), and `p.kind` names the kind.  New kinds (decision 0021's
restrictions) come as new constructors.

A cosine constriction with `s0 = 0.25` needs 36 layers at the default
tolerance.  Each layer adds a full cross-section of cells, so a fine
profile is cheap compared with refining `n_arc` (doubling `n_arc` and `n_radial`
quadruples the cells per layer).

### Transition

```python
Transition(
    outlet: PipeSpec,
    *,
    length: float,
    n_layers: int | None = None,
    axial_grading: float = 1.0,
)
```

A straight transition that changes outline shapes: a circle to a
rectangle (either way), or a rectangle to one of another size or aspect
(decision 0009, task 0029), in every layer of a stack at once (decision
0026, task 0046): an insulated round pipe into an insulated duct, say.
`outlet` is the outlet spec.

- **Specs.** Equal in everything but each layer's outline: the same
  layers (names, order, `n_radial`, `radial_grading`), the same counts per side in
  every layer (a circle's `n_arc` equals a rectangle's `n_width` and
  `n_height`), `arc_bump` and `rot`. Then the two faces have the same mesh
  connectivity (switch class 0). A layer can't start or end in one (use
  `stack_changes`). Circles at both ends in every layer is a `Reducer`:
  **`Reducer` changes sizes, `Transition` shapes.**
- **Stations.** One per axial layer, spaced by `axial_grading` as for
  `Straight`. Each layer's station outline is the point-by-point blend of
  its two end outlines at equal arc-length fractions; a shell's corner
  lines blend with them. So wall and interface nodes lie on the station
  curves, and the end faces are the exact end outlines.
- **Nesting.** Each station's outlines must nest with the containment gap
  of `.shell()`, checked before GMSH at every station and 33 fractions
  between; the error names the station and the layer. (Measured: when the
  ends nest, the blend has kept every station nested.)
- **Corners.** Corner k meets corner k: a circle's corners at 45° + k·90°
  go to the rectangle's corners, with no twist.
- **An H end** (tasks 0085, 0086). One end may be an H duct
  (`layout="h"`) with the other end's counts per side, with or without
  shells. The transition blends to the O-H face of that rectangle (the
  other end's `n_radial` and `radial_grading`, the H end's shells) and embeds a
  `Switch` in the slabs at the H end: the fewest of the `n_layers` that
  give it the switch's shortest length (`Switch`, `length`), at equal
  shares of the length. At least one layer stays for the blend, else a
  `ValueError` names the `n_layers` needed. The same rectangle at both
  ends is a `Switch`; H at both ends is a `Reducer`.

### Switch

```python
Switch(
    *,
    length: float,
    n_layers: int | None = None,
    outlet: PipeSpec | None = None,
)
```

Changes a rectangular duct between the O-H and H sections (decision
0036, task 0085): switch class 1, a pillow (DESIGN A4), in either
direction. The rectangle, counts, `arc_bump`, `rot` and name stay.

- **`outlet`.** The outlet spec. From an O-H inlet it defaults to the
  ungraded H face; give it to grade the H walls (`first_cell=`,
  `wall_bump=`). From an H inlet it is required (it carries `n_radial` and
  the ring's `radial_grading`).
- **Blocks.** Six (the capped construction): the ring sheets close as a
  cup across the duct, open toward the O-H port. A core block runs from
  the O-H face's centre rectangle to a level one ring thickness t before
  the H face, a frustum cap joins it to the whole H face, and four side
  blocks fill the ring. The H grading starts at that level.
- **`length`.** Checked before GMSH: at least
  `max(1.25 t, Δ/0.4, t + Δ/1.0)` (`limits.SWITCH_MIN_LENGTH`,
  `SWITCH_MAX_SHEAR`, `SWITCH_MAX_CORE_SHEAR`; task 0086).  Δ is the
  largest shift of a wall node between the O-H face's sides and the H
  face's graded ones, 0 on an ungraded H face, so there the rule is
  1.25 t.  On a graded face the side blocks' cells shear by about Δ/L
  and the core block's by Δ/(L − t).  The error gives Δ, the limits and
  the shortest length. `n_layers` counts the core's cells (and the
  wall's); `None` resolves from `axial_cell` over `length − t`.
- **Quality.** On an ungraded H face, min scaled Jacobian 1/√3 = 0.577 at
  any aspect ratio, `n_radial` and length, non-orthogonality up to about 54°.
  On a graded one, `validate()` predicts the empirical bound at the
  switch's shear Δ/L (`limits.SWITCH_SHEAR_SJ`, measured over 450
  switches: 0.577 up to 0.1, 0.550 to 0.2, 0.548 to 0.3, 0.546 to 0.35,
  0.501 to 0.4), and `mesh()` applies the SJ tiers to the meshed cells
  too, naming the switch. **Steep wall gradings push the switch's
  non-orthogonality towards 70–80°** (first cell h/100 to h/200, a/b 4),
  and it rises with the length and the ring's `n_radial` (74° at the
  shortest length with n_radial 6, 79.5° at 20 t). So `mesh()` also checks
  the meshed non-orthogonality on the outline tiers: a warning above
  `OUTLINE_NONORTH_WARN` (70°), an `AssemblyError` above
  `OUTLINE_NONORTH_MAX` (80°). The same checks run on a `Transition`'s
  embedded switch and on a graded H main's switch legs.
- **Shells.** The shells run through unchanged: both faces' first shell
  starts at the rectangle's corners. The outlet's shells must be the
  inlet's; the default H outlet copies them.
- **Cells.** `n_width·n_height·(n_layers + n_radial) + 2·(n_width + n_height)·n_radial·n_layers`,
  and per shell `2·(n_width + n_height)·n_radial_shell·n_layers`.

### SplinePipe

```python
SplinePipe(
    *,
    points: Sequence[Vec3Like],
    n_layers: int | None = None,
    end_tangent: Vec3Like | None = None,
    axial_grading: float = 1.0,
)
```

A pipe along a cubic spline through `points`, parametrised by chord length.

- **Start.** `points[0]` must be the inlet position; the spline leaves along
  the inlet direction.
- **End.** It ends along `end_tangent` if given, otherwise with zero
  curvature.
- **Stations.** One station per axial layer, spread by arc length plus
  turning angle, with rotation-minimising (Bishop) frames. The outlet roll
  follows from the curve.
- **Validation.** It rejects curvature tighter than the outer radius, and
  more than 30° of turn per layer.  The tight-curvature error
  (`bend_radius_below_outer_radius`) names the tightest place: its arc
  length from the inlet, its point, and the segment `points[i]`–`points[i+1]`
  it lies in, with `where = {"field": "points", "index": i}`; the hint
  names the point to move (the segment's end nearer the place, never
  `points[0]`).  In the last segment it names `end_tangent` instead
  (`where = {"field": "end_tangent"}`) when the same points with a free
  end bend wider than the radius there (task 0129).

### Tee

```python
Tee(
    *,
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

A centred side-branch tee, perpendicular or a lateral (`angle`), built as
a block layout.

- **Ports.** `port_names = ("run", "branch")`; `add` returns
  `TeeOutlets(run, branch)`.  The run outlet is `2·run_length` downstream of the inlet and keeps the
  inlet's `up`. The branch leaves along the inlet's `up` rolled by `roll`
  about the main axis (0: `up`; 90: `right`) and ends `branch_length` from
  the main axis, measured along the branch axis.
- **Orientation.** `roll` must be a multiple of the section's period (90°
  for a circle), so the junction's corners land on the inlet face's: 45° is
  rejected, naming 90°. `toward=(x, y, z)` gives the branch direction
  instead; `add()` picks the nearest allowed roll, within 1°
  (`limits.JUNCTION_TOWARD_TOL`). Its component across the run sets the
  roll, and `angle` the lean. A direction between the allowed rolls
  twists the untwisted `Straight` before the tee by the rest (task 0062;
  see `Straight`), or is rejected naming the twist needed.
- **Laterals** (decision 0031, task 0060). `angle` is the angle in degrees
  from the run's downstream direction to the branch axis, in (0, 90]: 90 is
  a tee, 45 a 45° lateral leaning downstream. The axis passes through the
  T-point; the branch port's `up` is the axis's normal in the branch plane.
  The saddle is the exact cylinder–cylinder intersection (RESEARCH §3.1),
  so the hole reaches farther downstream (the acute side) than upstream,
  and the room checks below are measured there. The worst cell sits at the
  acute crotch, and quality falls with the angle. The smallest r/R that
  passes `PREDICTED_SJ_MIN` at a long run is 0.20 at 90°, 0.29 at 60°,
  0.50 at 45° and 0.875 at 35°; reaching `PREDICTED_SJ_WARN` needs 0.57 at
  90°, 0.88 at 60°, and no ratio below about 57°, so **those laterals
  always warn**. **30° laterals are rejected at every ratio** (0.074 at
  r/R 0.9). The meshed SJ equals the prediction at these edges (to 1e-3).
  A lateral's rejection or warning names the smallest r/R that reaches
  the tier at its angle (`Tee.smallest_ratio`). A branch leaning upstream is the same lateral
  with the run reversed. On a duct tap `angle` makes a shoe tap (below);
  duct taps reject `offset` (`offset_on_duct_tap`).
- **Offset taps** (decision 0031, task 0061). `offset` (a length, default
  0) moves the branch axis off the main axis by h, along the main's
  `right` after the roll: an offset set-on. The saddle is the exact
  intersection of the offset cylinders, and the hole's reach (run-length
  checks, a lateral's acute side) is measured on it. `offset=0` meshes
  exactly as before. Limits: `|offset| + branch_radius < R` (the branch
  stays inside the main's wall), and `|offset| ≤
  limits.TEE_MAX_OFFSET_RATIO × branch_radius` (1.0): past h = r the
  branch no longer covers the main's top line and the face fills fail
  erratically (from h/r 1.38 measured). Both raise
  `tee_offset_out_of_range`. Quality falls slowly with h: at 90° the
  predicted min SJ is 0.258 → 0.209 for r/R 0.5 from h/R 0 to 0.4, and
  0.150 → 0.136 for r/R 0.3. A tangential set-on (h = R − r) is outside
  both limits.
- **Run length.** `run_length=None` (or omitted) is resolved by `add()` to
  `branch_radius + T + R/2` (T the total shell thickness), or the shortest
  run whose predicted quality reaches the warning tier below, whichever is
  longer (for a lateral, the hole's downstream reach + R/2; where no run
  reaches the warning tier, the shortest that passes the minimum); the
  number is stored, so `to_dict()` stays explicit.
  `branch_length` and `branch_radius` are required.
- **Layers.** `n_run`, `n_branch` and `n_turn` are the axial layers of the
  runs, the branch, and the turning blocks.
- **Branch grading** (task 0131; decision 0028). By default the branch
  copies the main's core `n_radial` and `radial_grading`, so its wall cell scales with
  r/R (about half the main's at r/R 0.5). `branch_first_cell=` (as
  `PipeSpec.core`'s `first_cell`) or `branch_radial_grading=` gives the branch port
  its own core grading; at most one (`grading_args_conflict`).
  `branch_first_cell` resolves in `add()` to `branch_radial_grading`, which is what
  `to_dict()` stores and `refined(k)` takes the k-th root of, so the
  levels nest. The turning station keeps the main's grading and the
  branch run blends to the port's over its `n_branch` layers (the wall
  cell changes linearly along it); the branch port's spec carries the
  new grading, so the next fitting matches it. Counts and shells are
  unchanged, and so are the tee's worst cells (min SJ and
  non-orthogonality equal at r/R 0.3, 0.5 and 0.8, branch wall cell 0.5×
  to 2×, `n_branch` 3 and 6: the junction core sets them). Pipe tees with
  a smaller branch only: an equal tee or a duct tap raises
  `branch_grading_unsupported` (a grading-only `Reducer` after the
  branch does it there; it also gives a geometric change of `radial_grading`
  along its length instead of the linear blend). The agent's density table sets every grading,
  so `advise` drops `branch_radial_grading`.
- **Shells.** Any stack of circular shells runs through the junction
  (decision 0028). The branch copies the main's shells: same names,
  thicknesses, `n_radial` and `radial_grading`. `branch_shells=` is reserved for a
  branch with shells of its own, planned for 1.x (decision 0051): only
  `None` is accepted today (`branch_shells_reserved`). Circular shells and the copied branch
  are stated 1.0 limits (DESIGN §7.1, decision 0051;
  `junction_shells_not_circular`). Each interface group (`interface_fluid_steel`
  …) and the outer wall continue from the main through the junction into
  the branch. Wall and shell-boundary nodes lie on their offset cylinders
  to rounding: the faces are plates through cylinder points (3e-4 of the
  radius), and `mesh()` projects the nodes the rest of the way (decision
  0029, task 0051).
- **Limits.** Circular layers, `rot = 0`, and a branch ratio r/R of at
  most `limits.TEE_MAX_RATIO` (0.95): above it the saddle's curved sides
  pull the meshed quality below the prediction (0.30 against 0.57 at
  0.99). It is rejected with the hint "an equal tee, or a branch radius
  ≤ 0.95 R". r = R is an equal tee (below). With T the total shell thickness, `run_length` must
  exceed `branch_radius + T` (for a lateral, the outer hole's reach
  downstream), and `branch_length` the turning station's height,
  `R + T + (branch_radius + T)/2` (for a lateral, its distance along the
  branch axis that clears the main by that much on the acute side). Both
  are checked before GMSH.
- **Predicted quality.** `validate()` computes the layout's min corner
  scaled Jacobian before GMSH (`Tee.predicted_sj`). Below
  `limits.PREDICTED_SJ_MIN` (0.1) it raises; below
  `limits.PREDICTED_SJ_WARN` (0.3) it warns and records the warning in
  `Assembly.warnings`. Both messages give the shortest `run_length` that
  reaches the tier (`Tee.shortest_run`), or say that none does: the
  junction core's quality is set by the branch ratio, about 0.26 at
  r/R 0.5 at any run. **Tees with r/R below about 0.57 always warn** (task
  0052).
- **Predicted non-orthogonality** (task 0104). `validate()` also predicts
  the junction's worst non-orthogonality, OpenFOAM's definition, from its
  block layout before GMSH: the cells transfinite interpolation makes
  from the block edges' curves, divisions and grading. Above
  `limits.OUTLINE_NONORTH_WARN` (70°) it warns; above
  `OUTLINE_NONORTH_MAX` (80°) it raises `predicted_nonorth_above_maximum`.
  The message names the block (e.g. "the turn block on the branch's
  downstream side") and what lowers it. The same check runs on duct taps
  and wyes. Against the meshed value, over the conformance kit's
  junctions and a sweep of tees and laterals (85 cases), the median
  error is 0.2° and 71 cases are within 2°. **Its known error: up to 3.7°
  optimistic at r/R ≥ 0.6** (a 45° lateral at r/R 0.9 meshes at 66.9°,
  predicted 63.2°; task 0145), and up to 15° pessimistic on 90° tees at r/R 0.9
  with shells (benchmarks/junction_nonorth.py). So `mesh()` also checks
  every junction's meshed non-orthogonality on the same tiers
  (`meshed_nonorth_high`, `meshed_nonorth_above_maximum`), as for
  switches. It says nothing new where the prediction already warned on
  that tier. **Tees with r/R about 0.3
  warn at every angle** (72–77°). An unchanged junction's prediction is
  cached by value, so repeated `validate()` calls are cheap.
- **Equal tees** (decision 0043 amendment 2026-11-10, task 0122). A branch
  radius equal to the main's (within `limits.EQUAL_TEE_RTOL`) builds the
  oriented junction cube: a centre hex, a five-block column to each pipe,
  one projected block on each other side; every element from gmsh's
  transfinite meshing. Square and centred only: any other angle is
  `equal_lateral_angle_below_min` (`limits.EQUAL_LATERAL_ANGLE_MIN`, 90°;
  equal laterals fold as `n_arc` rises), an offset `tee_offset_out_of_range`.
  `run_length=None` resolves the length the cube needs (1.27 R bare, 1.58 R
  under insulation 0.25 R thick); a shorter one is `run_length_too_short`,
  a shorter branch `branch_length_too_short`. The meshed min corner SJ is
  checked at `mesh()`; above `limits.EQUAL_TEE_N_ARC_CLEAN` (48)
  `validate()` warns (`fitting_quality_warning`) before gmsh, naming the
  measured value, or that it is unmeasured above `n_arc` 64.  Measured on
  a 0.1 m pipe, single layer (shelled: the same scaled Jacobian, within
  0.4 % R of crease and 2° of non-orthogonality):

  | `n_arc` | min scaled Jacobian | max non-orthogonality | crease miss |
  |---|---|---|---|
  | 8 | 0.511 | 46° | 3.7 % R |
  | 16 | 0.399 | 47° | 2.0 % R |
  | 32 | 0.330 | 52° | 1.1 % R |
  | 48 | 0.305 | 58° | 0.7 % R |
  | 64 | 0.293 | 66° | 0.5 % R |

  The quality falls as `n_arc` rises: projection moves the side blocks'
  wall nodes up to 0.18 R whatever the cell size.  The crease where
  branch and main meet crosses the cube's faces beside the branch, so its
  chord error falls only as fast as the cells shrink.  `n_arc` 64 needs
  about 5 GB of memory.
  `mesh(order=2)` rejects it (`second_order_unsupported`), as it does the
  wye.
- **Duct taps** (decision 0033, task 0070). On a rectangular main the tee
  is a duct tap: `branch=RectShape(half_w, half_h, n_width=…, n_height=…)` or
  `branch=CircleShape(radius, n_arc=…)` (`branch_radius` is the pipe
  shorthand; on a pipe, `branch=CircleShape` is the same as it).
  - **Face and side.** `face="wide"` (default) or `"narrow"`; `roll` 0 puts
    the tap on the +`up` face (wide face of a duct wider than deep) or the
    +`right` face (narrow), 180 on the opposite one. `toward` is rejected.
  - **Branch frame.** The branch keeps the main's counts per side (a
    class-0 port), so its section must have the main's `(n_width,
    n_height)`, or for a round tap the main must have equal counts and
    `n_arc` match them. On an up/down face the branch's `up` is the main's
    axis, so its `half_w`/`n_width` run across (along the main's `right`)
    and `half_h` along the main; on a right/left face its `up` is the
    main's `up`, so `half_w` runs along the main and `half_h` across.
  - **Size.** A tap inside the face (pillowed) reaches at most
    `limits.DUCT_TAP_MAX_RATIO` (0.93) of the face's half-width across. A
    rectangular tap exactly as wide as the face is a **full-width tap**
    (below). In between is rejected with the largest tap that fits.
  - **Full-width taps** (task 0057). The pipe tee's layout with straight
    edges: the hole's corners lie on the duct's creases and every wall is
    a plane. No tunables (`margin` … `n_wall` are rejected); `n_turn` is
    the turning blocks' layers. `run_length=None` resolves to the tap's
    half-length along the main plus half the duct's smaller half-extent.
    The predicted SJ (meshed = predicted) depends only on the tap's length
    along the main, p, relative to the duct's ring thickness t =
    (1 − OH_RATIO)·min(half_w, half_h): 0.12 at p = 0.5 t, 0.20 at
    0.75 t, 0.40 at 1.5 t, 0.55 at 2.25 t, 0.58 (1/√3) at 3.75 t and beyond. Neither `run_length`, `n_arc`
    nor the aspect changes it, so its tier messages suggest a longer tap.
    `branch_length` must exceed the turning station, the face plus half
    the branch's smaller half-extent.
  - **Tunables.** `margin`, `dome`, `sheet` (layout shape) and `n_wall`
    (cells from a station to the hole) are resolved by `add()` to the best
    predicted quality and stored, so `to_dict()` stays explicit; give them
    to override. `run_length=None` resolves to the tap's reach along the
    main plus 4 ring thicknesses.
  - **Quality.** The predicted-SJ tiers as above. A round tap's prediction
    can overestimate by up to 0.13, so for round taps the prediction only
    rejects (below 0.1) and `mesh()` applies both tiers to the meshed
    cells, naming the fitting: one warning, not two. A narrow-face tap on a duct of
    aspect ≥ `limits.DUCT_TAP_NARROW_ASPECT_WARN` (3) warns and suggests
    the wide face (min SJ about 0.13, non-orthogonality up to 82°).
  - **Shoe taps** (decision 0031 stage 4, task 0063). `angle` α in (0, 90]
    leans the branch downstream, its axis through the main's axis point
    as a lateral's. Every tap kind takes it: rectangular, round,
    full-width, either face, an H main. The hole is the branch section cut
    by the face: stretched by 1/sin α along the main and centred b·cot α
    downstream, where b is the face's distance from the axis (an exact
    ellipse for a round branch).  There is no option yet to place the
    hole itself: place the junction point accordingly. Inside the main the layout is the
    perpendicular one on that hole; the branch run leans, so every wall
    stays exact (planes, and the cylinder, to 1e-15). The room checks
    measure the hole's acute end:
    - `branch_length` must exceed (b + p·cos α)/sin α, p being the branch's
      reach along the main; for a full-width tap, half its smaller
      half-extent more (the turning station);
    - `run_length` must exceed the hole's far end along the main plus the
      station margin. `run_length=None` resolves it.
    Measured on a 2:1 duct, wide face, reach 0.3 and 0.6 of the face
    (`validation/tools/duct_shoe.py`): pillowed rectangular and round shoes
    keep min SJ ≥ 0.34 down to 45° (0.37–0.43 at 90°); at 30° the branch
    run's acute edge sets 0.22, so they warn. Full-width shoes fall faster:
    0.22–0.29 at 45° and 0.13–0.16 at 30° (warn). Their tier messages name
    a larger angle.
  - **On an H main** (task 0086). The junction's blocks stay O-H: the
    main's rectangle pillowed into an O-H face with a ring of `n_radial`
    cells, and a `Switch` leg at each H port, the main's two and a
    rectangular branch's (a round branch stays O-H). Each leg is the
    switch's shortest (`Switch`, `length`), with `n_run` layers (`n_branch`
    for the branch), and comes out of `run_length` and `branch_length`:
    a room error from the junction inside names the legs. The ring is
    derived from the H face: `n_radial` is the number of H cells whose
    midpoint lies within a ring thickness of the wall on the smaller side
    (at least 1), and `radial_grading` puts the ring's wall cell at the H face's.
    Override with `Tee(n_radial=, radial_grading=)`, on an H main only. Both are stored
    resolved, so `to_dict()` is explicit and `refined(k)` gives `n_radial·k`,
    `radial_grading^(1/k)`. A quality warning names the ring. On a graded H main,
    `mesh()` checks the switch legs' meshed SJ and non-orthogonality
    (`Switch`, quality); a round tap's SJ check takes the whole tee.
  - **Limits.** Single-layer ducts, `rot = 0`, `n_outer = 4`;
    `branch_length` beyond the face.

### Wye

```python
Wye(
    *,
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

A symmetric Y-junction, built as a block layout around a hub (prototype,
decision 0017).

- **Ports.** `port_names = ("left", "right")`; it returns `[left, right]`,
  both with the inlet's spec. The daughters leave the bifurcation point,
  `run_length` downstream of the inlet, at ±`angle`/2 in the inlet's
  (normal, `right`) plane rolled by `roll`; `right` turns toward the
  rolled `right`. Each outlet is `branch_length` from the bifurcation
  point and keeps the rolled `up`.
- **Orientation.** `roll` is a multiple of the period, as for `Tee`;
  `toward` is the direction the `right` daughter turns toward, snapped the
  same way.
- **Layers.** `n_run` and `n_branch` are the axial layers of the straight
  runs (inlet, each daughter); `n_split` those of each daughter's turning
  block.  A count left `None` is resolved in `add()`: the fewest layers
  that keep every edge it divides, the hub cap's arcs included, no longer
  than the angular cell at the wall, (π/2)·R / `n_arc` (or `axial_cell` if
  shorter).  A resolved `n_split` is capped at `limits.WYE_N_SPLIT_MAX`
  (6), because more turning layers degrade the turning blocks and fold
  120° wyes; so the knee arcs stay coarser than the angular cell, about
  2–3× at `n_arc` 8.  An explicit count above the cap is allowed, and a
  fold is caught by `mesh()`'s inversion check, which names the wye.
  `refined(k)` holds `n_split` at the cap too (task 0056).
- **Limits of the cap.**  Default wyes are reliable to about `n_radial` 6;
  at 120° with `n_radial` 12 only `n_split` 3 is safe (4 folds).  So
  `refined(k)` of a wye may fold beyond k = 2; `mesh()` raises
  `AssemblyError` naming the wye.  The wall error at the knee, 3–6 % of R
  away from the creases, doesn't fall with `n_arc` (the knee arcs stay at
  6 layers), so grid studies over wyes stop at k = 2.
- **Limits.** Circular core and shells, `rot = 0`, `n_outer = 4`, and
  `angle` from 30° to 120°. `run_length` must exceed R·(tan(angle/2) + 0.1)
  and `branch_length` R·(cot(angle/2) + 1); the messages give the numbers.
- **Shells** (task 0053).  Each shell boundary is the wall's level set at
  R + T_l, built and projected like the wall.  Checked before gmsh:
  - `angle` ≥ 40° (`limits.WYE_SHELL_MIN_ANGLE`; the shell cells' min
    corner SJ is 0.11–0.13 at 40°, 0.04 at 30°);
  - total shell thickness T ≤ R · min(0.65 tan(angle/2), 0.55)
    (`WYE_SHELL_TAN_FACTOR`, `WYE_SHELL_MAX`): 0.27 / 0.38 / 0.55 R at
    45° / 60° / 90°–120°.  The measured limits are 0.28 / 0.40 / 0.59 /
    0.84 R at 45° / 60° / 90° / 120°; past them the daughters' shells fold.
  A pipe wall (T ≈ 0.04 R) is well inside.
- **Quality warning.** `validate()` warns when the layout's predicted min
  corner SJ is below `PREDICTED_SJ_MIN` (0.1): single-layer wyes at 30°
  and 35°.  It also warns when the predicted non-orthogonality (see the
  tee's) is above `OUTLINE_NONORTH_WARN`: every wye does, at 72–82°, in
  the ring at the crotch, highest at narrow angles.  There is no reject
  tier for the wye, for either measure, predicted or meshed, until its
  layout redesign.
- **Wall.** The union of the inlet and daughter tubes, with a sharp crotch
  crease. `mesh()` projects the junction's wall nodes onto it (decision
  0029), so they lie on it to rounding; the faces between them are
  chords. At the crease the chord error is about 3 %, 1 % and 0.3 % of R at
  `n_arc` 4, 8 and 16 (task 0051). The hub's spherical cap is resolved by
  `n_run`, not `n_arc`: chords there stay about 10 % of R.
- **Quality.** Measured, not gated (decision 0017). The worst cells, min
  scaled Jacobian 0.06–0.16 depending on the angle, sit next to the hub's
  back corners. The numbers are in task 0030; projection leaves them
  within 0.04 (task 0051).

### Closure

```python
Closure(
    *,
    n_layers: int | None = None,
    tension: float = 1.0,
    axial_grading: float = 1.0,
)
```

For `close()` only. It runs a cubic Hermite centreline between two existing
interfaces, leaving and arriving along their normals. The roll mismatch is
taken modulo the cross-section's symmetry period (90° for a circle or a
square, 180° for a rectangle) and spread along the run; exactly half the
period is ambiguous and rejected.
`tension` scales the end tangents. It is rejected if the curve is tighter
than the outer radius, or turns more than 30° per layer.
