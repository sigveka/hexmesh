# Reading plant data

Building a network from plant data (PCF piping files, bathymetry surveys), how hexmesh joins their ends, and cutting, joining and merging networks.

<picture><source media="(prefers-color-scheme: dark)" srcset="../gallery/img/pcf_isometric_and_mesh-dark.png"><img src="../gallery/img/pcf_isometric_and_mesh.png" alt="The sample PCF line twice.  Left, drawn from the file as an isometric: from nozzle N1 on vessel V-101, a 100 mm pipe, a 100 by 50 mm tee with a 50 mm branch, a 100 mm pipe, an elbow, a reducer from 100 to 80 mm, an 80 mm pipe, a valve and a last 80 mm pipe.  Right, its hexahedral mesh, seen from the same direction."></picture>

*The sample line `pcf_line.pcf`, and the mesh hexmesh builds from it
(`docs/gallery/guide_figures.py`).*

```python
from hexmesh.interchange import read_pcf

net = read_pcf("line.pcf")                       # Isogen PCF; units from its header
asm = net.to_assembly(pipe)                      # or pipe=lambda bore: PipeSpec(...)

net = read_pcf(["unit-a.pcf", "unit-b.pcf"])     # several files, one network
asm = net.to_assembly(pipe, inlet="A_100_end1")  # an open end by name or point
asm = net.to_assembly(pipe, insulation=True)     # insulation where the PCF says
```

The reader follows the PCF reference guide.  Units come from
`UNITS-CO-ORDS` and `UNITS-BORE`.  `bore` is the **nominal** size in
metres (4" → 0.1016 m), not an inside diameter.

`to_assembly` maps the PCF components to [fittings](glossary.md#fitting "One piece of a network: a Straight, Bend, Tee, Wye, Reducer …"):
- pipes, flanges, valves and caps become `Straight`;
- elbows and bends become `Bend`, from their corner point, checked against
  `ANGLE` and `BEND-RADIUS`;
- concentric reducers become `Reducer`;
- `TEE` becomes `Tee`; a set-on, stub-in or olet splits its host pipe
  around a `Tee`; a fabricated Y piece becomes `Wye`;
- welds, couplings and gaskets up to 1/16" long are absorbed into the
  neighbouring straight runs instead of being meshed as slivers.

**Branched files** are read as a tree, joined by end points across
pipelines and files.
- **The root** is the first [open end](glossary.md#open-end "A port no fitting continues from: an inlet or outlet of the network") (preferring a `FLOW`
  upstream end) from which every junction is entered through its inlet.
- **Labels trace patches back to the isometric:** fittings from the file
  (`TEE_1`, `OLET_2`, or the `COMPONENT-IDENTIFIER`), open ends from the
  pipeline (`A_100_end3`).
- **Junctions the fittings can't build** (crosses, offset or tangential
  tees, asymmetric Y pieces) are rejected, naming the component.

**Equal tees** are a `Tee` whose branch is as wide as the main.  It
needs 1.27 R of run each side of the centre, so against a forged tee's
run (ASME B16.9: about 1.84 R) it fits:

| The tee | Run it needs | Fits? |
|---|---|---|
| bare | 1.27 R | yes |
| under insulation 0.25 R thick | 1.58 R | yes |
| under insulation 0.5 R thick | 1.90 R | no: `run_length_too_short` |

The hint says, in the file's terms, how far the END-POINTs are from the
CENTRE-POINT, how far the junction needs them, or to thin the
insulation.

**Laterals:** a leaning branch is built as `Tee(angle=…)`, with the
angle from the file; within 1° of square it is a plain tee.
The range is DESIGN §7.1's:

| Angle | 90° | 60° | 45° | 35° | 30° |
|---|--:|--:|--:|--:|--:|
| smallest r/R that meshes | 0.20 | 0.29 | 0.50 | 0.875 | doesn't mesh |

Below it, `validate()` rejects the `Tee`, naming the angle, the smallest
ratio that passes there, and the file's line.  Laterals below about 57°
always warn.  A branch leaning upstream of the build is
`tee_branch_angled`: build from the other end (`inlet=`).

**Insulation** (`insulation=True`): components marked `INSULATION ON`
get an `insulation` [shell](glossary.md#core-and-shell "The layers around the core, inner first: a pipe wall, insulation") of the pipeline's `INSULATION-THICKNESS`.
Where it stops or starts (a bare valve or flange), the change sits one
cell inside the neighbouring straight component, giving `insulation_end`
wall patches.  Junctions carry it through; a bare branch ends it one
cell into its first straight.

**Equipment ends** (`END-CONNECTION-EQUIPMENT`) are named after the
nozzle (`V_101_N1`) and never extended by `extend_open_ends`.

Without Python, the `hexmesh` command does the same:
[From an isometric, without code](pcf-without-code.md).

**A sample** ships with the package:
`hexmesh.examples.applications.pcf_line.SAMPLE`, an insulated line from
a vessel nozzle through a reducing tee, an elbow, a concentric reducer
and a bare valve.  `python3 -m hexmesh.examples.applications.pcf_line`
meshes it; `hexmesh estimate line.pcf --spec sizes.json --insulation`
does the same as `insulation=True` from the command line.

Every component is checked against its PCF end points: a gap larger than
the snap tolerance (next section) raises `AssemblyError` naming it.

*Background:* [task 0103](../tasks/0103-network-angled-tees.md) · [task 0114](../tasks/0114-pcf-sample-and-cli-insulation.md)

## The sample line, in Python

```python
from hexmesh import PipeSpec
from hexmesh.examples.applications.pcf_line import SAMPLE   # a line shipped with hexmesh
from hexmesh.interchange import read_pcf

def pipe(bore):              # bore: each line's nominal size from the file, in metres
    return (PipeSpec(n_arc=8)
            .core("fluid", radius=bore / 2, n_radial=4)   # use your schedule's inside radius
            .shell("steel", dR=0.004, n_radial=2))

asm = read_pcf(SAMPLE).to_assembly(pipe, insulation=True)  # insulated where the file says
print(asm.cell_count())                                    # 35712
asm.write_openfoam("pcf_line.msh")
```

- Every component is checked against its end points.
- Every error and warning names the component and its line in the file.
  This is the sample with an equal tee: with its insulation, the forged tee's run is too short for the junction.

```json
{"code": "run_length_too_short",
 "message": "component 1 (TEE TEE_1 at [1.1 0.  0. ], line.pcf:19): run_length must exceed the equal tee's stations 0.1315",
 "where": {"field": "run_length", "part": "1", "source": {"file": "line.pcf", "line": 19, "record": "TEE"}}}
```

- **Not read yet:** crosses, `Y-PIECE-FITTING`s and asymmetric Y pieces,
and tangential set-ons (`TTSO`, `TTRF`). Each is rejected by name; offset set-ons (`TOSO`,
`TORF`) build.

## How ends are connected: the snap tolerance

A network model is a set of parts with end points.  When it is built,
two ends **closer than the snap tolerance are the same point**.  That is
the only way parts are joined by position.

**What it does.**
- Ends within it are one point.  Each component is placed from the
  previous component's outlet, so the next one starts exactly there.  A
  gap inside the tolerance is absorbed by the following straight.  It
  runs from the placed outlet to its own end point, so gaps never add
  up.  The largest sideways offset absorbed is in the report
  (`max_offset`).
- A pipe or fitting no longer than the tolerance is dropped.  Welds,
  couplings and gaskets up to `joint_max` (1/16") are joints, absorbed
  into the runs either side (the report lists them).
- A PCF set-on branch (`END-CONNECTION-PIPELINE`) is declared at a point
  where two [ports](glossary.md#port "A fitting's inlet or one of its outlets") meet within it.

**What it doesn't do.**
- It never adds pipe across a gap.  To join two ends that are apart,
  close the gap yourself: `Assembly.close(a, b, fitting)` adds the fitting
  you choose between two open [interfaces](glossary.md#interface "The face two fittings share at a port, built once").  `model.join(p, q, tol=…)`
  declares that two ports meet; above the snap tolerance the build needs
  the same `tol=` to place them as one point.
- Ends further apart than the tolerance stay apart.  Inside one chain of
  components that is `chain_gap`; between two pieces it is
  `network_disconnected`.  Both errors give the distance and name the
  part and its line in the file.

**The default:** 0.11" (2.79 mm, `TOL_FLOOR` in
`hexmesh.interchange.model`), or 1e-4 of the model's diagonal if that is
larger.
- It is the floor of pcf2iso, a PCF converter.  That is just above the
  1/16" (1.6 mm) weld root gap that gap-coupling exports leave between
  components that belong together.
- Why exactly 0.11" is undocumented
  ([the PCF reader's notes](../integrations/pcf.md), "Where hexmesh's
  0.11" comes from").
- In plant data it is far below any pipe length or bore: ½" NPS is
  0.84" outside.

**Why it is per reader.**  The value is a fact about PCF files, not
about geometry.

In a lab rig of 4 mm tubing, or a network of 1 mm
vessels, 2.79 mm is as large as the pipes.  Distinct ends that close
together would be **merged without an error**, and the mesh would follow
a network that isn't the one you drew.

So each model carries its own tolerance, `NetworkModel.snap_tolerance`
(metres):
- **The reader that made the model sets it:** `read_pcf` and
  `read_bathymetry` use 0.11" by default, and a model built by hand has
  it too.
- **Merging two models keeps the larger,** so a PCF file's weld gaps
  still snap.  If the two differ, `merge` warns
  (`snap_tolerance_mismatch`): the model with the smaller one may now
  have ends joined that stayed apart before.
- **To choose:** set `merged.snap_tolerance`, or pass `tol=` to the
  build.
- **The record:** `merged.report["merge"]["snap_tolerance"]` holds both
  values and the one kept.  A hand-set value isn't in the log, so
  `replay` merges, and warns, again.

**When to set it.**
- Small bores: below about ½", set it well under the smallest bore or
  pipe length, but above the gaps your source leaves.
- An exporter with other gaps: set it just above that exporter's gap.
- A model you build by hand from exact coordinates: anything above
  rounding, say 1e-6 m.

**How.**

```python
net = read_pcf("rig.pcf", snap_tolerance=0.2e-3)   # for this file
m = ix.NetworkModel(snap_tolerance=1e-6)           # a model built by hand
m.snap_tolerance = 0.5e-3                          # change it later
asm = ix.build(m, pipe, tol=1e-3)                  # one build only; wins over both
```

`read_pcf` records its value in the import log, so `replay` and `undo`
keep it.  After a build, `model.report["tolerance"]` holds the value
used and `model.report["tol_source"]` where it came from (the reader,
the default, 1e-4 of the diagonal, or `tol=`;
[the API reference, `build`](../api/interchange.md#network-interchange-hexmeshinterchange)).
`describe(model)` (`hexmesh.agent`) shows both before you build.

Pipeline routes from `hexmesh.interchange.read_bathymetry` bend at
their vertices without fittings, so build them with
`to_assembly(pipe, kinks="spline")`.

## Cutting, joining and merging networks

The network model (`net.to_model()`) can be broken and put back
together without re-importing:

```python
from hexmesh import interchange as ix

m = ix.read_pcf("line.pcf").to_model()
valve = m.parts["7"]                              # part ids are the file's component index
m.cut_at(valve.ports[1], names=("valve_out", "pump_feed"))
up = ix.build(m, pipe, m.select(from_port=m.parts["0"].ports[0]))
down = ix.build(m, pipe, m.select(from_port=m.parts["8"].ports[0]))
m.join(valve.ports[1], m.parts["8"].ports[0])     # back to the whole line
m.undo()                                          # …or to the cut state again

sheet = ix.NetworkModel.merge(ix.read_pcf("sheet1.pcf").to_model(),
                              ix.read_pcf("sheet2.pcf").to_model(), prefix="s2_")
```

- **select** chooses parts to build: by id, by network, or everything
  reachable from a port.
- **cut** / **cut_at** disconnect ports that meet; both sides become
  open ends.
- **join** connects two open ports, checking their distance, facing and
  sections.
- **merge** unites two models; `prefix=` renames the second model's ids.
- Each operation is logged in `m.log`: `m.replay(fresh)` re-applies the
  log to a new import of the same file, and `m.undo()` reverts the last.

Every method and its errors:
[the API reference, *The model*](../api/interchange.md#the-model-hexmeshinterchangemodel).

Two sheets of one isometric merge into the same assembly as reading
both files together only if their components carry
`COMPONENT-IDENTIFIER`.  Otherwise each file numbers its labels from 1
(`PIPE_1`, …).

---

**Next:** [Reading centreline graphs](centrelines.md) · [Back to the guide](../GUIDE.md)
