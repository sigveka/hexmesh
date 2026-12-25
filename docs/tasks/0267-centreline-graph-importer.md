# 0267 — Networks from a centreline graph: `read_centrelines` and `write_centrelines`

- **Status:** done (2026-12-25; CI run 51817533329 green at 3a827d6,
  promoted)
- **Decision:** [0085](../decisions/0085-centreline-graph-importer.md)
- **Depends on:** [0252](0252-example-bronchial-tree.md) for its test
  (the bronchial tree as a graph); the reader itself doesn't need it.
- **Blocks:** 0236 part B.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  Skeleton-based hex methods, vessel segmentation and scanned
pipework all reduce a network to a centreline graph with radii.
hexmesh can read plant isometrics and bathymetry routes, but not a
graph.  Decision 0085 has the format, the junction rules and the
reasons.

**Where.**  `hexmesh/interchange/importers/centrelines.py` (new),
`hexmesh/interchange/__init__.py` (lazy export, as `read_pcf`), a
writer next to it, a JSON schema in the folder where the network JSON's
is, `docs/guide/` (a page or a section next to *Reading plant data*),
the API page, tests under `tests/interchange/`, next to the PCF tests,
`CHANGELOG.md`.

**Do.**
1. **The format** (decision 0085, point 1): JSON with a `format`
   name and a version, the length unit, `nodes` (id, position, radius,
   optional name, optional `inlet: true`) and `edges` (two node ids,
   optional intermediate points, each with an optional radius).  Write
   the schema, and an example file in the guide.
2. **The reader** into a `NetworkModel`, with provenance on every part.
   Edges as `Polyline`s; radius steps as `Reducer`s (step 2 of the
   decision; set the tolerance and say why); ends as `Terminal`s.
3. **Junctions** (points 3 to 5):
   - the ball each junction claims, from the junction fitting's length
     rule, at least its largest leg radius; edges start at the ball; an
     edge too short is an error that names both nodes and the length
     missing;
   - degree 3: `tee` or `wye` by the angle rule, the plane from an SVD
     fit through the leg directions (Moola et al., Eq. 13 and 18), the
     stem the largest radius or the marked inlet;
   - degree 4 and up: an error that names the node and its degree;
     `split_junctions=True` splits it into wyes joined by short
     segments (Livesu et al.) and reports each segment.
4. **The writer:** `write_centrelines(asm)` gives the same format from
   an assembly.  The round trip is idempotent (Q1, option B):
   write → read → build gives the same graph back, and read → build →
   write → read → build gives an equal topology key
   (`hexmesh.study.stages.topology_key`).
5. **Tests:**
   - a single bend, a tee and a wye as graphs build;
   - a non-coplanar wye within the limits builds; one beyond them fails,
     naming the node and the angle;
   - a degree-4 node fails by default and builds with
     `split_junctions=True`;
   - an edge too short between two junctions fails, naming both nodes;
   - the bronchial tree of task 0252 round-trips (the three checks of
     Q1's answer);
   - a missing unit fails.
6. **Measure** on the bronchial tree and one more real-looking graph (a
   centreline of the idealised aorta, task 0121, written by the
   writer): how many junctions are tees, wyes and splits, and whether
   any fails a limit.  Report in *Outcome*.
7. **Docs:** a guide section with the example file, the junction rules
   in plain words, what isn't supported (smoothly varying radius along a
   curved edge, crosses without splitting, non-circular sections) and
   how to convert from VMTK (a few lines of Python with VTK, as an
   example, not a dependency).
8. **Outside the 1.0 promise** (decision 0085, point 8): don't add the
   names to `docs/api-1.0.json`; mark them not promised in the API page.

**Accept.**
- The tests of step 5 pass.
- The bronchial tree round trip: the same graph (nodes, degrees,
  junction forms, inlet; positions and radii within the tolerance), the
  same fitting types junction by junction, and an equal topology key
  from the second build on.
- The measurement of step 6 in *Outcome*.
- `git diff v0.9.0 -- docs/api-1.0.json` shows nothing from this task.

**Out of scope.**  A `.vtp` reader (decision 0085, option C: later);
radius estimation from point clouds; a `Cross` fitting.

## Agent notes

- Read before building (2026-12-25): the model's parts, `build`'s
  mapping (`_tee_from_file`, `_wye_from_file`), the bathymetry and PCF
  importers, `topology_key`.  No code written yet.
- **Built on the builder, not beside it.**  The reader makes the model
  parts the PCF reader makes, and `build` places them:
  - a tee is a *tap* (`Junction(form="tap")`) on a host `Straight`
    across its centre.  The builder then applies the `Tee`'s own run,
    which needs the spec (shells);
  - a wye is `Junction(form="wye")` at the end of its stem, which the
    builder trims, as for a PCF Y piece;
  - an edge is `Polyline`s and `Reducer`s; an end is a `Terminal`.
- **The `Tee`'s own run depends only on the radii and the angle**, not
  on the counts (measured: `n_arc` 4 and 8 give the same run for branch
  ratios 0.3 to 1.0, at 90° and 60°).  So the reader computes it, from
  a bare spec, for its ball and its edge-length check.
- **Step 3, refinements:**
  - *Balls per leg.*  Decision 0085 point 3 reads as one ball per
    junction.  One ball, the largest leg's, would fail the bronchial
    tree's generation 3: 18.6 mm needed of 17.8.  So each leg's ball is
    `BALL_MARGIN` (1.1) × the fitting's own length for that leg, at
    least the largest leg radius: the wye's stem trim
    `R·(tan h + 0.6)`, its daughter minimum `R·(cot h + 1)`, the tee's
    run and its turning station's height.
  - *"Near perpendicular, within the Tee's limits"* is read as the
    `Tee`'s range: a tee when a leg continues the stem within 10°
    (`COLLINEAR_TOL`), its branch at any angle in (0, 90].  A branch
    leaning upstream is `tee_branch_angled`.
  - *The wye's limits.*  A leg at most 10° out of the fitted plane
    (`PLANE_TOL`).  Each daughter turned at most 10° to make the wye
    symmetric (`SYMMETRY_TOL`), since a `Wye` is symmetric and the
    builder checks that to 0.1°.  The turn goes into the daughter's
    spline.  Both 10°: a judgment, measured below.
  - *The stem* is the leg toward the inlet.  The inlet is the marked
    end, else the end of largest radius: one rule for the whole tree,
    so every junction is entered by its stem.
- **Step 2, radii:**
  - consecutive radii within `RADIUS_TOLERANCE` (5 %) are one size, at
    their mean.  Why 5 %: nominal sizes differ by at least 6.7 % (NPS 30
    to 32);
  - between two sizes, the segment joining their points is a cone, the
    literal reading of a radius at each point;
  - a junction node's radius isn't its legs': each leg takes its own
    edge's;
  - a narrower wye daughter (a `Wye`'s keep its inlet's section) gets a
    reducer at the wye's outlet, a 30° half-angle cone
    (`REDUCER_HALF_ANGLE`).  15°, an ASME B16.9 reducer's, doesn't fit
    the bronchial tree's generations 2 and 3.
- **Splitting (step 3, point 5):** a leg that continues the stem stays
  the run (a cross becomes two tees).  Otherwise the leg farthest from
  the legs' mean peels off first.  The moved legs keep their direction
  at the original node.  Without that, a cross's second tee leaned
  27° upstream.  The segment is the two junctions' balls, found by
  fixed-point iteration.
- **Codes, none new** (`api-1.0.json` lists code names):
  - `reader_format_invalid` (`ReaderError`) for the format;
  - for the graph, `AssemblyError`, as the builder raises the same
    codes: `network_loop`, `network_disconnected`, `cross_unsupported`,
    `ypiece_asymmetric`, `angle_out_of_range`, `tee_branch_angled`,
    `branch_radius_out_of_range`, `inlet_not_open_end`,
    `terminal_name_duplicate`;
  - `run_length_too_short` for an edge too short for its junctions.
  Its description and `reader_format_invalid`'s (now covering the
  writer) are broadened in `hexmesh/errors.py` and `docs/api/errors.md`.
- **The schema** is `SCHEMA` in the reader's module.  The network JSON's
  is built in code too (`hexmesh/agent/_schema.py`), not kept as a
  file.  A test validates the examples against it with `jsonschema`.
- **`build` replaces `model.report`**, so the reader's report
  (`model.report["centrelines"]`) is read before building; the guide
  says so.

## Questions for design

**Q1. What must the bronchial tree's round trip preserve?**  Step 4 and
*Accept* ask that write → read → build gives the bronchial tree's
topology key, and decision 0085's *Consequences* says "the same
assembly".  As specified, that can't hold:

- `topology_key` hashes every fitting's type, ports and **integer
  counts** (`n_layers`, a wye's counts, …), in creation order.
- The format (decision 0085, point 1) carries positions, radii, names
  and the inlet: no counts and no fitting lengths.
- The reader chooses its own lengths: each junction's ball from the
  fitting's length rule (point 3), and its reducers' lengths.  The
  example chose others (`bronchial_tree._parts`: daughters at 1.1 × the
  shortest, reducers 0.6 D, no straight where the length runs out).
  So its counts, whether given or resolved from `axial_cell`, come out
  different.  Even the sequence can differ: the reader puts a straight
  where the example has none.

Options:

- **A. The format carries optional mesh hints**, which the writer fills
  and other producers leave out.  Per edge: each piece's type, length
  and count; per junction: its run and branch lengths and counts.  The
  round trip is then exact, the key equal.  But the format grows a
  hexmesh-specific layer, and a hand- or VMTK-written graph never has
  it.
- **B. The round trip is idempotent, not exact** (recommended).  The
  tests check:
  - write(asm) → read → build gives the same graph again: nodes,
    degrees, junction forms and inlet, positions and radii within the
    tolerance;
  - read → build → write → read → build gives an equal topology key,
    i.e. the reader is stable on its own output;
  - for the bronchial tree, the same fitting **types** junction by
    junction: 31 wyes, the reducers, 32 named outlets.
  The format stays pure geometry, as decision 0085 wants it for VMTK
  and agents.
- **C. The bronchial example becomes graph-native:** it builds its
  graph in the loop and calls `read_centrelines`, so its assembly *is*
  the reader's and the key is equal by construction.  This changes task
  0252's showcase ("how few lines build 31 wyes" with `Wye` and
  `Reducer` by hand), and the example would no longer test the reader
  against an independent build.

I'd take B.  The rest of the task doesn't depend on the answer, except
the writer's fields (A) and step 5's round-trip test.

**Answer (design, 2026-12-25): B.**  Decision 0085 keeps the format
geometry only (point 1), lets the reader choose lengths (point 3), and
says round trips test the reader (point 7); its Consequences bullet
("the same assembly") overstated that and now has a dated note.  Step 4,
step 5 and *Accept* are amended to B's three checks.  If the angle rule
classes a bronchial junction differently from the example (a tee for a
wye), that is a finding for *Outcome*, not a failure to hide: report the
node and its angle.  No mesh hints (A) and no graph-native example (C).

**Design review (2026-12-25), after the Outcome:** the readings in
*Agent notes* (a ball per leg, the tee's range and stem rule, the two
10° tolerances, the 30° reducer, splitting into tees or wyes) are
accepted as built and recorded in a dated note in decision 0085.  The
measurements are in RESEARCH §4.8.  Follow-ups: the curved edge at a
ball is task 0279 (after 1.0); naming an end without marking it as
equipment changes the promised `NetworkModel`, so it waits for a 1.x
decision; the `.vtp` reader stays decision 0085's option C, later.

## Outcome

- **Files:** `hexmesh/interchange/importers/centrelines.py` (new: the
  format, `SCHEMA`, `read_centrelines`, `write_centrelines`);
  `hexmesh/interchange/__init__.py` and `importers/__init__.py` (lazy
  export, outside `__all__`); `hexmesh/errors.py` (two descriptions);
  `tools/api_headings.py` (the `centrelines.` heading prefix);
  `docs/guide/centrelines.md` (new), `docs/GUIDE.md`,
  `docs/guide/plant-data.md` (its *Next*), `docs/api/interchange.md`,
  `docs/api/errors.md`, `docs/WHY.md`, CHANGELOG;
  `tests/interchange/test_centrelines.py` (24 tests),
  `tests/project/test_docs_form.py` (the page's ceiling, 13.4).
- **Step 5:** a bend, a tee and a wye build.  A wye with a leg tilted 40°
  builds (the fitted plane spreads the tilt: 9.2° worst, 4.9° turn);
  tilted 60° it fails, naming node w and 11.3°.  A degree-4 node fails
  (`cross_unsupported`); with `split_junctions=True` it builds as two
  tees.  An edge 1 m long between two wyes needing 4.1 m fails, naming
  w1 and w2 and the 3.1 m missing.  A missing unit fails.
- **The bronchial tree round trip** (Q1, option B):
  - the same graph back: 64 nodes with the same positions, radii,
    degrees, names and inlet;
  - the same junction fittings, 31 `Wye`s, and the 32 named outlets;
  - an equal topology key from the second build on.  It was equal
    from the first rebuild too, but the test asks only for the second.
  Built from its graph: 101 844 cells (the example: 98 928).  The
  reader's stem trim, 1.43 R, is longer than the example's 1.2 R, so
  there are 66 straights against 35.  `checkMesh`: Mesh OK, max
  non-orthogonality 75.9° (the example's 75.9°), skewness 2.06.
- **Step 6, the measurement:**

  | graph | nodes | tees | wyes | splits | over a limit |
  |---|---|---|---|---|---|
  | bronchial tree (0252) | 64 | 0 | 31 (70°) | 0 | none: every wye in its plane, symmetric |
  | idealised aorta (0121) | 10 | 3 (90°) | 1 (45°) | 0 | none of the reader's |

  No junction is classed differently from the example.  **But the aorta
  doesn't mesh from its graph.**  `validate` refuses the spline before
  the brachiocephalic tee: it bends at radius 1.7 mm on a 13.25 mm pipe.
  - The reader's tee run (1.1 × the `Tee`'s own, about 15 mm) is longer
    than the example's hand-shortened 11 mm.
  - So the reader cuts the arch's spline short of the tee, and the
    spline points it keeps then hook into the run.
  - The example's prose says the same arch at its cited size can't
    carry three tees either.
  The guide's example meshes: 33 088 cells, Mesh OK, max
  non-orthogonality 78.1°.
- **Acceptance:** the tests of step 5 pass; the bronchial round trip's
  three checks pass; the measurement is above;
  `python3 tools/api_inventory.py --check` passes (`docs/api-1.0.json`
  unchanged).
- **Surprises:** the balls had to be per leg (*Agent notes*).  Ends
  become `Terminal`s, which mark them as equipment, so
  `extend_open_ends` won't extend a graph's outlets.
- **Follow-ups, proposed:**
  - points next to a junction's ball, for a curved edge.  Drop or
    re-fit the points that would make the spline hook, so graphs like
    the aorta's mesh;
  - a way to name an end without marking it as equipment: a model
    `Terminal` flag, or a port tag.  For CFD outlets, which
    `extend_open_ends` should extend;
  - a `.vtp` reader (decision 0085, option C), now that the guide's
    VMTK conversion runs in a test with VTK 9.2.
