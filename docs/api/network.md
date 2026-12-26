# Building a network

An `Assembly` is a graph of interfaces joined by fittings, built in pure
Python; `mesh()`, `to_mesh()` and `write()` realise it in GMSH.

The examples on this page start from:

```python
from hexmesh import (Assembly, Bend, Closure, Drum, Frame, Nozzle, OnHead, OnShell, PipeSpec,
                     Session, Straight, Tee)

pipe = PipeSpec(n_arc=8).core("fluid", radius=0.05, n_radial=4)
```

## Length units (`hexmesh.units`)

Plain floats, metres per unit: `m`, `cm`, `mm`, `um`, `inch`, `ft`.  Not
re-exported from `hexmesh`.

```python
from hexmesh.units import mm

blood = PipeSpec(n_arc=8).core("blood", radius=13.25 * mm, n_radial=6)
```

Nothing checks or converts: a length is a number in metres, and outputs
(meshes, saved files, `describe`) are in metres.  Give lengths in
metres, not in a unit of your own: hexmesh is **not quite scale-free**.
Its own plate tolerances are relative to each face, but the geometry
kernel keeps a fixed one.

The same network at another scale has the same cells and minimum
quality; a tee with a 0.1 m main builds down to 1:1000 (0.1 mm radius).
Its junction nodes against the full-size mesh × the scale (measured
2026-11-11):

| Scale | Node offset, of the size |
|---|---|
| 1:20 | 5e-6 |
| below about 1:30 | up to 0.6 % |

**Small parts: build at a reference size, scale at output.**
`write(..., scale=)` and `write_openfoam(..., scale=)` multiply the
written nodes once: the result is the full-size mesh × the scale to
within 1e-15, at any scale.  The assembly, its cell count and its checks
keep the built size ([`Assembly.write`](#assemblywrite)).

**Background:** decision [0047](../decisions/0047-length-units.md); tasks [0139](../tasks/0139-relative-plate-tolerance.md), [0150](../tasks/0150-api-review-and-freeze.md).

## Types (`hexmesh.types`)

Aliases for the shapes that recur in the signatures.  Import them to
annotate your own code.  Not re-exported from `hexmesh`.

| Alias | Means |
|---|---|
| `Vec3` | `tuple[float, float, float]`: a point or direction as hexmesh returns it |
| `Vec3Like` | a sequence of three numbers or a NumPy array: a point or direction as hexmesh accepts it (the length is checked at runtime) |
| `JSONObject` | `dict[str, Any]`: a `to_dict()` description, a report, a study row |
| `JSONValue` | one JSON value: an error's `value` or `limit` |

`hexmesh.Fitting` is the union of the fitting classes (`Sweep`
subclasses, `Switch`, `Tee`, `Wye`): what `Assembly.add` and
`Assembly.close` take.  `isinstance(x, Fitting)` works.  `Assembly.add`
is overloaded, so a type checker knows that `add(tee)` returns a
`TeeOutlets` and `add(bend)` an `Interface`:

```python
asm = Assembly(pipe, axial_cell=0.01)
run, branch = asm.add(Tee(branch_length=0.2, branch_radius=0.02))   # TeeOutlets
end = asm.add(branch, Bend(0.1, 90.0))                              # Interface
```

**Background:** decision [0064](../decisions/0064-typed-public-api-and-reference.md).

## Session

### Session

A context manager around the GMSH lifetime.

```python
Session(
    name: str = "hexmesh",
    verbose: bool = False,
)
```

```python
asm = Assembly(pipe)
asm.add(Straight(0.2, n_layers=4))
with Session():
    asm.mesh()
    print(asm.check_quality().ok)
```

**Parameters**

| Name | Type | Default | Meaning |
|---|---|---|---|
| `name` | `str` | `"hexmesh"` | the GMSH model added on enter |
| `verbose` | `bool` | `False` | `False` limits GMSH output to errors |

**Details**

- On enter it calls `gmsh.initialize()` and adds a model named *name*;
  on exit it calls `gmsh.finalize()`, also when an exception is raised.
- `Session.show()` opens the GMSH GUI on the current model and blocks
  until it is closed.
- `Assembly` builds into whatever GMSH model is current.  You can manage
  `gmsh.initialize()` yourself instead of using `Session`.
- A `Session` is needed for `mesh()`, `check_quality()` and the
  pipeline steps, which act on gmsh's current model.
  `Assembly.to_mesh()` needs none, and neither do `write` and
  `write_openfoam` outside one.
- A session started while a `Mesh` is open shares that gmsh, and at its
  end removes its own model and closes the `Mesh`es made inside it.

**Background:** task [0167](../tasks/0167-build-without-session.md).

## Assembly

### Assembly

An interface-first pipe network ([DESIGN.md](../../DESIGN.md) §5).

```python
Assembly(
    spec: PipeSpec, *,
    position: Vec3Like | None = None,
    direction: Vec3Like | None = None,
    up: Vec3Like | None = None,
    inlet_name: str = "inlet",
    axial_cell: float | None = None,
)
```

```python
asm = Assembly(pipe, position=(0, 0, 0), direction=(1, 0, 0), up=(0, 0, 1), axial_cell=0.02)
```

**Parameters**

| Name | Type | Default | Meaning |
|---|---|---|---|
| `spec` | `PipeSpec` | required | the `PipeSpec` of the inlet interface |
| `position` | `Vec3Like \| None` | `None` | the inlet's position; `None`: the origin |
| `direction` | `Vec3Like \| None` | `None` | the inlet's direction; `None`: +x |
| `up` | `Vec3Like \| None` | `None` | fixes the roll of the cross-section, made orthogonal to `direction`; `None`: +z |
| `inlet_name` | `str` | `"inlet"` | the inlet's patch name |
| `axial_cell` | `float \| None` | `None` | the target axial cell length, for fittings added with `n_layers=None`; saved in the file, and `refined(k)` divides it by k |

**Raises**

| Error | When |
|---|---|
| `AssemblyError` | a fitting with `n_layers=None` and no `axial_cell`, naming the fitting; `stack_changes` with `n_layers=None` (their indices need the count) |

**Details**

- **`axial_cell`.**  A sweep fitting added with `n_layers=None`
  (`Straight`, `Bend`, `Elbow`, `MiterBend`, `Reducer`, `Transition`,
  `SplinePipe`, `Closure`, `Switch`) gets `ceil(L / axial_cell)` layers,
  `L` its centreline length (for `MiterBend`, one end leg, since
  `n_layers` counts those).  Or it gets the fewest above that which pass
  its own checks: a bend's turn below 180° per layer, a spline's or
  closure's 30° per layer, a profiled reducer's `chord_tol`.  The count
  resolves in `add()` (in `close()` for `Closure`) and is stored in the
  fitting, so `to_dict()`, `cell_count()` and `refined(k)` see an
  ordinary count.

The other members:

| Member | Is |
|---|---|
| `interfaces`, `edges` | all interfaces and fitting edges, in creation order |
| `inlet` | the inlet interface |
| `open_interfaces()` | interfaces touched by one fitting only: the network boundary |
| `cell_count()` | the exact hex count of the whole assembly |
| `cell_counts()` | the exact hex count per fitting (edge index → count) |
| `to_mesh(*, dim=3, order=1, incomplete=False)` | a `Mesh` of a copy, with no `Session` ([`Assembly.to_mesh`](#assemblyto_mesh)) |
| `group_roles()` | physical-group name → role (`volume`, `open_end`, `wall`, `interface`), from the graph, as last written by `mesh()` |
| `check_quality(quality_name="minSICN", *, threshold=None, by="material")` | a `QualityReport` per material, or per fitting with `by="fitting"` ([Meshing and quality](meshing.md)) |
| `fitting_volumes()` | volume tags per fitting (edge index → tags) |
| `build_faces()`, `fill(order=None)` | the individual steps; `fill` takes any order of edge indices (rule A6) |
| `patch_name(interface)` | the patch name of an open interface |
| `to_dict()` / `Assembly.from_dict(d)` | the network description as plain JSON-serialisable data, and back ([the saved file](#the-saved-file)) |
| `save(path)` / `Assembly.load(path)` | the same, as a JSON file (indented, sorted keys) |
| `Assembly.from_msh(path)` | the assembly a `.msh` was written from, by its recipe block: `from_dict(read_recipe(path))`; `ValueError` when the file has no recipe |

```python
asm.save("network.json")
again = Assembly.load("network.json")
```

#### The saved file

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

- **Units.**  Lengths are stored unconverted; angles in degrees, as in
  the fitting.
- **Fitting types** are a fixed registry,
  `hexmesh.assembly.intent.FITTING_TYPES`.  An unknown type or field
  raises `ValueError`.
- **Versions.**  The format is version 4.  `from_dict` and `load`
  convert older files:

  | Version | Differs |
  |---|---|
  | 4 | the names of 0.8 (`n_arc`, `n_radial`, `radial_grading`, …), a reducer's profile as an object (`{"kind": "cosine", "s0": 0.25}`), and a `"kind": "concentric"` on every spec |
  | 3 | a profile as a tuple (`["cosine", 0.25]`) |
  | 2 | `nang`, `nang_w`, `nang_h`, `nrad`, `mprg` and `mbmp`; could hold `lc`, which is dropped |
  | 1 | also `PipeSpec.rot` in radians |

- A spec saved without `kind` is concentric; any other kind is a
  `section_kind_unsupported` error.
- A circle with per-arc counts is saved as `{"type": "circle", "radius":
  …, "arcs": [a, b, a, b]}` instead of `"n_arc"`; files without `arcs`
  load, and are written, unchanged.

**Background:** decision [0035](../decisions/0035-future-pipe-in-pipe-and-multi-core-sections.md) (stage B: other section kinds); task [0147](../tasks/0147-per-arc-counts-on-circles.md).

### Assembly.add

Attaches a fitting, to the tail or to a given interface.

```python
Assembly.add(
    source: Interface | Fitting | Head,
    fitting: Fitting | Head | None = None, *,
    names: Iterable[str] | Mapping[str, str] | None = None,
    label: str | None = None,
    origin: Mapping[str, object] | None = None,
) -> Interface | TeeOutlets | WyeOutlets | tuple[()]
```

```python
a = asm.add(Straight(0.5), names=["a"], label="first")
run, branch = asm.add(Tee(branch_length=0.3, branch_radius=0.025), names={"branch": "tap1"})
asm.add(branch, Bend(0.2, 90))
```

**Parameters**

| Name | Type | Default | Meaning |
|---|---|---|---|
| `source` | `Interface \| Fitting \| Head` | required | a fitting, attached to the tail; or an interface, with the fitting next |
| `fitting` | `Fitting \| Head \| None` | `None` | the fitting, when `source` is an interface |
| `names` | `Iterable[str] \| Mapping[str, str] \| None` | `None` | names for the outlet interfaces: a list in port order, or a dict keyed by port name, which may name only some |
| `label` | `str \| None` | `None` | the fitting's name: letters, digits, `_`; unique |
| `origin` | `Mapping[str, object] \| None` | `None` | where an importer read the fitting from (Details) |

**Returns:** the outlet `Interface`, or for a multi-outlet fitting a
named tuple in port order, `TeeOutlets(run, branch)` or
`WyeOutlets(left, right)`: it unpacks, and `ports.branch` reads by name.
`add(fitting)` moves the tail to the first outlet (a tee's `run`, a
wye's `left`); `add(interface, fitting)` leaves the tail where it is, so
continue that line from the returned outlet.

**Raises**

| Error | When |
|---|---|
| `AssemblyError` | an unknown `names` key, listing the valid ones |

**Limits**

| Check | Limit |
|---|---|
| a bend angle | below 2π° (6.28°) gives a `UserWarning` ("looks like radians?"): every angle is in degrees.  The thresholds are data, in `hexmesh.assembly.limits` |

**Details**

- **Port names** are `fitting.port_names`: `Tee` `run`, `branch`; `Wye`
  `left`, `right`; every one-outlet fitting `outlet`.  A named open end
  becomes the patch `<layer>_<name>`.
- **Input-only fields** resolve from the inlet frame: `toward=` becomes
  `roll`, and only `roll` is stored and saved.
- **`origin`** is a JSON-safe mapping such as `{"file": "plant.pcf",
  "line": 7, "record": "ELBOW", "record_id": "1"}`.  It is diagnostic
  only.  Every error and warning the assembly raises about that fitting
  carries it in `where["source"]`, and so does an error the fitting
  raises itself while meshing.  Each message names `<file name>:<line>`
  (`fitting BEND_1 (#1 Bend), plant.pcf:7: path bends with radius 0.05,
  …`).  It is never saved (`to_dict`, the `.msh` recipe), so a reloaded
  assembly has none.  The network builder sets it from each part's
  provenance.

**Background:** task [0096](../tasks/0096-pcf-line-numbers.md).

### Assembly.close

Joins two existing open interfaces.

```python
Assembly.close(
    source: Interface,
    target: Interface,
    fitting: Fitting, *,
    label: str | None = None,
    origin: Mapping[str, object] | None = None,
)
```

```python
loop = Assembly(pipe, axial_cell=0.02)
out = loop.add(Straight(0.4))
out = loop.add(out, Bend(0.2, 180, n_layers=16))
out = loop.add(out, Straight(0.4))
loop.close(out, loop.inlet, Closure(n_layers=24))
```

**Parameters**

| Name | Type | Default | Meaning |
|---|---|---|---|
| `source` | `Interface` | required | an outlet; flow runs source → target |
| `target` | `Interface` | required | an inlet |
| `fitting` | `Fitting` | required | `Closure` for any gap, or a `Straight` / `Bend` that fits exactly |
| `label` | `str \| None` | `None` | as for `add` |
| `origin` | `Mapping[str, object] \| None` | `None` | as for `add` |

A network can't *end* at a nozzle: `close()` needs the target to be the
inlet of a fitting.

**Background:** task [0010](../tasks/0010-equipment-nozzle-boundaries.md) (ending at a nozzle, a question for design).

### Assembly.prepend

Places a `Straight` upstream of the inlet.  A `Head` (not promised for
1.0) closes the inlet instead: it returns the inlet, now closed.

```python
Assembly.prepend(
    fitting: Straight | Head, *,
    label: str | None = None,
    origin: Mapping[str, object] | None = None,
) -> Interface
```

```python
new_inlet = asm.prepend(Straight(0.2, n_layers=4))
```

**Parameters**

| Name | Type | Default | Meaning |
|---|---|---|---|
| `fitting` | `Straight \| Head` | required | the `Straight`; or a `Head`, which closes the inlet |
| `label` | `str \| None` | `None` | as for `add` |
| `origin` | `Mapping[str, object] \| None` | `None` | as for `add` |

**Returns:** the new inlet: the straight's start, which takes the inlet
name.

### Assembly.extend_open_ends

Straight runs before the inlet and after every open outlet.

```python
Assembly.extend_open_ends(
    upstream: float = 5.0,
    downstream: float = 10.0, *,
    cells_per_diameter: float = 4.0,
)
```

```python
asm.extend_open_ends(upstream=5, downstream=10)
```

**Parameters**

| Name | Type | Default | Meaning |
|---|---|---|---|
| `upstream` | `float` | `5.0` | the inlet run, in diameters of the end's core (hydraulic diameters for a duct); 0 skips it |
| `downstream` | `float` | `10.0` | each outlet run, likewise |
| `cells_per_diameter` | `float` | `4.0` | each run gets `round(diameters × cells_per_diameter)` axial cells |

**Details:** patch names don't change.  Ends marked `equipment` are
skipped.  Call it before building.

### Assembly.validate

Checks every interface and fitting, in pure Python.

```python
Assembly.validate(
    max_cells: int | None = None,
)
```

```python
asm.validate(max_cells=2_000_000)
```

**Parameters**

| Name | Type | Default | Meaning |
|---|---|---|---|
| `max_cells` | `int \| None` | `None` | also reject an assembly over this budget |

**Raises:** `AssemblyError` naming the offender.

### Assembly.mesh

Builds the faces, fills every fitting, writes the physical groups and
meshes, in the current `Session`.

```python
Assembly.mesh(
    dim: int = 3, *,
    order: int = 1,
    incomplete: bool = False,
    walls_by_fitting: bool = False,
)
```

```python
with Session():
    asm.mesh(walls_by_fitting=True)
    asm.write("network.msh")
```

**Parameters**

| Name | Type | Default | Meaning |
|---|---|---|---|
| `dim` | `int` | `3` | the mesh dimension |
| `order` | `int` | `1` | 2 raises the checked linear mesh to second order (Hex27) |
| `incomplete` | `bool` | `False` | at order 2, Hex20 instead of Hex27 |
| `walls_by_fitting` | `bool` | `False` | split each wall group per fitting, `{group}_{name}`; *name* is the fitting's label or `<Type><index>` (`Bend3`) |

**Raises**

| Code | When |
|---|---|
| (`AssemblyError`) | a folded cell (corner SJ ≤ 0) in a projected fitting or its neighbours, naming the fitting; an OCC or GMSH error inside a fitting's fill, naming the fitting and quoting the original message |
| `second_order_inverted` | at order 2, a hex whose Jacobian determinant is ≤ 0 at one of its nodes or Gauss4 points, naming the fitting |
| `second_order_unsupported` | order 2 with a `Wye` (its hexes at the creases invert), before meshing |
| `remesh_with_other_options` | `mesh()` again with another `dim`, `order` or `incomplete` |

**Limits**

| Check | Limit |
|---|---|
| a projected node's move | warns beyond `limits.WALL_PROJECTION_WARN_MOVE` (1) wall radii |
| `n_outer = 8` `Transition`, mid-face nodes against the 4-corner mesh's | up to 4e-4 R (both on an approximate OCC filling) |

**Details**

- **Projection.**  Between the surface and volume mesh, junction wall
  nodes are projected onto their analytic walls.  `projection_report`
  holds each fitting's largest move, absolute and in local wall radii,
  and its cells' min corner scaled Jacobian.  Projected nodes keep stale
  parametric coordinates, so leave GMSH's mesh optimisers off.
- **Walls** are `{layer}_wall`, after the layer outermost where they
  are, plus `{layer}_end` for the end faces of a terminated layer.
- **Second order.**  High-order nodes on projected walls are projected
  too, and a bend's high-order nodes between stations are placed exactly
  on its arcs (gmsh leaves interior axial edges straight, which folds
  thin shells in tight bends).  gmsh's high-order optimisers are never
  run.  `mesh_order` records the order; `cell_count()` doesn't change
  (cells, not nodes).  Verified with FEniCSx on straights, bends and
  tees, Hex27; not for wyes and equal tees (rejected), second-order
  OpenFOAM output, or flow.
- **Once per session.**  `mesh()` again with the same `dim`, `order` and
  `incomplete` does nothing, so writing an assembly again (another
  format, another `scale`) is cheap, and a different `walls_by_fitting`
  rewrites only the physical groups.  For other options, build it again
  in a new `Session`.

**Background:** projection, decision [0029](../decisions/0029-wall-exactness-by-node-projection.md); second order, tasks [0076](../tasks/0076-second-order-export.md),
[0077](../tasks/0077-validation-fenicsx-second-order.md) and RESEARCH [§7.15](../RESEARCH.md); `n_outer = 8`, task [0088](../tasks/0088-n-outer-sub-partition.md);
once per session, task [0163](../tasks/0163-write-twice-in-one-session.md).

### Assembly.to_mesh

Meshes a copy of the assembly in a gmsh model of its own, with no
`Session`, and returns the result as a value.

```python
Assembly.to_mesh(*,
    dim: int = 3,
    order: int = 1,
    incomplete: bool = False,
) -> Mesh
```

```python
small = Assembly(PipeSpec(n_arc=4).core("fluid", radius=0.01, n_radial=1))
small.add(Straight(0.05, n_layers=2))
with small.to_mesh() as mesh:
    print(mesh.cell_count, mesh.check_quality().ok)
    mesh.write("pipe.msh")
    mesh.write_openfoam("pipe-foam.msh")
    hexes = mesh.nodes[mesh.cells["hex8"]]          # (M, 8, 3)
```

**Parameters**

| Name | Type | Default | Meaning |
|---|---|---|---|
| `dim` | `int` | `3` | as `mesh()` |
| `order` | `int` | `1` | as `mesh()` |
| `incomplete` | `bool` | `False` | as `mesh()` |

**Returns:** a [`Mesh`](#mesh).  The assembly is meshed as it was before
any build, and stays unbuilt and unmeshed: call `to_mesh` again with
other options, or `refined(k).to_mesh()`.

**Details**

- gmsh is initialized on first use if nothing has, and finalized when
  the last `Mesh` closes (or at exit).  In a `Session`, or in gmsh you
  initialized yourself, it shares that gmsh; the current model and
  gmsh's options are left as they were.
- **Not thread-safe** (gmsh isn't).  To build in parallel, use a process
  pool with one build per worker, each returning what it wrote or the
  arrays (the GUIDE has an example).

### Mesh

A meshed assembly as arrays, from `Assembly.to_mesh()`.

**Parameters:** none; `to_mesh()` makes it.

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

**Raises**

| Code | When |
|---|---|
| `mesh_closed` | any member but `description` and `closed`, after `close()` |
| `mesh_not_picklable` | pickling |

The arrays are read-only.  `hexmesh.ELEMENT_TYPES` maps gmsh's element
type numbers to the names (`5` → `"hex8"`, `12` → `"hex27"`, …).

### Assembly.write

Writes the mesh; the format follows the extension.

```python
Assembly.write(
    path: str, *,
    dim: int = 3,
    order: int = 1,
    incomplete: bool = False,
    walls_by_fitting: bool = False,
    provenance: bool = True,
    scale: float = 1.0,
)
```

```python
small.write("pipe-mm.msh", scale=1e3)
```

**Parameters**

| Name | Type | Default | Meaning |
|---|---|---|---|
| `path` | `str` | required | the file; its extension sets the format |
| `dim` | `int` | `3` | as `mesh()` |
| `order` | `int` | `1` | as `mesh()`; `.msh` 2.2 and 4.1 both carry Hex27 and the physical groups |
| `incomplete` | `bool` | `False` | as `mesh()` |
| `walls_by_fitting` | `bool` | `False` | as `mesh()` |
| `provenance` | `bool` | `True` | a `.msh` carries the recipe block ([Meshing and quality](meshing.md)); `False` writes exactly gmsh's file |
| `scale` | `float` | `1.0` | multiplies the written nodes, once (gmsh's `Mesh.ScalingFactor`); the model keeps its size |

**Raises**

| Code | When |
|---|---|
| `value_not_positive` | a `scale` that isn't positive and finite |

**Details**

- Outside a `Session`: `to_mesh(...).write(...)`, the same bytes.  In
  one: `mesh()`, then `gmsh.write(path)`.
- The recipe block's write line adds `scale=…`, and at order 2 `order=2
  incomplete=…`.
- **Other extensions are experimental:** `.unv` (code_saturne), `.su2`
  (SU2) and `.cgns` (where gmsh has CGNS) keep the group names and hex
  cells (the guide's
  [*Other solvers*](../guide/solvers.md#other-solvers-experimental));
  not checked in Fluent or STAR-CCM+, and a Fluent `.msh` is a different
  format.

**Background:** export checks, decision [0057](../decisions/0057-two-kinds-validation-and-export-checks.md).

### Assembly.write_openfoam

Writes a `.msh` for `gmshToFoam`, and the role manifest.

```python
Assembly.write_openfoam(
    path: str, *,
    interfaces: bool = False,
    walls_by_fitting: bool = False,
    provenance: bool = True,
    order: int = 1,
    scale: float = 1.0,
)
```

A part built at 1000:1, written in metres:

```python
small.write_openfoam("micromixer.msh", scale=1e-3)
```

**Parameters**

| Name | Type | Default | Meaning |
|---|---|---|---|
| `path` | `str` | required | the `.msh` file; the role manifest is `<stem>.roles.json` beside it |
| `interfaces` | `bool` | `False` | keep the material-interface groups (the split rebuilds them as `mappedWall`; kept, they become faceZones) |
| `walls_by_fitting` | `bool` | `False` | as `mesh()` |
| `provenance` | `bool` | `True` | the recipe block, as for `write`; `gmshToFoam` skips it |
| `order` | `int` | `1` | 1 only |
| `scale` | `float` | `1.0` | as for `write` |

**Raises**

| Code | When |
|---|---|
| `openfoam_needs_order_1` | `order` other than 1: `gmshToFoam` reads first-order elements only |

**Details:** outside a `Session`, through `to_mesh()`, as `write`.  In
one: `mesh()`, then MSH 2.2 ASCII; the GMSH options and groups are
restored afterwards.

### Assembly.refined

A new assembly at k× the resolution, built from `to_dict()`.

```python
Assembly.refined(
    k: int,
) -> Assembly
```

```python
fine = small.refined(2)        # 8× the cells
```

**Parameters**

| Name | Type | Default | Meaning |
|---|---|---|---|
| `k` | `int` | required | the factor, an integer ≥ 1 |

**Returns:** the new assembly, with **k³× the cells**:

| Field | At level k |
|---|---|
| `n_arc` (a circle's `arcs`, each), every `n_radial`, every `n_layers` | × k |
| a tee's `n_run`, `n_branch`, `n_turn`; a wye's `n_run`, `n_branch` | × k |
| a wye's `n_split` | × k up to `WYE_N_SPLIT_MAX` (6), never below its own value: more turning layers fold the wye |
| each `stack_changes` entry's axial cell index | × k |
| `radial_grading`, `axial_grading` | their k-th root |
| `axial_cell` | ÷ k |
| geometry, topology, `arc_bump` | unchanged |
| `first_cell` specs | keep their resolved `radial_grading` (an H core: `wall_bump`), so the levels nest |

**Background:** task [0056](../tasks/0056-projection-limits-and-wye-axial-counts.md).

### AssemblyError

A subclass of `ValueError`, raised by validation and graph operations.
The message names the fitting, by its label if it has one (`fitting #3
Bend`, `fitting BEND_1 (#3 Bend)`), or the interface.  Codes are on
[Errors and codes](errors.md).

### Interface

A node of the graph.

| Member | Is |
|---|---|
| `frame` | its `Frame` |
| `spec` | its `PipeSpec` |
| `name`, `index` | its name and its index in `interfaces` |
| `is_open` | touched by one fitting only |
| `equipment` | an end attached to equipment (`from_nozzle`'s inlet, a PCF equipment connection): nothing is prepended to it and `extend_open_ends` skips it.  Saved files list the marked interfaces under `"equipment"` |
| `face` | set once the assembly is built |

### Frame

The absolute pose of an interface.

```python
Frame(
    position: np.ndarray,
    normal: np.ndarray,
    up: np.ndarray,
)
```

```python
f = Frame.from_vectors((0, 0, 0), (1, 0, 0), (0, 0, 1))
```

**Parameters**

| Name | Type | Default | Meaning |
|---|---|---|---|
| `position` | `np.ndarray` | required | the interface's centre |
| `normal` | `np.ndarray` | required | points downstream |
| `up` | `np.ndarray` | required | fixes the roll; `right = normal × up` |

`Frame.from_vectors(position, normal, up)` normalises the vectors and
makes `up` orthogonal to `normal`.

### Other names

For a fitting's author; a network's user doesn't need them.

| Name | Is |
|---|---|
| `FillResult` | the entities one fitting's fill creates: `volumes` by material, `walls`, `wall_groups`, `interfaces` |
| `port_type(spec)` | the hashable key of a `PipeSpec`'s topology and density (rule A4): two ports join only if their keys are equal |

## Equipment (`hexmesh.assembly.equipment`)

Pure Python: a drum gives nozzle poses and builds no geometry.

### Drum

A drum: a shell and two heads, with nozzles.

```python
Drum(
    name: str, *,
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

```python
drum = Drum("D101", diameter=2.0, length=6.0, axis=[1, 0, 0], up=[0, 0, 1],
            nozzles=[Nozzle("N1", spec=pipe, location=OnShell(axial=1.5, angle=0, projection=1.4)),
                     Nozzle("N2", spec=pipe, location=OnHead("second", offset=0.0, angle=0,
                                                              projection=0.8))])
drum.validate()
```

**Parameters**

| Name | Type | Default | Meaning |
|---|---|---|---|
| `name` | `str` | required | the drum's name, in its nozzles' patch names |
| `diameter` | `float` | required | the inside diameter |
| `length` | `float` | required | tangent line to tangent line |
| `position` | `Vec3Like` | `(0,0,0)` | the centre of the first tangent plane |
| `axis` | `Vec3Like` | `(1,0,0)` | from the first tangent plane to the second; a vertical drum is `axis=(0, 0, 1)` |
| `up` | `Vec3Like` | `(0,0,1)` | where nozzle angles start |
| `head` | `str` | `"ellipsoidal_2_1"` | `"ellipsoidal_2_1"` (depth D/4), `"hemispherical"` (depth D/2), or `"torispherical"` |
| `crown_radius` | `float \| None` | `None` | a torispherical head's; required for one, with no default, because the proportions depend on the design code |
| `knuckle_radius` | `float \| None` | `None` | likewise |
| `nozzles` | `Sequence[Nozzle]` | `()` | the `Nozzle`s |

**Raises:** `validate()` raises `EquipmentError` naming the drum and
nozzle when:

- a face lies inside the shell or head over the nozzle footprint;
- a nozzle is too large for the drum;
- a footprint crosses a tangent line or leaves the head (the crown
  region, for a torispherical head);
- two footprints overlap.

**Details**

- **Angles** are in degrees about `axis` from `up`, right-handed.
- `frame(name) -> Frame`: the nozzle face.  `normal` points away from
  the drum; `up` is the drum axis for a shell nozzle, and the head's
  radial direction for a head nozzle (the drum `up` when centred).
- `head_height(rho)`: the head profile.  `to_dict()` /
  `Drum.from_dict(d)` serialise the drum.

**Background:** decision [0002](../decisions/0002-equipment-nozzle-boundaries.md).

### Nozzle

A nozzle on a drum's shell or head.

```python
Nozzle(
    name: str, *,
    spec: PipeSpec,
    location: OnShell | OnHead,
)
```

**Parameters**

| Name | Type | Default | Meaning |
|---|---|---|---|
| `name` | `str` | required | the nozzle's name |
| `spec` | `PipeSpec` | required | the pipe that leaves it |
| `location` | `OnShell \| OnHead` | required | `OnShell(axial, angle, projection)`: a radial nozzle on the shell, `projection` from the drum axis to the face.  Or `OnHead(head, offset, angle, projection)`: on the `"first"` or `"second"` head, parallel to the axis, `projection` from the tangent plane to the face |

### Assembly.from_nozzle

Starts a network at a nozzle face.

```python
Assembly.from_nozzle(
    drum: Drum,
    nozzle: str, *,
    axial_cell: float | None = None,
) -> Assembly
```

```python
asm = Assembly.from_nozzle(drum, "N1")   # inlet patch fluid_D101_N1
asm.add(Straight(0.5, n_layers=10))
```

**Parameters**

| Name | Type | Default | Meaning |
|---|---|---|---|
| `drum` | `Drum` | required | the drum; validated first |
| `nozzle` | `str` | required | the nozzle's name |
| `axial_cell` | `float \| None` | `None` | as for `Assembly` |

**Returns:** an assembly whose inlet is named `"{drum.name}_{nozzle}"`
(patch `fluid_D101_N1`) and marked `equipment`: nothing can be
prepended upstream of it, and `extend_open_ends` skips it.  Saved files
keep the drum, which sets the pose on load.

**Background:** task [0010](../tasks/0010-equipment-nozzle-boundaries.md).
