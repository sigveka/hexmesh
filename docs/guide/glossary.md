# Glossary

The words the guide uses for meshes, sections and quality, each in a sentence or two, with where it is explained in full.

**Validation's words** (gate, level, GCI, y⁺ …) have their own
glossary: [the validation glossary](../../validation/GLOSSARY.md).

| Group | Terms |
|---|---|
| The network | [Fitting](#fitting) · [Port](#port) · [Interface](#interface) · [Open end](#open-end) · [Fill](#fill) · [Conformal](#conformal) |
| The cross-section | [Core and shell](#core-and-shell) · [O-H face](#o-h-face) · [`n_arc`](#n_arc) · [`n_radial`](#n_radial) · [`n_layers`](#n_layers) · [First cell](#first-cell) |
| Into a solver | [Physical group and patch](#physical-group-and-patch) · [Roles file](#roles-file) · [Region](#region) · [CHT](#cht) |
| Quality | [SICN](#sicn) · [Scaled Jacobian](#scaled-jacobian) · [Non-orthogonality](#non-orthogonality) |

## The network

### Fitting

One piece of a network: a `Straight`, `Bend`, `Tee`, `Wye`, `Reducer` … Each meshes the space between its ports.  In full: [Fittings](networks.md#fittings).

### Port

A fitting's inlet or one of its outlets: where it meets the next fitting, or ends. A tee has three.  In full: [Building a network](networks.md#building-a-network).

### Interface

The face two fittings share at a port.  It is built once, and both fittings mesh against it, so the mesh is conformal.  In full: [How it works](first-network.md#how-it-works).

### Open end

A port no fitting continues from: an inlet or outlet of the network.  It becomes a boundary patch.  In full: [Physical groups](solvers.md#physical-groups).

### Fill

The step where a fitting fills hex blocks between its port faces, after every interface face exists.  In full: [How it works](first-network.md#how-it-works).

### Conformal

Neighbouring cells share whole faces and nodes, with no hanging nodes and nothing merged after meshing.  In full: [How it works](first-network.md#how-it-works).

## The cross-section

### Core and shell

The core is the innermost material, usually the fluid.  Shells are the layers around it, inner first: a pipe wall, insulation.  In full: [Cross-section specification](sections.md#cross-section-specification).

### Material interface

The face two touching materials share: the core and its first shell, or two shells.  It is conformal, so both materials' cells meet node to node.  In OpenFOAM, after `splitMeshRegions`, it becomes a `mappedWall` pair, one patch in each region.  Not a fitting's [interface](#interface).  In full: [Physical groups](solvers.md#physical-groups).

### O-H face

The cross-section's block layout: an O-grid ring of four patches round an H (Cartesian) square in the middle, five patches in all.  It keeps every cell a quadrilateral without a pole at the centre.  In full: [Cross-section specification](sections.md#cross-section-specification).

### `n_arc`

Cells per quarter of the circumference, the same in every layer.  In full: [Resolution and cell count](sections.md#resolution-and-cell-count).

### `n_radial`

Cells across one layer.  For an O-H core, across its ring, from the central square to the wall.  In full: [Cross-section specification](sections.md#cross-section-specification).

### `n_layers`

Cells along a fitting's axis.  In full: [Along the axis](sections.md#along-the-axis).

### First cell

The height of the cell at a wall.  `first_cell=` grades a layer so its wall cell has that height.  In full: [Cross-section specification](sections.md#cross-section-specification).

## Into a solver

### Physical group and patch

A physical group is gmsh's name for a set of faces or volumes.  After `gmshToFoam`, each named face group is an OpenFOAM patch: `fluid_wall`, an open end.  In full: [Physical groups](solvers.md#physical-groups).

### Roles file

`NAME.roles.json`, written beside the mesh: each group's role, wall, open end or interface.  It is used to set the walls' type in OpenFOAM.  In full: [OpenFOAM](solvers.md#openfoam).

### Region

One material's cells as a mesh of its own, after `splitMeshRegions`.  Neighbouring regions are coupled at their shared faces.  In full: [OpenFOAM](solvers.md#openfoam).

### CHT

Conjugate heat transfer: heat solved through the fluid and the solid layers together, one region each (`chtMultiRegionFoam`).  In full: [Your first simulation](first-simulation.md#several-materials-conjugate-heat-transfer).

## Quality

### SICN

Signed inverse condition number: gmsh's measure of a cell's shape, from 1 (a cube) down; 0 or less is an inverted cell.  hexmesh reports each material's worst (`minSICN`).  It rates long, thin cells as poor.  In full: [Quality](../api/meshing.md#quality).

### Scaled Jacobian

A cell's worst corner: det(J)/(|e1||e2||e3|) over its 8 corners, 1 for a right-angled corner, 0 or less folded.  The junctions' quality warnings are given in it.  In full: [Quality](../api/meshing.md#quality).

### Non-orthogonality

The angle between a face's normal and the line joining the two cells' centres.  OpenFOAM's `checkMesh` reports the largest; above about 70° a solver needs non-orthogonal correctors.  In full: [Limitations](limitations.md).

---

**Next:** [Back to the guide](../GUIDE.md)
