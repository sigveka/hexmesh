# 0269 — Where the irregular edges are: a report per fitting, and the worst cell next to each

- **Status:** done (2026-12-26; CI run 51866621151 green at 0dfc216, promoted)
- **Decision:** none new: a report.  The idea is Viville et al.'s
  [`viville_and_kraemer_etal_2023`] (RESEARCH §4.5): a skeleton's
  junctions fix where a mesh's irregular edges are.
- **Depends on:** none.
- **Blocks:** none.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  An irregular edge is one where more or fewer cells meet than
in a regular grid: inside the mesh, not four; on the wall, not two.
The worst cells of a structured mesh sit next to them.  In hexmesh
their place is fixed by each fitting's block template, not by the
geometry.  Today a user sees a tee's worst cell in the quality report,
but not why it is there.  Viville et al. show the irregular edges as the
mesh's skeleton of singularities; hexmesh can report them per fitting.

**Where.**  `hexmesh/assembly/quality.py` (or a new private module next
to it), the CLI's `check` command, the API page, the guide's
*What to watch* page (`docs/guide/what-to-watch.md`), tests under
`tests/assembly/` (next to `test_quality_report.py`), `CHANGELOG.md`.

**Do.**
1. **Find them** from the meshed hexahedra: every edge, its number of
   cells, inside or on the boundary; irregular when inside and not 4,
   or on the boundary and not 2.  Join consecutive irregular edges into
   lines (chains through vertices where exactly two meet).  Pure
   NumPy on the connectivity; time it on the largest example.
2. **Report** per fitting: the lines, each with its cell count, length,
   end points and whether it lies on a wall or inside; the worst cell
   that touches each line; and the fitting's worst cell overall, with
   whether it touches an irregular line.
3. **The API:** outside the 1.0 promise: a function or an option that
   adds no name to `docs/api-1.0.json` (say which in *Agent notes*).
   The CLI: `hexmesh check --irregular` (or the task's better name),
   Markdown by default, `--json` for agents.
4. **A fixed count is a topology fact.**  Test that each fitting's
   irregular lines (count and cells per line) are equal across geometry
   variants of the same topology key, for the straight, the bend, the
   tee, the wye and the transition.  Test a known case by hand: the
   O-H straight's four inner corners give four interior lines where
   three cells meet.
5. **Docs:** a short section in *What to watch*: what an irregular edge
   is, the picture of one fitting's lines (a cut-away of the tee with
   the lines drawn, the dark version too, as task 0240's pictures),
   and how to read the report.

**Accept.**
- The tests of step 4 pass.
- The report on the tee names the line its worst cell touches.
- Its time on the largest example in *Outcome*.
- `git diff v0.9.0 -- docs/api-1.0.json` shows nothing from this task.

**Out of scope.**  Moving irregular edges (that's a template change);
Viville's virtual branches (RESEARCH §4.6).

## Agent notes

- **The rule, refined (step 1).**  Boundary edges of one cell are left
  out: they are the domain's rims, where a wall meets an open end, one
  cell in every structured mesh.  The plain "not 2" rule would list
  every open end's rim as an irregular line.  I first tried judging a
  boundary edge by the angle its cells fill (round(Σ dihedral / 90°)).
  That isn't a topology fact: the tee's crease fills about 270° at its
  front and back but nearer 180° on its flanks, as r/R sets, and the
  tee's two variants disagreed.  So the rule is counts only: inside not
  4, on the boundary not 2, one-cell boundary edges excepted.
- **Lines** join irregular edges with the same count and place (inside
  or boundary) through vertices where exactly two of them meet.  A
  change of count breaks a line, so each line has one count.  Per
  fitting, the edges of its own hexes; the counts are over the whole
  mesh, so an edge on an interface counts the cells on both sides.
- **"Touches"** is sharing a vertex: a cell at a line's end, or beside
  it, is next to the singularity even without one of its edges on it.
- **The API (step 3):** a module, `hexmesh.assembly.irregular`, with no
  `__all__` (the inventory lists only modules with one), not exported
  from `hexmesh.assembly`.  `irregular_lines(asm, *, points=False)`,
  plus `irregular_edges(conn)` (NumPy), `chain`, `signature` and
  `format_markdown`.
- **The CLI (step 3):** `hexmesh irregular NETWORK [--json]`, not
  `hexmesh check --irregular`.  The inventory records every argument of
  the manifest's commands, so a flag on `check` would change
  `docs/api-1.0.json`, which the Accept rules out.  It's routed before
  the main parser, as `hexmesh study` is, so it's in neither the
  manifest nor the inventory.  `check` doesn't mesh; this does.
- **Architecture:** `hexmesh.agent` may import only the public API
  (`AGENT_IMPORTS` in `tests/project/test_architecture.py`).  I added
  `hexmesh.assembly.irregular` there with its reason, as task 0204 did
  for `hexmesh.study.cli`.
- **The picture (step 5):** `docs/gallery/guide_figures.py irregular`:
  the shipped example's equal tee, the front half cut away, the lines
  as tubes (blue 3 cells, orange 5), the worst cell labelled; its dark
  twin from `themes.pair_folder`, as task 0240's are.

## Questions for design

## Outcome

- **Files:** `hexmesh/assembly/irregular.py` (new);
  `hexmesh/agent/cli.py` (`hexmesh irregular`, its start-screen row);
  `tests/assembly/test_irregular.py` (new, 12 tests);
  `tests/project/test_architecture.py` (`AGENT_IMPORTS`);
  `tests/project/test_docs_form.py` (*What to watch*'s ceiling 15.9 →
  14.4); `docs/guide/what-to-watch.md` (the section and its table row);
  `docs/guide/cli.md`, `docs/api/agent.md` (the command);
  `docs/api/meshing.md` (`irregular.irregular_lines`);
  `tools/api_headings.py` (its module); `docs/gallery/guide_figures.py`
  and `docs/gallery/img/irregular_lines_tee{,-dark}.png`;
  `CHANGELOG.md`.
- **Tests (step 4):** for the straight, the bend, the tee, the wye and
  the transition, two geometries with one topology key give the same
  lines per fitting (where, cells round, edges along).  The O-H
  straight by hand: four inside lines of 3 cells, each the straight's
  length.  A Cartesian block has none; a notch gives two boundary edges
  of 3; the chain closes loops and breaks at a change of count; a model
  with no mesh is `no_mesh_yet`; the CLI's JSON names the tee's lines,
  and `irregular` isn't in the manifest.
- **The tee (Accept):** the example's equal tee has 8 lines: six of 3
  cells (the O-H core's corners along the main and up the branch) and
  two of 5, along the junction cube's edges.  Its worst cell (0.577)
  touches lines 1.5 (3 cells) and 1.7 (5 cells).
- **Time, largest example** (`subsea_pipeline`, 183 744 cells,
  569 178 edges): 2088 irregular edges in 20 lines, reported in 6.3 s,
  against 216 s to mesh it.  Most of the 6.3 s is Python, not NumPy:
  the per-fitting vertex-to-cell map and the walk.
- **`api-1.0.json`:** `tools/api_inventory.py --check` passes, unchanged.
- **Follow-ups, proposed:**
  - the report's 6.3 s could fall below 1 s with a NumPy vertex-to-cell
    map (CSR), if it moves into `check_quality`;
  - task 0271 can use it to show the wye hub's corners before and after.
