# The `hexmesh` command

The `hexmesh` command counts, checks, draws and meshes a network from the
terminal, without writing Python.

## Try it

Installing hexmesh gives you the command (`python3 -m hexmesh.agent.cli`
in a checkout that isn't installed).  With no arguments it says what it
does and what to try first.  Its *Try it* part:

<!-- output: the start screen -->
```text
## Try it

hexmesh ships a small network, `example`: a straight pipe, a tee and a bend.

| step | command                                  | does                     |
|-----:|------------------------------------------|--------------------------|
|    1 | `hexmesh estimate example`               | count its cells, exactly |
|    2 | `hexmesh preview example --out view.png` | draw it                  |
|    3 | `hexmesh build example --out mesh.msh`   | mesh it                  |
```

`example` is a small network shipped in the package.  Count its cells:

```bash
hexmesh estimate example
```

<!-- output: tests/data/cli/estimate.md -->
```text
## Cells: example

| fitting | type      | cells |
|--------:|-----------|------:|
|       0 | Straight  |   512 |
|       1 | Tee       | 1 168 |
|       2 | Bend      |   384 |
|       3 | Straight  |   384 |
|         | **total** | 2 448 |

Exact, before meshing.  Doubling every density parameter gives 8× the cells.

**Next:**
- `hexmesh preview example --out view.png`: see it
- `hexmesh build example --out mesh.msh`: mesh it
```

See what it is:

```bash
hexmesh describe example
```

<!-- output: tests/data/cli/describe.md -->
```text
## Network: example

- 4 fittings, 3 open ends, 2 448 cells
- extent 0.728 × 0.15 × 0.4 m
- centreline 1.214 m of fluid circle r=0.05

### Fittings

|   # | name      | type     | length (m) | cells |
|----:|-----------|----------|-----------:|------:|
|   0 | Straight0 | Straight |        0.4 |   512 |
|   1 | Tee1      | Tee      |      0.278 | 1 168 |
|   2 | Bend2     | Bend     |     0.2356 |   384 |
|   3 | Straight3 | Straight |        0.3 |   384 |

### Open ends

| name       | position (m)     | facing     |
|------------|------------------|------------|
| inlet      | (0, 0, 0)        | (-1, 0, 0) |
| main_end   | (0.728, 0.15, 0) | (0, 1, 0)  |
| branch_end | (0.489, 0, 0.4)  | (0, 0, 1)  |

### Junctions

|   # | type | centre (m)    | angles |
|----:|------|---------------|--------|
|   1 | Tee  | (0.489, 0, 0) | 90°    |

**Next:**
- `hexmesh preview example --out view.png`: draw it
- `hexmesh estimate example`: count its cells
```

Each command prints Markdown like this: tables and lists that read in a
terminal, and paste into an editor, an issue or an email as they are.
Each ends with a **Next:** block, the commands to run next.

## The commands

A network is a saved description (`Assembly.save`, `.json`), a PCF file
with `--spec`, or `example`:

```bash
hexmesh estimate example                 # the exact cell count, per fitting
hexmesh preview example --out view.png   # a drawing (needs matplotlib)
hexmesh check net.json                   # errors and warnings, each with its fix
hexmesh check net.json --blocks out.vtk  # also every fitting's blocks, for ParaView
hexmesh describe net.json                # fittings, open ends, junctions, size
hexmesh advise net.json --inputs inputs.json --out table.json
hexmesh apply net.json --table table.json --out net-resolved.json
hexmesh build net.json --out mesh.msh    # writes the mesh: gmsh runs here
hexmesh build net.json --out mesh.msh --openfoam   # MSH 2.2 and mesh.roles.json, for gmshToFoam
hexmesh doctor                           # Python, gmsh, the extras, temp space
hexmesh study run study.json             # a parameter study (studies.md)
hexmesh irregular net.json               # meshes in memory: where the irregular edges are
```

`hexmesh irregular` isn't promised for 1.0; [*What to watch*](what-to-watch.md#the-worst-cells-sit-on-irregular-edges)
shows how to read it.  Nor is `check --blocks`.  It writes one cell per
block, before meshing.  With `--json`, the result gains `blocks`: the
file, the count and the worst block.  [*What to watch*](what-to-watch.md#see-a-fittings-blocks-before-meshing)
shows how to read it.

| You want | Do or look for |
|---|---|
| a clean file | `> out.md` |
| colour | only on a terminal, never with `NO_COLOR` set |
| progress and errors | on stderr |
| an error | what went wrong and how to fix it; `--debug` adds the traceback |
| a mistyped command | the nearest one: `hexmesh estimat` suggests `estimate` |
| a command's arguments and examples | `hexmesh <command> --help` |

The validation cases aren't part of the command: in a checkout, see
`python3 -m validation`.

## The advisor's inputs

`hexmesh advise` chooses the mesh resolution for a flow.  It reads the
flow from a JSON file, `--inputs`.  The smallest file names the fluid
and the inlet velocity:

<!-- inputs: minimal -->
```json
{"fluid": "water", "flow": {"velocity": 0.005}}
```

Saved as `inputs.json`:

```bash
hexmesh advise example --inputs inputs.json
```

<!-- output: tests/data/cli/advise-minimal.md -->
```text
## Advice: example (medium)

| fitting   | port |    Re | regime  | first cell (m) | class  |
|-----------|-----:|------:|---------|---------------:|--------|
| Straight0 |    0 |   499 | laminar |       0.004095 | medium |
| Tee1      |    0 |   499 | laminar |       0.004095 | medium |
| Bend2     |    0 | 249.5 | laminar |       0.004095 | medium |
| Straight3 |    0 | 249.5 | laminar |       0.004095 | medium |

### Resolution

- `n_arc` = 12
- `n_radial` = 6
- `radial_grading` = 1

Cells with this resolution: 46 224.

### Notes

- calibrated on developed laminar flow in straight runs; bends, junctions and switches may be less accurate at the same counts
- doubling every count (n_arc, n_radial, n_layers) doubles the cells in each direction: 8× the cells

**Next:**
- `hexmesh advise example --inputs inputs.json --out table.json`: keep the table, for apply
```

`--out table.json` keeps the table; `hexmesh apply` writes it into the
description.  A file with every field:

<!-- inputs: full -->
```json
{
  "length_unit": "m",
  "fluid": {"density": 998, "viscosity": 1.0e-3},
  "flow": {"flow_rate": 4e-5},
  "wall": {"treatment": "wall-resolved", "y_plus": 1},
  "accuracy": "fine",
  "budget": 200000
}
```

| name | meaning | unit | default | allowed |
|---|---|---|---|---|
| `fluid` | the fluid | | required | `"water"` or `"air"` (20 °C), or `{"density", "viscosity"}` |
| `flow` | the flow at the inlet; it splits at a junction by the open area downstream | m/s or m³/s | required | `{"velocity": …}` or `{"flow_rate": …}` |
| `length_unit` | the unit the network's lengths are in | | `"m"` | `"m"`, `"mm"` |
| `wall` | how the wall is resolved | | `"wall-resolved"` | `"wall-resolved"`, or `{"treatment": "wall-resolved", "y_plus": 1}` |
| `accuracy` | the error the counts aim for, in the validation cases' gated quantities | | `"medium"` | `"coarse"` (1 %), `"medium"` (0.3 %), `"fine"` (0.1 %) |
| `budget` | the most cells; over it, the resolution is lowered, the straights first | cells | none | a positive whole number |

- `density` is in kg/m³ and `viscosity` (dynamic) in Pa·s.
- `y_plus` is the first cell's target in wall units.
- Wall functions (`"wall-function"`) are refused: they aren't validated
  yet.

Without `--inputs`, `advise` prints the smallest file to copy.

## A PCF file

A PCF file needs `--spec` (each nominal size's section) on every
command, and `--insulation` for the file's insulation:
[From an isometric, without code](pcf-without-code.md).  `--spec`
takes a JSON file.  A spec file is read strictly: a key that isn't
known, or a required one missing, is an error (`spec_key_invalid`).
It names the entry, the key and the keys allowed there.

## For agents and scripts

`--json` (or `HEXMESH_OUTPUT=json` for a whole session) prints one JSON
envelope instead of Markdown, `{command, ok, result, version}`.
`hexmesh manifest` describes every command's result.  The commands,
their results and exit codes are listed in
[the API reference](../api/agent.md#resolution-advice-hexmeshagentadvise-apply-and-the-hexmesh-cli).

### The loop

An agent, or a person, chains the commands: check, count, advise a
resolution, write it in, check again, build.

```mermaid
flowchart LR
  accTitle: The hexmesh command's loop
  accDescr: check a network description, estimate its cells, advise a resolution from inputs.json into table.json, apply the table into net-resolved.json, check that again, then build the mesh.
  check[check] --> estimate[estimate]
  estimate --> advise[advise]
  advise -->|table| apply[apply]
  apply -->|resolved| check2[check again]
  check2 -->|errors: fix| apply
  check2 --> build[build]
```

## An agent session

A session that builds the network in the README's picture (an
insulated header with a tee and a wye), and then refines it:

> **You:** Read `hexmesh manifest`. Build me a water header: 200 mm bore,
> 6 mm steel, 25 mm insulation. A 0.4 m straight; a tee to a 120 mm
> branch, 0.3 m long, then 0.4 m more that goes bare after its first
> cell; 0.4 m more header; then a 60° wye with 0.15 m of run and two
> 0.4 m legs, each followed by 0.3 m.
>
> **Agent:** Writes `header.json` (to `hexmesh schema`), and runs
> `hexmesh check` (no errors; one warning: the wye's predicted
> non-orthogonality, 76°, at its crotch) and `hexmesh estimate`:
> 18 012 cells, exact. `hexmesh preview` draws it.
>
> **You:** Refine it for water at 1 cm/s, fine accuracy, but stay under
> 200 000 cells.
>
> **Agent:** `hexmesh advise` says fine accuracy needs 641 680 cells. To
> fit the budget it first stretched the straights' cells (axial aspect 6
> → 12, 536 432 cells), then fell back to medium: `n_arc` 12, `n_radial` 6,
> 72 048 cells. It also notes that it was calibrated on developed flow in
> straight runs, so the junctions may be less accurate. `hexmesh apply`
> writes the counts in, `check` passes again, and `hexmesh build`
> writes the mesh.

Every number above is what the commands return for that network. Under
the conversation, the agent runs:

```bash
export HEXMESH_OUTPUT=json                       # the envelope from every command
hexmesh manifest                                 # the whole tool, as JSON: read first
hexmesh check header.json                        # errors and warnings, each with a code
hexmesh estimate header.json                     # the exact cell count, before meshing
hexmesh advise header.json --inputs inputs.json  # counts for an accuracy class or a budget
hexmesh apply header.json --table table.json     # write the counts in
hexmesh build header.json --out header.msh       # the only step that runs gmsh
```

## Old names

`hexmesh validate` is the old name of `check`, and `hexmesh-study` of
`hexmesh study`.  Both still work; neither is listed.

---

**Next:** [From our validation: what to watch](what-to-watch.md) · [Back to the guide](../GUIDE.md)
