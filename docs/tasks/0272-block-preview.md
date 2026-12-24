# 0272 — A preview of the blocks before meshing: `hexmesh check --blocks`

- **Status:** ready (before 1.0; doesn't block it)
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

## Questions for design

## Outcome
