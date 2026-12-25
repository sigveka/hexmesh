# Readers and interchange

Importers read plant data into a format-neutral **network model**; one
builder turns any model into an `Assembly`.

The examples on this page start from a short line, written as a PCF
file, and a spec that sizes the pipe from its bore:

```python
import numpy as np
from hexmesh import PipeSpec
from hexmesh import interchange as ix

with open("line.pcf", "w") as f:
    f.write("""\
ISOGEN-FILES ISOGEN.FLS
UNITS-BORE MM
UNITS-CO-ORDS MM
PIPELINE-REFERENCE L-1
PIPE
    END-POINT 0 0 0 100
    END-POINT 1000 0 0 100
VALVE
    END-POINT 1000 0 0 100
    END-POINT 1300 0 0 100
PIPE
    END-POINT 1300 0 0 100
    END-POINT 2000 0 0 100
ELBOW
    END-POINT 2000 0 0 100
    END-POINT 2300 300 0 100
    CENTRE-POINT 2300 0 0
    ANGLE 9000
PIPE
    END-POINT 2300 300 0 100
    END-POINT 2300 1300 0 100
""")

pipe = lambda bore: PipeSpec(n_arc=8).core("fluid", radius=bore / 2, n_radial=4)
```

## Readers (`hexmesh.interchange.importers`)

The importers live in `hexmesh.interchange.importers`;
`hexmesh.interchange` exports `read_pcf` and `read_bathymetry`.

### pcf.read_pcf

Parses Isogen PCF files, following the *PCF Reference Guide*
([the PCF note](../integrations/pcf.md)).

```python
pcf.read_pcf(
    path: str | os.PathLike[str] | list[str | os.PathLike[str]] | tuple[str | os.PathLike[str], ...], *,
    unit_scale: float | None = None,
    ignore_types: set[str] | None = None,
    joint_max: float = 1.6e-3,
    snap_tolerance: float = 0.11 * inch,
) -> NetworkSpec
```

```python
line = ix.read_pcf("line.pcf")
```

**Parameters**

| Name | Type | Default | Meaning |
|---|---|---|---|
| `path` | `str \| os.PathLike[str] \| list[str \| os.PathLike[str]] \| tuple[str \| os.PathLike[str], ...]` | required | a file, or a list of files read into one network: components in list order, each file with its own units |
| `unit_scale` | `float \| None` | `None` | metres per coordinate unit; overrides the header, with a warning if they disagree |
| `ignore_types` | `set[str] \| None` | `None` | component types with no geometry to ignore (supports, bolts) |
| `joint_max` | `float` | `1.6e-3` | `WELD`, `COUPLING` or `GASKET` no longer than this (metres) is a joint; just above the 1/16" weld gap |
| `snap_tolerance` | `float` | `0.11 * inch` | metres: ends closer than this are one point when the network is built.  The default is 0.11", 2.79 mm |

**Returns:** a `NetworkSpec`.

**Raises**

| Code | When |
|---|---|
| `size_not_positive` (`ReaderError`) | `snap_tolerance` not a positive length |

**Units**

| Header | Keywords | Scales |
|---|---|---|
| `UNITS-CO-ORDS` | `MM`, `MM-HUNDREDTHS`, `INCH` | coordinates; a file without it is read as mm, with one warning |
| `UNITS-BORE` | `MM`, `INCH`, `INCH-SIXTEENTH` | bore, independently of the coordinates |

**Bore is the nominal size in metres** (4" → 0.1016), not an inside
diameter.  Map it to a cross-section with `to_assembly(lambda bore: …)`.

**Junctions**

| PCF type | Read as `kind` |
|---|---|
| `TEE` (the branch may also be a third `END-POINT`) | `"tee"` |
| `TEE-SET-ON`, `TEE-STUB`, `OLET` | `"seton"` |
| `Y-PIECE-FABRICATED` | `"ypiece"` |
| crosses, `Y-PIECE-FITTING` | `"junction?"`, rejected by `to_assembly` |

Each is read with `branch`, `branch2`, their bores and `skey`.

**Details**

- **Header.**  Header keywords go to `NetworkSpec.header`.
- **Sections.**  `PIPELINE-REFERENCE` attributes go to
  `NetworkSpec.pipelines`; each component records its `pipeline`.
  `END-CONNECTION-*` and `EQUIPMENT-REFERENCE` blocks go to
  `NetworkSpec.connections`.  `MATERIALS` (the last section) is skipped.
- **Joints.**  `GAP`, and `WELD`, `COUPLING` or `GASKET` no longer than
  `joint_max`, become `kind="joint"`.  Longer ones are fittings.
- **Snap tolerance.**  The model keeps it
  (`NetworkModel.snap_tolerance`, source `"pcf"`), and so does its import
  log entry, so `replay` and `undo` keep it.  GUIDE, *How ends are
  connected: the snap tolerance*.
- **Insulation and equipment.**  `INSULATION` and keypoint
  `INSULATION-*` words are read per component (`insulation`,
  `end_insulation`, `branch_insulation`); `INSULATION-THICKNESS` per
  pipeline, in metres, goes to `NetworkSpec.insulation_thickness`.
  `EQUIPMENT-REFERENCE` blocks (also before the first pipeline) keep
  their repeated `NOZZLE` entries as a list under `"NOZZLES"`.
- **Annotations.**  The guide's information items (`MESSAGE`,
  `MESSAGE-SQUARE` and the other boxes, `TEXT`, `REFERENCE-DIMENSION`,
  `TML`, `FLOW-ARROW`, `ISO-SPLIT-POINT`, `LOCATION-POINT`, `PIPE-BREAK`,
  `SPOOL-IDENTIFIER`, `SYSTEM-SPLIT`, the `END-POSITION-*` records, …;
  `pcf.ANNOTATION_TYPES`), a `WELD` given only by `CO-ORDS`, and the
  `ignore_types` have no geometry.  They are ignored without a warning
  and counted by type in `NetworkSpec.report["ignored"]`.
- **Unknown inline components** (a type the reader doesn't know, with
  two `END-POINT`s, e.g. `UNION`, `MISC-COMPONENT`): a straight fitting,
  or a reducer if the two sizes differ, with one warning per type.  If
  its legs turn at `CENTRE-POINT` by more than `pcf.INLINE_ANGLE_TOL`
  (1°), e.g. `VALVE-ANGLE`, it is read as `kind="angled"` and rejected by
  `to_assembly`, naming it and the angle.
- Other unsupported types are listed in `NetworkSpec.skipped`, with one
  warning each.

**Background:** tasks [0066](../tasks/0066-network-model-operations.md), [0150](../tasks/0150-api-review-and-freeze.md) (the old `hexmesh.io.readers` removed).

### NetworkSpec.to_model

The file as a [network model](#network-interchange-hexmeshinterchange).

```python
NetworkSpec.to_model() -> NetworkModel
```

```python
m = line.to_model()
```

**Parameters:** none.

**Returns:** a fresh model per call:

| PCF | In the model |
|---|---|
| each component | one part, part id = component index: `Straight`, `InlineEquipment`, `Bend` with `ANGLE` / `BEND-RADIUS` as stated values, `Reducer`, `Joint`, `Junction` "tee" / "tap" / "wye" / "cross" |
| each equipment connection | a `Terminal` |
| pipelines | `Network`s (`kind="pipeline"`, with their insulation thickness) |
| `FLOW` | port flow |
| keypoint insulation | on the ports |
| `END-CONNECTION-PIPELINE` points | declared connections |

Messages name parts as `component <n> (<TYPE> <label>[, SKEY …] at
<point>)`.

### NetworkSpec.to_assembly

The file as an `Assembly`: `interchange.build(self.to_model(), spec,
…)`.

```python
NetworkSpec.to_assembly(
    spec: PipeSpec | Callable[[Section], PipeSpec] | Callable[[float], PipeSpec], *,
    axial_cell: float | None = None,
    kinks: str = "error",
    tol: float | None = None,
    inlet: str | Vec3Like | None = None,
    insulation: bool = False,
    insulation_n_radial: int = 2,
) -> Assembly
```

```python
asm = line.to_assembly(pipe)
print([i.name for i in asm.open_interfaces()])     # ['L_1_end1', 'L_1_end2']
```

**Parameters**

| Name | Type | Default | Meaning |
|---|---|---|---|
| `spec` | `PipeSpec \| Callable[[Section], PipeSpec] \| Callable[[float], PipeSpec]` | required | a `PipeSpec`, or a callable `bore → PipeSpec` (nominal size in metres). With a single spec, a reducer outlet scales the core radius by the bore ratio |
| `axial_cell` | `float \| None` | `None` | target axial cell length; defaults to the outer radius. Passed to the `Assembly` (`Assembly(axial_cell=…)`), which sets every component's `n_layers` from it |
| `kinks` | `str` | `"error"` | `"error"` raises on pipes that change direction without a fitting; `"spline"` joins such runs into one `SplinePipe` (bathymetry routes) |
| `tol` | `float \| None` | `None` | position tolerance in metres.  Default: 1e-4 × the model diagonal, at least the snap tolerance `read_pcf` was given (default 0.11", 2.79 mm, just above the weld gap) |
| `inlet` | `str \| Vec3Like \| None` | `None` | the root: an open end's name or a point (metres).  Default below |
| `insulation` | `bool` | `False` | add a shell named `insulation` to insulated components (below).  Off: the spec alone decides the layers |
| `insulation_n_radial` | `int` | `2` | radial cells across that shell |

**Returns:** the `Assembly`.

**Raises**

| Error | When |
|---|---|
| `AssemblyError` | the network isn't one tree (three components at one point, a loop or a disconnected part), naming a component; a disconnected file also lists its pieces (pipelines and component ranges) and points to `to_assemblies` |
| `AssemblyError` | no root enters every junction through its inlet, naming a junction |
| `AssemblyError` | an equipment connection with no open end within `tol` |
| `AssemblyError` | a component that doesn't match its PCF end points (and branch points) |
| `AssemblyError` | an insulation case below that can't be built, naming the component or pipeline |

**Mapping**

| PCF component | Fitting |
|---|---|
| pipe, flange, valve, cap | `Straight`, from the placed outlet to the component's end point |
| elbow, bend | `Bend`.  `CENTRE-POINT` is the corner where the tangent legs meet: θ = 180° − ∠(start − C, end − C), R = \|start − C\| / tan(θ/2).  Checked against `ANGLE` (hundredths of a degree) and `BEND-RADIUS` (`nD` × nominal size, or absolute) when present |
| concentric reducer | `Reducer` |
| eccentric reducer | rejected |
| `TEE` | `Tee`: run from the two `END-POINT`s, branch `CENTRE-POINT` → `BRANCH1-POINT`, its radius from the branch bore (`spec(bore)`, or the main radius × bore ratio).  A branch that leans is a lateral, `Tee(angle=…)` with the measured angle to the downstream run; within 1° of square it is a plain 90° tee.  The range is DESIGN §7.1's: the `Tee`'s quality tiers reject an angle and ratio it can't mesh, at `validate()`, naming the smallest r/R that passes at that angle |
| `TEE-SET-ON`, `TEE-STUB`, `OLET` | the host `PIPE` through `CENTRE-POINT` is split: straight + `Tee` + straight.  The tee's run on each side of `CENTRE-POINT` is the `Tee`'s own default (`run_length=None`: r + T + R/2, or longer to reach `PREDICTED_SJ_WARN`), from the spec's radii and shells, and for an angled set-on its acute lean; a host too short for it is rejected, naming the length needed.  An offset set-on (`TOSO`, `TORF`) is `Tee(offset=…)`: the straight leaving `BRANCH1-POINT` gives the branch axis, and the offset is `BRANCH1-POINT`'s distance from the plane of that axis and the host's; without that straight, or with a branch axis that misses `CENTRE-POINT` along the host, it is rejected (`seton_offset_branch`).  A tangential set-on (`TTSO`, `TTRF`) maps the same way and is the `Tee`'s rejection: its h = R − r is outside the offset range (`tee_offset_out_of_range`).  A junction whose branch is between the period's rolls from the one before twists the straight piece before it (`Straight(twist=…)`) |
| `Y-PIECE-FABRICATED` | its stem `PIPE` (ending at `CENTRE-POINT`) is cut back by the `Wye`'s inlet run, r·(tan h + 0.6) with r the nominal radius, h half the angle; then `Wye`, `BRANCH1-POINT` as the right daughter |
| rejected, naming the component and the limit | crosses, `Y-PIECE-FITTING`, tangential set-ons (`TTSO`, `TTRF`: by the `Tee`'s offset range), a branch leaning upstream of the build (`tee_branch_angled`: build from the other end with `inlet=`), asymmetric or non-coplanar Y pieces, daughters of another size, and the junctions' own limits (a wye's shell thickness and angle, a tee's predicted quality) |
| joint | absorbed: the preceding straight run is extended over it, or else the following one starts at it; dropped at an open end next to a non-straight fitting; rejected between two non-straight fittings |

**Details**

- **Insulation** (`insulation=True`).  A component is insulated when it
  says `INSULATION ON` (absent counts as off); an `INSULATION-ON` /
  `-SINGLE` / `-OFF` word on an `END-POINT` or branch point overrides
  that end.  The shell is the pipeline's `INSULATION-THICKNESS`
  (coordinate units).  Where the insulation starts or stops, the change
  sits one cell inside the straight component next to it, the bare one
  when both are straight: a bare valve between insulated pipes gets
  insulation one cell in at each side.  A straight whose two ends differ
  switches at its middle.  Each switch is an `insulation_end` wall.
- **Insulated junctions.**  A junction with any insulated leg is
  insulated throughout: the `Tee` or `Wye` carries the shell, and a bare
  leg ends it one cell into its first straight.  The runs into the
  junction get the shell before it.  Rejected, naming the component or
  pipeline: a junction whose legs have two insulation thicknesses, a
  switch with no straight neighbour, a thickness change between two
  insulated components, an insulated pipeline without
  `INSULATION-THICKNESS`, and a spec that already has an `insulation`
  shell.
- **Equipment.**  An open end at an `END-CONNECTION-EQUIPMENT` (or
  column-1 `NOZZLE`) record is named `<equipment>_<nozzle>` and marked
  `equipment`.  The `CONNECTION-REFERENCE` is a nozzle `REFERENCE` from
  an `EQUIPMENT-REFERENCE` block, whose `CO-ORDS` must agree with the
  connection, or `<equipment>/<nozzle>`.  No equipment geometry is
  built.
- **Graph.**  Components join where their end points meet within `tol`,
  across pipelines and files (`END-CONNECTION-PIPELINE` is
  informational).  Joints are absorbed on the run they sit on.
- **Root.**  Every junction must be entered through its inlet (a tee's
  run end, a Y piece's stem).  The default root is the first open end in
  file order from which that holds, trying first the ends a `FLOW`
  attribute marks as upstream.  The root's `up` is rolled so the first
  junction's branch lands on a multiple of 90°.
- **Names.**  Fittings are labelled `<TYPE>_<n>` (`n` counts that PCF
  type in file order, e.g. `TEE_SET_ON_1`), or
  `<TYPE>_<COMPONENT-IDENTIFIER>`.  A split host keeps its label with
  `_1` / `_2`.  Open ends are named `<pipeline>_end<k>` (`k` in file
  order).  The same files give the same `to_dict()`.
- **Offsets.**  Lateral offsets within `tol` are accepted, a documented
  deviation: exporters offset components by up to the weld gap.
  `NetworkSpec.report` records the tolerance and where it came from
  (`tol_source`), the joints absorbed or dropped, and the largest
  lateral offset absorbed.

**Background:** tasks [0054](../tasks/0054-insulated-junctions-end-to-end.md), [0061](../tasks/0061-tee-offset-taps.md), [0062](../tasks/0062-straight-twist.md), [0103](../tasks/0103-network-angled-tees.md).

### NetworkSpec.to_assemblies

One `Assembly` per connected piece, for a file holding pipelines that
don't connect.

```python
NetworkSpec.to_assemblies(
    spec: PipeSpec | Callable[[Section], PipeSpec] | Callable[[float], PipeSpec], *,
    axial_cell: float | None = None,
    kinks: str = "error",
    tol: float | None = None,
    insulation: bool = False,
    insulation_n_radial: int = 2,
) -> dict[str, Assembly]
```

```python
pieces = line.to_assemblies(pipe)
```

**Parameters**

| Name | Type | Default | Meaning |
|---|---|---|---|
| `spec` | `PipeSpec \| Callable[[Section], PipeSpec] \| Callable[[float], PipeSpec]` | required | as for `to_assembly` |
| `axial_cell` | `float \| None` | `None` | as for `to_assembly` |
| `kinks` | `str` | `"error"` | as for `to_assembly` |
| `tol` | `float \| None` | `None` | as for `to_assembly` |
| `insulation` | `bool` | `False` | as for `to_assembly` |
| `insulation_n_radial` | `int` | `2` | as for `to_assembly` |

**Returns:** `{name: Assembly}` in file order, named after each piece's
first `PIPELINE-REFERENCE` (`piece<k>` without one).
`report["pieces"]` holds each piece's report.

**Raises:** unsupported components anywhere in the file (crosses,
angled inline components) raise before any piece is built.

**Details:** each piece is built as `to_assembly` builds a file, with its
own root; fittings keep their whole-file labels, and an equipment
connection goes to the piece it sits at.

### bathymetry.read_bathymetry

Projects a 2-D route onto a seabed surface (XYZ, GeoTIFF or NetCDF).

```python
bathymetry.read_bathymetry(
    surface_path: str | Path,
    route: str | Path | np.ndarray | Sequence[Vec3Like], *,
    burial_depth: float = 0.0,
    surface_format: str = "xyz",
    route_format: str | None = None,
    unit_scale: float = 1.0,
    max_segment_length: float | None = None,
) -> NetworkModel
```

A sloping seabed on a 10 m grid, and a route along it, buried 1 m:

```python
x, y = np.meshgrid(np.arange(0, 101, 10.0), np.arange(-20, 21, 10.0))
z = -50 + 0.02 * x
np.savetxt("seabed.xyz", np.column_stack([x.ravel(), y.ravel(), z.ravel()]))
route = ix.read_bathymetry("seabed.xyz", np.array([[0, 0], [100, 0]]),
                           burial_depth=1.0, max_segment_length=10)
buried = ix.build(route, PipeSpec(n_arc=8).core("fluid", radius=0.2, n_radial=4),
                  kinks="spline", axial_cell=0.5)
```

**Parameters**

| Name | Type | Default | Meaning |
|---|---|---|---|
| `surface_path` | `str \| Path` | required | the surface file |
| `route` | `str \| Path \| np.ndarray \| Sequence[Vec3Like]` | required | 2-D waypoints `[x, y]` in the surface's coordinates, or a route file |
| `burial_depth` | `float` | `0.0` | the centreline's depth below the interpolated surface (metres, positive downward); 0 for an exposed pipeline |
| `surface_format` | `str` | `"xyz"` | `"xyz"`, `"geotiff"` or `"netcdf"` |
| `route_format` | `str \| None` | `None` | `"csv"` or `"shp"`; `None`: from the extension |
| `unit_scale` | `float` | `1.0` | multiplies all coordinates |
| `max_segment_length` | `float \| None` | `None` | splits longer segments, for sparse waypoints |

**Returns:** a model holding one `Polyline` (`PIPE`; segments `PIPE_1`,
`PIPE_2`, …) with no sizes.  Build it with `kinks="spline"`.

**Details**

- GeoTIFF and NetCDF surfaces and shapefile / GeoPackage routes need the
  `bathymetry` extra (`pip install -e ".[bathymetry]"`: rasterio,
  xarray, fiona, shapely).
- A surface whose points are every x with every y (GeoTIFF without
  rotation, NetCDF, a gridded XYZ file) is interpolated bilinearly in
  each cell, the same on every platform.  Other points, scattered or a
  rotated grid, are interpolated linearly on a Delaunay triangulation:
  where four points are co-circular, the heights there can differ by
  platform.

### centrelines.read_centrelines

**Not promised for 1.0** (decision 0085): importable from
`hexmesh.interchange`, outside its `__all__` and `docs/api-1.0.json`.
Reads a centreline graph, nodes with radii joined by edges, and chooses
a tee or a wye at each junction.  The format and the rules are in
[Reading centreline graphs](../guide/centrelines.md).

```python
centrelines.read_centrelines(
    source: str | Path | JSONObject, *,
    units: str | None = None,
    split_junctions: bool = False,
    radius_tolerance: float = 0.05,
) -> NetworkModel
```

A wye's stem and two narrower daughters, in metres:

```python
graph = {"format": "hexmesh-centrelines", "version": 1, "unit": "m",
         "nodes": [{"id": "a", "position": [0, 0, 0], "radius": 1.0},
                   {"id": "w", "position": [0, 0, 6], "radius": 1.0},
                   {"id": "l", "position": [-4.6, 0, 12.6], "radius": 0.7},
                   {"id": "r", "position": [4.6, 0, 12.6], "radius": 0.7}],
         "edges": [{"nodes": ["a", "w"]}, {"nodes": ["w", "l"]}, {"nodes": ["w", "r"]}]}
model = ix.read_centrelines(graph)
assert model.report["centrelines"]["junctions"]["w"]["form"] == "wye"
fork = ix.build(model, lambda section: PipeSpec(n_arc=4).core(
    "fluid", radius=section.diameter / 2, n_radial=2), axial_cell=0.3, kinks="spline")
```

**Parameters**

| Name | Type | Default | Meaning |
|---|---|---|---|
| `source` | `str \| Path \| JSONObject` | required | a file, or the parsed JSON |
| `units` | `str \| None` | `None` | the length unit when the file has none (`"mm"`, …); a file's own must agree |
| `split_junctions` | `bool` | `False` | split a node of four or more legs into junctions of three |
| `radius_tolerance` | `float` | `0.05` | relative: radii closer than this are one size |

**Returns:** a `NetworkModel`; `model.report["centrelines"]` lists the
inlet, each junction's form and angle, the splits, the reducers and
the runs built at a mean radius.  `build` replaces the report, so read
it first.

**Raises:** `ReaderError` (`reader_format_invalid`) for the format;
`AssemblyError` for the graph, naming its nodes in `where["nodes"]`:
`network_loop`, `network_disconnected`, `cross_unsupported`,
`ypiece_asymmetric`, `angle_out_of_range`, `tee_branch_angled`,
`run_length_too_short` (an edge too short for its junctions).

### centrelines.write_centrelines

**Not promised for 1.0.**  An assembly's centreline graph, in the format
`read_centrelines` reads; written to *path* as JSON when given.

```python
centrelines.write_centrelines(
    asm,
    path: str | Path | None = None, *,
    unit: str = "m",
) -> JSONObject
```

| Name | Type | Default | Meaning |
|---|---|---|---|
| `asm` | | required | the assembly |
| `path` | `str \| Path \| None` | `None` | the file to write |
| `unit` | `str` | `"m"` | the unit of the file's numbers |

**Returns:** the graph.  Reading it back and building gives an assembly
whose own graph reads back to the same one: the round trip is stable,
not exact.  A non-circular section, a `Transition`, `Switch` or
`Closure`, an offset tee or a profiled reducer can't be written
(`reader_format_invalid`).

## Network interchange (`hexmesh.interchange`)

Importers → a format-neutral network model → one builder.  The builder
never looks at the source format; what a format says reaches it as model
content (stated bend angles, `reject` reasons, flow directions,
equipment tags) and through the importer's message formatter.
`read_pcf(...).to_model()` and `read_bathymetry(...)` give models; a
model can also be written by hand.

The part classes share names with the assembly's fittings
(`interchange.Straight` is a part, `assembly.Straight` a fitting): use
them through the module, `from hexmesh import interchange as ix`.

```python
hand = ix.NetworkModel()
hand.networks["L-1"] = ix.Network("L-1")
a = hand.add_part(ix.Straight, [(0, 0, 0), (1, 0, 0)], system="L-1")
hand.ports[a.ports[0]].section = ix.Section(nominal=0.1)
hand.add_part(ix.Bend, [(1, 0, 0), (1.3, 0.3, 0)], corner=(1.3, 0, 0), system="L-1")
hand.add_part(ix.Straight, [(1.3, 0.3, 0), (1.3, 1, 0)], system="L-1")
asm = ix.build(hand, pipe)            # or hand.to_assembly(pipe)
```

**Background:** decision [0032](../decisions/0032-network-interchange.md).

### The model (`hexmesh.interchange.model`)

| Class | Fields |
|---|---|
| `NetworkModel` | `ports` (id → `Port`), `parts` (id → `Part`, in order), `connections`, `networks` (name → `Network`), `report`, `cuts`, `log`; `snap_tolerance` (metres; ends closer are one point when built; default `TOL_FLOOR`, 0.11") and `snap_source` (the reader that set it: `"pcf"`, `"bathymetry"`, or `"default"`); `add_port(position, **kw)`, `add_part(cls, positions_or_ports, **kw)`, `to_assembly`, `to_assemblies`; the operations below |
| `Port` | `id`, `position`, `direction`, `flow` ("in" / "out" / None), `section`, `insulation` ("on" / "off" / None: the part's), `equipment` (`{"tag", "nozzle"}`), `provenance`, `tag` (the open end's name at a cut or a selection's boundary) |
| `Part` | `id`, `ports` (ids, in order), `name` (the fitting's label; default `<TYPE>_<id>`), `type`, `system` (its network), `insulation`, `attributes`, `provenance`, `reject` (why it can't be built) |
| `Straight`, `InlineEquipment` | two ports; meshed as a straight |
| `Bend` | two ports; `corner` (where the tangent legs meet), `stated_angle` (°), `stated_radius` (m), `stated_names` (how messages name them) |
| `Reducer` (`eccentric`), `Transition` | two ports, sizes from their sections |
| `Junction` | `form`: "tee" (run in, run out, branch), "tap" (point on the host straight, branch), "wye" (stem, right daughter, left daughter), "cross" (rejected); `centre`; `offset` (a tangential or off-centre tap: rejected) |
| `Joint` | two ports; absorbed into the adjacent straight run |
| `Terminal` | one port: names the open end there and marks it as equipment; `check_point` must agree with it |
| `Polyline` | ports in order: straights, or a spline with `kinks="spline"` |
| `Connection` | `a`, `b` (port ids), `origin` ("declared" / "inferred"), `distance`, `provenance` (the declaring record).  Recorded; the builder still joins parts by position within the tolerance |
| `Cut` | `a`, `b` (port ids): ports that meet but are not connected |
| `Selection` | a `frozenset` of part ids, with `how` (the arguments that made it) |
| `Network` | `name`, `parts`, `kind` ("pipeline", "system": for messages), `insulation_thickness`, `attributes` |
| `Section` | `shape` ("circle" / "rect"), `nominal`, `diameter`, `width`, `height`; `bore` = `nominal` |
| `Provenance` | `source`, `format`, `record`, `record_id`, `line`, `guid`, `attributes` |

**Messages.**  `register_formatter(format, fn)`: messages name a part
whose provenance has that format as `fn(part, at, name)`;
`describe(part, at=None, name=None)` applies it (default `part <id>
(<TYPE> <name> at <point>)`).  The PCF reader's formatter adds the file
name and the line of the record's keyword: `component 1 (ELBOW ELBOW_1
at [1. 0. 0.], plant.pcf:7)`.

**Background:** task [0096](../tasks/0096-pcf-line-numbers.md).

### Operations: select, cut, join, merge

Networks can be broken and rebuilt without re-importing.  Ports
*connect* where they meet within the builder's tolerance (as `build`
joins them), unless a `Cut` separates them.

Cut the line at the valve's outlet, build the two sides, then join them
again:

```python
m.cut_at("p3", names=("valve_out", "line_in"))
up = ix.build(m, pipe, selection=m.select(from_port="p0"))
down = ix.build(m, pipe, selection=m.select(from_port="p4"))
m.join("p3", "p4")                 # ix.build(m, pipe) is the original line again
```

| Method | Does | Logged |
|---|---|---|
| `select(parts=None, *, network=None, from_port=None, up_to=())` | one of: part ids; a network's parts; or the parts reachable from a port (its own part first, never back through it).  `up_to`: ports not crossed, and parts included but not crossed.  Terminals at the parts come along.  Returns a `Selection` for `build` | no |
| `cut(connection)` | disconnect two connected ports (a `Connection`, or a pair of ids); returns the `Cut` | yes |
| `cut_at(port, names=None)` | disconnect *port* from every port it meets; `names`: tags for (*port*, the other), with one other only | yes |
| `join(port_a, port_b, *, tol=None)` | connect two open ports: within *tol* (default the builder's), facing each other within `JOIN_ANGLE_TOL` (1°), same section; undoes a cut between them; returns the declared `Connection` | yes |
| `NetworkModel.merge(a, b, *, prefix=None, infer=False, tol=None)` | a new model, *a* ∪ *b*; shared ids are an error unless `prefix` renames *b*'s; networks of one name unite; the snap tolerance is the larger of the two, with a `snap_tolerance_mismatch` warning when they differ (both, and the one kept, in `report["merge"]["snap_tolerance"]`); `infer`: an inferred `Connection` between each pair of *a*'s and *b*'s open ports that meet | yes (*a*'s log, then a `merge` entry holding *b*'s) |
| `replay(source)` | apply the log (after its import entry) to *source*, a fresh import, in place; a `merge` re-reads its other model through `IMPORTERS` | — |
| `undo()` | revert the last logged operation (replays the rest on the state before the first) | — |

**Raises** (`AssemblyError`, with the ids, and for `join` the numbers)

| Code | When |
|---|---|
| `join_gap` | the ports are farther apart than *tol* (the distance) |
| `join_direction` | they don't face each other (the angle) |
| `join_section` | their sections differ |
| `join_port_not_open` | a port isn't open |
| `model_cut_bypassed` | at build: a cut that other ports at the same point bypass (a zero-length weld); `cut_at` separates them all |

**Details**

- **The log.**  `model.log` is a list of `{op, args, time, version}`.
  `args` names ports and parts by id.  The importer writes the first
  entry: `{"op": "import", "args": {"importer": "pcf", "source": [...],
  "options": {...}}}`.  `read_bathymetry` writes one too, but registers
  no re-reader.
- **Names.**  At a cut, or where a part outside the selection meets the
  ones built, an open end is named by its port's `tag`, or
  `<network>_<port id>`.  It isn't counted in the `<network>_end<k>`
  numbering.

**Background:** task [0066](../tasks/0066-network-model-operations.md).

### build

Builds an `Assembly` from any model.

```python
build(
    model: NetworkModel,
    spec: PipeSpec | Callable[[Section], PipeSpec] | Callable[[float], PipeSpec], *,
    selection: Iterable[str] | None = None,
    axial_cell: float | None = None,
    kinks: str = "error",
    tol: float | None = None,
    inlet: str | Vec3Like | None = None,
    insulation: bool = False,
    insulation_n_radial: int = 2,
) -> Assembly
```

```python
whole = ix.build(m, pipe)
```

**Parameters**

| Name | Type | Default | Meaning |
|---|---|---|---|
| `model` | `NetworkModel` | required | the model |
| `spec` | `PipeSpec \| Callable[[Section], PipeSpec] \| Callable[[float], PipeSpec]` | required | a `PipeSpec`, or a callable.  A callable whose first parameter is named `section` or annotated `Section` gets the port's `Section`; any other gets its nominal size in metres (`spec(bore)`, 0 if unknown) |
| `selection` | `Iterable[str] \| None` | `None` | the part ids to build, e.g. a `Selection`; `None`: all |
| `axial_cell` | `float \| None` | `None` | as for `to_assembly` |
| `kinks` | `str` | `"error"` | as for `to_assembly` |
| `tol` | `float \| None` | `None` | as for `to_assembly` |
| `inlet` | `str \| Vec3Like \| None` | `None` | as for `to_assembly` |
| `insulation` | `bool` | `False` | as for `to_assembly` |
| `insulation_n_radial` | `int` | `2` | as for `to_assembly` |

**Returns:** the `Assembly`.  `model.report` gets the tolerance
(`tolerance`) and where it came from (`tol_source`: `"given"`,
`"relative"`, `"reader <name>"` or `"default"`), the joints absorbed or
dropped, the largest lateral offset, and `selection` (the parts built,
and how they were chosen).  The `Assembly` itself doesn't record them,
so a selected build's `to_dict()` is unchanged by how it was chosen.

**Details:** what `NetworkSpec.to_assembly` documents, for any model.
The parts are joined into a graph where their ports meet within `tol`,
which must be one tree; the root is the first open end (ports with
`flow="in"` first) that enters every junction through its inlet; each
part is placed from the previous outlet and checked against its ports.
Open ends are named `<network>_end<k>`, or by a `Terminal`.  Insulation
comes from the parts' and ports' status and the network's thickness.

### build_pieces

`build` per connected piece.

```python
build_pieces(
    model: NetworkModel,
    spec: PipeSpec | Callable[[Section], PipeSpec] | Callable[[float], PipeSpec], *,
    axial_cell: float | None = None,
    kinks: str = "error",
    tol: float | None = None,
    insulation: bool = False,
    insulation_n_radial: int = 2,
) -> dict[str, Assembly]
```

```python
pieces = ix.build_pieces(m, pipe)
```

**Parameters**

| Name | Type | Default | Meaning |
|---|---|---|---|
| `model` | `NetworkModel` | required | the model |
| `spec` | `PipeSpec \| Callable[[Section], PipeSpec] \| Callable[[float], PipeSpec]` | required | as for `build` |
| `axial_cell` | `float \| None` | `None` | as for `to_assembly` |
| `kinks` | `str` | `"error"` | as for `to_assembly` |
| `tol` | `float \| None` | `None` | as for `to_assembly` |
| `insulation` | `bool` | `False` | as for `to_assembly` |
| `insulation_n_radial` | `int` | `2` | as for `to_assembly` |

**Returns:** `{name: Assembly}`, each named after its first network
(`piece<k>` without one), as `NetworkSpec.to_assemblies`.

### Other names

| Name | Is |
|---|---|
| `PART_TYPES` | the model's part classes, in order: `Straight`, `InlineEquipment`, `Bend`, `Reducer`, `Transition`, `Junction`, `Joint`, `Terminal`, `Polyline` |
| `FORMATTERS` | the `describe` formatters by format name, filled by `register_formatter` (`pcf` once the importers load) |
