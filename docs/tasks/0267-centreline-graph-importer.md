# 0267 — Networks from a centreline graph: `read_centrelines` and `write_centrelines`

- **Status:** ready (2026-12-25: Q1 answered, option B)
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

## Outcome
