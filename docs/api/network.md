# Building a network

## Length units (`hexmesh.units`)

Plain floats, metres per unit (decision 0047): `m`, `cm`, `mm`, `um`,
`inch`, `ft`.  Not re-exported from `hexmesh`.

```python
from hexmesh import PipeSpec
from hexmesh.units import mm
pipe = PipeSpec(n_arc=8).core("blood", radius=13.25 * mm, n_radial=6)
```

Nothing checks or converts: a length is a number in metres, and outputs
(meshes, saved files, `describe`) are in metres.  Give lengths in metres,
not in a unit of your own: hexmesh is **not quite scale-free**.  Its
own plate tolerances are relative to each face (task 0139), but the
geometry kernel keeps a fixed one.  The same network at another scale
has the same cells and minimum quality: a tee with a 0.1 m main builds
down to 1:1000 (0.1 mm radius).  Its junction nodes are off from the
full-size mesh × the scale by 5e-6 of the size at 1:20, and up to 0.6 %
below about 1:30 (measured 2026-11-11).

**Small parts: build at a reference size, scale at output.**
`write(..., scale=)` and `write_openfoam(..., scale=)` multiply the
written nodes once (task 0150): the result is the full-size mesh × the
scale to within 1e-15, at any scale.  The assembly, its cell count and
its checks keep the built size.

```python
asm.write_openfoam("micromixer.msh", scale=1e-3)   # built at 1000:1, written in metres
```

## Types (`hexmesh.types`)

Aliases for the shapes that recur in the signatures (decision 0064).
Import them to annotate your own code.  Not re-exported from `hexmesh`.

| Alias | Means |
|---|---|
| `Vec3` | `tuple[float, float, float]`: a point or direction as hexmesh returns it |
| `Vec3Like` | a sequence of three numbers or a NumPy array: a point or direction as hexmesh accepts it (the length is checked at runtime) |
| `JSONObject` | `dict[str, Any]`: a `to_dict()` description, a report, a study row |
| `JSONValue` | one JSON value: an error's `value` or `limit` |

`hexmesh.Fitting` is the union of the fitting classes (`Sweep` subclasses,
`Switch`, `Tee`, `Wye`): what `Assembly.add` and `Assembly.close` take.
`isinstance(x, Fitting)` works.  `Assembly.add` is overloaded, so a type
checker knows that `add(tee)` returns a `TeeOutlets` and `add(bend)` an
`Interface`:

```python
from hexmesh import Assembly, Bend, PipeSpec, Tee

asm = Assembly(PipeSpec(n_arc=8).core("fluid", radius=0.05, n_radial=4), axial_cell=0.01)
run, branch = asm.add(Tee(branch_length=0.2, branch_radius=0.02))   # TeeOutlets
end = asm.add(branch, Bend(0.1, 90.0))                              # Interface
```

## Session

### Session

```python
Session(
    name: str = "hexmesh",
    verbose: bool = False,
)
```

Context manager around the GMSH lifetime. On enter it calls
`gmsh.initialize()` and adds a model named *name*; on exit it calls
`gmsh.finalize()`, also when an exception is raised. `verbose=False` limits
GMSH output to errors.

- `Session.show()` opens the GMSH GUI on the current model and blocks until
  it is closed.

`Assembly` builds into whatever GMSH model is current. You can manage
`gmsh.initialize()` yourself instead of using `Session`.

A `Session` is needed for `mesh()`, `check_quality()` and the pipeline
steps, which act on gmsh's current model.  `Assembly.to_mesh()` needs
none, and neither do `write` and `write_openfoam` outside one (task 0167).
A session started while a `Mesh` is open shares that gmsh, and at its
end removes its own model and closes the `Mesh`es made inside it.

## Meshing without a Session: `Assembly.to_mesh()` and `Mesh`

### Assembly.to_mesh

```python
Assembly.to_mesh(
    *,
    dim: int = 3,
    order: int = 1,
    incomplete: bool = False,
) -> Mesh
```

Meshes a copy of the assembly, as it was before any build, in a gmsh
model of its own, and returns the result as a value.  The assembly
stays unbuilt and unmeshed: call `to_mesh` again with other options, or
`refined(k).to_mesh()`.  *dim*, *order*, *incomplete*: as `mesh()`.

gmsh is initialized on first use if nothing has, and finalized when the
last `Mesh` closes (or at exit).  In a `Session`, or in gmsh you
initialized yourself, it shares that gmsh; the current model and gmsh's
options are left as they were.

```python
from hexmesh import Assembly, PipeSpec, Straight

asm = Assembly(PipeSpec(n_arc=4).core("fluid", radius=0.01, n_radial=1))
asm.add(Straight(0.05, n_layers=2))
with asm.to_mesh() as mesh:
    print(mesh.cell_count, mesh.check_quality().ok)
    mesh.write("pipe.msh")
    mesh.write_openfoam("pipe-foam.msh")
    hexes = mesh.nodes[mesh.cells["hex8"]]          # (M, 8, 3)
```

**Not thread-safe** (gmsh isn't).  To build in parallel, use a process
pool with one build per worker, each returning what it wrote or the
arrays (the GUIDE has an example).

### `Mesh`

| Member | Is |
|---|---|
| `nodes` | `(N, 3)` float array, in the unit the assembly was built in |
| `cells` | element type name → `(M, k)` int array: the 0-based rows of each element's nodes in `nodes`, in gmsh's node order for the type, for every dimension the mesh has (`"hex8"`, `"quad4"`, `"line2"`, `"point1"`; `"hex27"`, `"hex20"` at order 2) |
| `groups` | physical group name → {type name → row indices into `cells[type]`}, volumes and boundaries alike, as `write` writes them with `walls_by_fitting=False` |
| `cell_count` | the number of volume elements |
| `dim`, `order` | as meshed |
| `description` | the assembly's `to_dict()`, or `None` for an assembly no description holds; works after `close()` |
| `check_quality(quality_name="minSICN", *, threshold=None, by="material")` | as `Assembly.check_quality` |
| `write(path, *, walls_by_fitting=False, provenance=True, scale=1.0)` | the bytes `Assembly.write` gives in a `Session` with the same options |
| `write_openfoam(path, *, interfaces=False, walls_by_fitting=False, provenance=True, scale=1.0)` | as `Assembly.write_openfoam`; a first-order mesh only |
| `close()`, `closed` | remove the gmsh model; again: nothing.  Also a context manager, and done when the `Mesh` is collected or its `Session` ends |

The arrays are read-only.  After `close()` every member but
`description` and `closed` raises `AssemblyError` (`mesh_closed`).  A
`Mesh` can't be pickled (`mesh_not_picklable`).

`hexmesh.ELEMENT_TYPES` maps gmsh's element type numbers to the names
(`5` → `"hex8"`, `12` → `"hex27"`, …).

## Assembly

### Assembly

```python
Assembly(
    spec: PipeSpec,
    *,
    position: Vec3Like | None = None,
    direction: Vec3Like | None = None,
    up: Vec3Like | None = None,
    inlet_name: str = "inlet",
    axial_cell: float | None = None,
)
```

An interface-first pipe network ([DESIGN.md](../../DESIGN.md) §5).

| Parameter | Meaning |
|---|---|
| `spec` | `PipeSpec` of the inlet interface |
| `position`, `direction`, `up` | inlet pose; defaults are the origin, +x and +z. `up` fixes the roll of the cross-section and is made orthogonal to `direction` |
| `inlet_name` | patch name of the inlet |
| `axial_cell` | target axial cell length. A sweep fitting added with `n_layers=None` (`Straight`, `Bend`, `Elbow`, `MiterBend`, `Reducer`, `Transition`, `SplinePipe`, `Closure`, `Switch`) gets `ceil(L / axial_cell)` layers, `L` its centreline length (for `MiterBend`, one end leg, since `n_layers` counts those), or the fewest above that which pass its own checks: a bend's turn below 180° per layer, a spline's or closure's 30° per layer, a profiled reducer's `chord_tol`. Resolved in `add()` (in `close()` for `Closure`) and stored in the fitting, so `to_dict()`, `cell_count()` and `refined(k)` see an ordinary count. `n_layers=None` without `axial_cell` is an `AssemblyError` naming the fitting, and so are `stack_changes` with `n_layers=None` (their indices need the count). Saved in the file; `refined(k)` divides it by k |

**Building the graph (pure Python, no GMSH)**

| Method | Does |
|---|---|
| `add(fitting, *, names=None, label=None, origin=None)` | Attach *fitting* to the tail and move the tail to its first outlet (a tee's `run`, a wye's `left`). Returns the outlet `Interface`, or a list in port order for multi-outlet fittings. *names* names the outlet interfaces; *label* names the fitting (letters, digits, `_`; unique) |
| `add(interface, fitting, *, names=None, label=None, origin=None)` | Attach *fitting* to *interface*; the tail does not move. Use the returned outlet to continue that line |
| `close(source, target, fitting, *, label=None, origin=None)` | Join two existing open interfaces. *source* must be an outlet and *target* an inlet, so flow runs source → target. Use `Closure` for any gap, or a `Straight` / `Bend` that fits exactly |
| `prepend(straight, *, label=None, origin=None)` | Place a `Straight` upstream of the inlet and make its start the new `inlet`; the inlet name moves with it. Returns the new inlet |
| `extend_open_ends(upstream=5.0, downstream=10.0, *, cells_per_diameter=4.0)` | Straight runs before the inlet and after every open outlet, in diameters of each end's core (hydraulic diameters for a duct); 0 skips a side. Each run gets `round(diameters × cells_per_diameter)` axial cells. Patch names are unchanged. Ends marked `equipment` are skipped. Call before building |
| `interfaces`, `edges` | All interfaces and fitting edges, in creation order |
| `inlet` | The inlet interface |
| `open_interfaces()` | Interfaces touched by one fitting only: the network boundary |

`names` is a list with one name per outlet, in port order, or a dict keyed
by port name, which may name only some: `names={"branch": "tap1"}`. Port
names are `fitting.port_names`: `Tee` `run`, `branch`; `Wye` `left`,
`right`; every one-outlet fitting `outlet`. A multi-outlet fitting's `add`
returns them as a named tuple, `TeeOutlets(run, branch)` or
`WyeOutlets(left, right)`: it unpacks as before, and `ports.branch` reads
by name. An unknown key is an
`AssemblyError` listing the valid ones. A named open end becomes the patch
`<layer>_<name>`.

*origin* is where an importer read the fitting from: a JSON-safe mapping
such as `{"file": "plant.pcf", "line": 7, "record": "ELBOW", "record_id":
"1"}` (task 0096).  It is diagnostic only.  Every error and warning the
assembly raises about that fitting carries it in `where["source"]`.  So
does an error the fitting raises itself while meshing.  Each message
names `<file name>:<line>`
(`fitting BEND_1 (#1 Bend), plant.pcf:7: path bends with radius 0.05, …`).
It is never saved (`to_dict`, the `.msh` recipe), so a reloaded assembly
has none.  The network builder sets it from each part's provenance.

`add()` also resolves input-only fields from the inlet frame: `toward=`
becomes `roll`, and only `roll` is stored and saved. A bend angle below
2π° (6.28°) gives a `UserWarning` ("looks like radians?"): every angle is
in degrees. The thresholds are data, in `hexmesh.assembly.limits`.

**Validation and size (pure Python)**

| Method | Does |
|---|---|
| `validate(max_cells=None)` | Check every interface and fitting; raise `AssemblyError` naming the offender. With `max_cells`, also reject an assembly over budget |
| `cell_count()` | Exact hex count of the whole assembly |
| `cell_counts()` | Exact hex count per fitting (edge index → count) |

**Realisation (GMSH)**

| Method | Does |
|---|---|
| `mesh(dim=3, *, order=1, incomplete=False, walls_by_fitting=False)` | Build faces, fill all fittings, write physical groups, and mesh. Between the surface and volume mesh, junction wall nodes are projected onto their analytic walls (decision 0029); `projection_report` holds each fitting's largest move, absolute and in local wall radii, and its cells' min corner scaled Jacobian. A move beyond `limits.WALL_PROJECTION_WARN_MOVE` (1) wall radii warns; a folded cell (corner SJ ≤ 0) in a projected fitting or its neighbours raises `AssemblyError`, naming the fitting. An OCC or GMSH error inside a fitting's fill also becomes an `AssemblyError` naming the fitting and quoting the original message. Projected nodes keep stale parametric coordinates, so leave GMSH's mesh optimisers off. Walls are `{layer}_wall`, after the layer outermost where they are, plus `{layer}_end` for the end faces of a terminated layer. With `walls_by_fitting`, each is split per fitting, `{group}_{name}`; *name* is the fitting's label or `<Type><index>` (`Bend3`). *order* 2 (task 0076) raises the checked linear mesh to second order: Hex27, or Hex20 with *incomplete*.  High-order nodes on projected walls are projected too, and a bend's high-order nodes between stations are placed exactly on its arcs (gmsh leaves interior axial edges straight, which folds thin shells in tight bends).  gmsh's high-order optimisers are never run.  A hex whose Jacobian determinant is ≤ 0 at one of its nodes or Gauss4 points raises `AssemblyError` (`second_order_inverted`), naming the fitting.  A `Wye` is rejected before meshing (`second_order_unsupported`): its hexes at the creases invert.  On an `n_outer = 8` `Transition` the mid-face nodes differ from the 4-corner mesh's by up to 4e-4 R (both lie on an approximate OCC filling; task 0088).  `mesh_order` records the order; `cell_count()` is unchanged (cells, not nodes).  Once per session (task 0163): `mesh()` again with the same `dim`, `order` and `incomplete` does nothing, so writing an assembly again (another format, another `scale`) is cheap, and a different `walls_by_fitting` rewrites only the physical groups; other options raise `AssemblyError` (`remesh_with_other_options`): build it again in a new `Session`.  Second order is verified with FEniCSx (task 0077, [RESEARCH §7.15](../RESEARCH.md)) on straights, bends and tees, Hex27; not for wyes and equal tees (rejected), second-order OpenFOAM output, or flow |
| `to_mesh(*, dim=3, order=1, incomplete=False)` | A `Mesh` of a copy of the assembly, with no `Session` (see Meshing without a Session) |
| `write(path, *, dim=3, order=1, incomplete=False, walls_by_fitting=False, provenance=True, scale=1.0)` | Outside a `Session`: `to_mesh(...).write(...)`, the same bytes.  In one: `mesh()`, then `gmsh.write(path)`; the format follows the extension.  *scale* multiplies the written nodes, once (gmsh's `Mesh.ScalingFactor`); the model keeps its size, and the recipe block's write line adds `scale=…`; not positive and finite: `AssemblyError` (`value_not_positive`).  A `.msh` carries the recipe block (see below) unless `provenance=False`, which writes exactly gmsh's file.  *order*, *incomplete*: as for `mesh()`; `.msh` 2.2 and 4.1 both carry Hex27 and the physical groups, and the recipe block's write line adds `order=2 incomplete=…`  Other extensions are **experimental**: `.unv` (code_saturne), `.su2` (SU2) and `.cgns` (where gmsh has CGNS) keep the group names and hex cells (export checks, decision 0057; the guide's [*Other solvers*](../guide/solvers.md#other-solvers-experimental)); not checked in Fluent or STAR-CCM+, and a Fluent `.msh` is a different format |
| `write_openfoam(path, *, interfaces=False, walls_by_fitting=False, provenance=True, order=1, scale=1.0)` | Outside a `Session`, through `to_mesh()`, as `write`.  In one: `mesh()`, then write a `.msh` for `gmshToFoam` (*scale* as for `write`): MSH 2.2 ASCII, without the material-interface groups unless `interfaces=True` (the split rebuilds them as `mappedWall`; kept, they become faceZones); the GMSH options and groups are restored afterwards.  Also writes the role manifest `<stem>.roles.json`.  The recipe block as for `write`; `gmshToFoam` skips it.  *order* other than 1 raises `AssemblyError` (`openfoam_needs_order_1`): `gmshToFoam` reads first-order elements only |
| `group_roles()` | Physical-group name → role (`volume`, `open_end`, `wall`, `interface`), from the graph, as last written by `mesh()` |
| `check_quality(quality_name="minSICN", *, threshold=None, by="material")` | `QualityReport` per material, or per fitting with `by="fitting"` (see Quality) |
| `fitting_volumes()` | Volume tags per fitting (edge index → tags) |
| `build_faces()`, `fill(order=None)` | The individual steps; `fill` takes any order of edge indices (rule A6) |
| `patch_name(interface)` | Patch name of an open interface |

**Saving and loading (no GMSH)**

| Method | Does |
|---|---|
| `to_dict()` / `Assembly.from_dict(d)` | The network description as plain JSON-serialisable data, and back |
| `save(path)` / `Assembly.load(path)` | The same, as a JSON file (indented, sorted keys) |
| `Assembly.from_msh(path)` | The assembly a `.msh` was written from, by its recipe block: `from_dict(read_recipe(path))`.  `ValueError` when the file has no recipe |
| `refined(k)` | A new assembly at k× the resolution (integer k ≥ 1), built from `to_dict()`: `n_arc` (a circle's `arcs`, each), every `n_radial`, every `n_layers`, a tee's `n_run` / `n_branch` / `n_turn` and a wye's `n_run` / `n_branch` × k (a wye's `n_split` × k up to `WYE_N_SPLIT_MAX` = 6, never below its own value: more turning layers fold the wye, task 0056), the axial cell index of each `stack_changes` entry × k, and `radial_grading` and `axial_grading` → their k-th root.  Geometry, topology and `arc_bump` stay; `first_cell` specs keep their resolved `radial_grading` (an H core: `wall_bump`), so the levels nest.  **k³× the cells.** |

The file records how the network was built, not its geometry:
- the pose and spec of the first interface;
- every `add`, `close` and `prepend` in order, each with its fitting's
  type and fields, and the index of the interface it starts from
  (`source`) or joins (`close: [source, target]`), or `prepend: true`;
- the interface names, the tail and `axial_cell`.

Replaying it recreates the interfaces in the same order, so interface
indices are stable, and editing a fitting in the file moves everything
downstream of it.  An outlet frame set by hand after `add()` is the one
exception; it is stored as an override under `frames`.

**Units.** Lengths are in your unit, stored unconverted; angles in
degrees, as in the fitting.

**Versions.** The format is version 4: the names of 0.8 (`n_arc`,
`n_radial`, `radial_grading`, …), a reducer's profile as an object
(`{"kind": "cosine", "s0": 0.25}`), and a `"kind": "concentric"` on every
spec.  `from_dict` and `load` convert older files: version 3 saved a
profile as a tuple (`["cosine", 0.25]`); version 2 used `nang`, `nang_w`,
`nang_h`, `nrad`, `mprg` and `mbmp`, and could hold `lc`, which is
dropped; version 1 also stored `PipeSpec.rot` in radians.  A spec saved
without `kind` is concentric; any other kind is a
`section_kind_unsupported` error until decision 0035 stage B adds
pipe-in-pipe and multi-core sections.
A circle with per-arc counts (0.7, task 0147) is saved as
`{"type": "circle", "radius": …, "arcs": [a, b, a, b]}` instead of
`"n_arc"`; files without `arcs` load unchanged, and are written
unchanged.

The fitting types are a fixed registry, `hexmesh.assembly.intent.FITTING_TYPES`.
An unknown type or field raises `ValueError`.

### `AssemblyError`

A subclass of `ValueError`, raised by validation and graph operations. The
message names the fitting, by its label if it has one
(`fitting #3 Bend`, `fitting BEND_1 (#3 Bend)`), or the interface.

### `Interface`

A node of the graph: `frame` (a `Frame`), `spec` (a `PipeSpec`), `name`,
`index`, `is_open`, `equipment`. Its `face` is set once the assembly is built.
`equipment` marks an end attached to equipment (`from_nozzle`'s inlet, a PCF
equipment connection): nothing is prepended to it and `extend_open_ends`
skips it.  Saved files list the marked interfaces under `"equipment"`.

### Frame

```python
Frame(
    position: np.ndarray,
    normal: np.ndarray,
    up: np.ndarray,
)
```

The absolute pose of an interface. `normal` points downstream, `up` fixes the
roll, and `right = normal × up`. `Frame.from_vectors(position, normal, up)`
normalises the vectors and makes `up` orthogonal to `normal`.

## Equipment (`hexmesh.assembly.equipment`)

Pure Python: a drum gives nozzle poses and builds no geometry
(decision 0002).

### Drum

```python
Drum(
    name: str,
    *,
    diameter: float,
    length: float,
    position: Vec3Like = (0,0,0),
    axis: Vec3Like = (1,0,0),
    up: Vec3Like = (0,0,1),
    head: str = "ellipsoidal_2_1",
    crown_radius: float | None = None,
    knuckle_radius: float | None = None,
    nozzles: Sequence[Nozzle] = (),
)
```

- **Dimensions:**
  - `diameter` is the inside diameter;
  - `length` is tangent line to tangent line;
  - `position` is the centre of the first tangent plane;
  - `axis` runs from the first tangent plane to the second.  A vertical
    drum is just `axis=(0, 0, 1)`.
- **Head:**
  - `"ellipsoidal_2_1"` (depth D/4);
  - `"hemispherical"` (depth D/2);
  - `"torispherical"`, which needs both `crown_radius` and
    `knuckle_radius`.  There is no default, because the proportions
    depend on the design code.
- **Angles** are in degrees about `axis` from `up`, right-handed.
- `frame(name) -> Frame`: the nozzle face.  `normal` points away from
  the drum; `up` is the drum axis for a shell nozzle, and the head's
  radial direction for a head nozzle (the drum `up` when centred).
- `validate()` raises `EquipmentError` naming the drum and nozzle when:
  - a face lies inside the shell or head over the nozzle footprint;
  - a nozzle is too large for the drum;
  - a footprint crosses a tangent line or leaves the head (the crown
    region, for a torispherical head);
  - two footprints overlap.
- `head_height(rho)`: the head profile.  `to_dict()` / `Drum.from_dict(d)`
  serialise the drum.

### Nozzle

```python
Nozzle(
    name: str,
    *,
    spec: PipeSpec,
    location: OnShell | OnHead,
)
```

`location` is one of:
- `OnShell(axial, angle, projection)`: a radial nozzle on the shell.
  `projection` is measured from the drum axis to the face.
- `OnHead(head, offset, angle, projection)`: on the `"first"` or
  `"second"` head, parallel to the axis.  `projection` is measured from
  the tangent plane to the face.

### Assembly.from_nozzle

```python
Assembly.from_nozzle(
    drum: Drum,
    nozzle: str,
    *,
    axial_cell: float | None = None,
) -> Assembly
```

Starts a network at the nozzle face.  The drum is validated first, and
the inlet is named `"{drum.name}_{nozzle}"` (patch `fluid_D101_N1`).
The inlet is marked `equipment`: nothing can be prepended upstream of
it, and `extend_open_ends` skips it.  Saved files keep the drum, which sets the pose on load.

A network cannot yet *end* at a nozzle: `close()` needs the target to be
the inlet of a fitting (task 0010, question for design).
