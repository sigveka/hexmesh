# 0272 — A preview of the blocks before meshing: `hexmesh check --blocks`

- **Status:** done (2026-12-27; CI run 52152319168 green at cc293f0, promoted)
- **Decision:** none new: a view of what hexmesh already computes.  The
  idea is classy_blocks' debug VTK, each block one cell (RESEARCH §15).
- **Depends on:** none.
- **Blocks:** none.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  hexmesh knows every fitting's blocks before gmsh runs: the
junctions' `BlockLayout`s, and each sweep's O-H patches between its
stations.  A user sees none of it until the mesh exists.  A file with
one cell per block, opened in ParaView, shows why a junction is blocked
the way it is, where its worst block corner is, and what a change does,
in seconds instead of a meshing run.

**Where.**  The `check` command (`hexmesh/agent/cli.py`,
`hexmesh/agent/_commands.py`), a writer next to the other output code
(say where in *Agent notes*), `BlockLayout` in
`hexmesh/assembly/blocks.py` if it needs a method to list its blocks,
`docs/guide/cli.md`, `docs/guide/what-to-watch.md`, tests under
`tests/agent/` or `tests/assembly/`, `CHANGELOG.md`.

**Do.**
1. **The blocks of every fitting**, without meshing: junctions from
   their `layout()`; sweeps as their O-H patches between consecutive
   stations (one block per patch per station interval, or per sweep:
   say which reads better in ParaView).  Straight-edged blocks are
   enough: the corners are exact, the curved edges are not drawn.
2. **The file:** VTK (legacy or XML, no new dependency), one hexahedron
   per block, with cell data: the fitting's name, its type, the block's
   material (fluid, wall, …), its cell counts, and its smallest corner
   scaled Jacobian (`corner_jacobians`).
3. **The command:** `hexmesh check <spec> --blocks out.vtk`, alongside
   today's checks.  It never starts gmsh.  `--json` reports the file and
   the worst block (fitting, block, value).
4. **Outside the 1.0 promise:** the option and any new function add no
   name to `docs/api-1.0.json`.
5. **Docs:** a short paragraph and one picture (the tee's blocks
   coloured by worst corner, light and dark versions as [task 0240](0240-dark-pictures.md)'s) in
   *What to watch*, and the option in the CLI page.

**Accept.**
- The file opens in ParaView with one cell per block for the hero
  network, and its cell data as listed.
- The command runs without gmsh imported (test it).
- The worst block it names is the block of the fitting's worst corner
  in `validate()`.
- `git diff v0.9.0 -- docs/api-1.0.json` shows nothing from this task.

**Out of scope.**  Drawing curved edges; editing blocks; the mesh
itself.

## Agent notes

- **Where the writer is:** `hexmesh/assembly/block_preview.py`, beside
  `assembly.irregular` (task 0269), and like it with no `__all__`, so
  outside the inventory.  Not in `_output.py`, which imports gmsh.  Not
  in `hexmesh/agent`: the agent may import only the public API, and the
  module needs `blocks.py`'s private names (DESIGN §3.1, the
  architecture tests).  `AGENT_IMPORTS` lists it, as it lists
  `irregular`.  It gathers the blocks and writes the file; `cli._write_blocks`
  calls it.  `BlockLayout` gains no method: the writer reads its
  `blocks`, `coords` and division classes.
- **Sweeps (step 1):** one block per section patch per slab of the
  sweep's `path()`.  That is the sweep's own grain, so it reads as the
  mesher sees it: a straight of one slab shows one block per patch, and
  a bend one per slab.  Each station face comes from
  `blocks.face_vertices`, rolled so its corner 0 is the previous
  station's (`frame_offset`), with a miter's stretch applied.  Layer
  termination takes each slab's trimmed spec.
- **Composites:** a tee on an H main (`TapTemplate._parts`: its switch
  legs and O-H junction) and a transition with an H end
  (`Transition._parts`: its blend and switch) are drawn part by part.
  So each block also carries `part` and `part_type`.  Without this, six
  examples missed cells (the layouts alone hold only the O-H junction).
- **The file (step 2):** legacy ASCII VTK, with string arrays in its
  `FIELD` data (vtk 9.2 reads them as `vtkStringArray`).  The task's
  data plus `fitting` (the index, an integer to colour by),
  `material_id` and `cells` (the product of `counts`).  Checked with
  vtk's own reader: 211 hexahedra for the hero network
  (`sections.insulated_network`).  Its `vtkMeshQuality` scaled Jacobian
  matches `min_sj` to 1e-15.
- **Checked on every example (42):** each fitting's blocks hold its
  exact cell count, and no block is inverted.  Extraction takes
  0.02–0.9 s, 3.3 s for `subsea_pipeline` (8092 blocks).
- **Outside the promise (step 4), a choice:** the inventory copies the
  manifest's commands, so a new option would add a name to
  `api-1.0.json`.  Hiding it from the manifest would hide it from
  agents too.  So `_commands.UNPROMISED` lists it, the manifest marks it
  `"promised": false`, and `tools/api_inventory.py`
  (`promised_commands`) leaves such options out.  `--check` passes
  unchanged.  If design prefers another way (a `not_promised` entry, or
  promising the option), it is a small change.
- **A failing check writes no file:** `blocks` is `null` in the result.
  A layout may not exist past the first error.
- **The picture (step 5):** `docs/gallery/guide_figures.py blocks`.  It
  shows the tee example's junction blocks, with the front half cut away
  so the saddle's blocks show, and labels the worst block.  The dark
  twin comes from `themes.pair_folder`, as the other guide figures'.

## Questions for design

None blocking; see the choice under *Agent notes* (step 4).

## Outcome

- **Files:**
  - `hexmesh/assembly/block_preview.py` (new);
  - `tests/project/test_architecture.py` (`AGENT_IMPORTS` gains it);
  - `hexmesh/agent/cli.py` (`_write_blocks`, the Markdown line);
  - `hexmesh/agent/_commands.py` (`--blocks`, `UNPROMISED`);
  - `hexmesh/agent/_manifest.py` (`"promised": false`);
  - `tools/api_inventory.py` (`promised_commands`);
  - `docs/gallery/guide_figures.py` (`blocks`) and
    `docs/gallery/img/tee_blocks.png` with its dark twin;
  - `docs/guide/what-to-watch.md` (*See a fitting's blocks before
    meshing*), `docs/guide/cli.md`, `CHANGELOG.md`;
  - `tests/agent/test_check_blocks.py` (new, 17 tests).
- **Accept:**
  - the hero network's file opens in vtk 9.2's reader with 211 cells
    and the listed data;
  - the command doesn't import gmsh (a child-process test);
  - the worst block is `validate()`'s worst corner's block (tee, wye,
    and the hero's wye);
  - `api_inventory.py --check` passes, so nothing from this task is in
    `docs/api-1.0.json`.
- **Tests:** the whole suite passes (5707 tests, the 17 new ones included).
- **Follow-up:** `hexmesh irregular` could write its lines to the same
  kind of file.

