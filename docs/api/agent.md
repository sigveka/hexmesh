# Agent and CLI

## Schema and limits (`hexmesh.agent`, `hexmesh.assembly.limits`)

`hexmesh.agent.schema()` returns a JSON Schema (draft 2020-12) of the
saved description, `Assembly.to_dict()` (task 0095).
`hexmesh schema` prints it (in the CLI's envelope, under `result`), and
`hexmesh.agent.dumps()` returns the schema as text.  It is generated at call time from the registries,
never hand-edited, and deterministic (sorted keys):
- `$defs` has one entry per fitting type (`intent.FITTING_TYPES`), plus
  `PipeSpec`, `Core`, `Shell`, the shapes, `Drum`, `Nozzle`, the nozzle
  locations, `Edge` and `Assembly`;
- each field has its JSON type, `x-unit`, `description`, range
  (`minimum`, `exclusiveMinimum`, …, `enum`) and default;
- a field checked against a limit below names it in `x-limit`, and
  `x-limits` holds the whole table;
- `x-version` is the description's `intent.VERSION`.  Validate an older
  description after `intent.upgrade()`.

The schema checks shape and ranges only.  Rules across fields, such as a
bend's radius exceeding the pipe's outer radius, are in the descriptions.
`Assembly.validate()` is still the check that the assembly builds.

Units (`hexmesh.core.params.UNITS`):
- `length`: metres; hexmesh converts nothing (multiply by a
  `hexmesh.units` constant to give another unit);
- `deg`;
- `1`: a ratio or factor;
- `cells`: a cell or layer count;
- `direction`: a 3-vector that hexmesh normalises, so only its direction
  counts (`toward`, `end_tangent`, `Drum.axis`, `Drum.up`);
- `-`: not a quantity (a name, a choice, a spec, a shape).

Every range in the schema is one that the constructors or `validate()`
enforce.

Fields carry this metadata themselves: `dataclasses.field(metadata=…)`
through `hexmesh.core.params.param`, and the tables `PipeSpec.PARAMS`,
`CORE_PARAMS` and `SHELL_PARAMS` for the spec's methods.  These are
public, as is the registry the schema reads:
- `hexmesh.core.params`: `UNITS`, `RANGES`, `param()`, `describe()`;
- `hexmesh.core.shape.SHAPES`: the `to_dict()` type tag (`"circle"`,
  `"rect"`) → outline class.  `limits` adds
`t` (ring thicknesses), `R` (radii) and `layers`.

`limits.LIMITS` maps each name to `Limit(value, unit, kind, doc)`; every
name is also a module constant.  Errors name these entries in `limit`.
Kinds:
- `error`: past it, the input is rejected;
- `warn`: past it, `validate()` warns;
- `info`: a cap or a table hexmesh applies itself, rejecting nothing.

| name | value | unit | kind | doc |
|------|-------|------|------|-----|
| `RADIANS_WARNING_BELOW` | 6.28319 | `deg` | warn | a bend, elbow or wye angle below this is probably in radians |
| `TOWARD_MIN_ANGLE` | 1 | `deg` | error | smallest angle between toward= and the inlet axis |
| `JUNCTION_TOWARD_TOL` | 1 | `deg` | error | largest miss of a junction's toward= from its nearest allowed direction |
| `OUTLINE_MIN_GAP` | 0.001 | `1` | error | smallest gap between consecutive layer outlines, over the outer one's extent |
| `OUTLINE_NONORTH_WARN` | 70 | `deg` | warn | predicted or meshed non-orthogonality above this warns |
| `OUTLINE_NONORTH_MAX` | 80 | `deg` | error | predicted or meshed non-orthogonality above this is rejected |
| `PREDICTED_SJ_WARN` | 0.3 | `1` | warn | predicted or meshed min corner scaled Jacobian below this warns |
| `PREDICTED_SJ_MIN` | 0.1 | `1` | error | predicted or meshed min corner scaled Jacobian below this is rejected |
| `TEE_MAX_RATIO` | 0.95 | `1` | error | largest branch radius of a pipe tee, over the main radius |
| `TEE_MAX_OFFSET_RATIO` | 1 | `1` | error | largest offset of a pipe tee's branch axis, over the branch radius |
| `EQUAL_TEE_RTOL` | 1e-09 | `1` | info | relative tolerance within which a branch radius equals the main's (an equal tee) |
| `EQUAL_LATERAL_ANGLE_MIN` | 90 | `deg` | error | smallest angle of an equal tee (branch as wide as the main): square only |
| `EQUAL_TEE_N_ARC_CLEAN` | 48 | `1` | warn | largest n_arc at which an equal tee measured meshed SJ >= 0.3 |
| `DUCT_TAP_MAX_RATIO` | 0.93 | `1` | error | largest reach across of a duct tap, over the face's half-width |
| `DUCT_TAP_NARROW_ASPECT_WARN` | 3 | `1` | warn | a tap on the narrow face of a duct this deep (depth / width) or deeper warns |
| `SWITCH_MIN_LENGTH` | 1.25 | `t` | error | shortest Switch, in ring thicknesses |
| `SWITCH_MAX_SHEAR` | 0.4 | `1` | error | largest side-block shear of a switch to a graded H face (wall shift / length) |
| `SWITCH_MAX_CORE_SHEAR` | 1 | `1` | error | largest core-block shear of a switch to a graded H face (wall shift / core length) |
| `SWITCH_SHEAR_SJ` | `((0.1, 0.577), (0.2, 0.55), (0.3, 0.548), (0.35, 0.546), (0.4, 0.501))` | `1` | info | (wall shear, smallest meshed min corner SJ) of measured switches, for reports |
| `COSINE_S0_MIN` | -1 | `1` | error | smallest cosine-profile s0 (inclusive): a bulge to 3 R |
| `COSINE_S0_MAX` | 0.5 | `1` | error | largest cosine-profile s0 (exclusive): a throat of zero radius |
| `WYE_N_SPLIT_MAX` | 6 | `layers` | info | largest Wye.n_split that resolution or refined(k) chooses |
| `WYE_SHELL_TAN_FACTOR` | 0.65 | `1` | error | a wye's total shell thickness is at most this × R × tan(angle / 2) |
| `WYE_SHELL_MAX` | 0.55 | `R` | error | a wye's total shell thickness is at most this many core radii |
| `WYE_SHELL_MIN_ANGLE` | 40 | `deg` | error | narrowest wye with shells |
| `WALL_PROJECTION_WARN_MOVE` | 1 | `R` | warn | a wall projection moving a node further than this many local wall radii warns |
| `CORRECTION_MIN_MOVE` | 1e-09 | `R` | info | smallest move, in local wall radii, a correction record counts |
| `MIN_MITER_CUT` | 1 | `deg` | error | smallest turn of each MiterBend cut |
| `MAX_MITER_CUT` | 90 | `deg` | error | largest turn of each MiterBend cut |
| `MAX_CHORD_TURN` | 30 | `deg` | error | largest turn of one axial layer with straight axial edges (splines, closures) |
| `STRAIGHT_TWIST_WARN` | 15 | `deg` | warn | a twisted straight's roll per axial layer above this warns |
| `STRAIGHT_TWIST_MAX` | 30 | `deg` | error | largest roll of one axial layer of a twisted straight |
| `MAX_SLAB_TURN` | 180 | `deg` | error | a bend's axial layer turns less than this (exclusive) |
| `MAX_RESOLVED_LAYERS` | 100000 | `layers` | error | largest axial layer count n_layers=None resolution tries |
| `WYE_ANGLE_MIN` | 30 | `deg` | error | narrowest Wye |
| `WYE_ANGLE_MAX` | 120 | `deg` | error | widest Wye |
| `VENTURI_DIVERGENT_MIN` | 7 | `deg` | error | narrowest venturi divergent (ISO 5167-4) |
| `VENTURI_DIVERGENT_MAX` | 15 | `deg` | error | widest venturi divergent (ISO 5167-4) |
| `MAX_WALL_GROWTH` | 1.2 | `1` | info | largest growth ratio between neighbouring cells from the wall cell inward that the advisor plans [casey_and_wintergerste_2000] |
| `MAX_AXIAL_ASPECT_STRAIGHT` | 6 | `1` | info | the advisor's axial cell over core cell in straights: the calibrated runs had 5–7.5 (validation/poiseuille, rect_duct) |
| `MAX_AXIAL_ASPECT_FITTING` | 2 | `1` | info | the advisor's axial cell over core cell in bends, junctions and other fittings, where the flow develops (judgement; no validated case) |
| `MAX_AXIAL_ASPECT_BUDGET` | 12 | `1` | info | the straights' axial aspect the advisor relaxes to first when over the budget |

## Describe and preview (`hexmesh.agent`)

What a network is, before meshing and without a GMSH session (task
0097).  Both functions take an `Assembly`, its `to_dict()` description
(any version `intent.upgrade` reads), or a
`hexmesh.interchange.NetworkModel`.

`describe(x)` returns JSON-safe data, deterministic to the byte.  Floats
are rounded to 12 significant digits.

- **Assemblies** (`"kind": "assembly"`):
  - `fittings`: per fitting:
    - index, label, name and type, and how it was added (`kind`);
    - `inlet` and `outlets`: interface, position and direction;
    - `centreline_length`;
    - `section`: layout, and every layer's name and outline;
    - the exact `cells`.
  - `open_ends`: the patch name the build gives each end, its position,
    its `outward` direction, whether equipment ends it, and its section.
  - `junctions`: the centre, each branch's direction and `deflection`
    from the inlet direction, and the `angles` between the branches.
  - `totals`: the bounding box of the centrelines, the centreline length
    per section, and the total cells.  The total equals
    `Assembly.cell_count()`.
  - `warnings` (code and message) and `error` (`HexmeshError.to_dict()`)
    from `validate()`.  A failing assembly is described, not raised.
  - `units`: `{"length": "m", "angle": "deg"}`.
- **Network models** (`"kind": "network_model"`): `parts`, `ports`,
  `connections` (`inferred` or declared), `networks`, and `rejected`.
  `rejected` lists the parts the builder refuses: `Part.reject`, with the
  record and source line.  Lengths are in metres.

```python
>>> from hexmesh.agent import describe
>>> d = describe(wye_example)            # hexmesh/examples/fittings/wye.py
>>> d["junctions"][0]["angles"]
[{'ports': [1, 2], 'angle': 60.0}]
>>> d["totals"]
{'bounding_box': {'min': [0.0, -0.45, 0.0], 'max': [1.47942286341, 0.45, 0.0]},
 'centreline_length': [{'section': 'fluid circle r=0.1', 'length': 2.5}],
 'cells': 5724, 'fittings': 4, 'open_ends': 3}
>>> d["open_ends"][0]["name"], d["open_ends"][0]["outward"]
('inlet', [-1.0, 0.0, 0.0])
```

`preview(x, path)` writes a PNG and returns its path.  It shows:
- the centrelines;
- each interface's outer outline;
- labels at the fittings and at the open ends, which are red and named
  by their patch;
- four views: top (x, y), front (x, z), side (y, z) and isometric.

It needs matplotlib, from the `preview` extra (`pip install
'hexmesh[preview]'`).  The figure size and DPI are fixed, and the PNG
has no timestamp or software tag, so the same input gives the same
bytes.  The examples each take under 1 s.

![preview of a PCF tee](../agent/preview_pcf_tee.png)

More references: `docs/agent/preview_hvac_branched.png` and
`docs/agent/preview_bifurcation_tree.png`.

## Resolution advice (`hexmesh.agent.advise`, `apply`) and the `hexmesh` CLI

Task 0098, decision 0040.  `advise(x, inputs)` chooses the counts:
- `n_arc`, `n_radial`, or `n_width` / `n_height`;
- the wall grading;
- every fitting's axial counts.

It takes an `Assembly` or its `to_dict()`, and returns a JSON-safe
report.  `apply(description, table)` writes the report's `table` into
the description; build it with `Assembly.from_dict`.  No GMSH is needed.

```python
>>> from hexmesh.agent import advise, apply
>>> r = advise(asm, {"fluid": "water", "flow": {"velocity": 0.005}})   # a 20 mm pipe
>>> r["density"]
{'n_arc': 12, 'n_radial': 6, 'n_width': None, 'n_height': None, 'radial_grading': 1.0, 'wall_bump': None}
>>> built = Assembly.from_dict(apply(asm.to_dict(), r["table"]))
>>> built.cell_count() == r["totals"]["cells"]
True
```

**Inputs** (SI units, except lengths):

| key | value | default |
|-----|-------|---------|
| `length_unit` | the geometry's unit, `"m"` or `"mm"`.  hexmesh doesn't convert, and Re and y⁺ need metres; a diameter above 5 read as metres is noted (`advice_length_unit_suspect`) | `"m"` |
| `fluid` | `"water"` or `"air"` at 20 °C [white_2011], or `{"density": kg/m³, "viscosity": Pa·s}` (dynamic) | required |
| `flow` | `{"velocity": m/s}` or `{"flow_rate": m³/s}` at the inlet.  At a junction it splits in proportion to the open area downstream of each outlet | required |
| `wall` | `"wall-resolved"`, or `{"treatment": "wall-resolved", "y_plus": 1}`.  `"wall-function"` is `advice_wall_function_unsupported` until task 0049 | `"wall-resolved"`, y⁺ 1 |
| `accuracy` | `"coarse"`, `"medium"` or `"fine"`: ≤ 1 %, 0.3 % or 0.1 % in the validation cases' gated quantities | `"medium"` |
| `budget` | the maximum cells | none |

**The rules**, each recorded in the report's `reasons`:
- **Re and regime.**  Re = U D_h / ν.  Laminar below 2300; transitional
  up to 4000, which is noted and graded as turbulent; turbulent above.
- **Core counts** come from `hexmesh/agent/calibration.json`.  It holds
  the cells across D (circles, `n_arc + 2 n_radial`) or D_h (H rectangles,
  square cells) at which each class's error was measured:
  - poiseuille for circles;
  - rect_duct's uniform H series at a/b 1, 2 and 4 for rectangles.
    Between those ratios, the worse neighbour is used.
  - Classes between measured levels are interpolated.  Past the finest
    level, a class is extrapolated (at most 2× in k) and marked
    `"validated": false`, with its `basis`.
  - `python3 -m hexmesh.agent._calibrate` regenerates the file from
    `validation/*/results.json`; `--check` reports whether it is stale.
- **Shared counts.**  Density is shared by every section of an
  assembly, so the largest count any section needs wins.
  - A circle's `n_arc` is even, so a node sits mid-arc.
  - A circle meeting a rectangle ties `n_arc = n_width = n_height`: a
    circle → rectangle Transition, a round tap on a duct, or a layer
    stack with both.  The reason names the fitting or layer.  A stack of
    rectangles isn't tied.
  - A rectangle in the O-H layout is `advice_layout_unsupported`: only
    H is calibrated.
- **Wall.**
  - Laminar: the calibrated runs' uniform grading.
  - Turbulent: the first cell for the y⁺ target, y = y⁺ ν / u_τ with
    u_τ = U √(f/8).  f is Blasius below Re 10⁵ [blasius_1913] and
    Haaland (smooth) above [haaland_1983].
  - Circles get `radial_grading`, with `n_radial` raised until the growth is within
    `MAX_WALL_GROWTH`; H rectangles get `wall_bump`.
  - No validated case covers turbulent flow, so the report says
    `advice_not_validated`.
- **Axial counts.**
  - The core cell × `MAX_AXIAL_ASPECT_STRAIGHT` in straights, and
    `MAX_AXIAL_ASPECT_FITTING` elsewhere, never below the fitting's
    minimum (`layers_ok`).
  - A tee's `n_run` and `n_branch` are set; its `n_turn` is kept.
  - A wye and a switch keep their own rules.
- **Budget.**  Over it, the resolution is lowered in this order:
  1. the straights' aspect, to `MAX_AXIAL_ASPECT_BUDGET`;
  2. the accuracy class, one step at a time;
  3. the fittings' axial counts, to their minima.

  A turbulent first cell never moves.  Each step's cells are in
  `budget_steps`.  If the budget is still missed, the closest result
  comes back with `ok: false` and the `advice_budget_unreachable` error,
  whose `value` is the cells and `limit` the budget.

**The report:**
- `sections`: per fitting inlet, and per outlet with another section:
  - Re, regime, flow rate, velocity and `first_cell`;
  - `y_plus` when turbulent;
  - the class and its expected errors;
  - `reasons`.
- `density` and `density_reasons`.
- `fittings`: counts and reasons.
- `totals`: `cells`, exact (`cell_count()`), against the budget.
- `budget_steps`.
- `calibration`: the class, case, `validated` and `basis` used.
- `table`.
- `notes`: coded; every report has `advice_calibration_scope` and
  `advice_eight_x`.
- `validation`: `validate()` on the result, run once.

**The scope:** calibrated on developed laminar flow in straight runs.
Bends, junctions and switches may be less accurate at the same counts.

**`hexmesh`**, the console script (`hexmesh.agent.cli:main`).  `pip
install` (`pip install -e .` from a checkout) creates it.  Without an
install, run `python3 -m hexmesh.agent.cli COMMAND …` from the
repository root, which is the same command.  `hexmesh` alone shows a
start-here screen, and `hexmesh COMMAND --help` each command's arguments
and examples (decision 0061, task 0204):

| command | output (`result`, with `--json`) |
|---------|-------------------|
| `hexmesh manifest` | the manifest (below): read it first; always JSON |
| `hexmesh schema` | the JSON Schema; always JSON |
| `hexmesh check NET` | `{ok, errors, warnings, notices, complete}`; `complete` is false when checking stopped at its first error |
| `hexmesh validate NET` | the same: the old name of `check`, kept through 1.x |
| `hexmesh estimate NET` | `{cells, exact, per_fitting}` |
| `hexmesh describe NET` | `describe()` |
| `hexmesh preview NET --out P.png` | `{path}` |
| `hexmesh advise NET --inputs I.json [--out T.json]` | the report; `--out` also writes its resolution table, for `apply --table` |
| `hexmesh apply NET --table T.json [--out N.json]` | the description with the table applied; `--out` also writes it |
| `hexmesh build NET --out M.msh [--order 2] [--openfoam]` | `{path, cells, order, corrections, roles}`; the only command that needs GMSH; the `.msh` carries its recipe block.  `--openfoam` writes as `Assembly.write_openfoam`: MSH 2.2 and `M.roles.json` (`roles`; null without it) |
| `hexmesh doctor` | `{ok, checks}`, each check `{name, ok, required, detail, fix}`: Python, gmsh (imported in a child process), the optional extras, `gmshToFoam`, temp space |
| `hexmesh study run\|status\|export S.json` | the study runner (the guide's [*Running studies*](../guide/studies.md)); prints text, not the envelope. `hexmesh-study`, its old name, keeps working and says so |

- *NET* is an `Assembly` description (`Assembly.save`), `example` for
  the network shipped in the package
  (`hexmesh/examples/networks/example.json`), or a PCF file (`.pcf`)
  with `--spec SPEC.json` (task 0066).
  - *SPEC* is a `PipeSpec` description (`PipeSpec.to_dict()`), used for
    every part, or a list of `{"nominal": metres, "spec": {...}}`, one
    per nominal size.
  - A size the list lacks is `cli_spec_size_missing`, naming the sizes
    it has.
  - `--insulation` adds the PCF file's insulation where it says, as
    `to_assembly(insulation=True)` does (task 0114).  A description
    carries its own, so on one it is `cli_input_unreadable` with
    `where: {field: "insulation"}`.
  - A PCF to try it on ships with the package:
    `hexmesh.examples.applications.pcf_line.SAMPLE`.
- **By default stdout is Markdown for people** (tables, lists, a
  **Next:** block; colour only on a terminal, never with `NO_COLOR`).
  Its layout isn't promised and may improve in 1.x.  Errors go to
  stderr as the cause and its fix; `--debug` adds the traceback.
- **With `--json`** (on any command, before or after it) **or
  `HEXMESH_OUTPUT=json`**, stdout is one JSON object: `{version,
  command, ok, result}`, or `{…, ok: false, error}`, on stdout for
  errors too.  Keys are sorted and lines end in `\n`, so the same
  input gives the same bytes.  This envelope is what 1.0 promises;
  scripts and agents pass `--json`.
- Exit codes, the same in both forms: 0 when `ok`; 1 for invalid input
  (including `check` errors); 2 for a failure, such as an unreachable
  budget or a failed required `doctor` check.

## Manifest (`hexmesh.agent.manifest`, `hexmesh manifest`)

An agent should read the manifest first (task 0102; decision 0040,
amendment 2026-11-07).  `manifest()` returns one JSON document that says
what hexmesh does, how its commands chain and what it accepts.  It is
built from the registries, needs no GMSH session, is deterministic, and
is strict JSON (no NaN).

| key | holds |
|---|---|
| `version`, `manifest_version`, `schema` | hexmesh's version; the manifest's; the description format and version that `schema` describes |
| `invocation`, `envelope` | the two ways to run a command; the output object and the exit codes |
| `commands` | each subcommand, from the CLI's parser: its arguments (help, choices, defaults), its `result`, whether it needs GMSH |
| `workflow` | the steps from a description or a PCF file to a mesh, each with its command and what it hands to the next |
| `support` | per fitting type (`FITTING_TYPES`) and probe spec (circle, circle with shells, H and O-H rectangles, rectangular shells, a circle in a rectangle, `n_outer = 8`): `{"supported": true}`, or the `code`, `error` class and `message` the library raised; `Closure` is `"probed": false` |
| `limits` | `LIMITS`: value, unit, kind, doc |
| `errors` | `CODES`: each code's one-line rule |
| `advise` | the report's format and version, the calibration's, the scope caveat, and per accuracy class its maximum error and, per calibrated series, its basis (measured, interpolated, extrapolated) and whether it is validated |
| `validation` | every validation case (title, status, category, gates, levels, cells) and, per feature tag, the cases that cover it; under `exports`, every export check apart (title, status `passes` or `fails`, format, consumer, checks, features, levels, cells; decision 0057) |
| `conventions` | lengths as given, angles in degrees, the 8× rule, topology vs density, orders from k |

The support matrix is **probed**: each fitting is built after a short
`Straight` on each probe spec and run through `Assembly.validate()`.  The
probe takes over a second, so its result is package data:
`hexmesh/agent/support.json`, written by `python3 -m hexmesh.agent._probe`.
`validation` is package data too: `hexmesh/agent/validation.json`,
written by `python3 -m validation.tools.summary`.  The tests probe and
summarise again, and fail with these commands when the library or a case
has changed.
