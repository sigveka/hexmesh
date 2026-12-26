# Features

The building blocks of a hexmesh network, by family: what each looks like, how good its cells are, the API sections that explain its parameters, and the validation cases that cover it.  [The gallery](../GALLERY.md) explains the numbers.

| Family | Examples |
|---|---|
| [Bends](#bends) | [smooth_bend](#smooth_bend), [miter_bend](#miter_bend), [spline_pipe](#spline_pipe) |
| [Reducers and profiles](#reducers-and-profiles) | [reducer_network](#reducer_network), [stenosis](#stenosis) |
| [Junctions](#junctions) | [tee](#tee), [equal_tee](#equal_tee), [wye](#wye), [junction_walls](#junction_walls) |
| [Sections and transitions](#sections-and-transitions) | [rect_duct](#rect_duct), [duct_transition](#duct_transition), [duct_switch](#duct_switch) |
| [Layers](#layers) | [insulated_pipe](#insulated_pipe), [insulated_route](#insulated_route), [layer_outlines](#layer_outlines), [lagged_duct](#lagged_duct), [insulated_transition](#insulated_transition), [insulated_tee](#insulated_tee), [insulated_network](#insulated_network) |
| [Grading and resolution](#grading-and-resolution) | [graded_bend](#graded_bend) |
| [Building networks](#building-networks) | [loop](#loop), [pipe_network](#pipe_network), [pipe_rack](#pipe_rack), [distribution_tree](#distribution_tree), [bifurcation_tree](#bifurcation_tree), [skewed_network](#skewed_network) |

## Bends

A pipe that changes direction: a smooth circular arc, a standard butt-weld elbow, a mitred bend of straight pieces, or a pipe along a spline through given points.  Every bend carries the whole cross-section, layers included.

**Fittings:** [`Bend`](../../docs/api/fittings.md#bend), [`Elbow`](../../docs/api/fittings.md#elbow), [`MiterBend`](../../docs/api/fittings.md#miterbend), [`SplinePipe`](../../docs/api/fittings.md#splinepipe).

**Validated by** (tags `bend`, `elbow`, `miter`, `spline`):

- ✅ [Laminar flow in a helical pipe (the SIET coil)](../../validation/helical_pipe/README.md) (V3, accepted; `spline`)
- ✅ [Manufactured solutions for conduction on every fitting](../../validation/mms/README.md) (V1, accepted; `bend`, `miter`, `spline`)
- ✅ [Laminar flow in a 90° square-duct bend, Re 790](../../validation/square_bend/README.md) (V3, accepted; `bend`)
- 🔄 [Turbulent flow in a 90° bend, k-ω SST, against the PTB LDA](../../validation/turbulent_bend/README.md) (V3, in progress; `bend`)

**Export checks:**

- ✅ [FEniCSx: second-order export checked end to end](../../validation/exports/fenicsx/README.md) (`.msh` 4.1 (Hex8, Hex27) in FEniCSx (dolfinx), passes; `bend`)

| Example | Shows | Cells | min SICN | min SJ | Build |
|---|---|---|---|---|---|
| [smooth_bend](#smooth_bend) | Smooth 90° bend between two straight runs. | 6 528 | 0.239 | 0.792 | 3.7 s |
| [miter_bend](#miter_bend) | Mitred bends: a single 90° miter joint and a 3-cut segmented elbow. | 9 792 | 0.110 | 0.531 | 6.5 s |
| [spline_pipe](#spline_pipe) | Pipe along a 3-D cubic spline through given points. | 9 360 | 0.146 | 0.792 | 10.8 s |

### smooth_bend

**Smooth 90° bend between two straight runs.**

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/smooth_bend-dark.png"><img src="img/smooth_bend.png" width="68%" alt="smooth_bend"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/smooth_bend_section-dark.png"><img src="img/smooth_bend_section.png" width="29%" alt="smooth_bend, inlet section"></picture></p>

The bend places a station at every axial layer and joins them with exact
circular arcs, so every wall node lies on the torus.

```bash
python3 -m hexmesh.examples.fittings.smooth_bend
```

Source: [hexmesh/examples/fittings/smooth_bend.py](https://github.com/sigveka/hexmesh/blob/main/hexmesh/examples/fittings/smooth_bend.py).

| Fittings | Volumes | Cells | min SICN | mean SICN | min SJ (where) | max aspect | Build |
|---|---|---|---|---|---|---|---|
| 3: Straight ×2, Bend | 126 | 6 528 | 0.239 | 0.440 | 0.792 (#1 Bend) | 10.7 | 3.7 s |

- **Open ends:** `fluid_inlet`, `fluid_outlet`, `pipe_wall_inlet`, `pipe_wall_outlet`
- **Walls:** `pipe_wall_wall`
- **Interfaces:** `interface_fluid_pipe_wall`
- **Colours:** fluid blue, pipe_wall orange; walls grey.
- **Parameters:** [`Straight`](../../docs/api/fittings.md#straight), [`Bend`](../../docs/api/fittings.md#bend)

### miter_bend

**Mitred bends: a single 90° miter joint and a 3-cut segmented elbow.**

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/miter_bend-dark.png"><img src="img/miter_bend.png" width="68%" alt="miter_bend"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/miter_bend_section-dark.png"><img src="img/miter_bend_section.png" width="29%" alt="miter_bend, inlet section"></picture></p>

A `MiterBend` has the same ports as the smooth `Bend` with equal radius
and angle.  Its cut faces are the exact ellipses where the straight pipe
pieces meet, so wall nodes on a cut lie on both pipes.

```bash
python3 -m hexmesh.examples.fittings.miter_bend
```

Source: [hexmesh/examples/fittings/miter_bend.py](https://github.com/sigveka/hexmesh/blob/main/hexmesh/examples/fittings/miter_bend.py).

| Fittings | Volumes | Cells | min SICN | mean SICN | min SJ (where) | max aspect | Build |
|---|---|---|---|---|---|---|---|
| 5: Straight ×3, MiterBend ×2 | 243 | 9 792 | 0.110 | 0.433 | 0.531 (#1 MiterBend) | 22.2 | 6.5 s |

- **Open ends:** `fluid_inlet`, `fluid_outlet`, `pipe_wall_inlet`, `pipe_wall_outlet`
- **Walls:** `pipe_wall_wall`
- **Interfaces:** `interface_fluid_pipe_wall`
- **Colours:** fluid blue, pipe_wall orange; walls grey.
- **Parameters:** [`Straight`](../../docs/api/fittings.md#straight), [`MiterBend`](../../docs/api/fittings.md#miterbend)

### spline_pipe

**Pipe along a 3-D cubic spline through given points.**

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/spline_pipe-dark.png"><img src="img/spline_pipe.png" width="68%" alt="spline_pipe"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/spline_pipe_section-dark.png"><img src="img/spline_pipe_section.png" width="29%" alt="spline_pipe, inlet section"></picture></p>

The spline leaves the inlet along its direction; cross-sections follow
rotation-minimising (Bishop) frames, one station per axial layer.

```bash
python3 -m hexmesh.examples.fittings.spline_pipe
```

Source: [hexmesh/examples/fittings/spline_pipe.py](https://github.com/sigveka/hexmesh/blob/main/hexmesh/examples/fittings/spline_pipe.py).

| Fittings | Volumes | Cells | min SICN | mean SICN | min SJ (where) | max aspect | Build |
|---|---|---|---|---|---|---|---|
| 3: Straight ×2, SplinePipe | 378 | 9 360 | 0.146 | 0.295 | 0.792 (#1 SplinePipe) | 19.0 | 10.8 s |

- **Open ends:** `fluid_inlet`, `fluid_outlet`, `pipe_wall_inlet`, `pipe_wall_outlet`
- **Walls:** `pipe_wall_wall`
- **Interfaces:** `interface_fluid_pipe_wall`
- **Colours:** fluid blue, pipe_wall orange; walls grey.
- **Parameters:** [`Straight`](../../docs/api/fittings.md#straight), [`SplinePipe`](../../docs/api/fittings.md#splinepipe)

## Reducers and profiles

A pipe that changes size: a concentric cone, or a profile along the axis, such as a smooth constriction (a stenosis) or a venturi.  The cell counts stay the same; only the sizes change.

**Fittings:** [`Reducer`](../../docs/api/fittings.md#reducer).

**Validated by** (tags `reducer`, `profiled-reducer`):

- ✅ [Manufactured solutions for conduction on every fitting](../../validation/mms/README.md) (V1, accepted; `profiled-reducer`)
- ✅ [Smooth cosine constriction, Re = 500](../../validation/stenosis/README.md) (V2, accepted; `profiled-reducer`)
- ✅ [Pulsatile flow through the cosine constriction (Varghese et al., Part 2)](../../validation/stenosis_pulsatile/README.md) (V2, accepted; `profiled-reducer`)

| Example | Shows | Cells | min SICN | min SJ | Build |
|---|---|---|---|---|---|
| [reducer_network](#reducer_network) | Reducer, bend and expander: a line that narrows, turns and widens again. | 11 832 | 0.221 | 0.788 | 10.1 s |
| [stenosis](#stenosis) | Stenosis: a smooth cosine constriction in a straight pipe, the benchmark geometry of Varghese et al. (RESEARCH §7.3). | 23 220 | 0.101 | 0.772 | 10.6 s |

### reducer_network

**Reducer, bend and expander: a line that narrows, turns and widens again.**

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/reducer_network-dark.png"><img src="img/reducer_network.png" width="68%" alt="reducer_network"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/reducer_network_section-dark.png"><img src="img/reducer_network_section.png" width="29%" alt="reducer_network, inlet section"></picture></p>

A `Reducer` may change radii only; the layer stack and every density
parameter must match on both sides, which `validate` checks before GMSH.

```bash
python3 -m hexmesh.examples.fittings.reducer_network
```

Source: [hexmesh/examples/fittings/reducer_network.py](https://github.com/sigveka/hexmesh/blob/main/hexmesh/examples/fittings/reducer_network.py).

| Fittings | Volumes | Cells | min SICN | mean SICN | min SJ (where) | max aspect | Build |
|---|---|---|---|---|---|---|---|
| 6: Straight ×3, Reducer ×2, Bend | 351 | 11 832 | 0.221 | 0.442 | 0.788 (#4 Reducer) | 10.4 | 10.1 s |

- **Open ends:** `fluid_inlet`, `fluid_outlet`, `pipe_wall_inlet`, `pipe_wall_outlet`
- **Walls:** `pipe_wall_wall`
- **Interfaces:** `interface_fluid_pipe_wall`
- **Colours:** fluid blue, pipe_wall orange; walls grey.
- **Parameters:** [`Straight`](../../docs/api/fittings.md#straight), [`Reducer`](../../docs/api/fittings.md#reducer), [`Bend`](../../docs/api/fittings.md#bend)

### stenosis

**Stenosis: a smooth cosine constriction in a straight pipe, the benchmark geometry of Varghese et al. (RESEARCH §7.3).**

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/stenosis-dark.png"><img src="img/stenosis.png" width="68%" alt="stenosis"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/stenosis_section-dark.png"><img src="img/stenosis_section.png" width="29%" alt="stenosis, inlet section"></picture></p>

A profiled `Reducer` with `profile=Profile.cosine(s0)` narrows the pipe to
a throat of radius `(1 − 2·s0)·R` and widens it back over `length`.
The defaults are the benchmark: `s0 = 0.25` (75 % area reduction),
`length = 2 D`, 3 D of pipe upstream and 16 D downstream of the throat.
Every wall node at a station lies on the profile, and `validate` rejects
a chord further than `chord_tol` from it, naming the layers needed.

`s0 < 0` makes a bulge instead (an aneurysm, an expansion chamber), of
largest radius `(1 − 2·s0)·R`; `s0 = 0` is a plain pipe.

The counts are fixed, not derived from the geometry, so every
`build(s0, length_d)` with `−1 ≤ s0 ≤ 0.25` and `length_d ≥ 1` has
the same mesh connectivity: node *i* is the same point of the network in
every variant, only moved.  That is what a parameter study or a surrogate
model over shapes needs, from constriction through plain pipe to bulge.
The counts are sized for the variant needing the most layers: the bulge
`s0 = −1` needs 71 to keep every wall chord within `chord_tol` of the
profile (a constriction of 0.25 needs 36).

Fittings are labelled, so with `walls_by_fitting=True` the constriction's
wall is its own patch (`fluid_wall_stenosis`), e.g. for wall shear
stress.  Open ends: `fluid_inlet`, `fluid_outlet`.

```bash
python3 -m hexmesh.examples.fittings.stenosis
```

Source: [hexmesh/examples/fittings/stenosis.py](https://github.com/sigveka/hexmesh/blob/main/hexmesh/examples/fittings/stenosis.py).

| Fittings | Volumes | Cells | min SICN | mean SICN | min SJ (where) | max aspect | Build |
|---|---|---|---|---|---|---|---|
| 3: Straight ×2, Reducer | 365 | 23 220 | 0.101 | 0.515 | 0.772 (#1 Reducer) | 28.3 | 10.6 s |

- **Open ends:** `fluid_inlet`, `fluid_outlet`
- **Walls:** `fluid_wall_downstream`, `fluid_wall_stenosis`, `fluid_wall_upstream`
- **Colours:** fluid blue; walls grey.
- **Parameters:** [`Straight`](../../docs/api/fittings.md#straight), [`Reducer`](../../docs/api/fittings.md#reducer)

## Junctions

Where a network branches: a tee puts a side branch on a pipe, a wye splits one pipe into two.  Junctions hold the lowest-quality cells of a network, so their limits are checked before meshing.

**Fittings:** [`Tee`](../../docs/api/fittings.md#tee), [`Wye`](../../docs/api/fittings.md#wye).

**Validated by** (tags `tee`, `duct-tap`, `wye`, `projection`):

- ⚠️ [Equal-diameter 90° tee: loss coefficients, k-ω SST](../../validation/junction_loss/README.md) (V3, missed; `tee`)
- ✅ [Manufactured solutions for conduction on every fitting](../../validation/mms/README.md) (V1, accepted; `tee`, `duct-tap`, `wye`, `projection`)
- 🔄 [Thermal mixing in a T-junction (Vattenfall)](../../validation/vattenfall_tee/README.md) (V3, in progress; `tee`)

**Export checks:**

- ✅ [code_saturne: the .unv export checked end to end](../../validation/exports/code_saturne/README.md) (`.unv` I-DEAS universal: datasets 2411, 2412, 2477 (Hex8) in code_saturne, passes; `tee`)
- ✅ [FEniCSx: second-order export checked end to end](../../validation/exports/fenicsx/README.md) (`.msh` 4.1 (Hex8, Hex27) in FEniCSx (dolfinx), passes; `tee`, `projection`)
- ✅ [SU2: the .su2 export checked end to end](../../validation/exports/su2/README.md) (`.su2` SU2 native ASCII (NDIME 3, VTK cell types) (Hex8) in SU2, passes; `tee`)

| Example | Shows | Cells | min SICN | min SJ | Build |
|---|---|---|---|---|---|
| [tee](#tee) | Side-branch tee: straight run, tee, then a bend on the main line. | 7 464 | 0.189 | 0.316 | 4.5 s |
| [equal_tee](#equal_tee) | Equal tee: a branch as wide as the main. | 8 000 | 0.167 | 0.511 | 3.8 s |
| [wye](#wye) | Symmetric wye: straight inlet, a 60° Y-junction, a straight on each daughter. | 5 724 | 0.170 | 0.156 | 2.1 s |
| [junction_walls](#junction_walls) | Exact junction walls: a tee and a 45° wye, their wall nodes moved onto the analytic walls after surface meshing. | 18 656 | 0.121 | 0.133 | 9.6 s |

### tee

**Side-branch tee: straight run, tee, then a bend on the main line.**

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/tee-dark.png"><img src="img/tee.png" width="68%" alt="tee"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/tee_section-dark.png"><img src="img/tee_section.png" width="29%" alt="tee, inlet section"></picture></p>

The tee is a block layout: its O-grid ring layer turns continuously from
the main pipe into the branch, so the junction is all-hex with no merged
nodes.  Ports are named, and the open ends become the patches
`fluid_inlet`, `fluid_main_end` and `fluid_branch_end`.
(Limits: circular layers, branch radius below the main radius.  Shells run
through the junction too: decision 0028.)

```bash
python3 -m hexmesh.examples.fittings.tee
```

Source: [hexmesh/examples/fittings/tee.py](https://github.com/sigveka/hexmesh/blob/main/hexmesh/examples/fittings/tee.py).

| Fittings | Volumes | Cells | min SICN | mean SICN | min SJ (where) | max aspect | Build |
|---|---|---|---|---|---|---|---|
| 5: Straight ×3, Tee, Bend | 99 | 7 464 | 0.189 | 0.478 | 0.316 (#1 Tee) | 10.4 | 4.5 s |

- **Open ends:** `fluid_branch_end`, `fluid_inlet`, `fluid_main_end`
- **Walls:** `fluid_wall`
- **Colours:** fluid blue; walls grey.
- **Parameters:** [`Straight`](../../docs/api/fittings.md#straight), [`Tee`](../../docs/api/fittings.md#tee), [`Bend`](../../docs/api/fittings.md#bend)

### equal_tee

**Equal tee: a branch as wide as the main.**

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/equal_tee-dark.png"><img src="img/equal_tee.png" width="68%" alt="equal_tee"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/equal_tee_section-dark.png"><img src="img/equal_tee_section.png" width="29%" alt="equal_tee, inlet section"></picture></p>

A `Tee` whose `branch_radius` is the main's builds its junction
around an oriented cube, square to all three pipes.  The cube is a
centre hex, a five-block column to each pipe, and one block on each of
the other three sides, whose outer face is projected onto the wall.
`run_length` is left out, so the tee resolves the length the cube
needs.  (Limits: circular layers, square and centred, first order only.
The crease where branch and main meet crosses the cube's faces beside
the branch, so its chord error falls as `n_arc` rises: 3.7 % of the
radius at `n_arc` 8.)

```bash
python3 -m hexmesh.examples.fittings.equal_tee
```

Source: [hexmesh/examples/fittings/equal_tee.py](https://github.com/sigveka/hexmesh/blob/main/hexmesh/examples/fittings/equal_tee.py).

| Fittings | Volumes | Cells | min SICN | mean SICN | min SJ (where) | max aspect | Build |
|---|---|---|---|---|---|---|---|
| 4: Straight ×3, Tee | 49 | 8 000 | 0.167 | 0.595 | 0.511 (#1 Tee) | 9.1 | 3.8 s |

- **Open ends:** `fluid_branch_end`, `fluid_inlet`, `fluid_main_end`
- **Walls:** `fluid_wall`
- **Colours:** fluid blue; walls grey.
- **Parameters:** [`Straight`](../../docs/api/fittings.md#straight), [`Tee`](../../docs/api/fittings.md#tee)

### wye

**Symmetric wye: straight inlet, a 60° Y-junction, a straight on each daughter.**

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/wye-dark.png"><img src="img/wye.png" width="68%" alt="wye"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/wye_section-dark.png"><img src="img/wye_section.png" width="29%" alt="wye, inlet section"></picture></p>

The wye is a block layout around a hub: the inlet core continues into the
hub, each daughter's core leaves one side of it, and the O-grid ring layer
covers the whole junction.  The daughters split in the inlet's (normal,
right) plane.  Ports are named, and the open ends become the patches
`fluid_inlet`, `fluid_left_end` and `fluid_right_end`.
(Prototype limits: single-layer spec, equal daughters, angle 30°–120°.)

```bash
python3 -m hexmesh.examples.fittings.wye
```

Source: [hexmesh/examples/fittings/wye.py](https://github.com/sigveka/hexmesh/blob/main/hexmesh/examples/fittings/wye.py).

| Fittings | Volumes | Cells | min SICN | mean SICN | min SJ (where) | max aspect | Build |
|---|---|---|---|---|---|---|---|
| 4: Straight ×3, Wye | 44 | 5 724 | 0.170 | 0.560 | 0.156 (#1 Wye) | 5.3 | 2.1 s |

- **Open ends:** `fluid_inlet`, `fluid_left_end`, `fluid_right_end`
- **Walls:** `fluid_wall`
- **Colours:** fluid blue; walls grey.
- **Parameters:** [`Straight`](../../docs/api/fittings.md#straight), [`Wye`](../../docs/api/fittings.md#wye)

### junction_walls

**Exact junction walls: a tee and a 45° wye, their wall nodes moved onto the analytic walls after surface meshing.**

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/junction_walls-dark.png"><img src="img/junction_walls.png" width="68%" alt="junction_walls"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/junction_walls_section-dark.png"><img src="img/junction_walls_section.png" width="29%" alt="junction_walls, inlet section"></picture></p>

A junction's wall is not one smooth surface: the tee's is the union of two
cylinders, the wye's the union of three tubes with a sharp crease at the
crotch.  The OCC surfaces between the layout's exact wall curves are
fillings.  They are within 0.03 % of the radius for the tee (plates
through wall points), but 16 % off for a 60° wye, 38 % for this 45° one
and 77 % for a 30° one.  So
`Assembly.mesh()` meshes the surfaces, moves every junction wall node
onto the analytic wall (`hexmesh.assembly.projection.TubeUnion`), then
meshes the volumes from the moved nodes (decision 0029, task 0051).

Near the crotch the nodes move along a smoothed normal, not to the nearest
point, so rows of nodes stay in order across the crease and no cell folds,
down to 30°.  `Assembly.projection_report` gives each fitting's largest
move.  The OCC geometry itself stays approximate: export the mesh, not
the CAD.

The wye was 30° until task 0280.  A 30° wye builds and projects
without folding, but its crotch's wall cells fail OpenFOAM
`checkMesh`'s skewness (4.53, past its limit of 4), so `mesh()`
warns (task 0275).  At 45° the largest is 3.27.  Why narrow wyes fail as
they are refined: `docs/RESEARCH.md` §7.21b.

```bash
python3 -m hexmesh.examples.fittings.junction_walls
```

Source: [hexmesh/examples/fittings/junction_walls.py](https://github.com/sigveka/hexmesh/blob/main/hexmesh/examples/fittings/junction_walls.py).

| Fittings | Volumes | Cells | min SICN | mean SICN | min SJ (where) | max aspect | Build |
|---|---|---|---|---|---|---|---|
| 7: Straight ×5, Tee, Wye | 78 | 18 656 | 0.121 | 0.679 | 0.133 (#4 Wye) | 9.8 | 9.6 s |

- **Open ends:** `fluid_branch_end`, `fluid_inlet`, `fluid_left_end`, `fluid_right_end`
- **Walls:** `fluid_wall`
- **Colours:** fluid blue; walls grey.
- **Parameters:** [`Straight`](../../docs/api/fittings.md#straight), [`Tee`](../../docs/api/fittings.md#tee), [`Wye`](../../docs/api/fittings.md#wye)

## Sections and transitions

The shape of the pipe: round, or a rectangular duct, and the fittings that change one into the other.

**Fittings:** [`PipeSpec`](../../docs/api/cross-sections.md#pipespec), [`Transition`](../../docs/api/fittings.md#transition), [`Switch`](../../docs/api/fittings.md#switch).

**Validated by** (tags `section:circle`, `section:rect`, `transition`, `switch`):

- ✅ [Heated multi-layer pipe with laminar flow (full CHT)](../../validation/heated_pipe/README.md) (V1, accepted; `section:circle`)
- ✅ [Solid rod with uniform heat generation](../../validation/heated_rod/README.md) (V1, accepted; `section:circle`)
- ✅ [Laminar flow in a helical pipe (the SIET coil)](../../validation/helical_pipe/README.md) (V3, accepted; `section:circle`)
- ⚠️ [Equal-diameter 90° tee: loss coefficients, k-ω SST](../../validation/junction_loss/README.md) (V3, missed; `section:circle`)
- ✅ [Conduction through a heated multi-layer cylinder](../../validation/layered_conduction/README.md) (V1, accepted; `section:circle`)
- ✅ [Manufactured solutions for conduction on every fitting](../../validation/mms/README.md) (V1, accepted; `section:circle`, `section:rect`, `transition`)
- ✅ [Laminar Hagen–Poiseuille pipe](../../validation/poiseuille/README.md) (V1, accepted; `section:circle`)
- ✅ [Laminar flow in rectangular ducts (aspect ratios 1, 2, 4)](../../validation/rect_duct/README.md) (V1, accepted; `section:rect`)
- ✅ [Laminar flow in a 90° square-duct bend, Re 790](../../validation/square_bend/README.md) (V3, accepted; `section:rect`)
- ✅ [Smooth cosine constriction, Re = 500](../../validation/stenosis/README.md) (V2, accepted; `section:circle`)
- ✅ [Pulsatile flow through the cosine constriction (Varghese et al., Part 2)](../../validation/stenosis_pulsatile/README.md) (V2, accepted; `section:circle`)
- ⚠️ [Taylor bubble rising in stagnant liquid](../../validation/taylor_bubble/README.md) (V3, missed; `section:circle`)
- 🔄 [Turbulent flow in a 90° bend, k-ω SST, against the PTB LDA](../../validation/turbulent_bend/README.md) (V3, in progress; `section:circle`)
- ✅ [Fully developed turbulent pipe flow, k-ω SST](../../validation/turbulent_pipe/README.md) (V2, accepted; `section:circle`)
- 🔄 [Thermal mixing in a T-junction (Vattenfall)](../../validation/vattenfall_tee/README.md) (V3, in progress; `section:circle`)
- ✅ [Womersley flow (pulsatile laminar pipe flow)](../../validation/womersley/README.md) (V1, accepted; `section:circle`)
- 📋 [task 0180](../tasks/0180-validation-kth-duct-dns.md) (V2, planned; `section:rect`)

**Export checks:**

- ✅ [code_saturne: the .unv export checked end to end](../../validation/exports/code_saturne/README.md) (`.unv` I-DEAS universal: datasets 2411, 2412, 2477 (Hex8) in code_saturne, passes; `section:circle`)
- ✅ [FEniCSx: second-order export checked end to end](../../validation/exports/fenicsx/README.md) (`.msh` 4.1 (Hex8, Hex27) in FEniCSx (dolfinx), passes; `section:circle`)
- ✅ [Nek5000: the second-order export checked end to end](../../validation/exports/nek/README.md) (`.msh` gmsh MSH 2.2 ASCII, read by Nek5000's gmsh2nek (Hex27) in Nek5000, passes; `section:circle`)
- ✅ [SU2: the .su2 export checked end to end](../../validation/exports/su2/README.md) (`.su2` SU2 native ASCII (NDIME 3, VTK cell types) (Hex8) in SU2, passes; `section:circle`)

| Example | Shows | Cells | min SICN | min SJ | Build |
|---|---|---|---|---|---|
| [rect_duct](#rect_duct) | Rectangular duct: a 2:1 duct with an easy-way and a hard-way bend. | 5 632 | 0.168 | 0.997 | 1.8 s |
| [duct_transition](#duct_transition) | Duct transition: a circular pipe into a 2:1 duct, a duct bend, and back. | 4 392 | 0.356 | 0.546 | 5.3 s |
| [duct_switch](#duct_switch) | Duct switch: an H duct switches to O-H for a row of close duct taps, then back to a graded H duct. | 21 184 | 0.096 | 0.146 | 4.5 s |

### rect_duct

**Rectangular duct: a 2:1 duct with an easy-way and a hard-way bend.**

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/rect_duct-dark.png"><img src="img/rect_duct.png" width="68%" alt="rect_duct"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/rect_duct_section-dark.png"><img src="img/rect_duct_section.png" width="29%" alt="rect_duct, inlet section"></picture></p>

The width runs along the frame's `right` and the height along `up`.
A bend with `roll=0` turns toward `up`, across the short side: the
"easy way" for a flat duct.  `roll=90` turns toward `right`, across the
long side: the "hard way", which needs the larger bend radius (it is
checked against the half-width).  The open ends become `air_inlet` and
`air_outlet`.

The section is an H face, one Cartesian patch (the default for a
rectangle since 0.4.0).  `first_cell` grades its walls: the end cell of
every side, here 4 mm against a uniform cell of 12.5 mm.  `layout="oh"` with `n_radial=` gives the O-H
face instead.
(Limits: no elbow for ducts yet; duct tees are single-layer.  A duct with a wall and lagging:
`sections.lagged_duct`.)

```bash
python3 -m hexmesh.examples.sections.rect_duct
```

Source: [hexmesh/examples/sections/rect_duct.py](https://github.com/sigveka/hexmesh/blob/main/hexmesh/examples/sections/rect_duct.py).

| Fittings | Volumes | Cells | min SICN | mean SICN | min SJ (where) | max aspect | Build |
|---|---|---|---|---|---|---|---|
| 5: Straight ×3, Bend ×2 | 25 | 5 632 | 0.168 | 0.489 | 0.997 (#1 Bend) | 12.5 | 1.8 s |

- **Open ends:** `air_inlet`, `air_outlet`
- **Walls:** `air_wall`
- **Colours:** air blue; walls grey.
- **Parameters:** [`Straight`](../../docs/api/fittings.md#straight), [`Bend`](../../docs/api/fittings.md#bend)

### duct_transition

**Duct transition: a circular pipe into a 2:1 duct, a duct bend, and back.**

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/duct_transition-dark.png"><img src="img/duct_transition.png" width="68%" alt="duct_transition"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/duct_transition_section-dark.png"><img src="img/duct_transition_section.png" width="29%" alt="duct_transition, inlet section"></picture></p>

`Transition` joins a circle and a rectangle with the same counts per
side: the circle's `n_arc` equals the duct's `n_width` and `n_height`.
Then the two faces have the same mesh connectivity (switch class 0), and
every station between them blends the two outlines.  The open ends
become `air_inlet` and `air_outlet`.
(Limits: equal counts per side.  A layer stack changes shape the same way:
`sections.insulated_transition`.)

```bash
python3 -m hexmesh.examples.sections.duct_transition
```

Source: [hexmesh/examples/sections/duct_transition.py](https://github.com/sigveka/hexmesh/blob/main/hexmesh/examples/sections/duct_transition.py).

| Fittings | Volumes | Cells | min SICN | mean SICN | min SJ (where) | max aspect | Build |
|---|---|---|---|---|---|---|---|
| 7: Straight ×4, Transition ×2, Bend | 106 | 4 392 | 0.356 | 0.625 | 0.546 (#5 Transition) | 5.3 | 5.3 s |

- **Open ends:** `air_inlet`, `air_outlet`
- **Walls:** `air_wall`
- **Colours:** air blue; walls grey.
- **Parameters:** [`Straight`](../../docs/api/fittings.md#straight), [`Transition`](../../docs/api/fittings.md#transition), [`Bend`](../../docs/api/fittings.md#bend)

### duct_switch

**Duct switch: an H duct switches to O-H for a row of close duct taps, then back to a graded H duct.**

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/duct_switch-dark.png"><img src="img/duct_switch.png" width="68%" alt="duct_switch"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/duct_switch_section-dark.png"><img src="img/duct_switch_section.png" width="29%" alt="duct_switch, inlet section"></picture></p>

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/duct_switch_section_oh-dark.png"><img src="img/duct_switch_section_oh.png" width="29%" alt="duct_switch, section oh"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/duct_switch_section_graded_h-dark.png"><img src="img/duct_switch_section_graded_h.png" width="29%" alt="duct_switch, section graded_h"></picture></p>

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/duct_switch_cutaway-dark.png"><img src="img/duct_switch_cutaway.png" width="60%" alt="duct_switch, cut away"></picture></p>

**When to add a `Switch` by hand:** when a stretch of duct needs the O-H
face throughout, such as several duct taps close together.  A tap on an
H duct embeds a switch leg at each of its main ports, so taps sit at
least 130 mm apart on this 200 × 100 mm duct.  On an O-H stretch they
can sit 80 mm apart, so switch once before the row and once after it.
Elsewhere `Transition` and the duct taps embed the switches they need.

The duct is 200 × 100 mm, 8 cells along each side.  An H run comes
first, then a `Switch` to the O-H face (`outlet=` the O-H spec, with
its `n_radial`; a switch from H needs it).  Three round taps follow,
90 mm apart, then a `Switch` back to the H face.  That switch's
`outlet=` grades the H walls to a 4 mm first cell, so it is longer:
on a graded face the side nodes shift between the two faces, and the
length rule (`switch.min_length`) keeps that shear small.  The
outlet is `outlet`, and the taps' ends are `tap1` to `tap3`.

The pictures show the inlet's H face, the O-H face after the first
switch, and the graded H face after the second.  The cut-away opens the
first switch along its plane of symmetry, so the cap block (the pillow
that ends the O-H ring sheets) shows.

```bash
python3 -m hexmesh.examples.sections.duct_switch
```

Source: [hexmesh/examples/sections/duct_switch.py](https://github.com/sigveka/hexmesh/blob/main/hexmesh/examples/sections/duct_switch.py).

| Fittings | Volumes | Cells | min SICN | mean SICN | min SJ (where) | max aspect | Build |
|---|---|---|---|---|---|---|---|
| 10: Straight ×5, Switch ×2, Tee ×3 | 143 | 21 184 | 0.096 | 0.566 | 0.146 (#2 Tee) | 17.9 | 4.5 s |

- **Open ends:** `air_inlet`, `air_outlet`, `air_tap1`, `air_tap2`, `air_tap3`
- **Walls:** `air_wall`
- **Colours:** air blue; walls grey.
- **Parameters:** [`Straight`](../../docs/api/fittings.md#straight), [`Switch`](../../docs/api/fittings.md#switch), [`Tee`](../../docs/api/fittings.md#tee)

## Layers

What surrounds the flow: a pipe wall, insulation, lagging, each its own region for conjugate heat transfer.  Every fitting carries the whole stack, and a layer can end or start along a straight run.

**Fittings:** [`PipeSpec`](../../docs/api/cross-sections.md#pipespec), [`Straight`](../../docs/api/fittings.md#straight).

**Validated by** (tags `layers`, `stack-changes`):

- ✅ [Heated multi-layer pipe with laminar flow (full CHT)](../../validation/heated_pipe/README.md) (V1, accepted; `layers`)
- ✅ [Conduction through a heated multi-layer cylinder](../../validation/layered_conduction/README.md) (V1, accepted; `layers`)
- ✅ [Manufactured solutions for conduction on every fitting](../../validation/mms/README.md) (V1, accepted; `layers`, `stack-changes`)

| Example | Shows | Cells | min SICN | min SJ | Build |
|---|---|---|---|---|---|
| [insulated_pipe](#insulated_pipe) | Three-layer insulated pipe: fluid, steel wall, insulation. | 10 800 | 0.144 | 0.792 | 5.5 s |
| [insulated_route](#insulated_route) | Insulated route: a three-layer stack carried through a reducer, a miter, a spline and an elbow. | 15 600 | 0.061 | 0.531 | 11.8 s |
| [layer_outlines](#layer_outlines) | Layer outlines: a round conductor in a square filler in a round sheath. | 11 040 | 0.132 | 0.706 | 10.7 s |
| [lagged_duct](#lagged_duct) | Lagged duct: a rectangular air duct with a steel wall and lagging, through a reducer and bends both ways. | 7 176 | 0.024 | 0.690 | 7.1 s |
| [insulated_transition](#insulated_transition) | Insulated transition: an insulated round pipe becomes an insulated duct, turns, and the insulation stops. | 6 972 | 0.048 | 0.577 | 13.5 s |
| [insulated_tee](#insulated_tee) | Insulated tee: a three-layer header with a side branch, the steel and the insulation running through the junction into the branch. | 13 164 | 0.107 | 0.316 | 11.5 s |
| [insulated_network](#insulated_network) | Insulated network: a three-layer header with a tee and a wye, the steel and the insulation running through both junctions, and one branch left bare. | 18 012 | 0.059 | 0.156 | 14.2 s |

### insulated_pipe

**Three-layer insulated pipe: fluid, steel wall, insulation.**

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/insulated_pipe-dark.png"><img src="img/insulated_pipe.png" width="68%" alt="insulated_pipe"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/insulated_pipe_section-dark.png"><img src="img/insulated_pipe_section.png" width="29%" alt="insulated_pipe, inlet section"></picture></p>

Each layer is its own physical volume, and the layers meet at conformal
material interfaces (`interface_fluid_steel`, …) for conjugate heat transfer.
`Elbow` takes its radius from the pipe: 1.5 D for a long-radius elbow.

```bash
python3 -m hexmesh.examples.sections.insulated_pipe
```

Source: [hexmesh/examples/sections/insulated_pipe.py](https://github.com/sigveka/hexmesh/blob/main/hexmesh/examples/sections/insulated_pipe.py).

| Fittings | Volumes | Cells | min SICN | mean SICN | min SJ (where) | max aspect | Build |
|---|---|---|---|---|---|---|---|
| 3: Straight ×2, Elbow | 182 | 10 800 | 0.144 | 0.362 | 0.792 (#1 Elbow) | 19.0 | 5.5 s |

- **Open ends:** `fluid_inlet`, `fluid_outlet`, `insulation_inlet`, `insulation_outlet`, `steel_inlet`, `steel_outlet`
- **Walls:** `insulation_wall`
- **Interfaces:** `interface_fluid_steel`, `interface_steel_insulation`
- **Colours:** fluid blue, steel orange, insulation green; walls grey.
- **Parameters:** [`Straight`](../../docs/api/fittings.md#straight), [`Elbow`](../../docs/api/fittings.md#elbow)

### insulated_route

**Insulated route: a three-layer stack carried through a reducer, a miter, a spline and an elbow.**

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/insulated_route-dark.png"><img src="img/insulated_route.png" width="68%" alt="insulated_route"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/insulated_route_section-dark.png"><img src="img/insulated_route_section.png" width="29%" alt="insulated_route, inlet section"></picture></p>

Every sweep fitting takes the whole layer stack, so fluid, steel and
insulation stay separate volumes with conformal `interface_*` groups
along the full route.  The reducer shrinks the core and keeps the shell
thicknesses; it may change radii only, never the stack or the densities
(CLAUDE.md, "Parameter separation").  The fluid core is graded from the
wall with `first_cell`.

```bash
python3 -m hexmesh.examples.sections.insulated_route
```

Source: [hexmesh/examples/sections/insulated_route.py](https://github.com/sigveka/hexmesh/blob/main/hexmesh/examples/sections/insulated_route.py).

| Fittings | Volumes | Cells | min SICN | mean SICN | min SJ (where) | max aspect | Build |
|---|---|---|---|---|---|---|---|
| 8: Straight ×4, Reducer, MiterBend, SplinePipe, Elbow | 442 | 15 600 | 0.061 | 0.289 | 0.531 (#3 MiterBend) | 47.5 | 11.8 s |

- **Open ends:** `fluid_inlet`, `fluid_outlet`, `insulation_inlet`, `insulation_outlet`, `steel_inlet`, `steel_outlet`
- **Walls:** `insulation_wall`
- **Interfaces:** `interface_fluid_steel`, `interface_steel_insulation`
- **Colours:** fluid blue, steel orange, insulation green; walls grey.
- **Parameters:** [`Straight`](../../docs/api/fittings.md#straight), [`Reducer`](../../docs/api/fittings.md#reducer), [`MiterBend`](../../docs/api/fittings.md#miterbend), [`SplinePipe`](../../docs/api/fittings.md#splinepipe), [`Elbow`](../../docs/api/fittings.md#elbow)

### layer_outlines

**Layer outlines: a round conductor in a square filler in a round sheath.**

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/layer_outlines-dark.png"><img src="img/layer_outlines.png" width="68%" alt="layer_outlines"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/layer_outlines_section-dark.png"><img src="img/layer_outlines_section.png" width="29%" alt="layer_outlines, inlet section"></picture></p>

A shell's outline need not be a circle (decision 0026).  ``.shell(name,
outer=…)` gives a layer its own outline, `CircleShape`` or
`RectShape`; `dR` grows the previous one.  Here the copper's circle
sits in a square filler, and the filler in a round sheath, so the stack
has a circle inside a rectangle and a rectangle inside a circle.  Every
layer goes through the bends as a separate volume, with conformal
`interface_*` groups between them.

Rules: a stack with a circle and a rectangle has one count on every
side (`n_arc` equals each rectangle's `n_width` and `n_height`), and each
outline lies inside the next all round.  Quality falls as the rectangles flatten;
task 0047 measured it.

```bash
python3 -m hexmesh.examples.sections.layer_outlines
```

Source: [hexmesh/examples/sections/layer_outlines.py](https://github.com/sigveka/hexmesh/blob/main/hexmesh/examples/sections/layer_outlines.py).

| Fittings | Volumes | Cells | min SICN | mean SICN | min SJ (where) | max aspect | Build |
|---|---|---|---|---|---|---|---|
| 5: Straight ×3, Bend ×2 | 351 | 11 040 | 0.132 | 0.330 | 0.706 (#3 Bend) | 16.7 | 10.7 s |

- **Open ends:** `copper_inlet`, `copper_outlet`, `filler_inlet`, `filler_outlet`, `sheath_inlet`, `sheath_outlet`
- **Walls:** `sheath_wall`
- **Interfaces:** `interface_copper_filler`, `interface_filler_sheath`
- **Colours:** copper blue, filler orange, sheath green; walls grey.
- **Parameters:** [`Straight`](../../docs/api/fittings.md#straight), [`Bend`](../../docs/api/fittings.md#bend)

### lagged_duct

**Lagged duct: a rectangular air duct with a steel wall and lagging, through a reducer and bends both ways.**

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/lagged_duct-dark.png"><img src="img/lagged_duct.png" width="68%" alt="lagged_duct"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/lagged_duct_section-dark.png"><img src="img/lagged_duct_section.png" width="29%" alt="lagged_duct, inlet section"></picture></p>

`dR` around a rectangle grows it: half_w and half_h each by `dR`,
corners kept sharp (decision 0026).  So the wall and the lagging are
rectangles too, and every ring's corner lines run along the diagonals.
The `Reducer` shrinks every layer's outline at once; it changes sizes
only.  A change of shape is a `Transition`
(`sections.insulated_transition`).

Rules: in a stack of rectangles every outline takes the core's counts,
here 6 × 6.  They may differ (`n_width ≠ n_height`, decision 0041).

```bash
python3 -m hexmesh.examples.sections.lagged_duct
```

Source: [hexmesh/examples/sections/lagged_duct.py](https://github.com/sigveka/hexmesh/blob/main/hexmesh/examples/sections/lagged_duct.py).

| Fittings | Volumes | Cells | min SICN | mean SICN | min SJ (where) | max aspect | Build |
|---|---|---|---|---|---|---|---|
| 7: Straight ×4, Bend ×2, Reducer | 288 | 7 176 | 0.024 | 0.328 | 0.690 (#3 Reducer) | 100.0 | 7.1 s |

- **Open ends:** `air_inlet`, `air_outlet`, `lagging_inlet`, `lagging_outlet`, `steel_inlet`, `steel_outlet`
- **Walls:** `lagging_wall`
- **Interfaces:** `interface_air_steel`, `interface_steel_lagging`
- **Colours:** air blue, steel orange, lagging green; walls grey.
- **Parameters:** [`Straight`](../../docs/api/fittings.md#straight), [`Bend`](../../docs/api/fittings.md#bend), [`Reducer`](../../docs/api/fittings.md#reducer)

### insulated_transition

**Insulated transition: an insulated round pipe becomes an insulated duct, turns, and the insulation stops.**

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/insulated_transition-dark.png"><img src="img/insulated_transition.png" width="68%" alt="insulated_transition"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/insulated_transition_section-dark.png"><img src="img/insulated_transition_section.png" width="29%" alt="insulated_transition, inlet section"></picture></p>

`Transition` changes the shape of every layer together (task 0046):
each station blends each layer's two end outlines, so the steel and the
insulation turn from circles into rectangles alongside the air, and stay
nested.  The two ends have the same layers, counts per side and radial
gradings.  `Reducer` changes sizes, `Transition` changes shapes.

Past the duct bend, `stack_changes` ends the insulation part-way along
the last straight.  Its end face becomes the `insulation_end` wall, and
the bare duct runs on.

```bash
python3 -m hexmesh.examples.sections.insulated_transition
```

Source: [hexmesh/examples/sections/insulated_transition.py](https://github.com/sigveka/hexmesh/blob/main/hexmesh/examples/sections/insulated_transition.py).

| Fittings | Volumes | Cells | min SICN | mean SICN | min SJ (where) | max aspect | Build |
|---|---|---|---|---|---|---|---|
| 5: Straight ×3, Transition, Bend | 249 | 6 972 | 0.048 | 0.400 | 0.577 (#1 Transition) | 50.0 | 13.5 s |

- **Open ends:** `air_inlet`, `air_outlet`, `insulation_inlet`, `steel_inlet`, `steel_outlet`
- **Walls:** `insulation_end`, `insulation_wall`, `steel_wall`
- **Interfaces:** `interface_air_steel`, `interface_steel_insulation`
- **Colours:** air blue, steel orange, insulation green; walls grey.
- **Parameters:** [`Straight`](../../docs/api/fittings.md#straight), [`Transition`](../../docs/api/fittings.md#transition), [`Bend`](../../docs/api/fittings.md#bend)

### insulated_tee

**Insulated tee: a three-layer header with a side branch, the steel and the insulation running through the junction into the branch.**

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/insulated_tee-dark.png"><img src="img/insulated_tee.png" width="68%" alt="insulated_tee"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/insulated_tee_section-dark.png"><img src="img/insulated_tee_section.png" width="29%" alt="insulated_tee, inlet section"></picture></p>

The branch copies the header's shells (same names, thicknesses and
densities), so `interface_fluid_steel` and `interface_steel_insulation`
each run as one conformal sheet from the header through the tee into the
branch (decision 0028).  Wall and shell-boundary nodes lie exactly on their
offset cylinders: `mesh()` projects them onto the analytic surfaces
(decision 0029).

The tee's `run_length` is left out: `add()` picks one that keeps the
shells' slabs well shaped (`r + T + R/2`, T the total shell thickness).
A run chosen too short is rejected before GMSH, naming the shortest run
that would do.  A branch below about 0.57 of the header radius also warns
at any run: the junction core's quality is set by the branch ratio
(`Assembly.warnings`; task 0052).

```bash
python3 -m hexmesh.examples.sections.insulated_tee
```

Source: [hexmesh/examples/sections/insulated_tee.py](https://github.com/sigveka/hexmesh/blob/main/hexmesh/examples/sections/insulated_tee.py).

| Fittings | Volumes | Cells | min SICN | mean SICN | min SJ (where) | max aspect | Build |
|---|---|---|---|---|---|---|---|
| 5: Straight ×3, Tee, Bend | 231 | 13 164 | 0.107 | 0.422 | 0.316 (#1 Tee) | 15.6 | 11.5 s |

- **Open ends:** `fluid_branch_end`, `fluid_inlet`, `fluid_main_end`, `insulation_branch_end`, `insulation_inlet`, `insulation_main_end`, `steel_branch_end`, `steel_inlet`, `steel_main_end`
- **Walls:** `insulation_wall`
- **Interfaces:** `interface_fluid_steel`, `interface_steel_insulation`
- **Colours:** fluid blue, steel orange, insulation green; walls grey.
- **Parameters:** [`Straight`](../../docs/api/fittings.md#straight), [`Tee`](../../docs/api/fittings.md#tee), [`Bend`](../../docs/api/fittings.md#bend)

### insulated_network

**Insulated network: a three-layer header with a tee and a wye, the steel and the insulation running through both junctions, and one branch left bare.**

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/insulated_network-dark.png"><img src="img/insulated_network.png" width="68%" alt="insulated_network"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/insulated_network_section-dark.png"><img src="img/insulated_network_section.png" width="29%" alt="insulated_network, inlet section"></picture></p>

Junctions carry the whole layer stack (decision 0028): the tee's branch
copies the header's shells, and the wye's daughters keep the header's
spec, so every `interface_*` group is one conformal sheet through the
network.  The tee's branch is bare beyond its first cell: its straight's
`stack_changes` drops the insulation, and the annulus where it stops is
`insulation_end` (decision 0006).  That is where the PCF reader places a
bare leg's switch too (task 0054).

Junction shells have limits, checked before GMSH (`API.md`).  A wye
with shells needs 40° or more, and its total shell thickness is at most
$R \min\left(0.65 \tan(\theta/2),\ 0.55\right)$ for a wye of angle $\theta$:
$0.375\,R$ at 60°; here $0.31\,R$.

```bash
python3 -m hexmesh.examples.sections.insulated_network
```

Source: [hexmesh/examples/sections/insulated_network.py](https://github.com/sigveka/hexmesh/blob/main/hexmesh/examples/sections/insulated_network.py).

| Fittings | Volumes | Cells | min SICN | mean SICN | min SJ (where) | max aspect | Build |
|---|---|---|---|---|---|---|---|
| 7: Straight ×5, Tee, Wye | 211 | 18 012 | 0.059 | 0.440 | 0.156 (#4 Wye) | 25.0 | 14.2 s |

- **Open ends:** `fluid_inlet`, `fluid_left`, `fluid_right`, `fluid_tap`, `insulation_inlet`, `insulation_left`, `insulation_right`, `steel_inlet`, `steel_left`, `steel_right`, `steel_tap`
- **Walls:** `insulation_end`, `insulation_wall`, `steel_wall`
- **Interfaces:** `interface_fluid_steel`, `interface_steel_insulation`
- **Colours:** fluid blue, steel orange, insulation green; walls grey.
- **Parameters:** [`Straight`](../../docs/api/fittings.md#straight), [`Tee`](../../docs/api/fittings.md#tee), [`Wye`](../../docs/api/fittings.md#wye)

## Grading and resolution

Where the cells go: thin cells at the wall for boundary layers, axial cells clustered where the flow changes, and straight runs added at the open ends for a CFD case.

**Fittings:** [`PipeSpec`](../../docs/api/cross-sections.md#pipespec), [`Assembly`](../../docs/api/network.md#assembly).

**Validated by:** no validation tag covers this family yet.

| Example | Shows | Cells | min SICN | min SJ | Build |
|---|---|---|---|---|---|
| [graded_bend](#graded_bend) | CFD-ready bend: wall grading, axial cells clustered at the bend, inlet and outlet extensions, and one wall patch per fitting. | 11 160 | 0.100 | 0.792 | 3.7 s |

### graded_bend

**CFD-ready bend: wall grading, axial cells clustered at the bend, inlet and outlet extensions, and one wall patch per fitting.**

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/graded_bend-dark.png"><img src="img/graded_bend.png" width="68%" alt="graded_bend"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/graded_bend_section-dark.png"><img src="img/graded_bend_section.png" width="29%" alt="graded_bend, inlet section"></picture></p>

- `first_cell` grades the core radially toward the wall.
- `axial_grading` is the ratio of consecutive axial cells, inlet to
  outlet: below 1 refines the upstream straight toward the bend, above 1
  refines the downstream straight from it.
- `extend_open_ends` adds developing lengths, in diameters.
- `walls_by_fitting=True` gives `fluid_wall_<label>` per fitting, so
  wall data can be read per fitting in the solver.  The extensions have
  no label, so their walls take the default `<Type><index>` names
  (`fluid_wall_Straight3`, …).

```bash
python3 -m hexmesh.examples.sections.graded_bend
```

Source: [hexmesh/examples/sections/graded_bend.py](https://github.com/sigveka/hexmesh/blob/main/hexmesh/examples/sections/graded_bend.py).

| Fittings | Volumes | Cells | min SICN | mean SICN | min SJ (where) | max aspect | Build |
|---|---|---|---|---|---|---|---|
| 5: Straight ×4, Bend | 100 | 11 160 | 0.100 | 0.363 | 0.792 (#1 Bend) | 28.5 | 3.7 s |

- **Open ends:** `fluid_inlet`, `fluid_outlet`
- **Walls:** `fluid_wall_Straight3`, `fluid_wall_Straight4`, `fluid_wall_bend`, `fluid_wall_downstream`, `fluid_wall_upstream`
- **Colours:** fluid blue; walls grey.
- **Parameters:** [`Straight`](../../docs/api/fittings.md#straight), [`Bend`](../../docs/api/fittings.md#bend)

## Building networks

Fittings join in any order and any orientation: a network is a sequence of `add` calls, branching from any open end, and `close` joins two ends into a loop.

**Fittings:** [`Assembly`](../../docs/api/network.md#assembly), [`Straight`](../../docs/api/fittings.md#straight), [`Closure`](../../docs/api/fittings.md#closure).

**Validated by** (tags `straight`, `closure`):

- ✅ [Heated multi-layer pipe with laminar flow (full CHT)](../../validation/heated_pipe/README.md) (V1, accepted; `straight`)
- ✅ [Solid rod with uniform heat generation](../../validation/heated_rod/README.md) (V1, accepted; `straight`)
- ✅ [Laminar flow in a helical pipe (the SIET coil)](../../validation/helical_pipe/README.md) (V3, accepted; `straight`)
- ⚠️ [Equal-diameter 90° tee: loss coefficients, k-ω SST](../../validation/junction_loss/README.md) (V3, missed; `straight`)
- ✅ [Conduction through a heated multi-layer cylinder](../../validation/layered_conduction/README.md) (V1, accepted; `straight`)
- ✅ [Manufactured solutions for conduction on every fitting](../../validation/mms/README.md) (V1, accepted; `straight`)
- ✅ [Laminar Hagen–Poiseuille pipe](../../validation/poiseuille/README.md) (V1, accepted; `straight`)
- ✅ [Laminar flow in rectangular ducts (aspect ratios 1, 2, 4)](../../validation/rect_duct/README.md) (V1, accepted; `straight`)
- ✅ [Laminar flow in a 90° square-duct bend, Re 790](../../validation/square_bend/README.md) (V3, accepted; `straight`)
- ✅ [Smooth cosine constriction, Re = 500](../../validation/stenosis/README.md) (V2, accepted; `straight`)
- ✅ [Pulsatile flow through the cosine constriction (Varghese et al., Part 2)](../../validation/stenosis_pulsatile/README.md) (V2, accepted; `straight`)
- ⚠️ [Taylor bubble rising in stagnant liquid](../../validation/taylor_bubble/README.md) (V3, missed; `straight`)
- 🔄 [Turbulent flow in a 90° bend, k-ω SST, against the PTB LDA](../../validation/turbulent_bend/README.md) (V3, in progress; `straight`)
- ✅ [Fully developed turbulent pipe flow, k-ω SST](../../validation/turbulent_pipe/README.md) (V2, accepted; `straight`)
- 🔄 [Thermal mixing in a T-junction (Vattenfall)](../../validation/vattenfall_tee/README.md) (V3, in progress; `straight`)
- ✅ [Womersley flow (pulsatile laminar pipe flow)](../../validation/womersley/README.md) (V1, accepted; `straight`)
- 📋 [task 0180](../tasks/0180-validation-kth-duct-dns.md) (V2, planned; `straight`)

**Export checks:**

- ✅ [code_saturne: the .unv export checked end to end](../../validation/exports/code_saturne/README.md) (`.unv` I-DEAS universal: datasets 2411, 2412, 2477 (Hex8) in code_saturne, passes; `straight`)
- ✅ [FEniCSx: second-order export checked end to end](../../validation/exports/fenicsx/README.md) (`.msh` 4.1 (Hex8, Hex27) in FEniCSx (dolfinx), passes; `straight`)
- ✅ [Nek5000: the second-order export checked end to end](../../validation/exports/nek/README.md) (`.msh` gmsh MSH 2.2 ASCII, read by Nek5000's gmsh2nek (Hex27) in Nek5000, passes; `straight`)
- ✅ [SU2: the .su2 export checked end to end](../../validation/exports/su2/README.md) (`.su2` SU2 native ASCII (NDIME 3, VTK cell types) (Hex8) in SU2, passes; `straight`)

| Example | Shows | Cells | min SICN | min SJ | Build |
|---|---|---|---|---|---|
| [loop](#loop) | Closed loop: three bends, a straight, and a `Closure` that joins the end back to the start. | 14 688 | 0.140 | 0.790 | 14.1 s |
| [pipe_network](#pipe_network) | Branched network built as a graph: a header with two side taps, each pointing a different way. | 11 496 | 0.189 | 0.316 | 7.2 s |
| [pipe_rack](#pipe_rack) | 3-D pipe route mixing every sweep fitting: elbow, riser, segmented miter, spline offset, reducer and a rolled bend. | 13 872 | 0.100 | 0.766 | 12.1 s |
| [distribution_tree](#distribution_tree) | Two-level distribution tree: a header with two tees, and a second tee on one of the branches after a reducer. | 16 152 | 0.149 | 0.258 | 12.4 s |
| [bifurcation_tree](#bifurcation_tree) | Two-level bifurcation tree: one inlet, two wyes deep, four parallel outlets. | 14 472 | 0.117 | 0.204 | 10.1 s |
| [skewed_network](#skewed_network) | Off-axis network: a drum on a skewed axis, a nozzle at 35° from vertical, and fittings at arbitrary angles and rolls. | 9 492 | 0.150 | 0.331 | 6.8 s |

### loop

**Closed loop: three bends, a straight, and a `Closure` that joins the end back to the start.**

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/loop-dark.png"><img src="img/loop.png" width="68%" alt="loop"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/loop_section-dark.png"><img src="img/loop_section.png" width="29%" alt="loop, inlet section"></picture></p>

`Assembly.close` joins two existing open interfaces.  The closure follows
a smooth curve, absorbs any roll mismatch modulo the cross-section symmetry,
and gives an assembly with no open ends (DESIGN.md §8).

```bash
python3 -m hexmesh.examples.fittings.loop
```

Source: [hexmesh/examples/fittings/loop.py](https://github.com/sigveka/hexmesh/blob/main/hexmesh/examples/fittings/loop.py).

| Fittings | Volumes | Cells | min SICN | mean SICN | min SJ (where) | max aspect | Build |
|---|---|---|---|---|---|---|---|
| 8: Straight ×4, Bend ×3, Closure | 468 | 14 688 | 0.140 | 0.411 | 0.790 (#5 Bend) | 20.0 | 14.1 s |

- **Open ends:** 
- **Walls:** `pipe_wall_wall`
- **Interfaces:** `interface_fluid_pipe_wall`
- **Colours:** fluid blue, pipe_wall orange; walls grey.
- **Parameters:** [`Straight`](../../docs/api/fittings.md#straight), [`Bend`](../../docs/api/fittings.md#bend), [`Closure`](../../docs/api/fittings.md#closure)

### pipe_network

**Branched network built as a graph: a header with two side taps, each pointing a different way.**

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/pipe_network-dark.png"><img src="img/pipe_network.png" width="68%" alt="pipe_network"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/pipe_network_section-dark.png"><img src="img/pipe_network_section.png" width="29%" alt="pipe_network, inlet section"></picture></p>

`add(fitting)` continues from the tail; `add(interface, fitting)`
branches from any interface.  `toward=` gives absolute directions, so a
tee's branch can leave sideways without an extra elbow.  Fittings are
placed and validated in pure Python first, then filled in any order
(DESIGN.md A6).

```bash
python3 -m hexmesh.examples.networks.pipe_network
```

Source: [hexmesh/examples/networks/pipe_network.py](https://github.com/sigveka/hexmesh/blob/main/hexmesh/examples/networks/pipe_network.py).

| Fittings | Volumes | Cells | min SICN | mean SICN | min SJ (where) | max aspect | Build |
|---|---|---|---|---|---|---|---|
| 8: Straight ×5, Tee ×2, Elbow | 123 | 11 496 | 0.189 | 0.432 | 0.316 (#4 Tee) | 10.4 | 7.2 s |

- **Open ends:** `water_header_end`, `water_inlet`, `water_tap0`, `water_tap1`
- **Walls:** `water_wall`
- **Colours:** water blue; walls grey.
- **Parameters:** [`Straight`](../../docs/api/fittings.md#straight), [`Tee`](../../docs/api/fittings.md#tee), [`Elbow`](../../docs/api/fittings.md#elbow)

### pipe_rack

**3-D pipe route mixing every sweep fitting: elbow, riser, segmented miter, spline offset, reducer and a rolled bend.**

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/pipe_rack-dark.png"><img src="img/pipe_rack.png" width="68%" alt="pipe_rack"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/pipe_rack_section-dark.png"><img src="img/pipe_rack_section.png" width="29%" alt="pipe_rack, inlet section"></picture></p>

Every fitting starts where the previous one ended, so the route is just a
sequence of `add` calls.  `toward=` turns a bend toward an absolute
direction, which is how a planar fitting leaves the plane.  The assembly's
`axial_cell` sets every fitting's axial layers from its length, so no
fitting gives `n_layers` (`Elbow` and `MiterBend` have their own
default, so they say `n_layers=None`).  Fittings of different kinds
share one cross-section, so they join conformally whatever their order
(DESIGN.md P1).

```bash
python3 -m hexmesh.examples.networks.pipe_rack
```

Source: [hexmesh/examples/networks/pipe_rack.py](https://github.com/sigveka/hexmesh/blob/main/hexmesh/examples/networks/pipe_rack.py).

| Fittings | Volumes | Cells | min SICN | mean SICN | min SJ (where) | max aspect | Build |
|---|---|---|---|---|---|---|---|
| 9: Straight ×4, Elbow, MiterBend, SplinePipe, Reducer, Bend | 396 | 13 872 | 0.100 | 0.282 | 0.766 (#3 MiterBend) | 28.8 | 12.1 s |

- **Open ends:** `fluid_inlet`, `fluid_outlet`, `pipe_wall_inlet`, `pipe_wall_outlet`
- **Walls:** `pipe_wall_wall`
- **Interfaces:** `interface_fluid_pipe_wall`
- **Colours:** fluid blue, pipe_wall orange; walls grey.
- **Parameters:** [`Straight`](../../docs/api/fittings.md#straight), [`Elbow`](../../docs/api/fittings.md#elbow), [`MiterBend`](../../docs/api/fittings.md#miterbend), [`SplinePipe`](../../docs/api/fittings.md#splinepipe), [`Reducer`](../../docs/api/fittings.md#reducer), [`Bend`](../../docs/api/fittings.md#bend)

### distribution_tree

**Two-level distribution tree: a header with two tees, and a second tee on one of the branches after a reducer.**

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/distribution_tree-dark.png"><img src="img/distribution_tree.png" width="68%" alt="distribution_tree"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/distribution_tree_section-dark.png"><img src="img/distribution_tree_section.png" width="29%" alt="distribution_tree, inlet section"></picture></p>

A tee's branch outlet carries a smaller spec, so every fitting after it is
sized from the branch.  To tee off a branch, first widen it with a
`Reducer`: a tee needs its branch smaller than the pipe it sits on.
The outlets are named, so each open end becomes its own patch
(`water_branch_a`, …), and the branches use different bend kinds.

```bash
python3 -m hexmesh.examples.networks.distribution_tree
```

Source: [hexmesh/examples/networks/distribution_tree.py](https://github.com/sigveka/hexmesh/blob/main/hexmesh/examples/networks/distribution_tree.py).

| Fittings | Volumes | Cells | min SICN | mean SICN | min SJ (where) | max aspect | Build |
|---|---|---|---|---|---|---|---|
| 13: Straight ×6, Tee ×3, MiterBend ×2, Elbow, Reducer | 232 | 16 152 | 0.149 | 0.412 | 0.258 (#7 Tee) | 15.6 | 12.4 s |

- **Open ends:** `water_branch_a`, `water_branch_a_tap`, `water_branch_b`, `water_header_end`, `water_inlet`
- **Walls:** `water_wall`
- **Colours:** water blue; walls grey.
- **Parameters:** [`Straight`](../../docs/api/fittings.md#straight), [`Tee`](../../docs/api/fittings.md#tee), [`MiterBend`](../../docs/api/fittings.md#miterbend), [`Elbow`](../../docs/api/fittings.md#elbow), [`Reducer`](../../docs/api/fittings.md#reducer)

### bifurcation_tree

**Two-level bifurcation tree: one inlet, two wyes deep, four parallel outlets.**

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/bifurcation_tree-dark.png"><img src="img/bifurcation_tree.png" width="68%" alt="bifurcation_tree"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/bifurcation_tree_section-dark.png"><img src="img/bifurcation_tree_section.png" width="29%" alt="bifurcation_tree, inlet section"></picture></p>

A flow-splitting manifold, or a symmetric model of a branching airway or
artery.  A 90° wye splits the inlet; each daughter bends back parallel to
the inlet and splits again in a 60° wye, whose daughters bend parallel
too.  The four outlets come out side by side, named `a` to `d`.

- A wye splits in the inlet's (normal, `right`) plane; `right` turns
  toward the inlet's `right`.  Its ports are `[left, right]`.
- A bend turns toward `up` at `roll=0` and toward `right` at
  `roll=90`, so the left daughters straighten with `roll=90` and the
  right ones with `roll=-90`.

Every junction keeps the inlet's spec, so the whole tree is one
connectivity type and meshes all-hex.  For a tree of five generations
with a reducer after each wye, sized from Weibel's airway model, see
`hexmesh.examples.applications.bronchial_tree`.  (Prototype limits of the wye:
single-layer, equal daughters, 30°–120°.)

```bash
python3 -m hexmesh.examples.networks.bifurcation_tree
```

Source: [hexmesh/examples/networks/bifurcation_tree.py](https://github.com/sigveka/hexmesh/blob/main/hexmesh/examples/networks/bifurcation_tree.py).

| Fittings | Volumes | Cells | min SICN | mean SICN | min SJ (where) | max aspect | Build |
|---|---|---|---|---|---|---|---|
| 16: Straight ×7, Wye ×3, Bend ×6 | 242 | 14 472 | 0.117 | 0.470 | 0.204 (#9 Wye) | 13.1 | 10.1 s |

- **Open ends:** `fluid_a`, `fluid_b`, `fluid_c`, `fluid_d`, `fluid_inlet`
- **Walls:** `fluid_wall`
- **Colours:** fluid blue; walls grey.
- **Parameters:** [`Straight`](../../docs/api/fittings.md#straight), [`Wye`](../../docs/api/fittings.md#wye), [`Bend`](../../docs/api/fittings.md#bend)

### skewed_network

**Off-axis network: a drum on a skewed axis, a nozzle at 35° from vertical, and fittings at arbitrary angles and rolls.**

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/skewed_network-dark.png"><img src="img/skewed_network.png" width="68%" alt="skewed_network"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/skewed_network_section-dark.png"><img src="img/skewed_network_section.png" width="29%" alt="skewed_network, inlet section"></picture></p>

Nothing in hexmesh is tied to the coordinate axes.  Every interface is a
`Frame` (position, normal, up) in absolute coordinates, so a drum axis,
a start direction, a bend angle and a `roll` can all take any value.
Here no pipe runs along x, y or z, and no bend lies in a coordinate plane.

```bash
python3 -m hexmesh.examples.networks.skewed_network
```

Source: [hexmesh/examples/networks/skewed_network.py](https://github.com/sigveka/hexmesh/blob/main/hexmesh/examples/networks/skewed_network.py).

| Fittings | Volumes | Cells | min SICN | mean SICN | min SJ (where) | max aspect | Build |
|---|---|---|---|---|---|---|---|
| 8: Straight ×4, Bend, Tee, MiterBend, Elbow | 164 | 9 492 | 0.150 | 0.412 | 0.331 (#2 Tee) | 15.0 | 6.8 s |

- **Open ends:** `water_D201_N1`, `water_branch`, `water_outlet`
- **Walls:** `water_wall`
- **Colours:** water blue; walls grey.
- **Parameters:** [`Straight`](../../docs/api/fittings.md#straight), [`Bend`](../../docs/api/fittings.md#bend), [`Tee`](../../docs/api/fittings.md#tee), [`MiterBend`](../../docs/api/fittings.md#miterbend), [`Elbow`](../../docs/api/fittings.md#elbow)

---

Generated 2026-12-26 from hexmesh a401c54, gmsh 4.12.1, Python 3.12.3, 8 CPUs, 1 job(s).
