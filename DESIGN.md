# hexmesh — Design

This document states the design philosophy of hexmesh: what the tool is,
the rules every part of it follows, and how pipe fittings are assembled
into a network.  Where current code deviates from these rules, the
deviation is listed in [Current deviations](#9-current-deviations) and is
considered technical debt, not precedent.

The mathematics behind individual fittings (frames, bend and miter
geometry, cylinder intersections, junction block topologies) and the
supporting literature are in [`docs/RESEARCH.md`](docs/RESEARCH.md).

---

## 1. Purpose and scope

hexmesh generates **structured, all-hex, conformal** meshes of pipe
networks for CFD (primarily OpenFOAM), including multi-material
cross-sections (fluid, pipe wall, insulation) for conjugate heat transfer.

**In scope**

- Circular and rectangular pipes with concentric material layers
- Standard fittings: straights, bends, elbows, miters, reducers,
  transitions, spline routes, tees, wyes, laterals, crosses
- Tree and looped networks with multiple inlets and outlets
- Networks defined in code or from piping data (graph, PCF, …)

**Out of scope**

- Arbitrary CAD geometry
- Tetrahedral or hex-dominant fallback meshing
- Repairing non-conformal geometry after the fact

If a geometry cannot be meshed under these rules, hexmesh rejects it with
an error that names the offending fitting or interface.

**Platforms** (decision 0039)

| layer | Linux | macOS | Windows |
|---|---|---|---|
| meshing (`core`, `sections`, `assembly`, `interchange`, `io`) | yes | yes | yes |
| studies and validation, Docker runner | yes | yes | yes (Docker Desktop) |
| studies and validation, native OpenFOAM runner | yes | — | WSL only |

Files meant for OpenFOAM or a shell are written with `\n` line endings
on every host.  Text I/O names its encoding (UTF-8).  POSIX-only calls
have a fallback and never crash elsewhere.  CI checks the meshing
claim on all three.

---

## 2. Core principles

1. **All-hex, structured, conformal.** Every cell is a hexahedron; every
   shared face has exactly one node set on both sides.
2. **Conformal by construction, never by repair.** No `occ.fragment()`,
   no `removeDuplicateNodes()`, no spatial (bbox) entity recovery.  If a
   fitting needs any of these, its block template is wrong.
3. **Topology first, geometry second, GMSH last.** Block structure is
   decided and validated before any point is placed; GMSH is only called
   once the whole network is known to be consistent.
4. **Fail before meshing.** Every check that can be made without GMSH is
   made without GMSH.
5. **Topology and density are separate.** Topology (`n_outer`, `rot`,
   layer stack) fixes where interfaces land.  Density (`n_arc`, `n_radial`,
   `n_layers`, grading) only sets resolution and can be scaled freely.
6. **gmsh meshes; hexmesh corrects, and says so.** gmsh creates every
   element of a default build.  hexmesh may move nodes onto the exact
   geometry afterwards (wall projection, second-order wall nodes), and
   records every such move in the quality report and the manifest.
   Elements written by hexmesh are an explicit opt-in per fitting,
   always stated ([decision 0046](docs/decisions/0046-gmsh-meshes-hexmesh-corrects.md)).

---

## 3. Layers

| Layer | Answers | Contains | Calls GMSH |
|---|---|---|---|
| **Intent** | *What* is the network? | Graph of nodes (absolute positions) and edges (fitting type + parameters + pipe spec) | No |
| **Topology** | *How* do blocks connect? | Interfaces with types and frames; fitting block templates with typed ports; resolved density | No |
| **Realisation** | *Where* are the points? | GMSH geometry, transfinite constraints, physical groups, mesh | Yes |

Each layer only consumes the one above it.  The turtle-style `Network.add()`
API is a front end to the Intent layer: it records nodes and edges, it
does not build geometry.

### 3.1 Capabilities

The layers above say *when* work happens.  The packages say *who owns*
it.  Each package is one capability.  It depends only on capabilities
to its left, and it reaches them only through their public names
([decision 0037](docs/decisions/0037-capability-boundaries.md)).

`core` → `sections` → `assembly` → `interchange` → `study` → `agent`

| Capability | Owns | Calls GMSH |
|---|---|---|
| `core` | shapes, specs, grading: pure data and geometry | No |
| `sections` | section layouts: how a cross-section is blocked, its signature, its corner and patch description, its GMSH face | Realisation part only |
| `assembly` | fittings, interfaces, the graph, validation, realisation, meshing | Realisation part only |
| `interchange` | the network model, importers, the builder | No |
| `study` | studies, solver stages | Through `assembly` |
| `agent` | the tool layer for agents and the `hexmesh` CLI: schema, describe, preview, advise (decision 0040).  Nothing else in hexmesh imports it | `build` only, through `assembly` |

`io.writers` is a leaf used by `assembly` and `study`.  `_occ` is the
shared OCC helper for `sections` and `assembly`.  `errors` (the
structured errors, task 0094), `version` and `_gmsh` (gmsh, loaded on
first use; decision 0040, amendment 2026-11-07) are shared leaves that
every package may import.  Only meshing loads gmsh; the agent commands
other than `build` load neither gmsh nor scipy (a test in
`test_architecture`).

Rules:
- **Shapes and section layouts own their behaviour.**  Code outside
  `core.shape` and `sections` asks a shape or layout; it doesn't switch
  on its type or read its fields to work out a shape-specific answer.
- **No private name crosses a package.**  If another capability needs
  it, it is public in its owner.
- **One description per concept.**  A layout's corners, edges and
  patches are declared once, and both the GMSH face and the block
  layouts use that declaration.
- `tests/test_architecture.py` checks the dependency order, private
  names and module cycles.  It also caps the number of shape-specific
  sites outside `core.shape` and `sections`.  The cap only goes down.

---

## 4. Assembly rules

Assembly is defined by one question: **who creates shared faces?**
The answer in hexmesh is: **the assembler does, once, before any fitting
is built.**

### Rule A1 — Interfaces are first-class

Every boundary between two fittings, and every open network end, is an
**interface**.  Interfaces are created by the assembler.  A fitting never
creates its own port faces.

### Rule A2 — Fittings are fills

A fitting is a **fill between N existing port faces**.  It creates only its
internal entities (points, curves, surfaces, volumes) and must not create,
modify or duplicate any entity belonging to an interface.

### Rule A3 — Every interface has its own frame

An interface has an absolute pose: position, normal, and roll (an `up`
vector).  The roll fixes where structural corners lie.  Any twist needed
between two frames is the responsibility of the fitting between them,
never of the assembler.

### Rule A4 — Ports are typed

An interface type consists of:

- boundary kind (circular / rectangular / square shell)
- section layout of the core (`oh`, or `h` for rectangular cores)
- layer stack (material names and order)
- `n_outer` and `rot`
- `n_arc` (or `n_width`, `n_height`) and per-layer `n_radial`

Every port that touches an interface must match its type exactly.
Between a fitting's own ports, the **mesh signatures** may differ only in
ways covered by a strategy the fitting declares (§6,
[decision 0011](docs/decisions/0011-port-face-signatures-and-switch-strategies.md)):

| Class | Signatures differ by | Strategy |
|---|---|---|
| 0 | nothing (only geometry or block boundaries) | sweep: every sheet continues |
| 1 | closed rings of cells (O-rings, outermost layers) | pillow / unpillow |
| 2 | counts or grading within the same layout | grading only: a sweep, grading interpolated per station ([decision 0016](docs/decisions/0016-class-1-granularity-and-grading-changes.md)); counts: refinement template (fixed ×2 or ×3) |
| 3 | anything else | declared non-conformal joint |

A section's shape is geometry: circular and rectangular O-H cores share
one layout, and the signature's symmetry period is the combinatorial one
(from the counts).  Roll handling uses the geometric P of §6.1.  So a
circle ↔ rectangle transition with equal counts is class 0
([decision 0009](docs/decisions/0009-rectangular-sections-and-transitions.md)).
The layout is topology: a rectangular O-H face is a pillowed H face, so
O-H ↔ H on a rectangle with equal `n_width`, `n_height` is class 1
([decision 0036](docs/decisions/0036-cartesian-rectangular-section.md)).

So type changes (diameter, layer stack, boundary kind) still happen
*inside* a fitting, never across an interface.  Outermost layers
(insulation, cladding) may stop or start at a station inside any sweep;
the end annulus becomes a wall
([decision 0006](docs/decisions/0006-layer-stack-changes-in-sweeps.md)).

### Rule A5 — Density is solved globally; axial resolution is local

`n_arc` and `n_radial` must agree across every connected interface and are
resolved over the whole network before realisation.  `n_layers` and axial
grading belong to the individual fitting.  `Network.refinement` scales
all of them uniformly.

### Rule A6 — Build order is irrelevant

Once interfaces exist, fittings may be filled in any order and must
produce an identical mesh.  Any order dependence indicates a violation of
A1 or A2.

### Rule A7 — Boundaries come from the graph

Physical groups are derived from the graph, not from geometric search:

- volumes — by material layer (optionally also by fitting)
- open interfaces (ports with no neighbour) — one patch per node, named
  after the node
- outer walls and material interfaces — from the fittings' declared
  wall and interface surfaces.  Material-interface groups are named
  `interface_<inner>_<outer>` (hexmesh-owned names, `[A-Za-z0-9_]`, so
  they never collide with names that solvers' tools invent)

Every group's **role** (`wall`, `open_end`, `interface`, `volume`) comes
from the graph as well, and is exported with the mesh, so downstream
tools apply boundary types without guessing from names
([decision 0013](docs/decisions/0013-openfoam-group-names-and-boundary-roles.md)).

---

## 5. The assembly pipeline

```
1. Intent      build graph (nodes, edges, specs)           net.add(...) / readers
2. Place       compute every interface pose                 absolute coordinates
3. Validate    port types, density, fit, clearance         errors name fitting/interface
4. Faces       build each interface face in GMSH, once
5. Fill        build each fitting between its port faces   any order
6. Groups      physical groups from the graph
7. Mesh        transfinite meshing + quality report
```

Steps 1–3 never touch GMSH.  A network that passes step 3 must mesh.

---

## 6. The fitting contract

Every fitting type provides:

| Member | Layer | Purpose |
|---|---|---|
| `ports(...)` | Topology | Given the incoming interface (or graph context), return the pose and type of every port |
| `validate(ports)` | Topology | Check that the fitting can be built between these ports (length, radius, angle, clearance); raise naming the fitting |
| `template` | Topology | The fixed block topology of the fitting for a given `n_outer` |
| `strategies` | Topology | The port-pair classes (A4) the fitting can bridge; `validate` rejects any other pair before GMSH, naming the difference and the strategy that would bridge it |
| `fill(port_faces)` | Realisation | Build internal entities between existing port faces; return volumes, walls and material interfaces |

The block template of a fitting is fixed for a given fitting type and
`n_outer`; only geometry is parameterised.  New fitting variants
(equal-diameter tee, lateral, cross) are new templates, not special cases
inside existing ones.

A **head** (`Head`, not promised for 1.0) is a fitting with one port.
It closes an outlet (`asm.add(outlet, Head(…))`) or the inlet
(`asm.prepend(Head(…))`, which turns the head's frame round), so a
network may have no open port: a closed vessel has walls, material
interfaces and volumes, and no `open_end` group (A7;
[decision 0087](docs/decisions/0087-public-head-and-vessel-examples.md)).

The fill primitive is a transfinite volume built between existing faces
(see `fittings._connect_layer`).  OCC `extrude` / `revolve` create their
own outlet face and therefore cannot be used to fill toward an existing
interface.

**Exactness lives in curves and nodes, not in OCC surfaces.**  OCC filled
surfaces deviate from the true geometry (≈3 % of radius on a 30° bend
slab, ≈21 % on a 90° slab), and exact trimmed surfaces of revolution are
unreliable in OCC.  A fitting therefore guarantees geometric accuracy by
placing every mesh node on an exact curve: station faces plus exact axial
curves (lines, circular arcs), with one axial layer per slab where the
axis is curved.  Filled side surfaces then only carry element faces
between exact nodes.  Interior nodes follow from transfinite
interpolation of those exact boundaries
([RESEARCH §5](docs/RESEARCH.md#5-filling-blocks-between-fixed-boundaries)).

A filled surface may carry interior mesh nodes only where it is the
exact surface.  A slab with several axial layers therefore needs exact
side surfaces: straight slabs use ruled surfaces (a ruled surface
between two identical parallel arcs is the cylinder).  Where no exact
surface is available, use one axial layer per slab.  A twisted `Straight`
places a station at every axial layer, rolled linearly with axial
distance; every node lies on an exact station face, so its walls are
exact without projection (decision 0031, amendment 2026-11-09).  The conformance
kit checks every wall and interface node against its analytic surface.
Where a face's exact surface can't be built as a conformal OCC surface
(junctions whose wall crosses several smooth pieces, or a crease), the
fitting supplies an analytic wall projector instead, and
`Assembly.mesh()` moves that face's mesh nodes onto the wall between
surface and volume meshing (decision 0029).  The projection maps each
node onto the wall along a smoothed normal: the nearest point away from
creases; near a crease it keeps neighbouring nodes in order and never
crosses into another branch.  `Assembly.mesh()` rejects inverted cells
in the projected fittings, and warns when a node moves more than its
wall's local radius (`limits.py`).  The kit checks the final mesh
nodes.  With second-order elements (`order=2`), the high-order
wall nodes of projected fittings are projected too, and gmsh's
high-order optimisers are not used: they move wall nodes back onto the
OCC surface (decision 0034).
(Decision 0015; plate-filled sides sagged up to 1.08 % of R and biased
Poiseuille Δp by 2.6 %, [RESEARCH §7.4](docs/RESEARCH.md#74-laminar-hagenpoiseuille-verification-task-0020).)

The prototype in `hexmesh/assembly/` implements this pipeline for
`Straight`, `Bend` and `Closure` (`tests/test_assembly.py`).

### 6.1 Shared fitting infrastructure

Fittings are thin: they describe *what* to build, and a small set of
shared builders does the building.  Five pieces, each with one rule.

**Sections — a cross-section's layout is described once, in `sections`.**
A section layout owns:
- its blocking;
- its port signature;
- its corner and patch declaration (pure, used by block layouts);
- its GMSH face.

There are two layouts ([decision 0036](docs/decisions/0036-cartesian-rectangular-section.md)):

| Layout | Shapes | Use |
|---|---|---|
| `oh`: the 5-patch O-H face | circle, rectangle, blend | every circular core; rectangular cores on request |
| `h`: one Cartesian patch, graded to the walls | rectangle | **the default for rectangular cores** |

The layout is chosen on the core (`PipeSpec.core(..., layout=)`), not on
the shape.  A saved description without a layout reads as `oh`.

Fittings and the assembler use the layout; they don't re-describe it.
A new layout is one new module in `sections`.  The interface all
layouts share is derived from `oh` and `h` (task 0084;
[decision 0037](docs/decisions/0037-capability-boundaries.md)).

**Sweeps — every single-path fitting is a sweep.**
A fitting with one inlet and one outlet is defined only by its *path* —
station frames, and the spec at each station — and the kind of axial
curve joining stations (line, arc about an axis).  One shared builder
creates the internal station faces and fills the slabs between them.

| Fitting | Path | Axial curve | Spec along path |
|---|---|---|---|
| Straight | two frames | line | constant |
| Bend | frames rotated about the bend axis | arc | constant |
| Closure | Hermite centreline, Bishop frames, distributed twist | line | constant |
| Reducer / Expander / profiled pipe | two frames + profile R(s) ([decision 0008](docs/decisions/0008-profiled-sweep.md)) | line (chords between exact stations, error bounded in `validate()`) | interpolated |
| Spline pipe | spline centreline, Bishop frames | line | constant |

Any sweep may also drop or add **outermost** layers at an internal
station ("Spec along path" then varies only in its outer layers); the
remaining layers must be identical on both sides (decision 0006).

Path geometry for each row (frames, torus bend, reducers) is in
[RESEARCH §1–2](docs/RESEARCH.md#1-frames-along-a-centreline).  Miter
bends are absent from the table: their oblique joint plane does not fit
the sweep model as it stands
([RESEARCH §2.3](docs/RESEARCH.md#23-miter-bend-miterbend)).

A new single-path fitting supplies a path and, where needed, its own
`validate` checks; it must not write its own fill.  `Sweep.validate`
checks every slab before GMSH: centreline bend radius above the pipe
outer radius, corner correspondence defined, and — where axial edges are
straight chords — a normal turn of at most 30° per slab.

**Corner identity — corners are named by the frame, never found by distance.**
Every section shape has numbered structural corners and a **symmetry
period P**: the smallest roll that maps the section's mesh onto itself.

| Section | Corner *k* | P |
|---|---|---|
| Circular O-H | at angle `π/4 + rot + k · 2π / n_outer` from `frame.right` | π/2 for every `n_outer` (the mesh repeats every 90°; `n_outer` only partitions it, [decision 0005](docs/decisions/0005-n-outer-as-sub-partition.md)) |
| Square | *k*-th corner (NE, NW, SW, SE), rotated by `rot` | π/2 |
| Rectangle, w ≠ h | *k*-th corner (NE, NW, SW, SE), rotated by `rot` | π |

The correspondence between two faces is the index offset given by their
frames alone.  Carry one frame onto the other face's plane by the minimal
rotation, take the roll between them, round it to a multiple of P, and
convert that to corner steps.  A roll within 10⁻⁹ of P/2 is ambiguous and
an error.  It is computed in pure numpy, so it is checked in validation
and reused unchanged in `fill`; curve directions are resolved by endpoint
tags.  Nearest-distance matching is forbidden: it fails for faces that
are far apart or at large angles to each other, such as a junction
branch.  ([Decision 0010](docs/decisions/0010-section-symmetry-period.md).
Rectangular sections: decision 0009, accepted.  A circle's P is π/2 at
every `n_outer`: `n_outer = 8` is a sub-partition, decision 0005.)

**Blocks — every multi-port fitting is a layout of hex blocks.**
A junction is built from hex blocks (8 corners, 12 edges with a curve
kind, 6 faces), some of whose faces are interface faces.  Blocks get
shared corners, edges and faces from a registry keyed by *topological
identity* (owning block and local index), never by coordinates.  This
keeps a junction conformal by construction (P2) without `fragment()` or
node merging.  Tee, wye, lateral and cross are block layouts on top of
this builder, not separate geometry code.  The closed-form tee/lateral
intersection curve and published bifurcation block layouts are in
[RESEARCH §3–4](docs/RESEARCH.md#3-tee-and-lateral-the-intersection-curve).

**Conformance — every fitting passes one shared test kit.**
A parametrised suite checks the design rules for any fitting:

- `ports` and `validate` run without GMSH (P3, P4)
- `fill` leaves port faces untouched (A1, A2)
- no coincident hex nodes; every interior interface is shared by
  exactly two fittings (P2)
- every permutation of the fill order gives the same mesh (A6)
- each surface belongs to exactly one physical group (A7)
- every port pair falls within the fitting's declared `strategies`, and
  undeclared pairs are rejected before GMSH (A4)

A fitting is not finished until it passes the kit.

**Not built on speculation.**  The infrastructure is a protocol plus
shared builders, not a class hierarchy or a plugin registry.  Generic
N-port junction topology is derived from at least two working junctions
(tee and wye), not designed ahead of them.  Published n-way constructions
exist ([RESEARCH §4.4](docs/RESEARCH.md#44-what-this-means-for-stage-6-y-junction-redesign))
but are held back by this rule.

---

## 7. Junctions

A junction is an ordinary fitting with three or more ports.  Its internal
blocks (stub, saddle, T-zone) are private to it.  Neighbouring fittings see
only its port faces.

Junction port frames must place structural corners where the junction
template needs them.  `n_outer` is a **partition** of the O-H face, not
a different mesh ([decision 0005](docs/decisions/0005-n-outer-as-sub-partition.md)):
`n_outer = 4m` cuts each ring patch into m and the core into m × m
along existing grid lines, with identical connectivity and node
positions.  So a template that needs corners at 0°/90°/180°/270° asks
for `n_outer = 8` at no mesh cost.  An interface carries the finest
partition any fitting on it needs.  The tee (§7.1) and the wye
(decision 0017) work with `n_outer = 4`.
[RESEARCH §4.4](docs/RESEARCH.md#44-what-this-means-for-stage-6-y-junction-redesign),
[§9.2](docs/RESEARCH.md#92-n_outer-as-a-sub-partition-no-mesh-change).
Tee side corners land at ±arcsin(r/R) for any `n_outer`
([RESEARCH §3.2](docs/RESEARCH.md#32-consequences-for-block-topology)).

### 7.1 Tee: continuous ring layer

The tee (`hexmesh/assembly/tee.py`, `n_outer = 4`, `rot = 0`) does not
place the branch on the main pipe's wall.  Instead the O-grid ring layer
stays continuous around the junction, as an offset of the whole tee wall:

- the main approach and departure top-ring blocks turn the corner into
  the branch's −x and +x ring blocks;
- the junction's two side-ring blocks turn into the branch's ±y ring
  blocks;
- one core block at the T-point links the main cores to the branch core.

Each turn face runs from a saddle arc to the branch core and bisects the
270° re-entrant corner, so every block stays a proper hex.  The saddle
corners are the branch OH's diagonal corners, at ±r/√2 along both the
main axis and the transverse direction.  They become the corners of the
junction's internal stations, so every arc keeps `n_arc` divisions and no
sub-arc rule is needed.  All three ports keep the standard OH pattern.

Tried and rejected: hole-on-wall layouts, where the branch's 5 patches
sit on the main pipe's wall and the main blocks below are split to
match.  The branch's ring sheet must then either end at a closed "cap"
or "plate" block with five faces on one smooth surface (degenerate
cells), or run through to the main inlet and outlet faces, which would
change their topology.

**Effective range** (decision 0031, amendment 2026-11-07; measured in
task 0060).  The branch may lean (`Tee(angle=…)`, a lateral).  The
branch-to-main radius ratio r/R is at most `TEE_MAX_RATIO` = 0.95; above
it the meshed quality falls below the prediction.  The smallest r/R that
passes the scaled-Jacobian floor (0.1), by angle:

| angle | smallest r/R |
|---|---|
| 90° | 0.20 |
| 60° | 0.29 |
| 45° | 0.50 |
| 35° | 0.875 |
| 30° | none |

There is no separate angle limit: the quality tiers reject, and the hint
names the angle and the smallest r/R that passes at it.  Laterals below
about 57° always warn.  The worst cell is the turn block at the acute
crotch.  30° laterals need a different crotch layout (held).

**Stated limits for 1.0**
([decision 0051](docs/decisions/0051-design-9-remaining-rows.md)).  A
pipe tee's shells are circular (`junction_shells_not_circular`), and the
branch's shells copy the main's: the same layers and thicknesses.
Either can be lifted in 1.x without breaking a description.

**Duct junctions and the H layout.**  Duct tees and taps keep O-H
blocks inside.  They accept H ports by embedding the O-H ↔ H switch in
their duct legs, a class-1 strategy they declare (A4,
[decision 0036](docs/decisions/0036-cartesian-rectangular-section.md)).
`Transition` does the same at its rectangular end.  Users don't place
switches around junctions.


### 7.2 Equal tee: the oriented cube

A branch as wide as the main can't keep §7.1's continuous ring: the
saddle corners would sit on the main's sides, where the ring blocks
collapse.  The equal tee is built instead around an oriented cube
(Bošnjak et al. 2024; [decision 0043](docs/decisions/0043-wye-layout-redesign.md)):
a centre hex at the T-point; on each side of the cube that a pipe
leaves, a column of five blocks (an O-H face) running to that pipe's
station; and on each of the other three sides one block, whose outer
face lies on the wall and is projected onto it (decision 0029).  Every
block is a transfinite hex; the ports keep the standard O-H pattern and
the inlet's spec.

The crease where branch and main meet lies on cube edges only on the
main's two sides; beside the branch it crosses the wall sides' faces,
so its chord error is first order in `n_arc` (3.7 % R at 8, 1.1 % at
32), stated rather than gated (decision 0043).  The wall sides' flat
faces sit up to 0.18 R inside the curved wall, and projection moves
their nodes that far at any `n_arc`, so the meshed quality falls with
refinement (min scaled Jacobian 0.511 at `n_arc` 8, 0.305 at 48, 0.293
at 64; above `EQUAL_TEE_NANG_CLEAN` = 48 `validate()` warns before
meshing, and nothing finer than 64 is measured; task 0127).

**Range.**  Square and centred only (`EQUAL_LATERAL_ANGLE_MIN` = 90°):
equal laterals build at `n_arc` 8 but degrade as `n_arc` rises and fail
checkMesh's skewness from 60° down.  First order only: second-order
hexes invert near the projected wall, as the wye's do, and `mesh(order=2)`
rejects them before meshing.  Measurements: task 0122.

---

## 8. Loops

A loop is closed by a fitting whose ports are *both* existing interfaces.
Under A1/A2 this needs no special assembly logic.  The closing fitting
must:

- absorb any roll mismatch between the two frames (A3), and
- reject closures it cannot fill within quality limits (A3, principle 4).

Implementation (`Assembly.close(source, target, fitting)`):

- Any fitting can close a loop if its `validate()` accepts the two given
  frames — a `Straight` or `Bend` that fits exactly, or a `Closure` for an
  arbitrary gap.
- Flow direction is enforced: *source* must be a downstream end and
  *target* an upstream end.  Joining two outlets head-on needs a
  different fitting and is not supported.  Closing one interface from
  both sides is: two heads, one added and one prepended on the start
  interface, make a sphere (`applications.storage_sphere`, §6).
- `Closure` follows a cubic Hermite centreline tangent to both interface
  normals, with parallel-transported (Bishop) frames.  In a non-planar
  loop the transported frame returns rotated (holonomy); this residual
  roll is distributed linearly by arc length.  Frame theory and a
  higher-order transport (double reflection) are in
  [RESEARCH §1](docs/RESEARCH.md#1-frames-along-a-centreline).
- Roll only matters modulo the section's symmetry period P (§6.1): 90°
  for circular sections (every `n_outer`) and for squares, 180° for
  rectangles.  The absorbed twist never exceeds P/2.
- Validation computes the minimum centreline bend radius before any GMSH
  call and rejects paths tighter than the pipe outer radius.

---

## 9. Current deviations

Known deviations of the current code (refreshed 2026-11-02 by decision
0037, and 2026-11-05 after tasks 0082–0087; the legacy connector rows
went with the legacy API, task 0017; the shape-switch row went with task
0151, decision 0051, 2026-11-12; the `io.readers` row, the last, went
with task 0150, which removed the old path, 2026-11-16):

| Deviation | Rule | Where | Removed by |
|---|---|---|---|
| *(none)* | | | |

The table is empty, as decision 0042's 1.0 exit criterion asks.  New
code must not add to it.

---

## 10. Open decisions

- **Library or tool?** A scripting library for engineers, or a tool that
  takes plant data and returns a mesh.  Determines how much investment
  goes into readers and automatic sizing.
  - **Partly settled by decision 0040:** both.  A library, with an
    agent tool layer, `hexmesh.agent` and the `hexmesh` CLI, over its
    public API.  It is a leaf that nothing in the library imports, and
    its functions are pure JSON-in, JSON-out except `build`.  Automatic
    sizing is `hexmesh.agent.advise`: flow conditions in, a resolution
    with its reasons out, wall-resolved first.
- **Reject or degrade?** When quality limits cannot be met, should
  validation fail, or warn and continue?  Published structured
  bifurcations reach min scaled Jacobian ≈ 0.49
  ([RESEARCH §4.2](docs/RESEARCH.md#42-hermite-curve-butterfly-marcinno_and_hinz_etal_2025)).
  Metric definitions and a flow-validation benchmark:
  [RESEARCH §7](docs/RESEARCH.md#7-validation-and-quality-metrics).
- **Loop twist.** User-supplied closing segment, or solver-distributed
  twist across the loop?
- **Interface placement at bends.** How tangent points are derived from
  piping data (trimming straight lengths against bend radii).
