# 0221 — `hexmesh build --openfoam`, strict spec files, and the CLI bugs from the PCF page

- **Status:** ready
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

## Questions for design

## Outcome
