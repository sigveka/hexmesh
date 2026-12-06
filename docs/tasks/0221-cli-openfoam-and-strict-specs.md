# 0221 — `hexmesh build --openfoam`, strict spec files, and the CLI bugs from the PCF page

- **Status:** done (2026-12-06)
- **Decision:** [0069](../decisions/0069-no-code-path-follow-ups.md) (points 1, 2, 4)
- **Depends on:** —

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  Task 0218's *without code* page found these:
- `hexmesh build` gives no OpenFOAM output and no roles, so walls are
  retyped by hand;
- a spec file silently ignores keys it doesn't know (`first_cell` in a
  core included);
- a missing key gives a bare `KeyError`;
- *Next:* suggests commands that fail without `--spec`;
- quality warnings print a 400-character repr.
0218's *Outcome*, items 2–6.

**Where.**  The CLI (`hexmesh/agent/cli.py` and the build command's
module), `PipeSpec.from_dict` (`hexmesh/core/spec.py`), the error codes
(`hexmesh.errors`), the quality warning's text, `docs/guide/cli.md`,
`docs/guide/pcf-without-code.md`, the manifest, `CHANGELOG.md`, tests.

**Do.**
1. **`build --openfoam`:** MSH 2.2 and `<name>.roles.json`, the same
   files as `Assembly.write_openfoam`.
   - Default `build` unchanged.  The manifest lists the option.  Its
     JSON result names both files.
   - Test: a PCF build with `--spec` and `--openfoam` gives the files,
     and the roles match `write_openfoam`'s for the same network.
2. **The page:** `pcf-without-code.md` uses `--openfoam` and the roles.
   - If retyping the walls still needs Python, say so plainly on the
     page.
   - Under *Questions for design*, propose the smallest CLI step that
     would remove that need (decision 0069 point 1).  Don't build it.
3. **Strict spec files:**
   - `PipeSpec.from_dict` accepts every key `PipeSpec.core()`,
     `.shell()` and the duct forms take (`first_cell` and the rest);
   - an unknown key fails with a new error code, the entry (nominal
     size, or the list position) and the allowed keys;
   - a missing required key (`"type"`) fails the same way;
   - round trip: `from_dict(spec.to_dict())` holds for every gallery
     example's spec;
   - tests for each.
4. ***Next:* keeps `--spec` and `--insulation`** (and any other option
   the command needs to run again), with a test on the PCF commands.
5. **The quality warning names the fitting:** its label if it has one,
   else `#n Type` (as `check_quality(by="fitting")` names it).  Test
   the text.
6. **CHANGELOG:**
   - *Added:* `--openfoam`;
   - *Behaviour:* strict spec files and the error code;
   - *Fixed:* *Next:*, the warning text.

**Accept.**
- The PCF page's commands run without Python up to the converted case;
  the wall step is as the page says.
- A spec with `first_cell` in a core grades the core, shown by the
  first cell's size in the mesh.  A spec with a misspelt key fails,
  naming it.
- Tests pass; the manifest and API.md's CLI section match.

**Out of scope.**  A `hexmesh roles` or case-writing command (only
proposed, step 2); other output formats on the CLI.

## Agent notes

- **One code for unknown and missing keys:** `spec_key_invalid`, as the
  task's "fails the same way".  `where["field"]` says which
  (`core.first_cel`, `shells[0].type`), `value` the key, `limit` the
  keys allowed there.  The checks are in `hexmesh.core.shape.check_keys` (in `shape`, which `spec` imports, so the two don't import each other).
  The shape's keys come from its class's signature (`CircleShape`:
  `radius`, `n_arc`, `arcs`).
- **The core takes every `core()` keyword:** `first_cell`, `radius`,
  `half_w`, `half_h` (a hand-written core may give `radius` instead of a
  `shape`).  `n_radial` stays required for an O-H core.  A core given
  `first_cell` and no `radial_grading` is graded by `first_cell`; with
  both, `core()` decides as it does in Python.  A shell takes every
  `shell()` keyword.  The legacy `square_shell` keeps its `half_w` and
  `half_h`.
- **`--spec` names the entry** by wrapping the `SpecError`
  (`SpecError.wrap`, keeping the code): `spec sizes.json, entry 2
  (nominal 0.05 m): …`, with `where["entry"]` and `where["source"]`.  A
  list entry that isn't `{"nominal", "spec"}`, or a nominal that isn't a
  number, is `cli_input_unreadable` naming the entry.  Before, a bare
  `KeyError` printed `'type'`.
- **The fitting in messages:** `Edge.__str__` is new (`fitting #1 Tee`,
  or `fitting TEE_1 (#1 Tee)` with a label, then `, file:line`).
  `__repr__` keeps the parameters for debugging.  Every message that
  formatted the edge changes, errors included, not only the quality
  warning.  `hexmesh/agent/support.json` is regenerated (8 messages).
- ***Next:*** a `_rerun(args)` helper gives the network with `--spec`
  and `--insulation`.  It is used in every *Next:* command and every
  "needs --out/--inputs/--table" hint.  After a plain `build`, *Next:*
  offers `build … --openfoam`.  After `build --openfoam` it offers
  `gmshToFoam`, with `-keepOrientation` when the quality check found no
  bad elements.

## Questions for design

**Step 2: the smallest CLI step that removes Python from the no-code path**
(proposed, not built; decision 0069 point 1).

After `build --openfoam`, `gmshToFoam` and the split, only the walls'
type needs Python: one line, `apply_boundary_roles_to_regions('.',
'../line.roles.json')`, which the page shows and says is Python.

- **Proposal:** `hexmesh retype CASE --roles M.roles.json`.  It runs
  `apply_boundary_roles_to_regions(CASE, roles)` on every region, or on
  the unsplit mesh.  It prints the retyped patches per region, and the
  role file's groups that the case doesn't have, which the function
  already warns about.  It needs neither gmsh nor OpenFOAM: it edits the
  `boundary` files.  The manifest lists it with a `{retyped: {region:
  [patches]}}` result.  About 40 lines and a test.  The page's Python
  line becomes `hexmesh retype . --roles ../line.roles.json`.
- **Alternatives, larger:**
  - `build --openfoam --case DIR` that runs `gmshToFoam` and the split
    itself.  That needs OpenFOAM and a runner, and makes `build`
    depend on the study's runner;
  - a case writer: out of scope by decision 0068.
- **Name:** `retype` is a verb for what it does.  `roles` would read as
  "show the roles".

## Outcome

**Files.**
- `hexmesh/agent/_commands.py`: `--openfoam` and the build result's
  `roles`.
- `hexmesh/agent/cli.py`: `--openfoam`; `_rerun`; the spec entry in
  errors; `--spec` list entries checked.
- `hexmesh/core/spec.py`: `from_dict` strict and complete;
  `check_keys`; the key lists.
- `hexmesh/core/shape.py`: `shape_from_dict` checks a shape's keys.
- `hexmesh/errors.py`: `spec_key_invalid`.
- `hexmesh/assembly/_graph.py`: `Edge.__str__`.
- `hexmesh/agent/support.json` (regenerated), `docs/api-1.0.json` (the
  CLI's option and result).
- Docs:
  - `docs/guide/pcf-without-code.md`: `--openfoam`, the roles, the
    case directory, and the wall step said to need Python, with its one
    line;
  - `docs/guide/cli.md`: `--openfoam`, PCF options, strict specs;
  - `API.md`: the build row and `from_dict`;
  - CHANGELOG: *Added*, *Behaviour*, *Fixed*.

**Tests.**
- `tests/core/test_spec_keys.py` (47):
  - the round trip for the sections of all 35 examples
    (`tests/data/examples_built.json`);
  - `first_cell` grades a core as `core(first_cell=)` does;
  - core and shell keywords are read;
  - 9 unknown or missing keys, each named with its `where` and allowed
    keys;
  - the CLI names the entry.
- `tests/agent/test_cli.py`:
  - `--openfoam` on the PCF sample gives MSH 2.2 and the same roles as
    `write_openfoam`;
  - *Next:* and hints keep `--spec` and `--insulation`;
  - the fitting's short name;
  - the build Markdown's new *Next:*.
- `tests/project/test_pcf_without_code.py` (8): the page's own build
  command, its roles file, and its Python line against the function.
- `tests/fittings/test_tee.py`: the warning's new prefix.

**Suite** (2026-12-06, in foreground batches after a memory stop): core,
interchange, agent, fittings, assembly, io_formats, project and
validation_suite pass.  Three fixes along the way:
- the CLI imported an io writer (the agent layer may not): the roles
  path is computed in place;
- `shape` and `spec` imported each other: `check_keys` moved to `shape`;
- the new code was missing from API.md's table and the inventory.
Two tests matched the old long fitting text (`test_assembly_guards`,
`test_io_readers`): updated.  Not run here: three round trips in
`test_msh_recipe.py` (`rocket_injector_manifold`, `micromixer`,
`subsea_pipeline`), over ten minutes each in parallel; CI runs them.
The other 51 pass.

**The acceptance, by hand** (OpenFOAM v2406 in Docker, 2026-12-06): the
page's `sizes.json` and build command, then `gmshToFoam -keepOrientation
../line.msh` and `splitMeshRegions -cellZonesOnly -overwrite` in a case
directory, then the page's Python line.  Regions `fluid`, `steel`,
`insulation`; `steel_wall`, `insulation_wall` and `insulation_end` are
`wall`; the open ends stay `patch`; the interfaces are `mappedWall`.
Up to the converted case, no Python; the wall step is as the page says.
