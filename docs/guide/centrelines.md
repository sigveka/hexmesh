# Reading centreline graphs

A centreline graph describes a network as **nodes** and **edges**.
Nodes are points with a radius; edges join two nodes, through optional
points.  Vessel segmentation, scanned pipework and skeleton-based
meshing methods all reduce a network to one.

`read_centrelines` reads such a graph, and hexmesh chooses the fittings:

| in the graph | becomes |
|---|---|
| a node of one edge | an open end, named from the file |
| an edge, or a node of two | straights, and a spline where it turns |
| a change of radius along an edge | a conical `Reducer` |
| three legs, one continuing the stem | a `Tee` |
| three legs, otherwise | a `Wye` |
| four legs or more | an error, or wyes and tees with `split_junctions=True` |

**Not promised for 1.0.**  `read_centrelines` and `write_centrelines`
can be imported from `hexmesh.interchange`, but the format and the rules
below may change in a 1.x release ([stability](../STABILITY.md)).

## An example file

A main pipe with a side branch, then a split into two narrower pipes
(millimetres):

```json
{
 "format": "hexmesh-centrelines", "version": 1, "unit": "mm",
 "nodes": [
  {"id": "in",  "position": [0, 0, 0],      "radius": 50, "name": "inlet", "inlet": true},
  {"id": "t",   "position": [600, 0, 0],    "radius": 50},
  {"id": "b",   "position": [600, 400, 0],  "radius": 25, "name": "branch"},
  {"id": "w",   "position": [1400, 0, 0],   "radius": 50},
  {"id": "up",  "position": [1920, 0, 300], "radius": 40, "name": "upper"},
  {"id": "low", "position": [1920, 0, -300], "radius": 40, "name": "lower"}
 ],
 "edges": [
  {"nodes": ["in", "t"]},
  {"nodes": ["t", "b"]},
  {"nodes": ["t", "w"], "points": [{"position": [1000, 0, 0]}]},
  {"nodes": ["w", "up"]},
  {"nodes": ["w", "low"]}
 ]
}
```

Read it, and build it with a spec for each section:

```python
from hexmesh import PipeSpec
from hexmesh.interchange import build, read_centrelines

model = read_centrelines("plant.json")
print(model.report["centrelines"]["junctions"])   # t: a tee; w: a 60° wye

def spec(section):                     # each section's circle
    return PipeSpec(n_arc=8).core("fluid", radius=section.diameter / 2, n_radial=4)

asm = build(model, spec, axial_cell=0.02, kinks="spline")
asm.write_openfoam("plant.msh")        # 33 088 cells; checkMesh: Mesh OK
```

Read the report before building: `build` replaces `model.report` with
its own.  `kinks="spline"` lets an edge that turns become a
`SplinePipe`.

## The format

| key | what |
|---|---|
| `format`, `version` | `"hexmesh-centrelines"`, `1` |
| `unit` | `m`, `cm`, `mm`, `um`, `inch` or `ft`: positions and radii |
| `nodes` | `id`, `position`, `radius`; optional `name` and `inlet` |
| `edges` | `nodes` (two ids); optional `points`, each a `position` and an optional `radius` |

**The unit is required.**  A file without one is an error, unless you
give it: `read_centrelines(path, units="mm")`.  There is no default
([decision 0047](../decisions/0047-length-units.md)).  The JSON schema
is `hexmesh.interchange.importers.centrelines.SCHEMA`.

**The graph must be a tree:** one piece, no loops.  A node of one edge
is an end, of two a point on a pipe, of three a junction.

## How a graph becomes fittings

**Radii.**  Along an edge, each point's radius holds until the next
point that has one.  The end nodes count too, except junction nodes:
a junction's legs take their own edges' radii.

Radii within 5 % of each other (`RADIUS_TOLERANCE`) are one size,
built at their mean.  Nominal pipe sizes differ by at least 6.7 %, so
5 % keeps every real change.  Between two sizes, the segment joining
their points becomes a conical `Reducer`.

**The inlet** is the end marked `"inlet": true`.  Without one, it is
the end of largest radius.  Each junction is entered by its *stem*,
the leg toward the inlet.

**Tee or wye.**  At a junction of three legs:

- if one leg continues the stem within 10° (`COLLINEAR_TOL`), the
  junction is a **tee**: that leg is the run, the third the branch.  The
  branch must lean downstream, and be no wider than the run;
- otherwise it is a **wye**.  Its plane is the best fit through the
  three legs (a singular value decomposition).  A leg more than 10°
  out of that plane (`PLANE_TOL`) is an error naming the node and the
  angle;
- a wye is symmetric, so each daughter may turn up to 10°
  (`SYMMETRY_TOL`) to make it so.  The daughters' angle must be a
  `Wye`'s, 30° to 120°.

**Lengths.**  Each junction claims a ball: for each leg, 1.1 × the
fitting's own length for it (`BALL_MARGIN`), at least the largest leg
radius.  Its edges start at the ball.  An edge shorter than the balls
at its two ends is an error naming both nodes and the length missing.

A `Wye`'s daughters keep its inlet's size, so a narrower daughter gets
a reducer just after the wye, a cone of 30° half-angle.

**Ends** are named from the file's `name`, or `end1`, `end2`, … in
file order.  A named node in the middle of a pipe is ignored, and the
report says so.

## Four legs or more

hexmesh has no cross fitting, so a node of four legs is an error:

```python
model = read_centrelines("cross.json", split_junctions=True)
```

With `split_junctions=True`, the node is split into junctions of three
legs, joined by short segments, as Livesu et al. split high-valence
nodes.  A leg that continues the stem stays the run; the others peel
off one at a time.  Each split, and its segment's length, is in
`model.report["centrelines"]["splits"]`.

## Writing a graph

`write_centrelines(asm, "graph.json", unit="mm")` writes an assembly's
graph.  Its open ends and junction centres are the nodes.  The edges run
through every interface, a bend's stations and a spline's points.  You
can edit a network as a graph, or hand it to another tool.

The round trip is *stable, not exact*.  The file holds geometry only,
and the reader chooses its own lengths, so reading a hand-built
assembly's graph gives a slightly different assembly.  Reading that
one's graph gives the same assembly again.  A bend comes back as a
spline through its stations.

## What isn't supported

- **Smoothly varying radius along a curved edge:** the reader steps it,
  and a step on a curve is an error (a `Reducer` is straight).  Put the
  change on a straight part.
- **Crosses** without `split_junctions=True`.
- **Sections other than circles.**  The radius is the fluid's.  Walls
  and insulation come from the spec at build time, so a junction's ball
  may then be too short; the builder says which.
- **Loops**, and offset tees.
- **Closed ends:** the format's ends are open, so `write_centrelines`
  refuses a network with a `Head`, and names it.
- Ends become `Terminal`s, which `extend_open_ends` doesn't extend.

## From VMTK

VMTK's centrelines are VTK polydata: lines, with the radius in a point
array.  A few lines of Python, with VTK, turn a branch-split centreline
(`vmtkbranchextractor`, or `vmtknetworkextraction`'s network) into a
graph.  Its lines must meet at shared end points:

```python
import json
import vtk
from vtk.util.numpy_support import vtk_to_numpy

reader = vtk.vtkXMLPolyDataReader()
reader.SetFileName("centerlines.vtp")
reader.Update()
data = reader.GetOutput()
xyz = vtk_to_numpy(data.GetPoints().GetData())
radius = vtk_to_numpy(data.GetPointData().GetArray("MaximumInscribedSphereRadius"))

nodes, edges = {}, []
def node(i):                           # lines meet where their end points do
    key = tuple(round(float(c), 6) for c in xyz[i])
    if key not in nodes:
        nodes[key] = {"id": f"n{len(nodes)}", "position": list(key),
                      "radius": float(radius[i])}
    return nodes[key]["id"]

for c in range(data.GetNumberOfCells()):
    ids = data.GetCell(c).GetPointIds()
    line = [ids.GetId(k) for k in range(ids.GetNumberOfIds())]
    edges.append({"nodes": [node(line[0]), node(line[-1])],
                  "points": [{"position": [float(v) for v in xyz[i]],
                              "radius": float(radius[i])} for i in line[1:-1]]})

with open("graph.json", "w") as f:
    json.dump({"format": "hexmesh-centrelines", "version": 1, "unit": "mm",
               "nodes": list(nodes.values()), "edges": edges}, f)
```

Set `unit` to your image's.  A segmented vessel's radius varies along
it, so expect reducers; `model.report["centrelines"]["steps"]` lists
them.

---

**Next:** [Running studies](studies.md) · [Back to the guide](../GUIDE.md)
