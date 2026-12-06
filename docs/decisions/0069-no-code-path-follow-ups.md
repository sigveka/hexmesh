# 0069 — After the first-use pages: `build --openfoam`, strict spec files, the OpenFOAM helpers in the 1.0 promise

- **Status:** accepted (2026-12-06, the user: "Add build --openfoam",
  "Read first_cell, reject unknown", "Promise what the guide uses")
- **Date:** 2026-12-06
- **Tasks:** 0221, 0222
- **Relates to:** [0067](0067-docs-paths-to-first-use-and-diagrams.md)
  (paths to first use), [0068](0068-write-openfoam-case-out-of-1-0.md),
  [0053](0053-api-hardening-before-freeze.md) (the 1.0 promise)

## Context

Task 0218 wrote *Your first simulation* and *From an isometric, without
code* and ran both end to end (the coding session, 2026-12-05/06).  Its
*Outcome* proposed seven follow-ups:
1. **`splitMeshRegions -cellZones` misnames a material that is in
   pieces** (v2406, `docs/integrations/openfoam.md`).  An insulated PCF
   line whose insulation stops at a bare valve gives regions `domain2`
   and `domain3`; `-cellZonesOnly` keeps `fluid`, `steel`,
   `insulation`.  `hexmesh.study.openfoam.convert(split_regions=True)`
   and `solvers.md` use `-cellZones`, and
   `apply_boundary_roles_to_regions` looks regions up by material, so
   the Python path misnames them.  No validation case has a material in
   pieces.
2. **`hexmesh build` writes no `roles.json` and has no OpenFOAM
   output.**  A reader without Python can't retype the walls; the page
   says to set `type wall;` by hand.
3. **The CLI's *Next:* drops `--spec` and `--insulation`:** after `check
   line.pcf --spec sizes.json` it suggests `estimate line.pcf`, which
   fails.
4. **`PipeSpec.from_dict` drops unknown keys silently:** `first_cell` in
   a `core` (which `PipeSpec.core(first_cell=…)` takes) is ignored, and
   the grading stays 1.0.
5. **A spec error says only `'type'`** (a bare `KeyError`).
6. **The quality warning prints a fitting's whole repr** (about 400
   characters) where its name would do.
7. **`hexmesh.study.openfoam` isn't in the 1.0 promise,** though API.md
   documents it and the guide now teaches five of its functions:
   `set_runner`, `convert`, `check_mesh`, `foam`, `would_invert`.

Items 1, 3, 5 and 6 are bugs.  Items 2, 4 and 7 change behaviour or the
promise, so they were put to the user.

## Decision

1. **`hexmesh build --openfoam`** writes what `Assembly.write_openfoam`
   writes: MSH 2.2 for `gmshToFoam`, and `<name>.roles.json`.  It is
   additive: the default `build` is unchanged.  The *without code* page
   then retypes the walls with the roles.
   - That step needs Python today (`apply_boundary_roles_to_regions`).
     If a reader without Python still can't do it, the task proposes
     the smallest CLI step that would (e.g. `hexmesh roles <case>
     <roles.json>`), as a question, not built unasked.
2. **Spec files are strict:**
   - `PipeSpec.from_dict` reads every key the Python API takes, so
     `first_cell` in a core and in a shell works as in `PipeSpec.core()`;
   - any other key fails, with an error naming the entry (nominal size
     or position), the key, and the keys allowed there.  An error code
     is added (codes are only added; README *Stability*);
   - a missing key, like a shell without `"type"`, gets the same kind of
     message, not a bare `KeyError` (item 5).
   - **Behaviour:** a spec file with a stray key that meshes today now
     fails.  The CHANGELOG says so under *Behaviour*, with the error
     code.  There are no users yet (decision 0053), so no warning period.
3. **The 1.0 promise gains the five helpers the guide teaches:**
   `hexmesh.study.openfoam.set_runner`, `convert`, `check_mesh`, `foam`
   and `would_invert`.
   - The module gets an `__all__` with exactly these.
   - API.md marks the rest of the module *not promised* (as README
     *Stability* names other importable-but-unpromised parts).
   - A helper the guide starts to use later joins the promise by a
     decision.
   - Before promising, check that their names, arguments and defaults
     are what 1.0 should freeze.  A change needed there is a question
     for design, not a quiet fix.
4. **The bugs (items 1, 3, 5, 6) are fixed** without a further decision:
   - `convert(split_regions=True)` runs `-cellZonesOnly`, `solvers.md`
     says why, and a test uses a material in two pieces;
   - *Next:* keeps `--spec` and `--insulation`;
   - the quality warning names the fitting (its label, else `#n Type`).

## Consequences

- **Task 0221:** the CLI and spec files: points 1, 2 and items 3, 5, 6.
- **Task 0222:** the OpenFOAM helpers: point 3 and item 1.
- **CHANGELOG:**
  - *Added:* `build --openfoam`, the promised helpers;
  - *Behaviour:* strict spec files; `split_regions` region names
    (`-cellZonesOnly`).  A study that relied on `domainN` names would
    see material names instead.
- **Future expansions:**
  - the agent SDK (0019/0040) gains: `build --openfoam` serves agents,
    and strict spec files catch an agent's typo;
  - the simulation suite (0030) builds on the promised helpers;
  - 0018, 0021, 0035: none.

## Verified vs. assumed

- **Verified:**
  - items 1–7 as the coding session reported them in 0218's *Outcome*
    (runs with v2406 in Docker; the `-cellZones` finding in
    `docs/integrations/openfoam.md`);
  - the five helpers' use in `docs/guide/` (grep, 2026-12-06);
  - `hexmesh.study.openfoam` has no `__all__`.
- **Assumed:**
  - that `-cellZonesOnly` changes no validation case's regions (0218
    found no material in pieces there).  Task 0222 checks it with
    `recheck` on the CHT cases;
  - that the five helpers' signatures are fit to freeze: task 0222
    checks.
