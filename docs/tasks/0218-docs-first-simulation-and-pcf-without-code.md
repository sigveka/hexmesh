# 0218 — Two guide pages: *Your first simulation* and *From an isometric, without code*

- **Status:** done (2026-12-06)
- **Decision:** [0067](../decisions/0067-docs-paths-to-first-use-and-diagrams.md)
  (point 1)
- **Depends on:** — (0217 links them; either can land first)

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  CFD engineers, hexmesh's main audience, have no path from a
mesh to a running case.  `guide/solvers.md` stops after the conversion
and the patch roles.  Plant engineers without Python have one sentence:
`hexmesh check line.pcf --spec sizes.json`, with `sizes.json` never
shown.  Decision 0067's assessment, items 1 and 2.

**Where.**
- New: `docs/guide/first-simulation.md`, `docs/guide/pcf-without-code.md`.
- Used: `hexmesh.io.write_openfoam_case` (public, `hexmesh/io/writers/openfoam.py`),
  `hexmesh.study.openfoam` (`convert`, `run_solver`, `set_runner`), the
  Poiseuille case's setup (`validation/poiseuille/`), the CLI's PCF
  `--spec`.
- Tests in `tests/project/` (or beside the CLI's tests).

**Do.**
1. **Find out what `write_openfoam_case` gives.**
   - Write a case for the quick start's elbow (one region) and the
     README's insulated tee (three regions).
   - Run it, or try to, with OpenFOAM v2406 in Docker.
   - Under *Agent notes*: what it writes, what is missing for a first
     run (boundary values in `0/`, `regionProperties`, …), and whether
     it fits the `Assembly` API or was written for the old `Network`.
   - If it can't serve a first run without changes that are API
     decisions, stop and ask under *Questions for design* (with the
     smallest change that would work).
2. **`first-simulation.md`: from the quick start's mesh to a picture.**
   Every command shown:
   - an incompressible run first: the elbow, `simpleFoam`, laminar
     water.  Mesh, convert (`convert` with `keep_orientation`), patch
     roles, the case files (from `write_openfoam_case`, or a small
     template the page shows in full), the inlet and outlet values, and
     the run;
   - OpenFOAM installed or in Docker (`set_runner`), and v2406 for
     buoyant and CHT solvers (said once, linked);
   - looking at the result: `paraFoam` / ParaView, which field, and what
     a converged run looks like (residuals; `checkMesh`'s verdict);
   - **then multi-region**, kept short: the insulated tee,
     `splitMeshRegions`, `chtMultiRegionFoam`, pointing to the heated-pipe
     validation case as a complete worked example;
   - what to watch: link `what-to-watch.md`, don't repeat it.
3. **`pcf-without-code.md`: from an isometric to a mesh and a case, with
   commands only.**
   - The spec file in full (`sizes.json`: each nominal size to its
     section), with a commented example for the shipped sample line.
   - `hexmesh check`, `estimate` (with `--insulation`), `preview`,
     `build`, then conversion.  What each prints, shortened.
   - How to read a PCF error (the file and line it names), and the snap
     tolerance (link).
4. **Tests:**
   - the pages' meshing commands and snippets run in the fast suite
     (the elbow's mesh, the PCF commands on the shipped sample);
   - the OpenFOAM run runs under `-m openfoam` (as the other
     OpenFOAM-backed tests);
   - a test that each page's shown output matches what the command
     prints, where it is stable (cell counts, group names).
5. **Links:** GUIDE's learning path gets *Your first simulation* as step
   6, and *I want to…* gets both pages.  `solvers.md`'s OpenFOAM section
   links the first simulation.  `plant-data.md` links the no-code page.
   Add both to the site's sidebar order.

**Accept.**
- A reader with OpenFOAM in Docker can follow *Your first simulation*
  from `pip install` to a converged elbow and a ParaView picture.  Shown
  by the `-m openfoam` test, and once by hand (*Outcome*: the time it
  took, the OpenFOAM version).
- A reader without Python can follow the PCF page to a `.msh` and a
  converted case.  Its commands are tested.
- Docs tests pass; the site builds with every link resolved.

**Out of scope.**  A case-template API beyond what step 1 asks for;
turbulence set-up advice beyond a link to `what-to-watch.md`; other
solvers' first runs.

## Agent notes

- **Step 1: what `write_openfoam_case` gives** (2026-12-05, OpenFOAM v2406
  in Docker, `opencfd/openfoam-default:2406`; the session's scratch
  folder, deleted after).
  - **The elbow,** fluid only (4992 cells, worst scaled Jacobian 0.79),
    `write_openfoam_case(case, regions=["fluid"], solver="simpleFoam")`,
    then `convert(case, msh, keep_orientation=True)`.
    - It writes 7 files: `system/controlDict`, `fvSchemes`,
      `fvSolution`, `system/fluid/fvSchemes` and `fvSolution`,
      `constant/regionProperties` and `Allrun`.
    - Nothing in `0/`, no transport properties, no turbulence model.
    - Its `fvSchemes` has `divSchemes { default none; }` with no entry.
      Its `fvSolution` has `p_rgh`, `U|T|k|epsilon` and `PIMPLE`, but no
      `p` and no `SIMPLE`.  The `regionProperties` and `system/fluid/`
      are always written, a single region included.
    - `simpleFoam` stops at once: `cannot find file "…/0/p"`.  The
      schemes and solution would fail next.
    - The conversion itself is right: `fluid_inlet` and `fluid_outlet`
      are patches, `fluid_wall` a wall.
  - **The README's insulated tee,** three regions, with
    `chtMultiRegionFoam` (the default) and
    `convert(…, split_regions=True)`: the split works (`fluid`, `steel`,
    `insulation`).  `chtMultiRegionFoam` stops at `cannot find file
    "…/constant/g"`, with every region's `0/` fields and
    thermophysical properties missing behind it.
  - **What it is:** a directory scaffold from before the `Assembly` API.
    Its docstring says "from a Network's regions", and it takes region
    names only: no mesh, no patches, no roles.  It prints its "next
    steps" to stdout, and its `Allrun` assumes `mesh.msh` and always
    splits regions.  It is public and frozen (`hexmesh.io.__all__`,
    `docs/api-1.0.json`), but not in API.md.  Its only test checks the
    line endings (`tests/io_formats/test_openfoam_output.py`, task 0092).
  - **What a first run needs instead: 7 files, 52 lines,** checked on
    the same mesh:
    - `controlDict` (simpleFoam, up to 2000 iterations);
    - `fvSchemes` (steady, `linearUpwind` for U);
    - `fvSolution` (GAMG for p, smooth for U, `SIMPLE` with
      `residualControl` p 1e-5, U 1e-6, relaxation 0.3/0.7);
    - `transportProperties` (ν 1e-6);
    - `turbulenceProperties` (laminar);
    - `0/U` (inlet 0.005 m/s, Re 1000; outlet zero gradient; noSlip
      wall);
    - `0/p` (outlet 0).
    The patch names are the roles hexmesh writes.  `checkMesh`: "Mesh
    OK."  `simpleFoam`: "SIMPLE solution converged in 95 iterations",
    in 2 s.  The dictionaries follow the Poiseuille case's
    (`validation/poiseuille/openfoam.py`).

## Questions for design

- **`write_openfoam_case` can't serve a first run** (step 1, *Agent
  notes*).  Every file a simpleFoam or chtMultiRegionFoam run needs
  beyond `controlDict` is missing or wrong, so the page can't use it
  as it is.  Changing it is an API decision: it is frozen in
  `docs/api-1.0.json`.  Options, smallest first:
  1. **No API change** (my recommendation).  The page shows the 7-file,
     52-line template in full (step 2 allows this) and doesn't mention
     `write_openfoam_case`.  The multi-region part links the heated-pipe
     validation case's files.  The function stays, documented for what it
     is (a multi-region directory scaffold), or is deprecated by a later
     decision, since it predates `Assembly`.
  2. **A new function** beside it, e.g.
     `hexmesh.study.openfoam.write_simple_case(case, *, inlet_velocity,
     nu)`, writing those 7 files from the mesh's roles.  This is new API
     (a decision), and it invites the next request: turbulence, CHT,
     other solvers.
  3. **Fix `write_openfoam_case` in place,** making `solver="simpleFoam"`
     write a runnable single-region case.  That changes a frozen
     function's output, and it still needs physical inputs it doesn't
     take (inlet velocity, viscosity), so its signature changes.
  Which one?  With option 1, step 2 can start at once.  Step 3 (the PCF
  page) doesn't depend on this.

  **Answer (the user, 2026-12-06, through the design session: "Show
  the template"; decision 0068).**  Option 1.
  - The page shows the 7-file template in full and doesn't mention
    `write_openfoam_case`.  The multi-region part links the heated-pipe
    validation case.
  - Step 2 goes on at once.
  - Test the template as the page shows it: the files the test writes
    are the page's text, so the two can't drift.
  - The function itself is deprecated and leaves the 1.0 promise (the
    user: "Deprecate, drop from 1.0"): task 0220, not this one.

## Outcome

**Files.**
- New pages:
  - `docs/guide/first-simulation.md`: the elbow's fluid; the 7 case files
    in full; `convert`, `check_mesh` and simpleFoam through
    `hexmesh.study.openfoam`, with the commands by hand; what a converged
    run looks like; ParaView; a short multi-region section linking the
    heated pipe case;
  - `docs/guide/pcf-without-code.md`: the sample's download, `sizes.json`
    in full with each key, `check`, `estimate`, `preview` and `build`
    with their output shortened, the conversion, and two errors read.
- New tests:
  - `tests/project/test_first_simulation.py`: 9 fast and 1 `-m
    openfoam`.  The case files the test writes are the page's blocks, and
    its Python blocks run as shown;
  - `tests/project/test_pcf_without_code.py`: 7 tests, about 22 s.  The
    page's `sizes.json` and commands run in a subprocess on the shipped
    sample, and every output line the page quotes is checked against
    what they print.
- Links:
  - GUIDE: the learning path's step 6, two *I want to…* rows, the
    chapter list, and the PCF page beside plant data;
  - `solvers.md`'s OpenFOAM section and `plant-data.md` link the pages;
  - `docs/site.py`'s `ORDER` places both.
- `docs/integrations/openfoam.md`: the `-cellZones` finding (below).

**Measured.**
- **The first simulation, run from the page's own text** by its
  `-m openfoam` test (OpenFOAM v2406 in Docker), mesh to converged run:
  8 s.  `checkMesh` says "Mesh OK."; simpleFoam converges in 95
  iterations; `fluid_wall` is typed `wall`.  The reader's time is
  mostly OpenFOAM's Docker pull (1.5 GB) and typing the 7 files.  I
  didn't open ParaView (no display here).  The page's description of
  the picture was checked on the fields instead:
  - along the outlet straight, the fastest fluid sits towards the
    outside (x = 0.855 against the axis at 0.8, at z = 0.35 to 0.75);
  - in the bend, p rises from the inner wall to the outer;
  - p falls from inlet to outlet.
  A first version said the fast fluid moves outwards *in* the bend; at
  45° it is still near the centre, so the page says "past the bend".
- **The PCF page:** 35,712 cells; `build` 16 s; the sample converts
  with `gmshToFoam -keepOrientation` and splits into `fluid`, `steel` and
  `insulation`.
- The site builds with both pages: 364 pages, every link and anchor
  resolved.

**Found (proposed follow-ups):**
1. **`splitMeshRegions -cellZones` misnames a material in pieces** (v2406,
   recorded in `docs/integrations/openfoam.md`).  The sample's insulation
   stops at the bare valve, so it is in two pieces, and `-cellZones`
   makes them regions `domain2` and `domain3`.  `-cellZonesOnly` keeps
   `fluid`, `steel` and `insulation`.  The PCF page uses
   `-cellZonesOnly`.  But `hexmesh.study.openfoam.convert(split_regions=
   True)` runs `-cellZones`, and `apply_boundary_roles_to_regions` looks
   regions up by material name, so an insulated PCF line through Python
   gets misnamed regions.  `solvers.md` shows `-cellZones` too.  A small
   code fix (`-cellZonesOnly`), with a test on a material in two pieces.
   No validation case has one.
2. **`hexmesh build` writes no roles file and has no OpenFOAM option.**
   Its MSH 4.1 converts fine with v2406 (as `write_openfoam`'s MSH 2.2
   does, the same patches but the `interface_*` groups), but without
   `line.roles.json` a reader without Python can't retype the walls.  The
   page says to set `type wall;` by hand.  A `build --openfoam` (MSH 2.2
   and roles, as `write_openfoam`) would close it: a CLI change, so a
   decision.
3. **The CLI's *Next:* suggestions drop `--spec` and `--insulation`.**
   After `check line.pcf --spec sizes.json` it suggests `hexmesh estimate
   line.pcf`, which fails without `--spec`.  A bug.
4. **`PipeSpec.from_dict` drops unknown keys silently:** `"first_cell"` in
   a `core` (as `PipeSpec.core(first_cell=…)` takes) is ignored, and the
   grading stays 1.0.  A spec file with a typo meshes without a word.
   It should be an error, or `first_cell` should be read.
5. **A spec error says only `'type'`:** a shell without `"type": "shell"`
   gives `spec sizes.json: a PipeSpec description or a list of
   {"nominal", "spec"}: 'type'` (a bare `KeyError`).  It should name the
   entry and the missing key.
6. **The quality warning prints the whole `Tee(...)` repr** (about 400
   characters) where `TEE_1` or "fitting #1 (Tee)" would do.
7. **`hexmesh.study.openfoam` isn't in `docs/api-1.0.json`**, though
   API.md documents it (*OpenFOAM helpers*) and both the solvers chapter
   and the first simulation use `set_runner`, `convert`, `check_mesh`
   and `foam`.  Whether they are promised for 1.0 is for design.
