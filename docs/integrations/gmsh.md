# gmsh (with OpenCASCADE)

## Role

**Backend.**  Pipeline steps 4–7 (DESIGN §5): build interface faces once,
fill fittings, write physical groups, and generate the transfinite hex
mesh.  Steps 1–3 must never call gmsh (DESIGN P3/P4).

## Versions

| gmsh | OCC | Source | Status |
|---|---|---|---|
| 4.12.1 | 7.6.3 | apt (`python3-gmsh`, `libgmsh4.12t64`, `gmsh-doc`), installed 2026-03-28 | **Tested**: the assembly suite runs here |
| 4.15.2 | bundled | PyPI wheel, scratch venv | Ran in CI as the newest `pip` gmsh until 2026-12-18; in task 0258, the examples' nodes equal 5.0.0's to 7e-13 of the radius |
| 5.0.0 | 8.0.1 (`General.BuildInfo`'s `OCC version`, checked in task 0260) | PyPI wheel, nox `tests-gmsh5` (task 0258, 2026-12-22) | **Tested**: the whole fast suite passes; see *gmsh 5.0.0* below |

To support a new version, the conformance kit
(`tests/assembly/test_fitting_conformance.py`) and the assembly tests must pass
unchanged.  Record the result here.  (gmsh 5.0 needed one change to the
kit: its face query goes through `hexmesh._gmsh.face_nodes`, task 0258.)

Packaging allows **`gmsh>=4.12,<6`** (decision 0082, task 0258): a new
major is added in a minor release once the suite passes on it.  Meshes
still differ between OCC versions (see quirks): the examples' nodes move
up to 7.5 % of the inlet core radius between 4.12.1 (OCC 7.6.3) and
4.15.2 or 5.0.0, at the duct taps (`hvac_branched`), and 0.07–0.4 % in tee,
wye and plate examples.  4.15.2 and 5.0.0 agree to rounding.

**The weekly newest-gmsh run** (task 0260, 2026-12-22,
`.github/workflows/gmsh-newest.yml`) installs hexmesh, then `pip
install --pre --upgrade gmsh`, and runs the fast suite.  pip 26.3.1
installs past an installed package's upper bound: in a scratch venv, a
package requiring `packaging<24` didn't stop `--upgrade packaging` from
installing 26.4.  pip prints a dependency conflict and exits 0, while
`pip check` exits 1.  So the job sees gmsh 6 without `--no-deps`.  The
OCC version is in `General.BuildInfo` as `OCC version: 8.0.1` (5.0.0)
or `7.6.3` (4.12.1); the job's summary shows it.

## Features used

Only the assembly path (`hexmesh/assembly/`, `hexmesh/sections/`) exists; the
legacy connectors were deleted in task 0017 (decision 0004).

- **Geometry (`gmsh.model.occ`):**
  - points and curves: `addPoint`, `addLine`, `addCircleArc`,
    `addEllipseArc`, `addSpline`, `addBSpline`;
  - surfaces: `addCurveLoop`, `addPlaneSurface`, `addSurfaceFilling`,
    `addBSplineFilling`;
  - volumes: `addSurfaceLoop`, `addVolume`;
  - housekeeping: `remove`, `synchronize`.
- **Topology queries (`gmsh.model`):** `getBoundary`, `getAdjacencies`,
  `getEntities`, `getType`, `getParametrizationBounds`, `getValue`.
- **Meshing (`gmsh.model.mesh`):** `setTransfiniteCurve` (with
  `meshType`/`coef` since task 0000), `setTransfiniteSurface`,
  `setTransfiniteVolume`, `setRecombine`, `generate`, `getElements`,
  `getElementQualities`.
- **Groups and output:** `addPhysicalGroup`, `setPhysicalName`,
  `gmsh.write`.

Deliberately **not** used, because DESIGN P2 forbids it: `occ.fragment`,
`removeDuplicateNodes`, bounding-box entity queries.

## Known quirks

### A `$Comments` section is read, kept, and re-wrapped at 255 characters — *verified*
gmsh 4.12.1, 2026-11-02, design session (scripts in its scratchpad).
- gmsh skips an unknown section; a `$Comments` … `$EndComments` block
  after `$MeshFormat` or at the end of the file is read without error.
  Nodes, hexes and physical groups are identical to the file without
  it.
- **On re-save it keeps the block**, in MSH 2.2 ASCII, 4.1 ASCII and
  4.1 binary.  It moves the block near the end of the file and breaks
  every line longer than 255 characters into ≤ 255-character lines.
- Nothing is lost: the block's text with the newlines removed is
  identical before and after.  A one-line JSON value therefore survives
  only if the reader joins its lines again.
- A `$Comments` block inserted into a 4.1 *binary* file (after the text
  `$EndMeshFormat`) is read too.
- **The binary header** (gmsh 4.12.1, 2026-11-02, task 0091): in
  `Mesh.Binary = 1` gmsh writes `$MeshFormat\n4.1 1 8\n`, then the
  integer 1 as 4 bytes (endianness marker, `01 00 00 00` here) and `\n`,
  then `$EndMeshFormat\n`.  The same in MSH 2.2 binary.  So "insert after
  `$EndMeshFormat\n`" places the block after the marker in both ASCII and
  binary files.  gmsh reads the result with identical nodes, hexes and
  physical groups (`tests/io_formats/test_msh_recipe.py`).

### OCC `getBoundary` returns curve end points in tag order — *verified*
For a curve, `gmsh.model.getBoundary([(1, c)], oriented=False)` lists its
two end points in **ascending tag order**, not start → end.  Read the
start from the curve's own parametrisation instead: the end point at the
lower parameter bound.  Implemented in `corners.curve_endpoints`
(`hexmesh/assembly/corners.py`).  Found during task 0000.  Matters for
orienting progressions (tasks 0000–0002).

### Re-applying transfinite curves overrides earlier gradings — *verified*
`setTransfiniteCurve(tag, n)` without `meshType`/`coef` resets the curve
to uniform.  Face builders set radial progressions, and `Assembly.mesh()`
used to re-apply every curve as `(tag, n)`, which silently dropped
`mprg`.  Measured: last/first radial cell ratio 1.000 for `mprg = 1.3`.
Fixed in task 0000: one record per curve, and conflicting records raise.

### Construction points become stray mesh nodes — *verified*
Face builders leave helper points (arc centres) that bound nothing.  Left
in the model, they become isolated mesh nodes.  `Assembly.fill` removes
every 0-D entity with no adjacencies after filling (`assembler.py`).

### `occ.fragment()` is OCC-version-dependent — *verified*, legacy only
- 4.12.1 / OCC 7.6.3: fragment on the legacy Y-junction fails with "Could
  not fix wire in surface N", whether `healShapes` is on or off.
- 4.15.2: fragment succeeds but renumbers entities, so bbox-based tag
  recovery goes stale.  The mesh comes out as tets and prisms, with zero
  hexes.

Cause of the 10 `TestYJunctionQuality` failures, which were removed with
the legacy code in task 0017 (last legacy commit: tag `legacy-final`).  It is the reason
behind DESIGN P2, and the wye is being rebuilt as a block layout instead.

### Plate filling is chaotic at rounding level (gmsh 4.12.1, task 0141, 2026-11-11) — *verified*

A pipe tee (R 0.02, steel shell 0.003, branch r 0.012) at direction
`[-1, 0, -1.2246e-16]` (−sin π), up `[0, -1, 0]`: one junction face
(two lines and two splines, 3 × 16 mm) fails in `addSurfaceFilling`
("Could not build surface filling") at gmsh's defaults.  At direction
`[-1, 0, 0]`, `+1.2246e-16`, `-1e-12` … `-1e-6` it builds.

- The face's curves, sampled from OCC, agree between the passing and the
  failing case to 1e-17; hexmesh's frames, corner order and block layout
  are the same.  So it isn't a sign or `atan2` flip in hexmesh.
- In the failing model: every `degree` (2–10), `numPointsOnCurves`
  (5–30), `maxDegree` 10 and `maxSegments` 20 fail too, and so do copies
  of the four curves; `tol3d` 1e-6 and 1e-3 build (1e-5 fails), and so
  do both B-spline fillings.
- The four curves alone, written to BREP and read back, build at every
  tolerance: the text format changes the last bits.  So there is no
  minimal file; the reproduction is the tee (task 0141).
- hexmesh's workaround (`blocks.BlockLayout._plate`): the default plate
  first, so every face that builds today is unchanged; a refused plate
  is retried at `tol3d` = 1e-6 then 1e-3 of the face's extent, with
  gmsh's messages off for the attempts that may fail.  Here the first
  retry builds (`tol3d` 1.65e-8 m); the mesh is within 1.8e-4 R of the
  `[-1, 0, 0]` tee's, worst minSICN 0.178 in both.
  Since task 0139 every plate starts at `tol3d` 1e-3 of the face's
  extent (relative `tol2d` too), and a refused one is retried at 1e-6.

### A free plate is a different surface in each OCC version (gmsh 4.12.1 / OCC 7.6.3 and 4.15.2 / OCC 7.8.1, task 0145, 2026-11-11) — *verified*
The gmsh 4.15.2 wheel `pip install` gives is built with OCC 7.8.1;
4.12.1 with 7.6.3 (`General.BuildInfo`).  The same model, each 4.12.1
surface node's distance to the 4.15.2 surface of the same tag
(`getClosestPoint`), as a fraction of the model's size:

| surface | tee r/R 0.5 | 35° lateral r/R 0.9 | duct taps (4 kit cases) |
|---|---|---|---|
| `addPlaneSurface` | 2e-17 | 5e-17 | ≤ 1.3e-16 |
| `addBSplineFilling` (Stretch) | 3e-16 | 4e-16 | ≤ 3.4e-16 |
| `addSurfaceFilling` with `pointTags` (tee walls) | 4.6e-5 | 3.6e-5 | (none) |
| `addSurfaceFilling`, no points (interior) | **3.3e-3** | **1.5e-2** | **3.4e-4 – 8.2e-3** |

No curve node moves.  The free plates move the junction's interior
nodes and its quality with them.  At the tee r/R 0.5, meshed
non-orthogonality is 63.1° on 4.12.1 and 61.4° on 4.15.2.  The 35°
lateral goes from 72.8° to 73.4°, and the offset set-on PCF case from
min SJ ≥ 0.1 to 0.088.  Those were three CI failures on 4.15.2.
**hexmesh's answer:** the tee's interior faces are Stretch B-spline
fillings (`Tee.layout`: `lay.filling = "Stretch"`), as the wye's and the
cube's.  The tee's versions then agree to ≤ 1.1e-4 of the size (the
pinned wall plates); min SJ is unchanged and max non-orthogonality equal
or better (12 junction examples).  This changes the interior faces only.
Task 0051's step 8 kept the pinned plates on the tee's *walls*, and they
stay.  The duct taps (`DuctTap`) still fill their interior faces with
free plates, which differ by up to 8.2e-3 of the size between the
versions, so their meshes do too.  No test fails on either version (a
follow-up).

### Filled OCC surfaces deviate from true geometry — *verified*
About 3 % of the radius on a 30° bend slab, and about 21 % on a 90° slab
(DESIGN §6).  Hence "exactness lives in curves and nodes": every node sits
on an exact curve, and filled surfaces only carry faces between them.

**Transfinite interior nodes land on the filled surface, not on the
interpolated cylinder.**  This applies to a straight slab with several
axial layers.
- **Setup:** the side surface is `addSurfaceFilling` between two exact 90°
  arcs and two straight axial lines, exactly a quarter cylinder.
- **What happens:** the interior wall nodes are placed on the OCC plate,
  which sags up to **1.08 % of R** (at ~30° from a corner).
- **Independent of refinement:** the same 0.98922 R minimum at `nang` 6
  and 24, and at 16 axial layers.  It is a surface-shape error, not a
  resolution error.
- **Exact alternatives:** `addBSplineFilling(loop, type="Stretch")` (the
  ruled `_ruled` that miter slabs use) puts every wall node on the
  cylinder to 4e-16 R, as does one station per axial layer.  Min SICN is
  unchanged in both cases.
- **Consequence (task 0020):** laminar pipe flow through `Straight` runs
  had a Δp error stuck at +2.6 %.  The sagged section's area accounts for
  it within 0.1 %.
- *Verified* 2026-10-26, gmsh 4.12.1.
- **Fixed (task 0025, 2026-10-26):** every straight slab now uses the
  ruled `addBSplineFilling(type="Stretch")` side surfaces.  Wall and
  interface nodes of every conformance-kit case lie on their analytic
  surface to ≤ 2.2e-15 R, where they were 4.0–6.9e-3 R off before.  Block
  layouts (`blocks.py`) use the same ruled filling for arc/line/arc/line
  faces, which also puts the tee's run-wall nodes on the cylinder.

### `Progression` nodes are ~1e-9 L off the closed form — *verified*
4.12.1.  `setTransfiniteCurve(c, n + 1, "Progression", q)` on a straight
line of length L puts node i at L(qⁱ − 1)/(qⁿ − 1) only to about
**1e-9 L** (1.2e-9 for n = 5, q = 1.3; 9.7e-10 for n = 10, q = √1.3; the
same for L = 1, 0.3, 0.1).  Uniform curves (q = 1) are exact to 1e-16.
Presumably the nodes come from numerically integrating the spacing law.
Consequence: a mesh and its `refined(k)` agree at the coarse nodes only to
~1e-9 L on graded curves, and transfinite interiors inherit it (task 0026;
`tests/assembly/test_refined.py` gates at 1e-8 R).  Measured 2026-10-26.

### Transfinite volumes need exactly 5 or 6 bounding surfaces — *verified*

- gmsh 4.12.1, 2026-10-27, task 0030.
- A hex whose top face is split into two surfaces, with explicit corners
  on both `setTransfiniteSurface` (for the 5-curve side faces) and
  `setTransfiniteVolume`, fails at `generate(3)` with "Transfinite
  algorithm only available for volumes bounded by 5 or 6 surfaces".
- Surfaces allow more than 4 boundary curves when the corners are given;
  volumes do not allow more than 6 faces.  A block face cannot be shared
  half-and-half by two neighbouring blocks.  Every block face must be a
  whole face of exactly one neighbour, so a split between two blocks has
  to run through the whole layout.
- Reproducer: `split_face.py` in the task 0030 notes.
- **Compound meshing doesn't lift the limit** (gmsh 4.12.1 and 4.15.2,
  2026-11-09, task 0116 B2).  The same 7-face box, with
  `mesh.setCompound(2, [top0, top1])`, and with `setCompound(1, …)` on
  the split top curves, fails at `generate(3)` with the same message, on
  both versions.  So does `Mesh.CompoundClassify` 0.  `setCompound`
  changes how the surfaces are meshed, not how many faces the volume
  has.  The 6-face control in the same script (top one 6-curve surface)
  meshes 64 structured hexes on both.
  - Reproducer: `evidence/gmsh_compound_transfinite.py` (variants `six`,
    `plain`, `compound`, `recombine`).

### 4.15.2 writes a few coordinates one ulp from 4.12.1's (task 0119, 2026-11-10) — *verified*

The helical pipe's nang 8 mesh (`validation/helical_pipe/run.py`, a
`SplinePipe`), written as MSH 2.2 by gmsh 4.12.1 and 4.15.2: the same
node tags, elements and physical groups, and 20 of 109 516 node lines
whose last digit differs (at most 1.4e-17 m).  The `$Comments` block
differs too (it names the gmsh version).  So the file bytes are not a
fingerprint across gmsh versions.  The volunteer tool's mesh hash
(`validation/volunteer.py`) uses physical names, elements, and node
coordinates rounded to 1e-12; with it, the nang 12 mesh hashes the same
on both versions (`b3e271a7…`); on one version, two writes were
byte-identical.  A 0117-sized OCC case
was byte-identical across the two versions (above): this shows up only
in larger or curved meshes.

### Hand-written hexes between OCC volumes (gmsh 4.12.1 and 4.15.2, task 0117, 2026-11-10) — *verified*

A discrete volume (`addDiscreteEntity(3, …)`) filled with hand-written
hexes (`addNodes`, `addElementsByType`) can sit between transfinite OCC
volumes, sharing their port surfaces' nodes by tag.  Tutorial x2 says
"only built-in CAD entities can be hybrid … OpenCASCADE does not support
this feature"; that didn't bite here:
- `addDiscreteEntity(3, -1, [OCC surface tags…, discrete wall])` is
  accepted, and `getBoundary` returns those surfaces.  Declaring no
  boundary works the same.
- The hexes reference the OCC surfaces' node tags (read with `getNodes`
  after meshing) and survive `write` (MSH 2.2 and 4.1), a re-read,
  `gmshToFoam` and `checkMesh` (v2406): one region, conformal, no
  `removeDuplicateNodes`.  A discrete wall surface carrying quads joins
  the straights' wall group as one connected OpenFOAM patch.
- The `.msh` is byte-identical on a rerun, and between 4.12.1 and
  4.15.2.
- Order: mesh the port surfaces first.  A second `generate(3)` leaves
  the written block in place and conformal; `refine()` splits it with
  the rest, conformally.
- `setOrder(2)` makes the written hexes Hex27, but a discrete wall has
  no geometry: its high-order nodes sit on the chords (0.981 R at
  `nang` 4), so the writer has to place them.

Evidence: `evidence/gmsh_discrete_block.py` (run from the repository with
`PYTHONPATH=.`; `--foam` adds the OpenFOAM step).

### A sub-partitioned face can't share entities with an uncut one (gmsh 4.12.1 and 4.15.2, task 0116 B1, 2026-11-09) — *verified*

Box A's face x = 1 is one surface.  Boxes B1 and B2 meet it with the
same face cut at y = 0.5.  On both versions:
- **`occ.fragment`** makes the entities shared by cutting A's face, so A
  is bounded by 7 surfaces.  `setTransfiniteAutomatic` then leaves A
  out, and gmsh meshes it with tetrahedra and pyramids: 170 boundary
  quads against 160 expected.
- **Distinct entities** (built-in kernel, every block transfinite with
  matching counts): A's face and B's faces carry coincident but separate
  nodes.  The mesh isn't conformal: 224 boundary quads against 160.
- **Distinct entities, then `mesh.removeDuplicateNodes()`:** conformal.
  128 hexes, 225 nodes (the 9 × 5 × 5 grid), 160 boundary quads.  The
  interface surfaces' quads stay on the duplicate geometric entities,
  so physical groups and the writer must leave them out.  DESIGN P2
  forbids this route today (see *Features used*).
- Reproducer: `evidence/gmsh_subpartitioned_port.py` (variants
  `occ-fragment`, `geo-raw`, `geo-coherence`).

### Filling choices for long curved block faces — *verified*

- gmsh 4.12.1 / OCC 7.6.3, 2026-10-27, task 0030 (wye).  The faces are
  four-sided, bounded by splines, arcs and degree-1 B-splines, and span
  2–3 R.
- **Plate (`addSurfaceFilling`)** sags up to **0.66 R** inside the
  intended wall.  The fillings of mirror-image loops are not mirror
  images: surface nodes differ by up to 3 % of R, while curve nodes agree
  to 6e-15 R.
- **Plate with `pointTags`** (points pushed onto the wall) is fragile.
  OCC sometimes rebuilds a boundary edge as new curves with no end points,
  which breaks conformity ("curve N has 0 end points" in our corner
  lookup).  Denser constraint grids made it worse: inverted cells at
  5 × 5, "Curve loop is not closed" at 9 × 9.
- **`addBSplineFilling(type="Coons")`** fails with "GeomFill_BSplineCurves:
  invalid filling style".
- **`addBSplineFilling(type="Curved")`** and **`"Stretch"`** both work.
  Mirror-image loops give mirror-image surfaces (nodes agree to 1e-14 R).
  `Stretch` gave the better cells (min scaled Jacobian 0.43 vs 0.27–0.38
  at nang 6) and is what the wye uses.  Neither follows a curved wall
  closely: about ±20 % of R on the wye's patches.

### Wall surfaces through analytic points — *verified*

gmsh 4.12.1 / OCC 7.6.3, 2026-10-29, task 0051 (tee and wye wall faces).
The goal: a face bounded by the layout's existing curves whose interior
lies on an analytic wall.

- **`addBSplineSurface(…, wireTags=[loop], wire3D=True)`** (and
  `addTrimmedSurface`) is exact, but **not conformal**.
  - The surface interpolated a projected 17 × 17 grid.  Interior nodes
    were within 1e-7 R of a cylinder on an isolated patch, against 3e-3
    for Stretch filling.
  - OCC projects the wire onto the surface and bounds the face by **new
    curves**: in the tee, surface 117 had curves 157–160, not the
    layout's.  Its neighbours don't share them, they get no transfinite
    constraint, and the volume fails ("Incompatible surface 117 in
    transfinite volume 7").
  - With the patch ending exactly on the wire: "Could not fix wire in
    surface N" or "Could not create wire".
- **Plate with `pointTags`** (Coons grid between the edges, interior 7 × 7
  points projected onto the wall, `tol3d` 1e-6 × face size,
  `maxDegree` 8, `maxSegments` 9) keeps the loop's curves.
  - **Tee:** reliable.  Wall nodes within 3.0e-4 R (r/R 0.5) and
    1.3e-4 R (r/R 0.9) at `nang` 4 and 8, including the oblique kit
    case, against 2.6–3.2 % before.  Cell quality unchanged; build +0.3 s
    per tee.  `BlockLayout._wall_surface`, used by `Tee`.
  - **Wye:** erratic, as in task 0030.  The best setting left 1–3 % of R
    on the hub's top and bottom and 5–9 % on the crotch face, which
    contains the crease.  Mirror-image faces differed: 0.0006 R vs
    0.46 R.  Other settings: 13 × 13 points, `numIter` 6, and
    `numPointsOnCurves` 40 failed to build; `degree` 2 and `anisotropic`
    didn't help.  Not used for the wye: its nodes are projected instead
    (next section).

### Transfinite surfaces: parameters from averaged opposite sides; moved curve nodes stick — *verified*

gmsh 4.12.1, 2026-11-11, task 0088 (decision 0005).  Scratch script: the
O-H circle face cut into a 2×2 core and 8 ring patches, against
`build_oh_circle`, `nang` 4/8/24.

- **The 2-D transfinite fill (`generate(2)`) parametrises a patch by the
  averaged segment lengths of its opposite sides**: node i's u is the
  cumulative ½(|b_i b_{i+1}| + |t_i t_{i+1}|) over bottom b and top t,
  normalised; v likewise from left and right.  Coons with these u, v
  reproduces gmsh's patch interior to 7e-16 R.  The four other choices
  (one side's own fractions, either pair; the fractions averaged) miss by
  1e-5 to 1.3e-4 R.  So a sub-patch of a Coons patch is *not* the
  restriction of the whole when its new side (a cut) is spaced unlike the
  side it faces: the averaging mixes them.  On the whole O-H core the
  opposite sides are mirror images, so the averaging changes nothing.
- **Explicit corners don't change it**: `setTransfiniteSurface(s,
  "Left", corners)` with the first two sides on the original boundary
  gives the same result.
- **1-D nodes moved between `generate(1)` and `generate(2)` stick**:
  `setNode(tag, xyz, [t])` on a straight line's interior nodes (t the
  line parameter of the new position), then `generate(2)`: the nodes stay
  (0.0 shift) and the patches are filled from them.  `generate(2)` keeps
  an existing 1-D mesh.
- **What makes the partitioned face exact**: move the cut lines' 1-D
  nodes onto the full patch's grid line after `generate(1)`, then each
  sub-patch's interior nodes onto the full patch's grid after
  `generate(2)` (with `getParametrization` for their (u, v)).  Result:
  identical node and quad counts, identical connectivity, max shift
  2.7e-15 R (`nang` 4, 8, 24; `mprg` 1, 1.2, 1.05).
- Construction points (arc centres, the centre point) get a mesh node
  each; compare only the nodes elements use.
- **Curved faces are filled in their own parameter space** (same task,
  whole assemblies): the interior nodes of a curved transfinite face (a
  ruled B-spline side face of a multi-layer `Straight`) are placed by
  TFI in the face's (u, v), then evaluated on the face.  A half face is
  parametrised differently from the whole, so the cut mesh differs from
  the 4-corner one there by 1.4e-7 R; the 4-corner mesh is itself
  1.3e-7 R off the exact extrusion, the cut one 2.7e-9 R.  Faces with
  one layer per slab carry no interior nodes, and planar faces are
  exact.
- **`setOrder(2)` places high-order nodes at the parameter midpoint of
  the CAD entity**: on a curve, the parameter midpoint between the end
  nodes, so a half B-spline's mid-edge nodes differ from the whole's
  (4e-4 R on a `Transition` station); copying them from the whole curve
  (meshed as a construction curve, whose line elements are raised too)
  fixes it.  On a B-spline filled face the mid-face nodes differ the
  same way and are left (4e-4 R; circular arcs: 3e-13 R).

### Moving surface nodes before volume meshing — *verified*

gmsh 4.12.1, 2026-10-29, task 0051 (decision 0029).  `Assembly.mesh()`
runs `generate(2)`, moves junction wall nodes onto the analytic wall with
`mesh.setNode`, then `generate(3)`.

- **Transfinite volumes use the moved positions.**  After `generate(3)`
  every projected wye and tee wall node is on the analytic wall to
  1e-15 R, and the volume interior follows (no folded cells at `nang` 4–32).
- **The OCC surfaces stay as built**: Stretch fillings (wye) or plates
  (tee), 3e-4 to 16 % of R off the wall.  Anything that reads the geometry
  (`getValue`, `getClosestPoint`, CAD export) sees those, not the mesh.
- **`setNode(tag, xyz, [])` keeps the old parametric coordinates**, which
  no longer match the node.  `getNode` returned the same (u, v) before
  and after the move on a cylinder face; passing new (u, v) is the only
  way to change them.  Anything that re-evaluates nodes from (u, v) on the
  OCC surface (mesh optimisation, `Mesh.SecondOrder` with curved
  elements) would undo or distort the projection.
- **`generate(3)` renumbers the surface nodes** in the assembly
  (`Mesh.Renumber` is 1 by default): of 3161 nodes after projection, 48
  kept both tag and position (60° wye kit model, `nang` 8).  A single
  OCC cylinder kept all its tags.  Match nodes across volume meshing by
  position (`Assembly._check_projection` does).

### Non-uniform `affineTransform` renumbers points and curves — *verified*
4.12.1 / OCC 7.6.3.  `occ.affineTransform` with a non-uniform scale keeps
the surface tags but gives the transformed surface's points and curves
new tags.  Tag-based corner identity (DESIGN §6.1) then breaks.  Found in
task 0012 (stretched miter cut faces).  The fix: build stretched faces
directly, through the `stretch=` argument of the face builders
(`sections/_gmsh_helpers.add_conic_arc`).

### `addEllipseArc` rejects arcs symmetric about the major axis — *verified*
4.12.1 / OCC 7.6.3.  `occ.addEllipseArc(start, centre, major, end)` fails
when the end points are mirror images about the major axis, which is
exactly the case for a stretched O-H arc.  Found in task 0012.  Stretched
arcs are built instead as exact rational quadratic B-splines: the
circle-arc NURBS with stretched control points, middle weight
√((1 + cos Δ)/2) (`add_conic_arc`).

### Stretch filling between an ellipse arc and a circle arc is the exact cylinder (gmsh 4.12.1, task 0063, 2026-11-09) — *verified*
4.12.1 / OCC 7.6.3.  Take a cylinder cut obliquely (a shoe tap's hole on
a duct face, at 30–90°).  Join a quarter of the cut, built with
`add_conic_arc` (a rational quadratic B-spline), to the matching quarter
of a normal section (`addCircleArc`) by two lines along the axis.
`occ.addBSplineFilling(loop, type="Stretch")` on that loop is the
cylinder to 2e-15 R over a 21 × 21 parameter grid.  The conic's
parameter matches the circle's, so the filling's rulings run along the
axis.  `blocks.ArcAbout(stretch=…)` relies on it: `BlockLayout._surface`
treats such an edge as an arc for the ruled-cylinder test, and the kit's
round shoe has wall nodes on the cylinder to 3e-15 without projection.

### `occ.getBoundingBox` pads by the OCC tolerance — *verified*
4.12.1 / OCC 7.6.3.  For a point, the box corners are about 1e-7 off its
coordinates.  Reading a coordinate from either corner put points 3e-8 off
the exact ellipse.  The box centre is exact (error 1e-17), and it works
before `synchronize`.  It is used only to read the coordinates of a
point whose tag is already known (`add_conic_arc`), never to find
entities.  Found in task 0012.

### Plate filling fails between nearly identical arcs — *verified*
4.12.1 / OCC 7.6.3.  `occ.addSurfaceFilling` on a 4-sided loop whose two
long sides are B-spline arcs less than about 0.2° apart produces an
invalid surface.  The volume then has a hole and meshing fails.
`occ.addBSplineFilling(loop, type="Stretch")` works on the same loop;
`type="Coons"` fails.  It shows up between the tilted stations of a miter
segment.  Prism slabs use Stretch filling (`sweep._ruled`), with a
regression test in `tests/fittings/test_miter.py`.  Found in task 0012.

### A plane face can replace an edge with one that has no end points (gmsh 4.12.1, task 0061, 2026-11-09) — *verified*
4.12.1 / OCC 7.6.3.  In an offset tee (r/R 0.3, h/R 0.6, nang 8),
`occ.addPlaneSurface` on a loop of four lines produced a surface whose
boundary listed a new curve (157), a `Line` along an existing edge (147)
whose `getBoundary` is empty.  Our corner lookup then raises "curve 157
has 0 end points".  The four points are exact (coplanar to 1e-18) and the
same loop, built alone or after a `.brep` round trip of the model, gives
a normal face.  `Geometry.OCCAutoFix 0` doesn't help.  It is erratic:
h/R 0.59 and 0.61 mesh.  Nearby offset tees also fail with failed
B-spline fills ("GeomFill_BSplineCurves: Courbes non jointives") and
folded wall projections.  All the failures have h > 1.38 r (the branch
clear of the main's top line); `Tee` rejects h > r
(`TEE_MAX_OFFSET_RATIO`).  Evidence: `validation/tools/tee_offset.py
--map`.

### `removePhysicalGroups([])` removes every group — *verified*
`gmsh.model.removePhysicalGroups(dimTags)` with an **empty** list removes
all physical groups; the docstring says so ("If `dimTags' is empty, remove
all groups").  Without groups, `gmsh.write` saves every element (points,
lines, quads, hexes) with physical tag 0, and `gmshToFoam` puts the whole
boundary in one `patch0`.  Guard the call with `if dimTags:`.  gmsh
4.12.1, 2026-10-25.  Hit by `Assembly.write_openfoam` on single-material
meshes, which have no interface groups to drop; found and fixed in task
0009, with a regression test in `tests/io_formats/test_openfoam_output.py`.

### `occ.synchronize` costs time proportional to the model — *verified*
4.12.1 / OCC 7.6.3.  Each call rebuilds the GMSH model from the whole OCC
model.  On a serpentine of straights and 180° bends, 1928 calls took
304 s at 1050 volumes (0.16 s per call), and the build grew as
volumes^1.73.  With 4 calls per assembly the same network builds in
19.8 s (task 0036, 2026-10-27; `benchmarks/build_time.py`).

### `occ.remove` costs time proportional to the model, per point — *verified*
4.12.1 / OCC 7.6.3, task 0036, 2026-10-27.  About 3.9 ms per removed
point at 2100 volumes, whether removed one call at a time or all in one
call (one call removing 2900 points: 19.7 s), before or after a
synchronize.  Removed tags are not reused: the next `addPoint` gets a new
tag.  hexmesh therefore makes fewer construction points (a sweep shares
one arc centre per corner height) and removes them in one call.

### What works before `synchronize` — *verified*
4.12.1 / OCC 7.6.3, task 0036, 2026-10-27.
- **OCC calls work on unsynchronized OCC entities:** `addCurveLoop`,
  `addPlaneSurface`, `addSurfaceFilling`, `addBSplineFilling`,
  `addSurfaceLoop`, `addVolume`, `remove`, and `occ.getBoundingBox` (its
  centre is a point's exact coordinates).  A whole assembly is built
  with none in between; the meshes are identical node for node (66 kit
  cases and examples).
- **`gmsh.model` queries and mesh constraints need one:** `getBoundary`,
  `getValue`, `getParametrizationBounds`, `getType`, `setTransfinite*`,
  `setRecombine`.  hexmesh records curve end points and kinds when it
  creates curves (`hexmesh/_occ.py`), so it never queries during a build.
- **Constraints survive a later synchronize:** a transfinite curve keeps
  its node count after a synchronize that adds unrelated entities.  (The
  old comment in `corners.py` said it may be reset; not reproduced.  Not
  tested: an entity that OCC itself modifies, e.g. by a boolean.)
- **OCC keeps a curve's start where hexmesh put it:** for `addLine(a, b)`,
  `addCircleArc(a, c, b)`, `addSpline([a, …, b])` and
  `addBSpline([a, …, b])` the start (lower parameter bound) is `a`, and
  `getType` gives `Line`, `Circle`, `BSpline`, `BSpline`.  Checked on
  every curve of every kit case (`tests/assembly/test_build_sync.py`).

### gmsh 5.0.0: what changed for hexmesh (task 0258, 2026-12-22) — *verified*
gmsh 5.0.0, PyPI wheel (its changelog: official builds use OCC 8.0.1),
released 2026-12-18, against
the apt 4.12.1.  Evidence: CI run 51075202120 (161cc84), where every job
that installed 5.0.0 failed the same 187 tests and the 4.12.1 job passed;
then a scratch venv with `gmsh==5.0.0` (the wheel's
`share/doc/gmsh/CHANGELOG.txt`, the docstrings, small scripts).
- **`getElementFaceNodes` has a new signature.**  4.x:
  `getElementFaceNodes(elementType, faceType, tag=-1, ...)` returns one
  array.  5.0: `getElementFaceNodes(elementType, tag=-1, ...)` returns
  `(nodeTags, faceSizes)`, every face of each element in canonical order.
  The old behaviour is `getElementFaceNodesByType(elementType, faceType,
  ...)`, which is new in 5.0.  The changelog lists this under
  *Incompatible API changes*.  hexmesh had one call, in the conformance
  kit (`_boundary_faces`: `getElementFaceNodes(5, 4)`).  Under 5.0 the
  `4` is read as an entity tag, which explains both failures:
  - **173 × `'tuple' object has no attribute 'reshape'`**: cases with
    a volume 4 get the tuple back;
  - **5 × `Volume 4 does not exist`**: the H-layout straights have fewer
    than four volumes.

  Not an OCC or numbering change, and no other getter changed type:
  `getNodes`, `getElements` and `getElementQualities` return what 4.12.1
  returns (arrays, and a list of arrays from `getElements`).
- **The default `.msh` is MSH 4.2** (`Mesh.MshFileVersion` reads 4.2
  after `initialize()`).  The changelog calls it "new revision 4.2 of
  the MSH format".  `Assembly.write` kept gmsh's default, so it wrote
  4.2: 7 failures in `test_export_formats` (6 × `not ASCII .msh 4.1:
  ['4.2', '0', '8']`, and the lost-group check) and 2 in
  `test_msh_recipe` (the header and the binary layout).  173 + 5 + 9 =
  187.  `write_openfoam` sets 2.2 and was unaffected.
- **hexmesh 0.9.0 still runs for a user.**  A clean venv with gmsh
  5.0.0 and the `v0.9.0` tree on `PYTHONPATH` runs the README's insulated
  tee: 13 164 cells, as on 4.12.1, and `write_openfoam` writes MSH 2.2.
  Only `write()` to `.msh` changes, to MSH 4.2, and FEniCSx's reader
  wants 4.1.  The nodes move: the largest displacement against 4.12.1 is
  1.45e-4 m, at a core radius of 0.1 m (outer radius 0.148 m), about
  0.1 % of the radius.  Node and element counts and tags are the same.
  This is the OCC 7.6.3 → 7.8 difference 4.15.2 already shows: 5.0.0's
  nodes equal 4.15.2's to rounding (*Versions*).
- Other incompatible changes in the changelog (boolean results, renamed
  transfinite `*_HWall` laws, `getFaces`, basis-function keys) touch
  nothing hexmesh calls.

### gmsh 5.0.0's automatic sweeps: pipes and bends as hex, junctions not (task 0263, 2026-12-23) — *verified*
gmsh 5.0.0 PyPI wheel (`.nox/tests-gmsh5`), scratch scripts with the
plain gmsh API and no hexmesh.  Sources: `RecombineAll` and
`Mesh.Algorithm` 8 (quads), `MeshSizeMax` 0.02 at R = 0.1.
`setExtrudedAutomatic` is new in 5.0; `setTransfiniteAutomatic` is
in 4.12.1 already.  Quality is gmsh's `minSJ`
(`getElementQualities`); conformity is "`removeDuplicateNodes`
removes nothing".

| Case | Cells | Swept | gmsh min SJ |
|---|---|---|---|
| straight cylinder | 4600 hex, 100 prism | yes | 0.215 |
| 90° bend (`addPipe`, line + arc + line) | 6072 hex, 132 prism | yes | 0.215 |
| 3 layers, straight (concentric cylinders fragmented) | 6275 hex, 50 prism | all 3, conformal | 0.183 |
| 3 layers, bend, `addPipe` of the fragmented profile | — | fails: `Could not find extruded vertex` (also separately swept faces, `CorrectedFrenet`) | — |
| 3 layers, bend by `extrude` + `revolve` + `extrude` | 16566 hex, 132 prism | all 9, conformal | 0.170 |
| equal tee, fused | 75830 tet, 3056 pyramid | none | 0.134 |
| equal tee, 3 arms + junction block | arms 6576 hex, 96 prism; junction 13998 tet, 725 pyramid | arms only | 0.198 |
| reducing tee r/R 0.5, likewise | arms hex; junction 12249 tet, 636 pyramid | arms only | **−0.161** |
| equal tee, `setTransfiniteAutomatic` | — | fails: "non-manifold quadrangle boundaries are not supported" | — |
| equal tee, junction with `Recombine3DAll` (Delaunay) | junction 6470 tet, 274 pyramid | arms only | 0.198 |
| equal tee, fused, `SubdivisionAlgorithm` 2 (all hex) | 572248 hex | — | **−3.97** |

- The source keeps 4 triangles (the quad algorithm's), so a few prisms
  run along every sweep; `SubdivisionAlgorithm` 1 didn't remove them.
- The worst cells are the source's unstructured quads; an O-grid
  source built by hand (transfinite patches) would sweep as well.
- hexmesh's meshes on the same measure, gmsh 4.12.1 and 5.0.0 alike:
  `smooth_bend` 6528 hex, min 0.809; `insulated_pipe` 10800 hex,
  0.813; `equal_tee` 8000 hex, 0.575; `tee` 7464 hex, 0.566.

### Default MSH output version is 4.1 (4.2 from gmsh 5.0.0)
gmsh 4.x writes MSH 4.1 unless `Mesh.MshFileVersion` is set; gmsh 5.0.0
writes MSH 4.2 (see *gmsh 5.0.0* below).  For
OpenFOAM this turned out **not** to matter: v1912 `gmshToFoam` reads 4.1
and 2.2 with identical results (task 0005).  `Assembly.write_openfoam`
writes 2.2 anyway, which every OpenFOAM line reads, and restores the
option afterwards.  `Assembly.write` keeps gmsh's default.
(Corrected 2026-10-25; this entry earlier said "nothing in hexmesh sets
it" and implied 4.1 was a problem.)

### Second-order hexes: `setOrder(2)` on transfinite meshes (gmsh 4.12.1, design session, 2026-10-31)

Probe: examples meshed with `Assembly.mesh(3)`, then
`gmsh.model.mesh.setOrder(2)`.  Script in the design session's scratchpad
(not kept); numbers below.

- **It works on transfinite hex meshes.**
  - Hex27 / Quad9 by default; Hex20 / Quad8 with
    `Mesh.SecondOrderIncomplete = 1`.
  - First-order nodes keep their tags and positions.
  - Takes 1.4–8 s (bend, tee, wye, stenosis).
- **New nodes go onto the OCC surface.**  On walls whose OCC surface is
  the true one (straight, bend, the stenosis loft), the high-order nodes
  are on it to 1e-14, with no invalid elements.
- **Projected walls (decision 0029) are not exact.**  The OCC surface
  there isn't the analytic one, and `setOrder` doesn't know about
  hexmesh's projection:
  - **tee:** high-order nodes up to 7.8e-4 R off the analytic surface
    (the linear chord midpoints are 1.5e-2 R off);
  - **wye:** up to **0.16 R** off, worse than the linear chords
    (0.036 R), and 32 hexes invert.
- **Re-projecting the high-order wall nodes** with the fitting's
  projector puts them on the analytic surface (to 1e-15):
  - **tee:** valid, min scaled Jacobian 0.536 (as linear);
  - **wye:** 36–52 hexes invert, all touching the projected wall.
    Recomputing face and body nodes from the Hex20 serendipity
    interpolant doesn't help (36).
  - **The wye gets worse with refinement** (`nang` 6 / 12 / 24:
    36 / 180 / 1044 inverted).  The worst chord-midpoint offset stays
    0.039 R at every resolution, so it is not curvature sag.  Likely
    cause (not verified): near the wye's creases, the union projector
    sends a chord midpoint onto the other tube.  A crease-aware rule
    (project onto the tube the edge's end nodes lie on) would be the
    first thing to try.
- **gmsh's high-order optimisers undo the projection:**
  - `optimize("HighOrder")` restores validity on the wye (min SJ 0.21)
    but pulls the wall nodes, vertices included, back onto the OCC
    surface (0.16 R off);
  - `"HighOrderElastic"` does the same and leaves 20 inverted;
  - with `Mesh.HighOrderFixBoundaryNodes = 1`, `"HighOrder"` hadn't
    finished after 11 min on 5.7 k hexes, so it was stopped.

  Don't run them on projected fittings.
- **Quality numbers:** `getElementQualities(…, "minSJ")` on high-order
  elements is computed over the whole element (Bézier bounds), not at
  the corners.  It isn't comparable to hexmesh's corner SJ (smooth
  bend: 0.809 linear vs 0.184 second order, both valid).

### Second-order hexes in hexmesh: what the implementation found (gmsh 4.12.1, task 0076, 2026-11-05) — *verified*

Follows the design probe above.  Evidence: `tests/assembly/test_second_order.py`
and the task file's measurements.
- **`setOrder(2)` leaves interior edges straight, even on transfinite
  volumes.**  It puts boundary high-order nodes on the OCC surfaces.  In
  a tight bend, a thin shell's interior axial edges are then chords
  while its walls are arcs, and the hexes fold:
  - `lagged_duct` Bend1: 72 of 1872 hexes;
  - `insulated_route` Elbow6: 16;
  - `pipe_rack` Elbow1: 24.
  All of these are in 6 mm steel shells with 2 radial cells.
  hexmesh places every high-order node between two bend stations itself:
  its station counterpart, rotated about the bend axis by half the slab
  turn.  That makes them exact, and all three examples are valid.
- **Re-projecting with the fitting's own projector is enough for tees.**
  - High-order wall nodes go onto the tube union to round-off.  With
    gmsh's placement alone they stay about 1e-3 R off, at every level.
  - No hex inverts at k = 1, 2 or 4.  The wall offset between nodes
    falls with refinement: 5.4e-5, 9.8e-6, 4.9e-6 R.
- **Wyes stay invalid.**  The probe's suspect was the union projector
  sending midpoints onto the other tube.  Two things were tried:
  - a crease-aware rule: put each high-order node on the tube all its
    parent corners lie on;
  - a transfinite carry of the wall offsets into the touching hexes'
    interior nodes (Coons on faces, Gordon-Hall in the body).
  With both, the example's inverted hexes, counted at the Hex27 nodes,
  went from 32 to 6 at k = 1, but were 94 at k = 2 and 684 at k = 4.
  The wall offset between nodes stayed about 0.016 R.  The linear
  mesh's own offset grows too (0.030, 0.034, 0.040 R), so the error sits
  where the mesh lines cross the creases, not in curvature sag.
  `Assembly.mesh(order=2)` rejects the wye.
- **Jacobian checks: Gauss points miss what the nodes catch.**  On the
  wye at k = 1, no hex has a determinant ≤ 0 at the Gauss3 points, but
  32 do at the Hex27 nodes.  hexmesh checks both: the element's own
  nodes and Gauss4.
- **`getJacobians` on a surface element in 3-D returns the area
  element.**  Σ w·det over Gauss6 gives the wall area: 2πRL to 1e-7 at
  order 2.
- **Hex20** (`Mesh.SecondOrderIncomplete = 1`) costs nothing extra.
  hexmesh sets the option for the call and restores it.
- **`.msh` 2.2 and 4.1 both carry Hex27 (type 12)**, and the physical
  groups read back unchanged.

### ASCII `.msh` on Windows has CRLF line endings — *verified*
gmsh 4.12.1 (pip wheel) on `windows-latest` writes ASCII `.msh` with
`\r\n`: it opens the file in C text mode.  Binary `.msh` is written in
binary mode, so its header lines end in `\n`.  Evidence: task 0092's
first CI run (GitHub Actions run 41537461766, 2026-11-02).  Every write
that then searched for `b"$EndMeshFormat\n"` failed ("no
$EndMeshFormat"): 97 and 104 failures on Python 3.10 and 3.x, out of
about 2280.  hexmesh now rewrites gmsh's ASCII output to LF right after
`gmsh.write` (`msh_comments.to_lf`), so the file is byte-identical to
Linux's and `gmshToFoam` gets LF (decision 0039).  `msh_comments.insert`
also follows a file's own line ending, for CRLF files hexmesh didn't
write.

### `gmsh.initialize()` on Windows replaces the process's native `PATH` (gmsh 4.15.2, 2026-11-18) — *verified*
gmsh 4.15.2 (pip wheel, Python 3.14.7, Windows 11) rewrites the
process's Win32 `PATH` during `gmsh.initialize()`.  On the development
laptop it went from 1656 characters to 323: eight entries were kept, `C:\`
was added, and the rest, including Rancher Desktop's `docker.exe`
directory, Git and PowerShell, were gone.  It stays that way after
`gmsh.finalize()`.  Python's `os.environ["PATH"]` is not updated and
still shows the full value.  `subprocess.Popen(["docker", ...])`
(with `env=None`) makes Windows `CreateProcess` search the *native*
`PATH`, so any program started after gmsh has run fails with
`FileNotFoundError: [WinError 2]`.  `shutil.which("docker")` still finds
it, because it reads `os.environ`.  Evidence: `python -m
validation.volunteer prepare helical_pipe re3000_n24` meshed, then
failed in `of.convert` → `foam()` → `Popen`.  A probe of
`GetEnvironmentVariableW("PATH")` before and after `gmsh.initialize()`
reproduced it.  Linux is unaffected (`execvpe` uses Python's `PATH`).
Workarounds: give `Popen` an absolute executable
(`shutil.which(argv[0])`) and `env=os.environ`, or reset the native
`PATH` from `os.environ` after `initialize`.

### Transfinite laws: only `Bump` is two-sided (gmsh 4.12.1, task 0084, 2026-11-03) — *verified*
Measured on a unit line, `setTransfiniteCurve(l, n + 1, kind, coef)`,
n = 8:

| law | coef | first cell | last cell | |
|-----|------|-----------|-----------|---|
| `Bump` | 0.2 | 0.05602 | 0.05602 | symmetric; mid cell 0.1934 |
| `Progression` | 1.2 | 0.06061 | 0.21717 | one-sided, geometric |
| `Progression` | −1.2 | 0.21717 | 0.06061 | sign flips the end |
| `Beta` | 0.5 | 0.125 | 0.125 | uniform |
| `Beta` | ±1.5 | 0.0895 / 0.1504 | 0.1504 / 0.0895 | one-sided |

So a side graded toward both walls (the H section's wall grading) needs
`Bump`: coef < 1 refines toward both ends, coef > 1 toward the middle.
`core.grading.bump(n, coef)` models it (node density ∝ 1/(K ∓ x²)) to
within 1.3e-8 for coef 0.05–0.9 and n = 4–33.  For coef 1.5 and 4 the
error is up to 3.3e-7, probably gmsh's own integration.  hexmesh solves
coef from a first cell or an end-cell ratio
(`bump_for_first_cell`, `bump_for_ratio`); the meshed H face's wall cell
is the requested one to 2.5e-8 relative.

### Opposite edges of a transfinite block may differ in grading (gmsh 4.12.1, task 0085, 2026-11-04) — *verified*
A transfinite volume needs equal node counts on opposite edges, not the
same law or coefficient.  The `Switch` core block has uniform edges on
its O-H face and `Bump` edges (the H grading) on the opposite face.  It
meshes, its nodes lie on each face's own curves (to 6e-10), and its min
scaled Jacobian is 0.547–0.577 with a graded H end.  hexmesh's
`BlockLayout` used to force one grading on each class of opposite edges.
An edge marked `own_grading` now keeps its own and joins its class for
the count only.

### Node tags change during volume meshing: `Mesh.Renumber` (gmsh 4.12.1, task 0126, 2026-11-10) — *verified*
`Mesh.Renumber` is 1 by default, and with it `generate(3)` can renumber
nodes that already exist: tags taken after `generate(2)` (or inside
`Assembly._project_walls`) may name other nodes afterwards.  Evidence:
an equal tee's wall face (surface 50); its interior node tags read inside
`_project_walls` were, after `Assembly.mesh()`, the tags of nodes on
curves 184–186, and the face had new tags.  The coordinates stored per
tag stayed consistent within each snapshot.  With `Mesh.Renumber` 0 the
tags stayed on the face.  A single transfinite box kept its tags with
the default, presumably because its numbering had no gaps to close.
**Consequence:** compare node positions across `generate(3)` only
inside one snapshot, or by entity, never by tag; any correction keyed
on node tags must run between `generate(2)` and `generate(3)`, as the
projection does.

### OCC fillings have absolute length tolerances: hexmesh isn't scale-free (gmsh 4.12.1 / OCC 7.6.3, task 0128, 2026-11-11) — *verified*
`gmsh.model.occ.addSurfaceFilling`'s defaults include `tol3d=1e-4`, a
length in model units (signature from `inspect.signature`; `tol2d=1e-5`
is parametric).  hexmesh passes `tol3d` scaled to the face only for the
wall plates (`blocks.py`, `_WALL_TOL * scale`); the interior plates
(`blocks.py` `addSurfaceFilling(loop)`, `corners.py`) take the default.
Evidence, the README tee (`tests/core/test_units.py::_readme`, main radius
0.1 m) with every length × s, nodes compared with the full-size mesh
× s:
- default `tol3d`: drift 7.4e-5 of the size at s = 0.5, 2.5e-4 at 0.05;
  the fill fails ("Could not build surface filling") at s ≤ 0.03.  Cell
  count and min scaled Jacobian unchanged where it builds.
- `tol3d = 1e-4 × s` (patched in a probe): drift 1e-15 at s = 0.5, but
  2.3e-5 at 0.1 and 3.3e-4 at 0.03; it builds at 0.03, and at 0.01 fails
  elsewhere: `GeomFill_BSplineCurves: Courbes non jointives` ("curves not
  joined", `addBSplineFilling`), presumably OCC's fixed
  `Precision::Confusion` (1e-7) on curve ends (*assumed*).
- A wye (`_wye`, no tee plates) is exact (≤ 1e-13) to s = 0.01 and
  drifts 3.9e-6 at 0.001, with or without the patch.
`Geometry.Tolerance` (set to 1e-8 × s) changed nothing.
**Consequence:** lengths are metres and hexmesh is tuned for pipes of
millimetres and up; a scaled-down network is a different mesh, and
junctions below a few millimetres fail.  Making the interior plates'
`tol3d` relative would change full-size meshes (task 0128, question for
design).

**Fixed in task 0139 (2026-11-11), with a second finding: `tol2d` is a
length too.**  Every plate hexmesh makes (`_occ.plate`, the wall plates)
now passes `tol3d` *and* `tol2d` relative to the face's extent:
`PLATE_TOL` 1e-3, `WALL_TOL` 1e-6, `PLATE_TOL2D` 1e-4 (today's
1e-4 / 1e-5 on a 0.1 m face).  Evidence, the README tee, nodes against
the full-size mesh × s, as a fraction of the size:
- relative `tol3d` alone: 1e-15 at s = 0.5, but 2.3e-5 at 0.1 and
  2.4e-4 at 0.05; fails at 0.02 (as the 0128 probe).
- with `tol2d` × s as well (patched in a probe): 7.6e-7 at 0.1.  So
  `tol2d`, documented as parametric, acts as a length (*verified* by
  this difference).  `Geometry.Tolerance` × s on top: no change.
- relative `tol3d` and `tol2d` (the fix): exact (≤ 1.4e-15) at s = 0.5
  and 0.25, where scaling is exact in binary.  7.6e-7 at 0.1, from four
  interior plates only: the scaled inputs differ in the last bits, and
  the plate is chaotic at rounding level (task 0141).  3.6e-6 at 1/16,
  4.5e-6 at 0.05, 6e-5 at 1/32, 3.3e-3 at 0.01, levelling at 5.8e-3
  from 1/128 down to 0.001, wall plates included there: presumably
  OCC's fixed `Precision::Confusion` (*assumed*; not reachable through
  the API).  It **builds down to s = 0.001** (0.1 mm main radius), with
  the same cell count and min scaled Jacobian (0.3156) at every scale.
- `tol3d` candidates at full size (15 junction examples): 1e-3 and 1e-6
  both build every one with the same min SJ and build time; 1e-3 moves
  today's nodes less (≤ 5.2e-5 of the size, against 1.4e-4) and builds
  the tee to 1:33 where 1e-6 fails at 1:20 (both before the `tol2d`
  fix).  Chosen: 1e-3.

### Removing a physical group keeps its name (gmsh 4.12.1, task 0163, 2026-11-16) — *verified*
`gmsh.model.removePhysicalGroups()` removes the groups but not their
names.  A new group then given a removed group's name stays unnamed:
`getPhysicalName` returns `""`, and the written `$PhysicalNames` loses
it.  Evidence: a box, group 1 named `a`, all groups removed, group 2
named `b` (fine), all removed, group 3 named `a` → `(3, 3, '')`;
after `removePhysicalName("a")` the same steps give `(3, 4, 'a')`.  New
groups' automatic tags also continue past the removed ones (2 → 15 on a
tee).
**Consequence:** to rewrite the groups, remove each name with
`removePhysicalName` as well, and give the tags explicitly if the file
must match a fresh write (`_realise._meshed_already`).

### Independent builds in one process: a model each (gmsh 4.12.1 and 4.15.2, task 0167, 2026-11-17) — *verified*
One `gmsh.initialize()` holds several models (`gmsh.model.add(name)`,
`setCurrent`, `remove`), and each has its own OCC state.  Evidence (a
spike in the coding session's scratchpad: `sections.insulated_tee`, 11 s,
and `fittings.wye`, 2 s; identical results on both versions):
- **Correct:** each built and written in its own model, one after the
  other, or interleaved (A meshed in model a, B meshed in model b, then
  `setCurrent("a")` and A written, then B), gives the same bytes as each
  built alone in its own `Session`.
- **OCC is per model:** a box added in model 1, then model 2 added,
  `occ.getEntities(3)` is empty in model 2; each model numbers its own
  volumes from 1.
- **Memory is released:** add, build, write, `gmsh.model.remove()`
  repeated 20 times (4.12.1) keeps RSS at 128-130 MB, as a fresh
  `Session` per build does.
- **Cost:** a model per build costs what a `Session` per build costs
  (about 10.2 s for the tee either way).  A worker process per build adds
  the interpreter and the imports: 0.59 s (4.12.1), 0.50 s (4.15.2) to
  import `gmsh` and `hexmesh`, so 11.1-11.6 s for the tee.  Timings were
  taken beside a running OpenFOAM job, so they are rough; their ratios
  are what matter.
- **hexmesh's own state:** `hexmesh._occ`'s record of the curves it
  creates is module-global and reset at each build (`build_faces`).  It
  is read while faces and fills are built, not when meshing or writing.
  So whole builds may interleave across models, but the steps of two
  builds may not (A's faces, then B's, then A's fill would use B's
  record).
**Consequence:** a build call can take a fresh model, build, mesh and
keep the model for writing, without a `Session` and without touching
the caller's current model.

**Starting gmsh again per call is free (task 0167 step 2, 2026-11-17):**
outside a `Session`, `to_mesh()` starts gmsh and finalizes it when the
last `Mesh` closes, so a loop of `with asm.to_mesh() as m: m.write(…)`
initializes and finalizes gmsh every call.  Medians over 13 calls,
beside a running OpenFOAM job (`time167.py` in the coding session's
scratchpad):

| gmsh | `initialize` + `finalize` | small pipe (64 cells): per call / one `Mesh` held open / one `Session` | `insulated_tee` |
|---|---|---|---|
| 4.12.1 | 0.9 ms | 129.5 / 125.1 / 125.2 ms | 10.27 / 10.18 / 10.30 s |
| 4.15.2 | 0.6 ms | 118.5 / 117.3 / 119.7 ms | 10.85 / 10.02 / 10.12 s |

So the restart costs about 1 ms.  The differences between the loops
(up to 4 ms for the small pipe, 0.8 s once for the tee on 4.15.2) are
far above that and change sign between versions: the OpenFOAM job's
noise, not the restart.  Keeping a `Mesh` open or a `Session` across
many builds buys nothing measurable.

### A merged mesh doesn't write back byte for byte (gmsh 4.12.1 and 4.15.2, task 0167, 2026-11-17) — *verified*
A `.msh` written by `Assembly.write`, merged into a fresh model
(`gmsh.merge`) and written again differs from the original (recipe block
aside): MSH 4.1 (plain and `Mesh.ScalingFactor` 2), `.vtk`, and for one
of three examples the MSH 2.2 written for OpenFOAM.  The merged model
holds only discrete entities, so `$Entities` loses its bounding boxes
(micromixer's become zeros); and `write_openfoam`'s and
`walls_by_fitting`'s physical groups are made at write time
(`insulated_tee`: 13 named groups for OpenFOAM against the merged
file's 15).  Nodes and elements were not compared separately.
**Consequence:** a result that keeps only the mesh as data can't
reproduce `write` and `write_openfoam` exactly; one that keeps its gmsh
model can.

### Formats for ANSYS: what gmsh writes, and whether the names survive (gmsh 4.12.1, 2026-11-18) — *verified for gmsh, not in ANSYS*
The user asked whether hexmesh's meshes can go to ANSYS.
`Assembly.write` and `Mesh.write` pass the file name to `gmsh.write`,
so gmsh's writers decide.  Only `.msh` gets the provenance block.
- **Probe:** the `equal_tee` example, written with `to_mesh().write`.
  Its groups are `fluid`, `fluid_inlet`, `fluid_main_end`,
  `fluid_branch_end` and `fluid_wall`.  The design session's scratchpad,
  deleted after.
- **Written, with the group names in the file:**
  - `.unv` (I-DEAS universal), 2.8 MB;
  - `.neu` (GAMBIT neutral, `CONTROL INFO 2.0.0`), 1.5 MB;
  - `.inp` (Abaqus), 1.0 MB;
  - `.su2`, 1.0 MB.
- **Written, but without the names:** `.bdf` (NASTRAN), 1.4 MB.  The
  groups are numbers only.
- **Not written:**
  - `.cgns`: "compiled without CGNS support" (the 4.12.1 build here).
    The pip wheel, 4.15.2, writes it (task 0181, the next section);
  - `.med`: no MED support;
  - `.cdb` (ANSYS Mechanical APDL), `.ans`: "Unknown output file format".
    gmsh has no ANSYS-native writer.
- **Not verified in ANSYS** (no licence here).  Fluent's import of
  I-DEAS `.unv`, GAMBIT `.neu` and CGNS is from ANSYS's documentation
  as commonly described, not a test.  So is whether the groups become
  Fluent's cell and boundary zones.
- **Name clash:** Fluent's own mesh files are also `.msh`, in a
  different format.  A gmsh `.msh` is not a Fluent mesh.

### `.unv` datasets, and CGNS from the pip gmsh (gmsh 4.12.1 and 4.15.2, 2026-11-19, task 0181)
- **`.unv`:** datasets 2411 (nodes, two lines each), 2412 (elements:
  type **115** the 8-node hexahedron, **94** the 4-node quadrilateral;
  a header line of six integers, the last the node count, then the
  nodes eight a line) and **2477** (permanent groups, by name; task
  0181 expected 2467).  A group's header ends with its entity count;
  the name follows; then entities two a line, `8 <element label> 0 0`
  (8 = an element).  Every element carries colour 7.  Parsed in
  `tests/io_formats/test_unv.py`; `gmsh.merge` reads it back with the same nodes
  and elements; code_saturne 9.2.0 reads the groups by name
  ([code_saturne.md](code_saturne.md)).
- **CGNS:** the system gmsh 4.12.1 (Ubuntu's build): "This version of
  Gmsh was compiled without CGNS support".  **The pip wheel, 4.15.2,
  writes it** (a fresh venv, `pip install gmsh`): one zone, an
  `Elements_t` section per geometric entity (QUAD_4, HEXA_8), a
  `ZoneBC` entry and a `Family_t` per entity whose `FamilyName` is the
  physical group's name.  The names survive, one family per entity
  rather than per group; `gmsh.merge` reads them back as the groups
  with the same counts (the equal tee: 8000 hexes, 192 + 192 + 192 +
  1312 quads).  `tests/io_formats/test_export_formats.py` checks it where gmsh
  has CGNS and skips elsewhere.  Not tried in a CGNS consumer.

## Open questions

- ~~Does `gmsh.write` keep physical names and element orientation the way
  `gmshToFoam` expects?~~  **Settled in task 0005:** physical volumes
  become cellZones and boundary groups become patches by name;
  orientation needs no `-keepOrientation`.  Internal groups are the
  exception (see [openfoam.md](openfoam.md), Known quirks).
- Can the transfinite cut lines of an `n_outer = 8` sub-partition
  reproduce the 4-corner face's nodes exactly?  Decision 0005,
  pre-acceptance check.
- Behaviour of the assembly path on 4.15.x is mostly untested.  The
  legacy wye, task 0116's two minimal experiments (B1, B2), task 0117's
  written block and task 0167's spike (two examples built, meshed and
  written on 4.15.2) were tried.

## The PyPI wheel on a bare Linux: system libraries (gmsh 4.15.2, 2026-12-15, task 0239)

- **Seen:** in a fresh `python:3.12-slim` container (Debian, Python
  3.12.14), `pip install gmsh` gives 4.15.2.  `import gmsh` fails with
  `OSError: libGLU.so.1: cannot open shared object file`.  With
  `libglu1-mesa` added, `ldd` on `libgmsh.so` still lacks `libGL.so.1`
  and `libgomp.so.1`.  The wheel links its GUI libraries, though hexmesh
  never opens a window.
- **Enough:** `apt-get install --no-install-recommends libglu1-mesa
  libgl1 libgomp1 libxcursor1 libxft2 libxinerama1`.  After that every
  library resolves, `gmsh.initialize()` runs, and hexmesh meshes.
- **Used by** the try-it notebook's install cell
  (`docs/notebooks/try-hexmesh.ipynb`).  It calls `apt-get` only if
  `import gmsh` fails in a child Python.

### `minSJ` doesn't see shear: an affine-distorted hex scores 1 (gmsh 4.12.1, 2026-12-24, design session) — *verified on 4.12.1; 5.x not checked*
`getElementQualities(tags, "minSJ")` is unchanged by affine maps of an
element.  It measures how far a hex is from a parallelepiped, not from
a cube.  Evidence (scratch script, plain gmsh API, one transfinite hex):

| Element | `minSJ` | `minSICN` | `minSIGE` | corner scaled Jacobian (Knupp) |
|---|---|---|---|---|
| unit cube | 1 | 1 | 1 | 1 |
| box 1 × 1 × 0.3 | 1 | — | — | 1 |
| unit cube sheared, x += z | **1** | 0.75 | 0.707 | 0.707 |
| unit cube, one node moved by (0.4, 0.4, 0) | 0.25 | 0.222 | — | — |

The same seen on a six-block hemispherical head (RESEARCH §14): squashing
it to a 2:1 ellipsoid left every `minSJ` value unchanged, while the
corner scaled Jacobian's minimum fell from 0.577 to 0.333.

- **What it means:** `minSJ` numbers are comparable with other `minSJ`
  numbers (task 0263's table, WHY.md's "about 0.2 against 0.8"), but not
  with the corner scaled Jacobian that papers report (Knupp's
  definition: Marcinnó, Moola, Viville, FieldCraft).
- **For hexmesh:** the library doesn't call `minSJ`; it uses its own
  corner scaled Jacobian (`hexmesh/quality_hex.py`,
  `corner_scaled_jacobians`) and gmsh's `minSICN`.  Compare against the
  literature with `quality_hex`, and give `minSJ` only next to other
  `minSJ` numbers.
- **gmsh's own words:** the 4.12.1 docstring calls it "the sampled
  minimal scaled jacobien", with no definition.  The shear case shows
  it isn't Knupp's corner measure.
- **Not checked:** gmsh 5.x.
