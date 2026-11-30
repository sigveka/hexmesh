# 0212 — The six longest geometry functions split into named steps, with docstrings

- **Status:** done
- **Decision:** [0062](../decisions/0062-maintainability-before-1-0.md) (item 4)
- **Depends on:** 0211 (types guard the refactor).
- **Blocks:** none.  Before 1.0.

Ground rules for all tasks: [README](README.md#ground-rules).

**The functions** (lengths at babe7aa):

| Function | Lines |
|---|---:|
| `hexmesh/assembly/corners.py` `connect_aligned` | 234 |
| `hexmesh/core/spec.py` `core` | 215 |
| `hexmesh/interchange/_build.py` `_place` | 192 |
| `hexmesh/assembly/tee.py` `layout` | 179 |
| `hexmesh/interchange/importers/pcf.py` `read_pcf` | 164 |
| `hexmesh/assembly/wye.py` `_layout` | 156 |

Also, if cheap: `_build._place_chain` (151), `duct_tap`'s `check` and
`layout` (128 and 127).

**Do.**
1. **The baseline first:** mesh every shipped example and the
   validation cases' smallest levels, and record each format-2 mesh
   fingerprint (task 0207) in a JSON in the task's scratch area.  Keep
   the numbers in *Agent notes*, not the meshes.
2. **Split each function** into steps named for what they do, each with
   a docstring saying what it takes, what it returns and which DESIGN or
   RESEARCH section it implements.
   - The public signature doesn't change.
   - Aim for no step over about 60 lines; say where that would hurt
     clarity, and stop there.
   - One function per commit.
3. **Behaviour preserved:** after each commit, the suite passes and every
   fingerprint matches, topology exactly.  A mismatch is a bug in the
   refactor, not a tolerance to widen.
4. **Docstrings across the touched modules:** every function in the six
   modules gets one.  Report the library-wide docstring share before
   (54 %) and after.
5. **No new behaviour, no fixes smuggled in.**  A bug found on the way
   goes in *Agent notes* and gets its own commit with a test.

**Accept.**
- The six functions are split.
- The suite passes and every fingerprint is unchanged.
- The docstring shares are reported.

## Agent notes

**Baseline (step 1)**, on 0f97dba (2026-11-30): 67 meshes, the 35
examples and each validation case's smallest from its `meshes()` (the
tee's k = 1, not the gallery's k = 2; every `mms` case), 1.52 million
nodes, 20 min with a peer's OpenFOAM run beside it.  Each written by
`write_openfoam` (MSH 2.2) and fingerprinted by
`validation.volunteer.fingerprint` (format 2).  Beside it, the SHA-256
of each entry's `Assembly.to_dict()`, about 1 s each: the check for
build-time code (`_place`, `core`, `read_pcf`), taken in a worktree at
0f97dba.  Sample topology hashes: `pcf_line` 91b9c8a7bfd8fe36, the
tee's k = 1 08360e33d93d0ae6, `mms:wye90_shell` b39a3546a03958e1,
`bifurcation_tree` d6352e624c77a4df.

**Steps refined (the user agreed):**
- after each commit, the descriptions and the mesh fingerprints, not
  the full suite (2 h 8 min under the peer's load, six times); the
  module's own test files ran instead, and CI runs the suite on the
  push;
- `subsea_pipeline` is meshed once at the end: its build (the
  bathymetry import through `_place`) is in the descriptions, and its
  5.7 min of meshing only repeats the slab builder every other mesh
  runs;
- commits 3 and 4, and 5 and 6, were fingerprinted together (separate
  modules, separate code paths); both pairs matched.

**Where 60 lines would hurt clarity:** `_place` stays at 95 lines.  Its
three closures (`junction`, `run_from`, `end_of`) share the assembly
and the junction count, and `run_from` recurses through them; splitting
further means a walker class, more restructuring than this task.
`PipeSpec.core` is 113 lines, 68 of them its public docstring.

**Order is behaviour here:** OCC numbers entities as they are created,
and a block layout's declaration order fixes the curve numbering.  Each
step creates in the original order; the topology hashes confirm it.
`PipeSpec.core`'s checks also keep their order (which error fires
first).

No bugs found.

## Questions for design

## Outcome

- **Status:** done.
- **The six functions, split** (one commit each, b1a8b70 … de62953):

  | Function | Before | After | Steps |
  |---|---:|---:|---|
  | `corners.connect_aligned` | 233 | 79 | `_slab_axial_lines`, `_slab_side_surfaces`, `_slab_core_volumes`, `_slab_curve_counts` |
  | `PipeSpec.core` | 219 | 113 (68 docstring) | `_core_shape`, `_core_layout`, `_h_wall_bump`, `_core_first_cell_grading` |
  | `_build._place` | 196 | 95 | `_start_assembly`, `_walk`, `_check_port`, `_check_junction_inlet`, `_tee_from_file`, `_wye_from_file` |
  | `Tee.layout` | 179 | 38 | `_TeeGeometry`, `_lay_stations`, `_lay_main_edges`, `_lay_turning_station`, `_lay_blocks` |
  | `read_pcf` | 164 | 95 (30 docstring) | `_merge_files`, `_component_spec`, `_scale_pipeline_points` |
  | `Wye._layout` | 156 | 31 | `_WyeGeometry`, `_lay_wye_stations`, `_lay_wye_runs`, `_lay_crotch_corners`, `_lay_daughter_edges`, `_lay_crotch_patch`, `_lay_wye_blocks` |

  Public signatures unchanged; no step over 60 lines but `_place`'s
  closures (agent notes).
- **Behaviour:** all 67 assembly descriptions and 66 mesh fingerprints
  match 0f97dba's after every split; `subsea_pipeline` on the final
  tree: matches (all 67).  The docstring commit (9a0d17a) changes no code:
  each module's syntax tree without docstrings equals the commit
  before.
- **Docstrings:** 61 added; the six modules at 100 %; the library
  54.7 % (806/1 474 functions) → 59.9 % (904/1 509).
- **Tests:** each module's test files after its split (spec 142,
  partition and architecture 127, interchange 135, tee 193, PCF 111,
  wye 166: all passed); mypy clean.  The full suite: on CI with the
  push (the local run was stopped at the user's word).
- **Proposed follow-ups:** the optional three, `_build._place_chain`
  (152 lines) and `duct_tap`'s `check` and `layout` (128, 130), not
  done: each wants another fingerprint cycle.  The fingerprint script
  (descriptions and meshes against a baseline) could become a tool for
  later refactors.
