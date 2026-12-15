# Concepts: hexmesh in one picture

What you describe, what you get, and which numbers you tune.  Each idea
is a figure first.

## What you describe

```mermaid
flowchart LR
  accTitle: The README's insulated tee as a graph
  accDescr: Five fittings joined at interfaces. The open end inlet feeds a Straight, then the Tee. The Tee's run goes on through a Straight to the open end main_end; its branch through a Bend and a Straight to the open end branch_end. Each open end becomes a patch per layer, such as fluid_main_end.
  inlet((inlet)) --- s0[Straight]
  s0 ---|interface| tee[Tee]
  tee ---|run| s2[Straight]
  s2 --- main((main_end))
  tee ---|branch| bend[Bend]
  bend ---|interface| s4[Straight]
  s4 --- branch((branch_end))
```

- **A cross-section,** a `PipeSpec`: a fluid
  [core and its shells](glossary.md#core-and-shell "The core is the innermost material; shells are the layers around it"),
  inside out.
- **[Fittings](glossary.md#fitting "One piece of a network: a Straight, Bend, Tee, Wye, Reducer …")**, added one after
  another: `Straight`, `Bend`, `Tee`, `Wye`, `Reducer` …
- **How they join:** each fitting's [ports](glossary.md#port "A fitting's inlet or one of its outlets")
  meet at an [interface](glossary.md#interface "The face two fittings share at a port, built once").
  Its face is built once and both fittings mesh against it, so the mesh is
  [conformal](glossary.md#conformal "Neighbouring cells share whole faces and nodes").

The graph above is the README's insulated tee.

## The cross-section

<picture><source media="(prefers-color-scheme: dark)" srcset="../gallery/img/insulated_tee_section_annotated-dark.png"><img src="../gallery/img/insulated_tee_section_annotated.png" alt="The README&#x27;s insulated tee in cross-section.  The fluid core is a 6 by 6 cell H square (n_arc by n_arc) inside an O ring of 5 cells across (its n_radial).  Around it, the steel shell is 2 cells across and the insulation shell 3.  One arc of the outer circle, between two of the four structural corners, has n_arc = 6 cells."></picture>

A circular core is an [O-H face](glossary.md#o-h-face "An O-grid ring round a Cartesian square: five patches"):
a square in the middle, a ring round it.  Every cell is a quadrilateral,
with no pole at the centre.

| Fixed when you build (topology) | Tuned freely (density) |
|---|---|
| the layers: which materials, in what order | [`n_arc`](glossary.md#n_arc "Cells per quarter of the circumference"): cells per quarter turn |
| the section's layout: O-H for a circle, H for a rectangle | [`n_radial`](glossary.md#n_radial "Cells across one layer"): cells across each layer |
| the four structural corners | [`n_layers`](glossary.md#n_layers "Cells along a fitting's axis"): cells along each fitting |

- **One density per network:** `n_arc` and each layer's `n_radial` are
  the same in every connected pipe.  Grading toward a wall
  (`first_cell`) may differ.
- In full: [Cross-sections](sections.md#cross-section-specification).

## What you get

| Out | What | In the insulated tee |
|---|---|---|
| **[Regions](glossary.md#region "One material's cells as a mesh of its own")** | one volume group per material | `fluid`, `steel`, `insulation` |
| **Patches** ([physical groups](glossary.md#physical-group-and-patch "gmsh's name for a set of faces; a face group becomes an OpenFOAM patch")) | each [open end](glossary.md#open-end "A port no fitting continues from") per layer; the outer wall; each pair of touching materials | `fluid_inlet`, `steel_main_end`, `insulation_wall`, `interface_fluid_steel` |
| **An exact cell count** | `asm.cell_count()`, before any geometry | 13 164 |

## How it is built

```mermaid
flowchart LR
  accTitle: hexmesh's pipeline
  accDescr: Seven steps in a fixed order. Intent, Place and Validate run in pure Python, with no geometry. Faces, Fill, Groups and Mesh run in gmsh: every interface face is built once, each fitting fills between its faces, the physical groups come from the graph, and transfinite meshing merges nothing.
  subgraph py [pure Python]
    direction LR
    intent[Intent] --> place[Place] --> validate[Validate]
  end
  subgraph g [gmsh]
    direction LR
    faces[Faces] --> fill[Fill] --> groups[Groups] --> mesh[Mesh]
  end
  validate --> faces
```

- **Pure Python first:** the network is placed and checked before any
  geometry exists.  A mistake costs no meshing time.
- **Then gmsh:** every interface face once, then each fitting's fill,
  the groups, and the mesh.  Nothing is merged afterwards.
- Each step in a table: [Your first network](first-network.md#how-it-works).

## Density and cell count

<picture><source media="(prefers-color-scheme: dark)" srcset="../gallery/img/insulated_section_densities-dark.png"><img src="../gallery/img/insulated_section_densities.png" alt="The insulated pipe&#x27;s cross-section twice, side by side.  Left, as written: 276 cells in the section.  Right, refined(2), every count doubled: 1104 cells, four times as many."></picture>

Doubling every count gives 4× the cells in a section and 2× along the
axis: **8× in all.**  The README's tee, `asm.refined(k)`:

| `refined(k)` | cells | × the first |
|---|---|---|
| 1 | 13 164 | 1 |
| 2 | 105 312 | 8 |
| 3 | 355 428 | 27 |
| 4 | 842 496 | 64 |

- Choose `n_arc` for the smallest pipe that matters; check
  `asm.cell_count()` before you mesh.
- In full: [Resolution and cell count](sections.md#resolution-and-cell-count).

*Both figures are drawn from the mesh by `docs/gallery/section_figure.py`.*

---

**Next:** [Your first network](first-network.md) · [Back to the guide](../GUIDE.md)

Stuck? Ask in [Discussions](https://github.com/sigveka/hexmesh/discussions/categories/q-a); a network that won't mesh: [an issue](https://github.com/sigveka/hexmesh/issues/new/choose).
