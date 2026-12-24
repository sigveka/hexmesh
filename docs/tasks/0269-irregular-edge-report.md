# 0269 — Where the irregular edges are: a report per fitting, and the worst cell next to each

- **Status:** ready (before 1.0)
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

## Questions for design

## Outcome
