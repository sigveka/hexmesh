# Readers and interchange

## Readers (`hexmesh.interchange.importers`)

The importers live in `hexmesh.interchange.importers` (task 0066), and
`hexmesh.interchange` exports `read_pcf` and `read_bathymetry`.
`hexmesh.io.readers`, deprecated in 0.7, is removed (task 0150).

### pcf.read_pcf

```python
pcf.read_pcf(
    path: str | os.PathLike[str] | list[str | os.PathLike[str]] | tuple[str | os.PathLike[str], ...],
    *,
    unit_scale: float | None = None,
    ignore_types: set[str] | None = None,
    joint_max: float = 1.6e-3,
    snap_tolerance: float = 0.11 * inch,
) -> NetworkSpec
```

Parses an Isogen PCF file, following the *PCF Reference Guide*
(`docs/integrations/pcf.md`).  `path` may be a list of files, read into
one network: components in list order, each file with its own units.

- **Header and units.**  Header keywords go to `NetworkSpec.header`.
  - Coordinates scale from `UNITS-CO-ORDS` (`MM`, `MM-HUNDREDTHS`, `INCH`).
  - Bore scales from `UNITS-BORE` (`MM`, `INCH`, `INCH-SIXTEENTH`),
    independently of the coordinates.
  - `unit_scale` (metres per coordinate unit) overrides the header, with a
    warning if they disagree.
  - A file without `UNITS-CO-ORDS` is read as mm, with one warning.
- **Bore is the nominal size in metres** (4" → 0.1016), not an inside
  diameter.  Map it to a cross-section with `to_assembly(lambda bore: …)`.
- **Sections.**  `PIPELINE-REFERENCE` attributes go to
  `NetworkSpec.pipelines`; each component records its `pipeline`.
  `END-CONNECTION-*` and `EQUIPMENT-REFERENCE` blocks go to
  `NetworkSpec.connections`.  `MATERIALS` (the last section) is skipped.
- **Joints.**  `GAP`, and `WELD`, `COUPLING` or `GASKET` no longer than
  `joint_max` (just above the 1/16" weld gap), become `kind="joint"`.
  Longer ones are fittings.
- **Snap tolerance.**  `snap_tolerance` (metres, default 0.11", 2.79 mm):
  ends closer than this are one point when the network is built.  The
  model keeps it (`NetworkModel.snap_tolerance`, source `"pcf"`), and so
  does its import log entry, so `replay` and `undo` keep it.  Not a
  positive length: `ReaderError` (`size_not_positive`).  GUIDE, *How
  ends are connected: the snap tolerance*.
- **Insulation and equipment.**  `INSULATION` and keypoint
  `INSULATION-*` words are read per component (`insulation`,
  `end_insulation`, `branch_insulation`); `INSULATION-THICKNESS` per
  pipeline, in metres, goes to `NetworkSpec.insulation_thickness`.
  `EQUIPMENT-REFERENCE` blocks (also before the first pipeline) keep their
  repeated `NOZZLE` entries as a list under `"NOZZLES"`.
- **Junctions.**  `TEE` (`kind="tee"`; the branch may also be a third
  `END-POINT`), `TEE-SET-ON` / `TEE-STUB` / `OLET` (`"seton"`) and
  `Y-PIECE-FABRICATED` (`"ypiece"`) are read with `branch`, `branch2`,
  their bores and `skey`.  Crosses and `Y-PIECE-FITTING` are read as
  `"junction?"` and rejected by `to_assembly`.
- **Annotations.**  The guide's information items (`MESSAGE`,
  `MESSAGE-SQUARE` and the other boxes, `TEXT`, `REFERENCE-DIMENSION`,
  `TML`, `FLOW-ARROW`, `ISO-SPLIT-POINT`, `LOCATION-POINT`, `PIPE-BREAK`,
  `SPOOL-IDENTIFIER`, `SYSTEM-SPLIT`, the `END-POSITION-*` records, …;
  `pcf.ANNOTATION_TYPES`), a `WELD` given only by `CO-ORDS`, and the
  `ignore_types` (supports, bolts) have no geometry.  They are ignored
  without a warning and counted by type in `NetworkSpec.report["ignored"]`.
- **Unknown inline components** (a type the reader doesn't know, with two
  `END-POINT`s, e.g. `UNION`, `MISC-COMPONENT`): a straight fitting, or a
  reducer if the two sizes differ, with one warning per type.  If its legs
  turn at `CENTRE-POINT` by more than `pcf.INLINE_ANGLE_TOL` (1°), e.g.
  `VALVE-ANGLE`, it is read as `kind="angled"` and rejected by
  `to_assembly`, naming it and the angle.
- Other unsupported types are listed in `NetworkSpec.skipped`, with one
  warning each.

### NetworkSpec.to_model

```python
NetworkSpec.to_model() -> NetworkModel
```

The file as a network model (see [Network interchange](#network-interchange-hexmeshinterchange)):
one part per component (part id = component index; `Straight`,
`InlineEquipment`, `Bend` with `ANGLE` / `BEND-RADIUS` as stated values,
`Reducer`, `Joint`, `Junction` "tee" / "tap" / "wye" / "cross"), one
`Terminal` per equipment connection, pipelines as `Network`s
(`kind="pipeline"`, with their insulation thickness), `FLOW` as port flow,
keypoint insulation on the ports, and `END-CONNECTION-PIPELINE` points as
declared connections.  Messages name parts as `component <n> (<TYPE>
<label>[, SKEY …] at <point>)`.  A fresh model per call.

### NetworkSpec.to_assembly

```python
NetworkSpec.to_assembly(
    spec: PipeSpec | Callable[[Section], PipeSpec] | Callable[[float], PipeSpec],
    *,
    axial_cell: float | None = None,
    kinks: str = "error",
    tol: float | None = None,
    inlet: str | Vec3Like | None = None,
    insulation: bool = False,
    insulation_n_radial: int = 2,
) -> Assembly
```

`interchange.build(self.to_model(), spec, …)`; kept so no caller breaks.

**Mapping**

| PCF component | Fitting |
|---|---|
| pipe, flange, valve, cap | `Straight`, from the placed outlet to the component's end point |
| elbow, bend | `Bend`.  `CENTRE-POINT` is the corner where the tangent legs meet: θ = 180° − ∠(start − C, end − C), R = \|start − C\| / tan(θ/2).  Checked against `ANGLE` (hundredths of a degree) and `BEND-RADIUS` (`nD` × nominal size, or absolute) when present |
| concentric reducer | `Reducer` |
| eccentric reducer | rejected |
| `TEE` | `Tee`: run from the two `END-POINT`s, branch `CENTRE-POINT` → `BRANCH1-POINT`, its radius from the branch bore (`spec(bore)`, or the main radius × bore ratio).  A branch that leans is a lateral, `Tee(angle=…)` with the measured angle to the downstream run (task 0103); within 1° of square it is a plain 90° tee.  The range is DESIGN §7.1's: the `Tee`'s quality tiers reject an angle and ratio it can't mesh, at `validate()`, naming the smallest r/R that passes at that angle |
| `TEE-SET-ON`, `TEE-STUB`, `OLET` | the host `PIPE` through `CENTRE-POINT` is split: straight + `Tee` + straight.  The tee's run on each side of `CENTRE-POINT` is the `Tee`'s own default (`run_length=None`: r + T + R/2, or longer to reach `PREDICTED_SJ_WARN`; task 0054), from the spec's radii and shells, and for an angled set-on its acute lean (task 0103); a host too short for it is rejected, naming the length needed.  An offset set-on (`TOSO`, `TORF`) is `Tee(offset=…)` (task 0061): the straight leaving `BRANCH1-POINT` gives the branch axis, and the offset is `BRANCH1-POINT`'s distance from the plane of that axis and the host's; without that straight, or with a branch axis that misses `CENTRE-POINT` along the host, it is rejected (`seton_offset_branch`).  A tangential set-on (`TTSO`, `TTRF`) maps the same way and is the `Tee`'s rejection: its h = R − r is outside the offset range (`tee_offset_out_of_range`).  A junction whose branch is between the period's rolls from the one before twists the straight piece before it (`Straight(twist=…)`, task 0062) |
| `Y-PIECE-FABRICATED` | its stem `PIPE` (ending at `CENTRE-POINT`) is cut back by the `Wye`'s inlet run, r·(tan h + 0.6) with r the nominal radius, h half the angle; then `Wye`, `BRANCH1-POINT` as the right daughter |
| rejected, naming the component and the limit | crosses, `Y-PIECE-FITTING`, tangential set-ons (`TTSO`, `TTRF`: by the `Tee`'s offset range), a branch leaning upstream of the build (`tee_branch_angled`: build from the other end with `inlet=`), asymmetric or non-coplanar Y pieces, daughters of another size, and the junctions' own limits (a wye's shell thickness and angle, a tee's predicted quality) |
| joint | absorbed: the preceding straight run is extended over it, or else the following one starts at it; dropped at an open end next to a non-straight fitting; rejected between two non-straight fittings |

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

**Insulation** (`insulation=True`)

A component is insulated when it says `INSULATION ON` (absent counts as
off); an `INSULATION-ON` / `-SINGLE` / `-OFF` word on an `END-POINT` or
branch point overrides that end.  The shell is the pipeline's
`INSULATION-THICKNESS` (coordinate units).  Where the insulation starts or
stops, the change sits one cell inside the straight component next to it,
the bare one when both are straight: a bare valve between insulated pipes
gets insulation one cell in at each side.  A straight whose two ends
differ switches at its middle.  Each switch is an `insulation_end` wall.

A junction with any insulated leg is insulated throughout: the `Tee` or
`Wye` carries the shell (task 0054), and a bare leg ends it one cell into
its first straight.  The runs into the junction get the shell before it.
Rejected, naming the component or pipeline: a junction whose legs have
two insulation thicknesses, a switch with no straight neighbour, a
thickness change between two insulated components, an insulated pipeline
without `INSULATION-THICKNESS`, and a spec that already has an
`insulation` shell.

**Equipment**

An open end at an `END-CONNECTION-EQUIPMENT` (or column-1 `NOZZLE`)
record is named `<equipment>_<nozzle>` and marked `equipment`.  The
`CONNECTION-REFERENCE` is a nozzle `REFERENCE` from an
`EQUIPMENT-REFERENCE` block, whose `CO-ORDS` must agree with the
connection, or `<equipment>/<nozzle>`.  A connection with no open end
within `tol` raises `AssemblyError`.  No equipment geometry is built.

**Graph, root and names**

Components join where their end points meet within `tol`, across
pipelines and files (`END-CONNECTION-PIPELINE` is informational).  The
network must be one tree: three components at one point, a loop or a
disconnected part raises `AssemblyError` naming a component.  For a
disconnected file the error also lists its pieces (pipelines and
component ranges) and points to `to_assemblies`.  Joints are
absorbed on the run they sit on.

Every junction must be entered through its inlet (a tee's run end, a Y
piece's stem).  The default root is the first open end in file order from
which that holds, trying first the ends a `FLOW` attribute marks as
upstream; if none qualifies, the error names a junction.  The root's `up`
is rolled so the first junction's branch lands on a multiple of 90°.

Fittings are labelled `<TYPE>_<n>` (`n` counts that PCF type in file
order, e.g. `TEE_SET_ON_1`), or `<TYPE>_<COMPONENT-IDENTIFIER>`.  A split
host keeps its label with `_1` / `_2`.  Open ends are named
`<pipeline>_end<k>` (`k` in file order).  The same files give the same
`to_dict()`.

Every component is checked against its PCF end points (and branch points), and a mismatch raises
`AssemblyError` naming the component.  Lateral offsets within `tol` are
accepted, a documented deviation: exporters offset components by up to the
weld gap.  `NetworkSpec.report` records the tolerance and where it came
from (`tol_source`), the joints absorbed or dropped, and the largest
lateral offset absorbed.

### NetworkSpec.to_assemblies

```python
NetworkSpec.to_assemblies(
    spec: PipeSpec | Callable[[Section], PipeSpec] | Callable[[float], PipeSpec],
    *,
    axial_cell: float | None = None,
    kinks: str = "error",
    tol: float | None = None,
    insulation: bool = False,
    insulation_n_radial: int = 2,
) -> dict[str, Assembly]
```

One `Assembly` per connected piece, for a file holding pipelines that
don't connect.  The result is `{name: Assembly}` in file order, named
after each piece's first `PIPELINE-REFERENCE` (`piece<k>` without one).
Each piece is built as `to_assembly` builds a file, with its own root;
fittings keep their whole-file labels, and an equipment connection goes
to the piece it sits at.  `report["pieces"]` holds each piece's report.
Unsupported components anywhere in the file (crosses, angled inline
components) raise before any piece is built.

### bathymetry.read_bathymetry

```python
bathymetry.read_bathymetry(
    surface_path: str | Path,
    route: str | Path | np.ndarray | Sequence[Vec3Like],
    *,
    burial_depth: float = 0.0,
    surface_format: str = "xyz",
    route_format: str | None = None,
    unit_scale: float = 1.0,
    max_segment_length: float | None = None,
) -> NetworkModel
```

Projects a 2-D route onto a seabed surface (XYZ, GeoTIFF or NetCDF): a
model holding one `Polyline` (`PIPE`; segments `PIPE_1`, `PIPE_2`, …)
with no sizes. Build it with `to_assembly(spec, kinks="spline")`. GeoTIFF and NetCDF surfaces
and shapefile / GeoPackage routes need the `bathymetry` extra
(`pip install -e ".[bathymetry]"`: rasterio, xarray, fiona, shapely).
A surface whose points are every x with every y (GeoTIFF without
rotation, NetCDF, a gridded XYZ file) is interpolated bilinearly in
each cell, the same on every platform.  Other points, scattered or a
rotated grid, are interpolated linearly on a Delaunay triangulation:
where four points are co-circular, the heights there can differ by
platform.

## Network interchange (`hexmesh.interchange`)

Decision 0032: importers → a format-neutral **network model** → one
builder.  The builder never looks at the source format; what a format
says reaches it as model content (stated bend angles, `reject` reasons,
flow directions, equipment tags) and through the importer's message
formatter.  `read_pcf(...).to_model()` and `read_bathymetry(...)` give
models; a model can also be written by hand.

The part classes share names with the assembly's fittings
(`interchange.Straight` is a part, `assembly.Straight` a fitting): use
them through the module, `from hexmesh import interchange as ix`.

```python
from hexmesh import PipeSpec
from hexmesh import interchange as ix

pipe = PipeSpec(n_arc=8).core("fluid", radius=0.05, n_radial=4)
m = ix.NetworkModel()
m.networks["L-1"] = ix.Network("L-1")
a = m.add_part(ix.Straight, [(0, 0, 0), (1, 0, 0)], system="L-1")
m.ports[a.ports[0]].section = ix.Section(nominal=0.1)
m.add_part(ix.Bend, [(1, 0, 0), (1.3, 0.3, 0)], corner=(1.3, 0, 0), system="L-1")
m.add_part(ix.Straight, [(1.3, 0.3, 0), (1.3, 1, 0)], system="L-1")
asm = ix.build(m, pipe)            # or m.to_assembly(pipe)
```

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

`register_formatter(format, fn)`: messages name a part whose provenance
has that format as `fn(part, at, name)`; `describe(part, at=None,
name=None)` applies it (default `part <id> (<TYPE> <name> at <point>)`).
The PCF reader's formatter adds the file name and the line of the
record's keyword: `component 1 (ELBOW ELBOW_1 at [1. 0. 0.], plant.pcf:7)`
(task 0096).

### Operations: select, cut, join, merge (task 0066)

Networks can be broken and rebuilt without re-importing.  Ports
*connect* where they meet within the builder's tolerance (as `build`
joins them), unless a `Cut` separates them.

| Method | Does | Logged |
|---|---|---|
| `select(parts=None, *, network=None, from_port=None, up_to=())` | one of: part ids; a network's parts; or the parts reachable from a port (its own part first, never back through it).  `up_to`: ports not crossed, and parts included but not crossed.  Terminals at the parts come along.  Returns a `Selection` for `build` | no |
| `cut(connection)` | disconnect two connected ports (a `Connection`, or a pair of ids); returns the `Cut` | yes |
| `cut_at(port, names=None)` | disconnect *port* from every port it meets; `names`: tags for (*port*, the other), with one other only | yes |
| `join(port_a, port_b, *, tol=None)` | connect two open ports: within *tol* (default the builder's), facing each other within `JOIN_ANGLE_TOL` (1°), same section; undoes a cut between them; returns the declared `Connection` | yes |
| `NetworkModel.merge(a, b, *, prefix=None, infer=False, tol=None)` | a new model, *a* ∪ *b*; shared ids are an error unless `prefix` renames *b*'s; networks of one name unite; the snap tolerance is the larger of the two, with a `snap_tolerance_mismatch` warning when they differ (both, and the one kept, in `report["merge"]["snap_tolerance"]`); `infer`: an inferred `Connection` between each pair of *a*'s and *b*'s open ports that meet | yes (*a*'s log, then a `merge` entry holding *b*'s) |
| `replay(source)` | apply the log (after its import entry) to *source*, a fresh import, in place; a `merge` re-reads its other model through `IMPORTERS` | — |
| `undo()` | revert the last logged operation (replays the rest on the state before the first) | — |

```python
m = ix.read_pcf("line.pcf").to_model()
m.cut_at("p14", names=("valve_out", "pump_feed"))
a = ix.build(m, pipe, m.select(from_port="p0"))
b = ix.build(m, pipe, m.select(from_port="p15"))
m.join("p14", "p15")                 # ix.build(m, pipe) is the original line again
```

- **The log.**  `model.log` is a list of `{op, args, time, version}`.
  `args` names ports and parts by id.  The importer writes the first
  entry: `{"op": "import", "args": {"importer": "pcf", "source": [...],
  "options": {...}}}`.  `read_bathymetry` writes one too, but registers
  no re-reader.
- **Names.**  At a cut, or where a part outside the selection meets the
  ones built, an open end is named by its port's `tag`, or
  `<network>_<port id>`.  It isn't counted in the `<network>_end<k>`
  numbering.
- **Errors** (`AssemblyError`) carry the ids and, for `join`, the
  numbers: `join_gap` (the distance), `join_direction` (the angle),
  `join_section`, `join_port_not_open`.  A cut that other ports at the
  same point bypass (a zero-length weld) is `model_cut_bypassed` at
  build; `cut_at` separates them all.

### build

```python
build(
    model: NetworkModel,
    spec: PipeSpec | Callable[[Section], PipeSpec] | Callable[[float], PipeSpec],
    *,
    selection: Iterable[str] | None = None,
    axial_cell: float | None = None,
    kinks: str = "error",
    tol: float | None = None,
    inlet: str | Vec3Like | None = None,
    insulation: bool = False,
    insulation_n_radial: int = 2,
) -> Assembly
```

What `NetworkSpec.to_assembly` documents above, for any model: the parts
are joined into a graph where their ports meet within `tol`, which must be
one tree; the root is the first open end (ports with `flow="in"` first)
that enters every junction through its inlet; each part is placed from
the previous outlet and checked against its ports.  Open ends are named
`<network>_end<k>`, or by a `Terminal`.  Insulation comes from the parts'
and ports' status and the network's thickness.

- `spec`: a `PipeSpec`, or a callable.  A callable whose first parameter
  is named `section` or annotated `Section` gets the port's `Section`;
  any other gets its nominal size in metres (`spec(bore)`, 0 if unknown).
- `selection`: the part ids to build (default all), e.g. a `Selection`.
- `model.report`: the tolerance (`tolerance`) and where it came from
  (`tol_source`: `"given"`, `"relative"`, `"reader <name>"` or
  `"default"`), the joints absorbed or dropped, the largest lateral
  offset, and `selection` (the parts built, and how they
  were chosen).  The `Assembly` itself doesn't record them, so a
  selected build's `to_dict()` is unchanged by how it was chosen.

### build_pieces

```python
build_pieces(
    model: NetworkModel,
    spec: PipeSpec | Callable[[Section], PipeSpec] | Callable[[float], PipeSpec],
    *,
    axial_cell: float | None = None,
    kinks: str = "error",
    tol: float | None = None,
    insulation: bool = False,
    insulation_n_radial: int = 2,
) -> dict[str, Assembly]
```

`build` per connected piece, named after its first network (`piece<k>`
without one), as `NetworkSpec.to_assemblies` above.
