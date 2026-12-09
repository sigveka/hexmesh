# hexmesh API reference

Everything here is importable from the package root (`from hexmesh import …`)
unless a module is named. Lengths are in metres and angles in degrees, unless
stated otherwise.  For other length units, multiply by a constant from
[`hexmesh.units`](docs/api/network.md#length-units-hexmeshunits).

**Types.**  hexmesh ships type information (`py.typed`), and each entry
shows its signature as the code declares it: every parameter's type and
default, generated from the code (`tools/api_headings.py`).
Run `mypy` or Pyright on a script to catch a wrong argument before a long
meshing run.  The shared aliases are in
[`hexmesh.types`](docs/api/network.md#types-hexmeshtypes).

**The main classes**, and how a network goes from a cross-section to a
mesh:

```mermaid
flowchart LR
  accTitle: The main classes and how they meet
  accDescr: A PipeSpec describes the cross-section. Assembly(spec) starts a network at its inlet Interface. add(fitting) attaches a Fitting, such as a Straight, Bend or Tee, and returns the next Interface, or a Tee's two; add(interface, fitting) continues from one. In a Session, write and write_openfoam give a .msh file; to_mesh gives a Mesh value. check_quality, on either, gives a QualityReport.
  spec[PipeSpec] -->|"Assembly(spec)"| asm[Assembly]
  asm -->|"add(fitting)"| fit[Fitting: Straight, Bend, Tee …]
  fit -->|returns| iface[Interface]
  iface -->|"add(interface, fitting)"| fit
  asm -->|"write, write_openfoam (in a Session)"| msh[.msh file]
  asm -->|to_mesh| mesh[Mesh]
  asm -->|check_quality| q[QualityReport]
  mesh -->|check_quality| q
```

## The pages

| Page | What it covers |
|---|---|
| [Building a network](docs/api/network.md) | `Session`, `Assembly`, `Interface`, `Frame`, equipment; units and types |
| [Cross-sections](docs/api/cross-sections.md) | `PipeSpec` and the shapes |
| [Fittings](docs/api/fittings.md) | `Straight`, the bends, `Reducer`, `Transition`, `Switch`, `SplinePipe`, `Tee`, `Wye`, `Closure` |
| [Meshing and quality](docs/api/meshing.md) | `check_quality`, corrections, notices, the `.msh` recipe, boundary roles, physical groups |
| [Readers and interchange](docs/api/interchange.md) | PCF and bathymetry readers, the network model and `build` |
| [Studies](docs/api/study-runner.md) | `hexmesh.study` |
| [Errors and codes](docs/api/errors.md) | the error classes and every code |
| [Agent and CLI](docs/api/agent.md) | limits, `describe`, `preview`, advice, the `hexmesh` command, the manifest |

## Every public name

<a id="assembly"></a> <a id="assemblycheck_quality"></a> <a id="assemblycheck_qualityquality_name-str--minsicn--threshold-float--none--none-by-str--material---qualityreport"></a> <a id="assemblyerror"></a> <a id="assemblyfrom_nozzle"></a> <a id="assemblyfrom_nozzledrum-drum-nozzle-str--axial_cell-float--none--none---assembly"></a> <a id="assemblyspec-pipespec--position-vec3like--none--none-direction-vec3like--none--none-up-vec3like--none--none-inlet_name-str--inlet-axial_cell-float--none--none"></a> <a id="assemblyto_mesh"></a> <a id="assemblyto_mesh-dim-int--3-order-int--1-incomplete-bool--false---mesh"></a> <a id="bathymetryread_bathymetry"></a> <a id="bathymetryread_bathymetrysurface_path-str--path-route-str--path--npndarray--sequencevec3like--burial_depth-float--00-surface_format-str--xyz-route_format-str--none--none-unit_scale-float--10-max_segment_length-float--none--none---networkmodel"></a> <a id="bend"></a> <a id="bendradius-float-angle-float--n_layers-int--none--none-roll-float--00-axial_grading-float--10-stack_changes-sequencetupleint-pipespec---toward-vec3like--none--none"></a> <a id="build"></a> <a id="build_pieces"></a> <a id="build_piecesmodel-networkmodel-spec-pipespec--callablesection-pipespec--callablefloat-pipespec--axial_cell-float--none--none-kinks-str--error-tol-float--none--none-insulation-bool--false-insulation_n_radial-int--2---dictstr-assembly"></a> <a id="buildmodel-networkmodel-spec-pipespec--callablesection-pipespec--callablefloat-pipespec--selection-iterablestr--none--none-axial_cell-float--none--none-kinks-str--error-tol-float--none--none-inlet-str--vec3like--none--none-insulation-bool--false-insulation_n_radial-int--2---assembly"></a> <a id="closure"></a> <a id="closure-n_layers-int--none--none-tension-float--10-axial_grading-float--10"></a> <a id="corename--half_w-half_h-first_cellnone-radial_gradingnone--rectangular-duct"></a> <a id="corename--half_w-half_h-layouth-first_cellnone-radial_gradingnone-wall_bumpnone--h-duct"></a> <a id="corename--half_w-half_h-n_radial-radial_grading10-layoutoh--o-h-duct"></a> <a id="corename--radius-n_radial-radial_grading10-first_cellnone"></a> <a id="cross-section-specification"></a> <a id="describe-and-preview-hexmeshagent"></a> <a id="drum"></a> <a id="drumname-str--diameter-float-length-float-position-vec3like--000-axis-vec3like--100-up-vec3like--001-head-str--ellipsoidal_2_1-crown_radius-float--none--none-knuckle_radius-float--none--none-nozzles-sequencenozzle--"></a> <a id="elbow"></a> <a id="elbowangle-float--900-schedule-str--long--n_layers-int--none--8-roll-float--00-axial_grading-float--10-toward-vec3like--none--none"></a> <a id="equipment-hexmeshassemblyequipment"></a> <a id="errors-hexmesherrors"></a> <a id="fittings"></a> <a id="frame"></a> <a id="frameposition-npndarray-normal-npndarray-up-npndarray"></a> <a id="hexvolumequality-hex_all_metrics"></a> <a id="interface"></a> <a id="length-units-hexmeshunits"></a> <a id="manifest-hexmeshagentmanifest-hexmesh-manifest"></a> <a id="mesh"></a> <a id="meshing-without-a-session-assemblyto_mesh-and-mesh"></a> <a id="miterbend"></a> <a id="miterbendradius-float-angle-float--n_cuts-int--1-n_layers-int--none--2-roll-float--00-toward-vec3like--none--none"></a> <a id="network-interchange-hexmeshinterchange"></a> <a id="networkspecto_assemblies"></a> <a id="networkspecto_assembliesspec-pipespec--callablesection-pipespec--callablefloat-pipespec--axial_cell-float--none--none-kinks-str--error-tol-float--none--none-insulation-bool--false-insulation_n_radial-int--2---dictstr-assembly"></a> <a id="networkspecto_assembly"></a> <a id="networkspecto_assemblyspec-pipespec--callablesection-pipespec--callablefloat-pipespec--axial_cell-float--none--none-kinks-str--error-tol-float--none--none-inlet-str--vec3like--none--none-insulation-bool--false-insulation_n_radial-int--2---assembly"></a> <a id="networkspecto_model"></a> <a id="networkspecto_model---networkmodel"></a> <a id="notices-assemblynotices"></a> <a id="nozzle"></a> <a id="nozzlename-str--spec-pipespec-location-onshell--onhead"></a> <a id="openfoam-boundary-roles-hexmeshiowritersopenfoam_boundary"></a> <a id="operations-select-cut-join-merge-task-0066"></a> <a id="pcfread_pcf"></a> <a id="pcfread_pcfpath-str--ospathlikestr--liststr--ospathlikestr--tuplestr--ospathlikestr---unit_scale-float--none--none-ignore_types-setstr--none--none-joint_max-float--16e-3-snap_tolerance-float--011--inch---networkspec"></a> <a id="per-arc-counts-circleshaperadius-arcs"></a> <a id="physical-groups"></a> <a id="pipespec"></a> <a id="pipespec-n_arc-int--none--none-n_width-int--none--none-n_height-int--none--none-arc_bump-float--10-rot-float--00-n_outer-int--4"></a> <a id="quality"></a> <a id="qualityreport"></a> <a id="readers-hexmeshinterchangeimporters"></a> <a id="reducer"></a> <a id="reduceroutlet-pipespec--length-float-n_layers-int--none--none-axial_grading-float--10-profile-profile--none--none-chord_tol-float--1e-3"></a> <a id="resolution-advice-hexmeshagentadvise-apply-and-the-hexmesh-cli"></a> <a id="schema-and-limits-hexmeshagent-hexmeshassemblylimits"></a> <a id="session"></a> <a id="sessionname-str--hexmesh-verbose-bool--false"></a> <a id="shellname--drnone-n_radial-radial_grading10-outernone-first_cellnone"></a> <a id="splinepipe"></a> <a id="splinepipe-points-sequencevec3like-n_layers-int--none--none-end_tangent-vec3like--none--none-axial_grading-float--10"></a> <a id="straight"></a> <a id="straightlength-float--n_layers-int--none--none-axial_grading-float--10-stack_changes-sequencetupleint-pipespec---twist-float--00"></a> <a id="study-runner-hexmeshstudy"></a> <a id="switch"></a> <a id="switch-length-float-n_layers-int--none--none-outlet-pipespec--none--none"></a> <a id="tee"></a> <a id="tee-run_length-float--none--none-branch_length-float--none--none-branch_radius-float--none--none-n_run-int--3-n_branch-int--3-n_turn-int--2-roll-float--00-toward-vec3like--none--none-angle-float--900-offset-float--00-branch-circleshape--rectshape--none--none-face-str--none--none-margin-float--none--none-dome-float--none--none-sheet-float--none--none-n_wall-int--none--none-n_radial-int--none--none-radial_grading-float--none--none-branch_first_cell-float--none--none-branch_radial_grading-float--none--none-branch_shells-none--none"></a> <a id="the-model-hexmeshinterchangemodel"></a> <a id="the-msh-recipe-block-hexmeshiowritersmsh_comments"></a> <a id="transition"></a> <a id="transitionoutlet-pipespec--length-float-n_layers-int--none--none-axial_grading-float--10"></a> <a id="types-hexmeshtypes"></a> <a id="what-hexmesh-changes-in-gmshs-mesh-assemblycorrections"></a> <a id="wye"></a> <a id="wye-angle-float-run_length-float-branch_length-float-n_run-int--none--none-n_branch-int--none--none-n_split-int--none--none-roll-float--00-toward-vec3like--none--none"></a>

<!-- api-index:start -->
| Name | Module | What it is | Page |
|---|---|---|---|
| `AdviceError` | `hexmesh.agent` | Inputs ``advise`` can't use, or a budget it can't meet | [errors](docs/api/errors.md#errors-hexmesherrors) |
| `advise` | `hexmesh.agent` | The resolution report for *x* (an ``Assembly`` or its ``to_dict()``) under *inputs* (module docstring) | [agent](docs/api/agent.md#resolution-advice-hexmeshagentadvise-apply-and-the-hexmesh-cli) |
| `apply` | `hexmesh.agent` | *description* (``Assembly.to_dict()``) with the resolution *table*'s density in every spec and its axial counts per fitting | [agent](docs/api/agent.md#resolution-advice-hexmeshagentadvise-apply-and-the-hexmesh-cli) |
| `Assembly` | `hexmesh`, `hexmesh.assembly` | Interface-first pipe network | [network](docs/api/network.md#assembly) |
| `AssemblyError` | `hexmesh`, `hexmesh.assembly` | Raised during validation; names the offending fitting or interface (and carries ``code``, ``where``, …: ``hexmesh.errors``) | [network](docs/api/network.md#assemblyerror) |
| `AssemblyTypeError` | `hexmesh.assembly` | An ``AssemblyError`` for an argument of the wrong kind: still a ``TypeError``, as it was before task 0094 | [errors](docs/api/errors.md#errors-hexmesherrors) |
| `Bend` | `hexmesh`, `hexmesh.assembly`, `hexmesh.interchange` | Circular-arc bend whose mesh nodes lie exactly on the true geometry | [fittings](docs/api/fittings.md#bend) |
| `BoundaryType` | `hexmesh.core` | — | [cross-sections](docs/api/cross-sections.md) |
| `build` | `hexmesh.interchange` | Build an ``hexmesh.assembly.Assembly`` from a network model | [interchange](docs/api/interchange.md#build) |
| `build_pieces` | `hexmesh.interchange` | One ``Assembly`` per connected piece of *model*: ``build`` with a selection per piece (same options; the root is chosen per piece) | [interchange](docs/api/interchange.md#build_pieces) |
| `BundleSpec` | `hexmesh.core` | Rectangular tiled array of identical pipe cells | [cross-sections](docs/api/cross-sections.md) |
| `canonical` | `hexmesh.study` | JSON-ready *obj* with floats in a canonical form: integral floats as ints (``90.0`` → ``90``), others by their shortest repr; NaN rejected | [study-runner](docs/api/study-runner.md) |
| `case_stage` | `hexmesh.study` | Make the OpenFOAM case of every meshed variant whose case is missing or out of date | [study-runner](docs/api/study-runner.md) |
| `check_mesh` | `hexmesh.study.openfoam` | Run ``checkMesh`` on *case* (or its *region*, after a split) and return ``mesh_ok`` (bool: "Mesh OK."), ``cells_foam`` (int), ``max_non_orthogonality`` (degrees), ``max_skewness`` and ``max_aspect_ratio`` (floats) | [study-runner](docs/api/study-runner.md#study-runner-hexmeshstudy) |
| `CircleShape` | `hexmesh`, `hexmesh.core` | Circular cross-section specification | [cross-sections](docs/api/cross-sections.md#per-arc-counts-circleshaperadius-arcs) |
| `Closure` | `hexmesh`, `hexmesh.assembly` | Smooth run between two *existing* interfaces — closes loops | [fittings](docs/api/fittings.md#closure) |
| `cm` | `hexmesh.units` | constant: `0.01` | [network](docs/api/network.md#length-units-hexmeshunits) |
| `CODES` | `hexmesh.errors` | mapping, 332 keys | [errors](docs/api/errors.md#errors-hexmesherrors) |
| `Connection` | `hexmesh.interchange` | Port ↔ port | [interchange](docs/api/interchange.md#operations-select-cut-join-merge-task-0066) |
| `convert` | `hexmesh.study.openfoam` | ``gmshToFoam`` *msh* into *case* (an existing directory with a ``system/``), then retype the patches from the mesh's role manifest, ``<msh>.roles.json`` (decision 0013) | [study-runner](docs/api/study-runner.md#study-runner-hexmeshstudy) |
| `CrossSection` | `hexmesh.core` | GMSH entity tags for one layer of a pipe cross-section, as every layout has them (task 0084): its patches, its outer corners and sides, its shape and plane | [cross-sections](docs/api/cross-sections.md) |
| `Cut` | `hexmesh.interchange` | Ports *a* and *b*, which meet, are not connected (task 0066): the builder leaves both as open ends | [interchange](docs/api/interchange.md#operations-select-cut-join-merge-task-0066) |
| `describe` | `hexmesh.agent`, `hexmesh.interchange` | A JSON-safe summary of *x*: an ``Assembly``, an ``Assembly.to_dict()`` description, or a ``NetworkModel`` | [agent](docs/api/agent.md#describe-and-preview-hexmeshagent) |
| `Drum` | `hexmesh`, `hexmesh.assembly` | Horizontal or vertical drum: a cylinder between two heads | [network](docs/api/network.md#drum) |
| `dumps` | `hexmesh.agent` | ``schema`` as deterministic JSON text (sorted keys) | [agent](docs/api/agent.md#schema-and-limits-hexmeshagent-hexmeshassemblylimits) |
| `Elbow` | `hexmesh`, `hexmesh.assembly` | Standard butt-weld elbow: a ``Bend`` whose radius follows the pipe | [fittings](docs/api/fittings.md#elbow) |
| `ELEMENT_TYPES` | `hexmesh`, `hexmesh.assembly` | mapping, 19 keys | [network](docs/api/network.md#mesh) |
| `EquipmentError` | `hexmesh`, `hexmesh.assembly` | Invalid equipment or nozzle; the message names the drum and nozzle | [network](docs/api/network.md#drum) |
| `export` | `hexmesh.study` | — | [study-runner](docs/api/study-runner.md#study-runner-hexmeshstudy) |
| `FillResult` | `hexmesh.assembly` | Entities created by one fitting fill | [network](docs/api/network.md) |
| `Fitting` | `hexmesh`, `hexmesh.assembly` | type alias | [network](docs/api/network.md#types-hexmeshtypes) |
| `foam` | `hexmesh.study.openfoam` | Run *cmd* (a shell command) in the existing directory *case* with the runner's OpenFOAM environment, and return its standard output | [study-runner](docs/api/study-runner.md#study-runner-hexmeshstudy) |
| `FORMATTERS` | `hexmesh.interchange` | mapping, 1 keys | [interchange](docs/api/interchange.md) |
| `Frame` | `hexmesh`, `hexmesh.assembly` | Absolute pose of an interface | [network](docs/api/network.md#frame) |
| `ft` | `hexmesh.units` | constant: `0.3048` | [network](docs/api/network.md#length-units-hexmeshunits) |
| `GmshUnavailable` | `hexmesh.errors` | gmsh could not be imported, so this call can't build or mesh: still an ``ImportError`` (task 0107) | [errors](docs/api/errors.md#errors-hexmesherrors) |
| `hex_all_metrics` | `hexmesh` | Return a dict of all Table-2 hex metrics for a single element | [meshing](docs/api/meshing.md#hexvolumequality-hex_all_metrics) |
| `HexmeshError` | `hexmesh`, `hexmesh.errors` | An error a user's input caused: the message, plus ``code``, ``where``, ``value``, ``limit`` and ``hint`` (module docstring) | [errors](docs/api/errors.md#errors-hexmesherrors) |
| `HexmeshNotice` | `hexmesh`, `hexmesh.errors` | A notice: a fact the user must be told that isn't a fault, so not a warning (decision 0046 rule 5: elements hexmesh writes) | [errors](docs/api/errors.md#errors-hexmesherrors) |
| `HexmeshWarning` | `hexmesh`, `hexmesh.errors` | A warning with the fields of ``HexmeshError`` | [errors](docs/api/errors.md#errors-hexmesherrors) |
| `HexVolumeQuality` | `hexmesh` | Aggregate quality statistics for one named physical volume | [meshing](docs/api/meshing.md#hexvolumequality-hex_all_metrics) |
| `inch` | `hexmesh.units` | constant: `0.0254` | [network](docs/api/network.md#length-units-hexmeshunits) |
| `InlineEquipment` | `hexmesh.interchange` | A valve, flange, instrument, …: meshed as a straight run | [interchange](docs/api/interchange.md#networkspecto_model) |
| `Interface` | `hexmesh`, `hexmesh.assembly` | Node of the assembly graph: a typed, posed, shared face | [network](docs/api/network.md#interface) |
| `InternalError` | `hexmesh.errors` | An internal invariant that failed: a bug in hexmesh, not the user's input (task 0106) | [errors](docs/api/errors.md#errors-hexmesherrors) |
| `Joint` | `hexmesh.interchange` | A weld, gasket, coupling or gap: absorbed into the adjacent run | [interchange](docs/api/interchange.md#networkspecto_model) |
| `jsonable` | `hexmesh.errors` | *x* as JSON-safe data: numbers, strings, lists and dicts (numpy scalars and arrays, tuples and sets converted; anything else as its ``repr``) | [errors](docs/api/errors.md) |
| `JSONObject` | `hexmesh.types` | type alias | [network](docs/api/network.md#types-hexmeshtypes) |
| `JSONValue` | `hexmesh.types` | type alias | [network](docs/api/network.md#types-hexmeshtypes) |
| `Junction` | `hexmesh.interchange` | Three or more legs meeting at ``centre`` | [interchange](docs/api/interchange.md#networkspecto_model) |
| `LayerSpec` | `hexmesh.core` | One shell layer in a pipe cross-section stack | [cross-sections](docs/api/cross-sections.md) |
| `load_study` | `hexmesh.study` | — | [study-runner](docs/api/study-runner.md#study-runner-hexmeshstudy) |
| `m` | `hexmesh.units` | constant: `1` | [network](docs/api/network.md#length-units-hexmeshunits) |
| `manifest` | `hexmesh.agent` | The manifest: what hexmesh does, how its commands chain, and what it accepts | [agent](docs/api/agent.md#manifest-hexmeshagentmanifest-hexmesh-manifest) |
| `MaterialGraph` | `hexmesh.core` | Directed graph of materials and their conformal interfaces | [cross-sections](docs/api/cross-sections.md) |
| `Mesh` | `hexmesh`, `hexmesh.assembly` | A meshed assembly, as a value (``Assembly.to_mesh()``) | [network](docs/api/network.md#mesh) |
| `mesh` | `hexmesh.study` | Mesh every "checked" row that isn't up to date; fills each row's mesh fields from its ``result.json`` | [study-runner](docs/api/study-runner.md#study-runner-hexmeshstudy) |
| `MiterBend` | `hexmesh`, `hexmesh.assembly` | Segmented (mitred) bend: straight pipe pieces joined at planar cuts | [fittings](docs/api/fittings.md#miterbend) |
| `mm` | `hexmesh.units` | constant: `0.001` | [network](docs/api/network.md#length-units-hexmeshunits) |
| `Network` | `hexmesh.interchange` | A named set of parts (a PCF pipeline, an IFC system) | [interchange](docs/api/interchange.md#the-model-hexmeshinterchangemodel) |
| `NetworkModel` | `hexmesh.interchange` | Ports, parts (in source order), connections and networks | [interchange](docs/api/interchange.md#pcfread_pcf) |
| `NetworkSpec` | `hexmesh.interchange`, `hexmesh.interchange.importers` | Declarative description of a pipe network parsed from an external file | [interchange](docs/api/interchange.md#pcfread_pcf) |
| `Nozzle` | `hexmesh`, `hexmesh.assembly` | A named nozzle with the cross-section of the pipe it connects to | [network](docs/api/network.md#nozzle) |
| `OnHead` | `hexmesh`, `hexmesh.assembly` | Nozzle on a head, parallel to the drum axis | [network](docs/api/network.md#nozzle) |
| `OnShell` | `hexmesh`, `hexmesh.assembly` | Radial nozzle on the cylindrical shell | [network](docs/api/network.md#nozzle) |
| `other_runs` | `hexmesh.study` | Command lines of pytest, OpenFOAM solver or mpirun processes that aren't this process, its ancestors or its children (CLAUDE.md: another session's runs on a shared machine) | [study-runner](docs/api/study-runner.md#study-runner-hexmeshstudy) |
| `Part` | `hexmesh.interchange` | A part of a network, referencing its ports (by id) in order | [interchange](docs/api/interchange.md#the-model-hexmeshinterchangemodel) |
| `PART_TYPES` | `hexmesh.interchange` | tuple: `Straight`, `InlineEquipment`, `Bend`, `Reducer`, `Transition`, `Junction`, `Joint`, `Terminal`, `Polyline` | [interchange](docs/api/interchange.md) |
| `PipeSpec` | `hexmesh`, `hexmesh.core` | Builder for a concentric-layer pipe cross-section | [cross-sections](docs/api/cross-sections.md#pipespec) |
| `Polyline` | `hexmesh.interchange` | A route through its ports in order (bathymetry routes, centrelines): built as straights between consecutive ports, joined by splines where they turn (``kinks="spline"``) | [interchange](docs/api/interchange.md#bathymetryread_bathymetry) |
| `Port` | `hexmesh.interchange` | A point where a part meets another, or an open end | [interchange](docs/api/interchange.md#the-model-hexmeshinterchangemodel) |
| `port_type` | `hexmesh.assembly` | Hashable type key of *spec* (rule A4) | [network](docs/api/network.md) |
| `preflight` | `hexmesh.study` | One row per variant: ``hash``, ``params``, ``status`` ("checked" or "preflight_failed"), ``cells``, ``topology``, ``warnings``, ``error``, ``preflight_time``, and ``network`` (the variant's ``to_dict``) | [study-runner](docs/api/study-runner.md) |
| `PreflightFailed` | `hexmesh.study` | Preflight found failing variants; nothing was meshed | [errors](docs/api/errors.md#errors-hexmesherrors) |
| `preview` | `hexmesh.agent` | Draw *x* (an ``Assembly``, its ``to_dict()`` description or a ``NetworkModel``) to the PNG *path*; returns the path | [agent](docs/api/agent.md#describe-and-preview-hexmeshagent) |
| `Profile` | `hexmesh`, `hexmesh.assembly` | A radius profile for ``Reducer(profile=…)`` (decision 0008, decision 0053): the radius ratio ``r(s) = R(s) / R_in`` along the sweep, ``s`` the arc-length fraction in [0, 1] | [fittings](docs/api/fittings.md#reducer) |
| `Provenance` | `hexmesh.interchange` | Where a port or part came from: the source file, its format, the record (type and id) and line, and a source GUID where one exists | [interchange](docs/api/interchange.md#the-model-hexmeshinterchangemodel) |
| `QualityReport` | `hexmesh` | Quality report for a meshed assembly | [meshing](docs/api/meshing.md#qualityreport) |
| `read_bathymetry` | `hexmesh.interchange`, `hexmesh.interchange.importers` | A network model of a pipeline route projected onto bathymetry | [interchange](docs/api/interchange.md#readers-hexmeshinterchangeimporters) |
| `read_pcf` | `hexmesh.interchange`, `hexmesh.interchange.importers` | Parse a PCF file, or several into one network, and return a NetworkSpec | [interchange](docs/api/interchange.md#readers-hexmeshinterchangeimporters) |
| `read_recipe` | `hexmesh.io` | The recipe in the file's hexmesh ``$Comments`` block, or None when there is no block or no recipe | [meshing](docs/api/meshing.md#the-msh-recipe-block-hexmeshiowritersmsh_comments) |
| `ReaderError` | `hexmesh.errors` | A file an ``interchange.importers`` reader can't read (its units, its format); ``where["source"]`` names the file | [errors](docs/api/errors.md#errors-hexmesherrors) |
| `ReaderFileNotFound` | `hexmesh.errors` | A reader's input file that does not exist: still a ``FileNotFoundError`` (task 0106) | [errors](docs/api/errors.md#errors-hexmesherrors) |
| `RectShape` | `hexmesh.core` | Rectangular cross-section specification | [cross-sections](docs/api/cross-sections.md#shellname--drnone-n_radial-radial_grading10-outernone-first_cellnone) |
| `Reducer` | `hexmesh`, `hexmesh.assembly`, `hexmesh.interchange` | Concentric reducer (or expander): a straight cone between two radii | [fittings](docs/api/fittings.md#reducer) |
| `RegionQuality` | `hexmesh` | Mesh quality statistics for one region: a material, or a fitting | [meshing](docs/api/meshing.md#qualityreport) |
| `register_formatter` | `hexmesh.interchange` | Name parts whose provenance has format *fmt* with ``fn(part, at, name)`` | [interchange](docs/api/interchange.md#the-model-hexmeshinterchangemodel) |
| `run` | `hexmesh.study` | Run the stages up to *stage* (default: the study's last); write the manifest; return the rows | [study-runner](docs/api/study-runner.md#study-runner-hexmeshstudy) |
| `run_stage` | `hexmesh.study` | Run the command in every ready case whose run is missing or out of date, then the post-processing function | [study-runner](docs/api/study-runner.md) |
| `schema` | `hexmesh.agent` | The JSON Schema (draft 2020-12) of an ``Assembly.to_dict()`` description at the current ``intent.VERSION`` | [agent](docs/api/agent.md#manifest-hexmeshagentmanifest-hexmesh-manifest) |
| `Section` | `hexmesh.interchange` | A cross-section: a circle (nominal size and/or actual diameter) or a rectangle (width × height), metres | [interchange](docs/api/interchange.md#build) |
| `Selection` | `hexmesh.interchange` | Part ids to build (``NetworkModel.select``; ``build`` takes it like any set of ids) | [interchange](docs/api/interchange.md#the-model-hexmeshinterchangemodel) |
| `Session` | `hexmesh` | Initialize GMSH, add a model, and finalize on exit | [network](docs/api/network.md#session) |
| `set_runner` | `hexmesh.study.openfoam` | Choose where OpenFOAM commands run, for this process: ``"native"``, ``"path"``, ``"docker:<image>"`` or ``"apptainer:<image>"`` (the module's *Runner*) | [study-runner](docs/api/study-runner.md#study-runner-hexmeshstudy) |
| `Shape` | `hexmesh.core` | What callers ask of any shape (module docstring, "The shape protocol") | [cross-sections](docs/api/cross-sections.md) |
| `SpecError` | `hexmesh.errors` | A cross-section (``core``, ``sections``) that can't be built | [errors](docs/api/errors.md#errors-hexmesherrors) |
| `SpecTypeError` | `hexmesh.errors` | A ``SpecError`` for a wrong combination of arguments: still a ``TypeError``, as it was before task 0094 | [errors](docs/api/errors.md#errors-hexmesherrors) |
| `SpecUsageError` | `hexmesh.errors` | A ``SpecError`` for ``PipeSpec`` methods called out of order (``core()`` twice, ``shell()`` first): still a ``RuntimeError``, as it was before task 0106 | [errors](docs/api/errors.md#errors-hexmesherrors) |
| `SplinePipe` | `hexmesh`, `hexmesh.assembly` | Pipe along a cubic spline through *points* (first point = inlet) | [fittings](docs/api/fittings.md#splinepipe) |
| `STAGES` | `hexmesh.study` | tuple: `preflight`, `mesh`, `case`, `run` | [study-runner](docs/api/study-runner.md) |
| `status` | `hexmesh.study` | — | [study-runner](docs/api/study-runner.md) |
| `Straight` | `hexmesh`, `hexmesh.assembly`, `hexmesh.interchange` | Straight pipe run between two parallel interfaces | [fittings](docs/api/fittings.md#straight) |
| `Study` | `hexmesh.study` | Study(path: 'Path', *, template: 'JSONObject', parameters: 'JSONObject' = <factory>, sampling: 'JSONObject \| None' = None, budget: 'JSONObject' = <factory>, output: 'Path' = PosixPath('study'), jobs: 'int' = 1, format: 'str' = 'msh', walls_by_fitting: 'bool' = False, case: 'JSONObject \| None' = None, run: 'JSONObject \| None' = None, raw: 'JSONObject' = <factory>) | [study-runner](docs/api/study-runner.md) |
| `StudyError` | `hexmesh.study` | A study file that can't be used, with what is wrong | [study-runner](docs/api/study-runner.md#study-runner-hexmeshstudy) |
| `Switch` | `hexmesh`, `hexmesh.assembly` | Change a rectangular duct between the O-H and H sections | [fittings](docs/api/fittings.md#switch) |
| `Tee` | `hexmesh`, `hexmesh.assembly` | Perpendicular side-branch tee | [fittings](docs/api/fittings.md#tee) |
| `TeeOutlets` | `hexmesh`, `hexmesh.assembly` | What ``Assembly.add`` returns for a ``Tee`` (decision 0053): unpacks as ``run, branch = asm.add(Tee(…))``, or reads by name | [network](docs/api/network.md#types-hexmeshtypes) |
| `Terminal` | `hexmesh.interchange` | An open end attached to equipment: one port, carrying the tag (``Port.equipment``), and the patch name in ``name`` | [interchange](docs/api/interchange.md#networkspecto_model) |
| `topology_key` | `hexmesh.study` | Hash over every interface's connectivity and every fitting's type, ports and counts, in creation order | [study-runner](docs/api/study-runner.md) |
| `Transition` | `hexmesh`, `hexmesh.assembly`, `hexmesh.interchange` | Straight transition that changes outline shapes: a circle to a rectangle, or a rectangle to another (decision 0009, option B; task 0029), in every layer of a stack (decision 0026, task 0046) | [fittings](docs/api/fittings.md#transition) |
| `um` | `hexmesh.units` | constant: `1e-06` | [network](docs/api/network.md#length-units-hexmeshunits) |
| `variant_hash` | `hexmesh.study` | A short stable name for a variant's resolved parameters | [study-runner](docs/api/study-runner.md) |
| `variants` | `hexmesh.study` | Every variant's resolved parameters: the fixed ones updated by each sample | [study-runner](docs/api/study-runner.md#study-runner-hexmeshstudy) |
| `Vec3` | `hexmesh.types` | type alias | [network](docs/api/network.md#types-hexmeshtypes) |
| `Vec3Like` | `hexmesh.types` | type alias | [network](docs/api/network.md#types-hexmeshtypes) |
| `would_invert` | `hexmesh.study.openfoam` | How many hexes of *msh* (MSH 2.2 ASCII, as ``write_openfoam`` writes) gmshToFoam's orientation test would turn inside out (``foam_would_invert``), counted in chunks | [study-runner](docs/api/study-runner.md#study-runner-hexmeshstudy) |
| `Wye` | `hexmesh`, `hexmesh.assembly` | Symmetric Y-junction: one inlet, two daughters with the inlet's spec | [fittings](docs/api/fittings.md#wye) |
| `WyeOutlets` | `hexmesh`, `hexmesh.assembly` | What ``Assembly.add`` returns for a ``Wye`` (decision 0053): unpacks as ``left, right = asm.add(Wye(…))``, or reads by name | [network](docs/api/network.md#assembly) |
<!-- api-index:end -->
