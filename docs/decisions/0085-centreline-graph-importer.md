# 0085 — Networks from a centreline graph: a plain format first, the junction rules from the skeleton literature

- **Status:** accepted (2026-12-24, the user: "I want them as tasks
  prior to 1.0")
- **Date:** 2026-12-24
- **Tasks:** [0267](../tasks/0267-centreline-graph-importer.md)
- **Builds on:** [0032](0032-network-interchange.md) (the network model
  and its builder)
- **Relates to:** [0018](0018-future-vascular-networks.md)
  (prerequisite 6: a centreline reader), [0047](0047-length-units.md),
  [0042](0042-road-to-1-0.md) (what 1.0 promises)

## Context

Every skeleton-based hex method in RESEARCH §4 starts from a centreline
graph with radii: Livesu [`livesu_and_muntoni_etal_2016`], Viville
[`viville_and_kraemer_etal_2021`], Decroocq
[`decroocq_and_frindel_etal_2023`], Bošnjak
[`bosnjak_and_pepe_etal_2024`] and Moola [`moola_and_gupta_etal_2026`].
Moola also estimates the radii from point clouds.  A centreline graph is
what vessel segmentation (VMTK), scanned as-built pipework and plant
models reduce to.  It is also what an agent can write without knowing
hexmesh's fittings.

hexmesh reads plant isometrics (PCF) and bathymetry routes into the
network model of decision 0032, which `hexmesh.interchange.build` turns
into an assembly.  The model already has the parts a centreline graph
needs: `Polyline` (a route through points, joined by splines where it
turns), `Junction` (forms `tee`, `wye` and `tap`; `cross` is read but
not buildable), `Reducer` and `Terminal`.  Decision 0018 lists "a VMTK
centreline reader (VTK XML polydata; a dependency question)" as a
prerequisite, and its constraint 4 asks that a new reader need no new
assembly concepts.

## Options

### A. A VMTK reader
Reads `.vtp` files.  VTK as a dependency is large; parsing VTK XML by
hand is possible for ASCII and base64 data, but harder for appended
binary data.  Only VMTK users can use it.

### B. A plain graph format
JSON: nodes (position, radius, an optional name) and edges (the two
nodes, optional points in between, an optional radius per point).  No
dependency.  An agent, a script or a converter from any tool can write
it.  VMTK users need a small converter.

### C. B first, VMTK through B
B now.  A `.vtp` reader later, either in hexmesh's standard library
only, or as a converter to B, decided when someone asks for it.

## Decision

**C**, with B before 1.0.

1. **The format:** `hexmesh.interchange.read_centrelines(path or dict,
   units=…)` reads the JSON graph into a `NetworkModel`.  It keeps the
   provenance of every node and edge, as the PCF reader does, so error
   messages name the node.  Units as decision 0047: the file states its
   length unit; there is no silent default.
2. **Edges:** each edge becomes a `Polyline` at its radius.  Where the
   radius steps along an edge by more than a tolerance, the edge is
   split there and a `Reducer` joins the pieces; smaller variation takes
   the mean, and the reader says so.  A radius that varies smoothly
   along a curved edge needs a profiled `SplinePipe`, which hexmesh
   doesn't have (decision 0018, prerequisite 3): the reader reports it
   and uses steps.
3. **Junction space** (after Moola's Algorithm 1): every junction node
   claims a ball whose radius comes from the junction fitting's own
   length rule, at least the largest leg radius.  Its edges start at the
   ball.  An edge shorter than its two junctions' balls is an error that
   names both nodes and the length missing.
4. **Junction form** at a node of degree 3: a `tee` when two legs are
   nearly collinear and the third is near perpendicular to them, within
   the `Tee`'s limits; otherwise a `wye`, with the stem the largest
   radius (or the leg the file marks as the inlet).  The junction's
   plane is the best fit through the three leg directions, by singular
   value decomposition (Moola, Eq. 13 and 18).  A leg too far out of
   that plane for the fitting is an error that names the node and the
   angle.
5. **Four or more legs:** an error by default, naming the node and its
   degree: hexmesh has no `Cross`.  With `split_junctions=True`, the
   reader splits such a node into wyes joined by short segments, the
   strategy of Livesu et al.  Each new segment and its length go in the
   reader's report.
6. **Ends:** a node of degree 1 becomes a `Terminal`, named from the file
   or `end1`, `end2`, …
7. **The other direction:** `hexmesh.interchange.write_centrelines(asm)`
   writes an assembly's centreline graph in the same format.  Round trips
   test the reader, and a user can edit a network as a graph.
8. **Outside the 1.0 promise:** both functions are *importable but not
   promised* at 1.0 (`docs/STABILITY.md`) and don't enter
   `docs/api-1.0.json`, so task 0236's "fixes only since 0.9.0" holds.

## Consequences

- No DESIGN.md change: the reader produces the network model's existing
  parts (decision 0032), and no new fitting.
- Task 0267.  Task 0236 part B waits for it.
- The format has a schema and a version, like the network JSON
  (decision 0030, constraint 3).
- The bronchial tree example (task 0252) can serve as a test: written as
  a graph and read back, it must give the same assembly.
  - **Note (2026-12-25, task 0267 Q1):** "the same assembly" overstated
    point 7.  The format is geometry only (point 1) and the reader
    chooses its own lengths (point 3), so a hand-built assembly's counts
    don't survive a round trip, and its topology key, which hashes
    them, can't be equal.  The round trip is idempotent instead: the
    same graph comes back, the reader is stable on its own output, and
    the bronchial tree keeps its fitting types junction by junction.
    No mesh hints enter the format.
- **Note (2026-12-25, design review of task 0267):** the reader's four
  readings of points 3 to 5 are accepted as built:
  - **a ball per leg** (point 3): each leg claims 1.1 × the junction
    fitting's own length for that leg, at least the largest leg radius.
    One ball per junction, the largest leg's, would have failed the
    bronchial tree's generation 3 (18.6 mm needed of 17.8);
  - **a tee** (point 4) when a leg continues the stem within 10° and the
    branch is anywhere in the `Tee`'s (0°, 90°]; the stem is the leg
    toward the inlet (the marked end, else the widest), one rule for the
    whole graph;
  - **10° out of plane and 10° of symmetry turn** for a wye, a judgment
    the measurement supports (a leg tilted 40° builds with 9.2° worst;
    60° fails);
  - **a 30° half-angle reducer** at a narrower wye daughter, since the
    `Wye`'s daughters keep its inlet's section and 15° doesn't fit
    generations 2 and 3;
  - **splitting** (point 5) gives tees where a leg continues the stem,
    wyes otherwise.
  Ends are `Terminal`s, so `extend_open_ends` skips a graph's outlets.
  Naming an open end without marking it as equipment would change the
  promised `NetworkModel` (`docs/api-1.0.json`), so it waits for 1.x.
- **Future expansions:**
  - Decision 0018 (vascular): this is its prerequisite 6 in part, the
    plain format; the `.vtp` reader stays open.  Constraint 4 holds (no
    new assembly concepts) and constraint 8 too (units stated, no
    pipe-sized defaults).  Prerequisites 3 to 5 still limit what a
    vessel tree can contain.
  - Decision 0019 (agent SDK): an agent can describe a network as a
    graph and let the reader choose the fittings.
  - Decision 0035: sections are circles in this format; a section per
    edge can join later through the model's `Section`.
  - Decisions 0021, 0030: none.

## Verified vs. assumed

- Checked in the code on 2026-12-24: the model's part types and
  `Junction` forms (`hexmesh/interchange/model.py`); `build` and
  `build_pieces` (`hexmesh/interchange/_build.py`); the PCF and
  bathymetry importers.
- Read: Moola et al. Sect. 3.4 (the junction plane, the splitting lines)
  and Algorithm 1 (pruning by the largest incident radius); Livesu et
  al. on splitting high-valence junctions (RESEARCH §4.3).
- Not checked: how often real centreline files have degree-4 nodes,
  whether the `Tee` and `Wye` limits accept the angles that real graphs
  have, and whether the junction ball fits the wye's length rule.  The
  task measures them on its examples.
