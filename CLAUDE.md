# hexmesh — Claude context

## Project overview

Structured all-hex mesh generator for CFD pipe networks using GMSH. Pipes are built as transfinite hex blocks using an OH (O-grid + H-block) cross-section topology. Designed for OpenFOAM simulations; tet elements in junction zones are not acceptable.

**Read `DESIGN.md` first.** It defines the design principles and assembly rules (interfaces first-class, fittings are fills, conformal by construction). New code must follow it and must not add to its "Current deviations" table.

For fitting mathematics (frames, bend/miter geometry, tee/lateral intersection
curves, published bifurcation block topologies) see `docs/RESEARCH.md`;
citations in `docs/references.bib`, papers in `docs/papers/`.

## Design ↔ coding workflow

Design discussion and coding happen in separate sessions, handed over
through files:

- `docs/decisions/NNNN-*.md`: why (options, choice, consequences).  The
  only route by which `DESIGN.md` changes.  Process and template in
  `docs/decisions/README.md`.
- `docs/tasks/NNNN-*.md`: what (steps, acceptance, findings).  Index,
  ground rules and template in `docs/tasks/README.md`.

**Coding session:** work only `ready` tasks, and keep the status current in
the task file and the index.  You may refine a task's steps (record it under
*Agent notes*).  Never edit `DESIGN.md` or a decision record.  For design
questions, or proposed DESIGN wording, write under *Questions for design*,
set the task to `blocked`, and stop or switch task.  Finish with *Outcome*:
files, test counts, measurements, surprises, proposed follow-ups.

**Both sessions:** record version-specific tool behaviour (gmsh/OCC,
OpenFOAM) in `docs/integrations/<tool>.md` as soon as it is found, with
version, evidence and date.  Check those files, and the installed
`help(gmsh…)` docstrings, before the vendor manuals in `docs/manuals/`.
The gmsh 3.0 PDF there is outdated.

**Before a push** (decision 0081; task 0256):
- `python3 tools/local_check.py --before-push`: syntax, lint, types, the
  links in changed records and pages, derived validation files, and the
  tests for the push's tier.  A missing ruff or mypy fails; `python3
  tools/dev_setup.py` sets them up.
- Never `git stash`: another session's uncommitted edits may share the
  working tree.  To see a file as committed, `git show HEAD:<path>`.
- In shared files such as `docs/tasks/README.md`, stage only your own
  hunks (`git add -p`), and leave others' edits unstaged.
- No local paths, cloud-folder names or employer in any file: the
  repository is public.
- `python3`, never `python`.

**Pushing** (decisions 0052, 0066, 0071): only the maintainer pushes,
and only to `next`, with the user's OK.  `main` moves only to a commit
whose CI run's `tests passed` gate is green (`tools/promote.py`).
`tools/ci_changes.py` sorts a push into one of three tiers:
**record-only**, **docs** or **full**.  The steps are the
`push-and-promote` skill (`.claude/skills/push-and-promote/`).  Outside
contributors open a pull request.

**Design session:** start by reading tasks that are `blocked` or newly
`done`.  Move measurements into `RESEARCH.md` and answer questions.
Record settled questions as decisions, then write tasks; unsettled ones
stay `proposed`, with no tasks.  Check every new decision against the
constraints of the future expansions listed in
`docs/decisions/README.md` (vascular networks, decision 0018; agent SDK, decision 0019; flow
restrictions, decision 0021; simulation suite, decision 0030; pipe-in-pipe
and multi-core sections, decision 0035).

---

## Cross-section topology: `n_outer`

### Parameter separation

Two kinds of parameters govern a `PipeSpec` cross-section.

**Topology** fixes where conformal interfaces land.  It can't change
without rebuilding geometry:
- `n_outer`: number of outer structural corners;
- `rot`: rotation of the outer corner frame;
- `layout`: the core's section layout, `oh` (5-patch O-H) or `h`
  (one Cartesian patch; the default for rectangular cores, decision
  0036);
- the layer stack: which materials, in what order.

**Density** is resolution only, and can be scaled without changing
topology:
- `n_arc`: divisions per 90° arc, shared by every layer (a circle with
  `arcs` gives each arc its own);
- `n_radial`: cells across each radial layer;
- `n_layers`: axial cells, per fitting.

**Per-arc counts** (`CircleShape(radius, arcs=[a, b, a, b])`, decision
0041, task 0147).  Today the layouts mesh only opposite-equal arcs, on
`n_outer = 4`.  Such a circle sets `n_width = a` and `n_height = b`, as a
rectangle does, and its signature is that of an O-H rectangle with the
same counts and layers (an H rectangle differs in core kind; a
`Transition` embeds the switch).
So the arcs are density, like a rectangle's side counts: `refined(k)`
scales them, and a circle-to-rectangle `Transition` with the same counts
joins.  A section signature `pattern` (topology) comes with general
arcs, in decision 0035 stage B.

`Reducer` relies on this split: its outlet may differ from its inlet in
radii only.  Topology and density must match.

### `n_outer`

| `n_outer` | outer arc angle | assembly support |
|-----------|-----------------|------------------|
| 4         | 90°             | yes: the 5-patch O-H face |
| 8         | 45°             | yes, except at junctions: the same face cut along its grid lines |
| 12 and up | ≤ 30°           | no: `check_supported` rejects it |

- **Constraint:** `n_arc % (n_outer // 4) == 0`, so each outer arc gets a
  whole number of divisions.  `n_outer` is a multiple of 4.  Both are
  enforced in `PipeSpec`.
- **`n_outer = 8` is a sub-partition** (decision 0005, task 0088): the
  4-corner mesh, cut along its 0°/90°/180°/270° grid lines into 8 ring
  patches and a 2×2 core.  Connectivity is identical.  gmsh's fill isn't
  a Coons patch, so the partition's nodes are set after `generate(2)`
  and recorded as `sub_partition` corrections.  Junctions still take
  `n_outer = 4` ports only.
- **Junction relevance:** junctions need corners at 0°/90°/180°/270°
  (DESIGN §7).  The wye's background is in `docs/RESEARCH.md` §4.

### Resolution and cell count

The assembly has no global `refinement` multiplier.  Density is set
explicitly on `PipeSpec` and on each fitting.  The cell count is exact
before meshing: `Assembly.cell_count()`, and
`Assembly.validate(max_cells=…)` for a budget.

Doubling every density parameter doubles the nodes in each direction,
which gives **8× the cells** in 3-D.  Users from unstructured meshing
expect a linear relationship, so keep this prominent in user docs.
