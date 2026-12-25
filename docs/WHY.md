# Why hexmesh?

For CFD engineers deciding whether hexmesh fits their pipe or duct
problem: what it does that other routes don't, the evidence, and when
to use something else.

## The problem

Pipe and duct networks look simple and mesh badly.

- **Straight runs and bends** are easy to sweep as hexes.  gmsh 5
  (2026) does it automatically, layers included.  Its cross-section is
  unstructured, though: its worst cells score about 0.2 in scaled
  Jacobian.  hexmesh's O-H section scores 0.8, on the same measure
  ([the comparison](integrations/gmsh.md)).
- **Junctions** are where it breaks down: tees, wyes, taps, transitions.
  - **Unstructured meshers** fill them with tetrahedra and pyramids, or
    with split hexes and polyhedra (snappyHexMesh, cfMesh).  The cells
    are badly aligned with the flow exactly where it separates and
    mixes.
  - **gmsh 5's automatic sweeps** mesh a tee's arms as hexes.  The
    junction itself still gets tetrahedra and pyramids.  Its
    hex-dominant option doesn't change that.  Its all-hex option
    inverts cells.
  - **Hand-built block topologies** (blockMesh, ICEM CFD Hexa,
    Pointwise) give good hexes, but every junction is hours of manual
    blocking.  It is redone for each variant, which rules out parameter
    studies.
  - **Scripted blocking** (classy_blocks, PTB's blockMesh generator)
    makes such meshes parametric.  Their junctions are fixed shapes:
    right-angled tees and crosses, or evenly spaced branches.  None
    carries wall layers through a junction.  None builds a wye at a
    chosen angle, or a lateral.
- **Conjugate heat transfer adds layers:** wall and insulation.  These
  must be conformal with the fluid, and stay conformal through every
  junction.  Most routes give up conformality there, or mesh the
  regions separately and map between them.

## What hexmesh does

You describe the network as fittings connected at named interfaces.
hexmesh then builds it as transfinite hex blocks:
- an **O-H cross-section**, with the same topology at every interface;
- each fitting filled between faces that already exist, so neighbours
  share faces and the mesh is **conformal by construction**, with no
  node merging (the rules: [the design](../DESIGN.md)).

What that gives you:

| | |
|---|---|
| **All-hex in junctions** | Tees, wyes, laterals and duct taps have their own block layouts.  Walls, steel and insulation shells run through them. |
| **Exact walls** | Every wall node lies on the true surface: a torus for bends, the intersection ellipse at miters, an analytic projection at junctions.  Poiseuille Δp is within 0.03 % after extrapolation. |
| **Regions for CHT** | Fluid, steel and insulation are separate regions with conformal interfaces.  The OpenFOAM writer sets up patches, regions and `regionProperties`. |
| **A known cell count** | `Assembly.cell_count()` is exact before any geometry is built.  `validate(max_cells=…)` enforces a budget. |
| **Studies and surrogates** | Change a dimension and the node numbering stays: node *i* is the same point in every variant.  Fields map one-to-one, which reduced-order models and surrogates need.  `hexmesh.study` runs the sweep, checks it stays on one mesh layout, and can start each shape from the last one's solution. |
| **Quality you can check** | Corner scaled Jacobian per fitting, a check before meshing (limits in `API.md`), and `checkMesh` in every validation case. |

## Where it fits

| Field | What hexmesh gives it |
|---|---|
| **Process piping and heat loss** | Insulated lines with fluid, steel and insulation as conformal regions, ready for `chtMultiRegionFoam`; plant data read from PCF isometrics. |
| **HVAC ducts** | Rectangular ducts, round-to-rectangle transitions, duct taps. |
| **Biomedical flows** | Stenoses, bifurcation trees, pulsatile inlets; the stenosis is validated against DNS.  A vessel's centreline graph reads in, its junctions chosen for you (not promised for 1.0). |
| **Studies and surrogates** | A sweep keeps the node numbering (above). |

## The evidence

- **The [gallery](GALLERY.md):** every example with its mesh, its quality
  numbers (min scaled Jacobian and where it is, SICN, aspect ratio) and
  its code: the [features](gallery/FEATURES.md) by family, and the
  [applications](gallery/APPLICATIONS.md).
- **Validation:** grid-convergence studies against exact solutions, DNS
  and (planned) experiments, with gates set before the runs.  Cases,
  categories and the coverage matrix:
  [the gallery's Validation page](gallery/VALIDATION.md).
- **Design records:** every design choice, the options rejected and the
  measurements behind it are in [decisions/](decisions/).  Fitting
  mathematics and sources: [the research notes](RESEARCH.md).

## When to use something else

hexmesh is for **networks of pipes and ducts**.  Use another tool for:
- **arbitrary CAD**: valve bodies, pump volutes, vessels with internals.
  Use snappyHexMesh, cfMesh or a commercial mesher;
- **junction types hexmesh doesn't have yet** (see the guide's
  [limitations](guide/limitations.md)), unless you can wait;
- **adaptive refinement**: hexmesh meshes are structured, so refinement
  is global, by density parameters.  Doubling every density parameter
  gives 8× the cells;
- **very poor junction quality budgets**: the worst cells of a wye or a
  narrow duct tap have scaled Jacobians around 0.1–0.2.  That's fine for
  OpenFOAM (`checkMesh` passes), but check it against your solver.  A
  published structured method reaches 0.6–0.7 at the same wye angles;
  hexmesh's equal tee matches it ([the comparison](RESEARCH.md#45-four--and-five-port-junctions-crosses-and-4-into-1-collectors-surveyed-2026-12-24-design-session)).

## Coming

Planned work, with its design decisions:
- second-order export for spectral-element and high-order solvers;
- general branches (angled, offset);
- flow restrictions (orifice plates, meters);
- vascular networks.

The live list is [tasks/](tasks/README.md).
