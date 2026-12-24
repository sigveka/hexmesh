# 0267 — Networks from a centreline graph: `read_centrelines` and `write_centrelines`

- **Status:** ready (before 1.0)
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
   an assembly.  A round trip (write, read, build) gives the same
   topology key (`hexmesh.study.stages.topology_key`) for the examples
   it can express.
5. **Tests:**
   - a single bend, a tee and a wye as graphs build;
   - a non-coplanar wye within the limits builds; one beyond them fails,
     naming the node and the angle;
   - a degree-4 node fails by default and builds with
     `split_junctions=True`;
   - an edge too short between two junctions fails, naming both nodes;
   - the bronchial tree of task 0252 round-trips;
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
- The bronchial tree round trip gives an equal topology key.
- The measurement of step 6 in *Outcome*.
- `git diff v0.9.0 -- docs/api-1.0.json` shows nothing from this task.

**Out of scope.**  A `.vtp` reader (decision 0085, option C: later);
radius estimation from point clouds; a `Cross` fitting.

## Agent notes

## Questions for design

## Outcome
