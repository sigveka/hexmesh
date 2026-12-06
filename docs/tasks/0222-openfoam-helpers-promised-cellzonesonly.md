# 0222 — The OpenFOAM helpers the guide teaches enter the 1.0 promise; `split_regions` keeps material names

- **Status:** ready
- **Decision:** [0069](../decisions/0069-no-code-path-follow-ups.md) (points 3, 4)
- **Depends on:** —

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  The guide now teaches five functions of `hexmesh.study.openfoam`
(`set_runner`, `convert`, `check_mesh`, `foam`, `would_invert`), but the
module isn't in `docs/api-1.0.json`.  And `convert(split_regions=True)`
runs `splitMeshRegions -cellZones`, which names a material that is in
pieces `domainN`.  `apply_boundary_roles_to_regions` then can't find
it.  Task 0218, *Outcome* items 1 and 7.

**Where.**  `hexmesh/study/openfoam.py`, `docs/api-1.0.json` and its
generator, API.md's *OpenFOAM helpers*, `docs/guide/solvers.md`,
`docs/integrations/openfoam.md`, `CHANGELOG.md`, tests (the API
inventory; an OpenFOAM-marked test for the split).

**Do.**
1. **Review the five before freezing them.**  For each: the name, the
   arguments (positional or keyword-only), the defaults, the return
   value, and the errors.  Is it what 1.0 should promise until 2.0?
   Record a line each under *Agent notes*.  A change that is more than
   adding keyword-only markers or docs is a question for design.
2. **`__all__`** in `hexmesh/study/openfoam.py` with exactly the five.
   Regenerate `docs/api-1.0.json`; the inventory tests pass.  API.md
   marks the module's other functions *not promised*.
3. **`-cellZonesOnly`:**
   - `convert(split_regions=True)` runs it;
   - `solvers.md` shows it and says why (a material in pieces), linking
     the integration note;
   - test with a network whose insulation stops at a bare valve (as the
     PCF sample), under `-m openfoam`: the regions are the material
     names, and `apply_boundary_roles_to_regions` retypes their walls.
4. **The validation cases:** check that no CHT case's regions change
   (decision 0069's assumption).  Read the stored region lists, or run
   `recheck` on the CHT cases.  Say which under *Outcome*.
5. **CHANGELOG:**
   - *Added:* the five promised helpers;
   - *Behaviour:* `split_regions` gives material names
     (`-cellZonesOnly`) where `-cellZones` gave `domainN` for a material
     in pieces.

**Accept.**
- The five are in `docs/api-1.0.json` and `__all__`, and API.md says
  which are promised.
- The split test passes with OpenFOAM v2406; no validation case's
  regions change.

**Out of scope.**  Promising other helpers (each by a decision);
`write_openfoam_case` (task 0220).

## Agent notes

## Questions for design

## Outcome
