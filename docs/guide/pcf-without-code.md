# From an isometric, without code

From a PCF isometric to a mesh and an OpenFOAM case with commands only: the spec file in full, what each command prints, and how to read an error.

<picture><source media="(prefers-color-scheme: dark)" srcset="../gallery/img/pcf_isometric_and_mesh-dark.png"><img src="../gallery/img/pcf_isometric_and_mesh.png" alt="The sample PCF line twice.  Left, drawn from the file as an isometric: from nozzle N1 on vessel V-101, a 100 mm pipe, a 100 by 50 mm tee with a 50 mm branch, a 100 mm pipe, an elbow, a reducer from 100 to 80 mm, an 80 mm pipe, a valve and a last 80 mm pipe.  Right, its hexahedral mesh, seen from the same direction."></picture>

*Where this page starts and where it ends: the sample line, and its mesh.*

PCF (the piping component file that Alias/Isogen and most plant-design
tools export) describes a line component by component.  hexmesh reads
it and builds the network; you only say what each pipe size's
cross-section is.  Everything here is a `hexmesh` command; Python users
can do the same in a script ([plant data](plant-data.md)).

**What you need:** hexmesh installed ([Installation](install.md);
`hexmesh doctor` checks it), and OpenFOAM for the last step.

## 1. The isometric

The examples use the sample line shipped with hexmesh: one insulated
100 mm line, A-100.  It leaves vessel V-101's nozzle N1, passes a
reducing tee to a 50 mm branch, then an elbow and a concentric reducer
to 80 mm.  Last come a bare flanged valve and a pipe.  Download it:

```bash
curl -O https://raw.githubusercontent.com/sigveka/hexmesh/main/hexmesh/examples/applications/pcf_line.pcf
mv pcf_line.pcf line.pcf
```

Or use your own `.pcf`.  Its sizes are in its `END-POINT` lines (the
fourth number, the nominal bore) and its units in `UNITS-BORE` and
`UNITS-CO-ORDS`.

## 2. The spec file: `sizes.json`

hexmesh needs the cross-section of each nominal size in the file.  The
sample has three: 100, 80 and 50 mm.  `sizes.json` gives each one's
section:

```json
[
  {"nominal": 0.1,
   "spec": {"n_arc": 8,
            "core": {"name": "fluid", "shape": {"type": "circle", "radius": 0.05, "n_arc": 8}, "n_radial": 4},
            "shells": [{"type": "shell", "name": "steel", "dR": 0.004, "n_radial": 2}]}},
  {"nominal": 0.08,
   "spec": {"n_arc": 8,
            "core": {"name": "fluid", "shape": {"type": "circle", "radius": 0.04, "n_arc": 8}, "n_radial": 4},
            "shells": [{"type": "shell", "name": "steel", "dR": 0.004, "n_radial": 2}]}},
  {"nominal": 0.05,
   "spec": {"n_arc": 8,
            "core": {"name": "fluid", "shape": {"type": "circle", "radius": 0.025, "n_arc": 8}, "n_radial": 4},
            "shells": [{"type": "shell", "name": "steel", "dR": 0.004, "n_radial": 2}]}}
]
```

Each entry:
- `nominal`: the nominal bore, in metres, as the file gives it (here
  `UNITS-BORE MM`, so 100 mm is 0.1).
- `spec`: the cross-section, from the centre out:
  - [`n_arc`](glossary.md#n_arc "Cells per quarter of the circumference, the same in every layer"): cells per quarter of the circumference, once for the
    section and once in its `shape`.  **The same in every entry:** one
    network has one density around, so a tee's branch can join its run
    ([one density per network](sections.md#one-density-per-network));
  - `core`: the fluid.  `radius` is the pipe's inner radius in metres;
    [`n_radial`](glossary.md#n_radial "Cells across one layer") the cells across the core's ring, from its central square
    to the wall;
  - `shells`: the layers outside it, inner first.  Here the steel wall,
    4 mm thick (`dR`), 2 cells across.  The insulation comes from the
    file (step 3).

A size the file uses but `sizes.json` lacks is an error that names it
(step 5).  Any `PipeSpec` option can go in `spec`; one section for every
size is a single object instead of the list.  The full form:
[sections](sections.md).

## 3. Check, count, look, mesh

```bash
hexmesh check line.pcf --spec sizes.json --insulation
hexmesh estimate line.pcf --spec sizes.json --insulation
hexmesh preview line.pcf --spec sizes.json --insulation --out view.png
hexmesh build line.pcf --spec sizes.json --insulation --out line.msh --openfoam
```

`--insulation` adds the file's insulation (`INSULATION ON`, of the
pipeline's `INSULATION-THICKNESS`) as a third layer.  Leave it out for
bare pipe.  Every command needs `--spec`.  `--openfoam` writes the mesh
for OpenFOAM (step 4); leave it out for any other solver.

**`check`** builds the network in pure Python, without meshing, and
reports errors and warnings, each with its fix.  The sample passes, with
one warning:

```
## Check: line.pcf passes

### Warnings

- `fitting_quality_warning`: fitting TEE_1 (#1 Tee), line.pcf:19: predicted corner
  scaled Jacobian 0.258 is below PREDICTED_SJ_WARN 0.3; …the branch ratio r/R 0.5
  limits the junction core
```

The reducing tee (file line 19) has a branch half its run's radius,
which limits its corner cells' shape.  It is a warning: the mesh is
valid ([what to watch](what-to-watch.md)).

**`estimate`** gives the exact cell count, per [fitting](glossary.md#fitting "One piece of a network: a Straight, Bend, Tee, Wye, Reducer …"), before any mesh:

```
| fitting | type      |  cells |
|--------:|-----------|-------:|
|       0 | Straight  |  6 080 |
|       1 | Tee       |  5 568 |
…
|         | **total** | 35 712 |
```

**`preview`** draws the line to `view.png` (it needs matplotlib).

**`build`** meshes it: the only command that runs gmsh, about 20 s here.

```
## Mesh written

- file: `line.msh`
- cells: 35 712 hexahedra
- boundary roles: `line.roles.json`
- quality: worst minSICN 0.062 (worst in fluid), no bad elements; checkMesh skewness 2.79 (interior face)
```

With `--openfoam` the mesh is MSH 2.2, the format `gmshToFoam` reads
best, and `line.roles.json` beside it says what each boundary is: wall,
[open end](glossary.md#open-end "A port no fitting continues from: an inlet or outlet of the network") or [interface](glossary.md#interface "The face two fittings share at a port, built once").

`gmsh line.msh` opens it.  The boundaries are named by the file:
`fluid_V_101_N1` at the vessel nozzle, `fluid_A_100_end2` and
`fluid_A_100_end3` at the two open ends.  Each layer has its own:
`steel_…` and `insulation_…`.  Then there are `steel_wall` and
`insulation_wall`, and `insulation_end` where the insulation stops at
the bare valve.

## 4. Convert for OpenFOAM

In your case directory, with its `system/` files (`controlDict`,
`fvSchemes`, `fvSolution`: [Your first simulation](first-simulation.md)
shows them):

```bash
gmshToFoam -keepOrientation ../line.msh
splitMeshRegions -cellZonesOnly -overwrite   # several materials only
```

- **`-keepOrientation`** is right when `build` reports no bad elements:
  every hex is then right-handed, and gmshToFoam's own test would flip
  some valid ones ([solvers](solvers.md#openfoam)).
- **`-cellZonesOnly`**, not `-cellZones`: this line's insulation is in two
  pieces either side of the bare valve.  `-cellZones` would make each
  piece its own [region](glossary.md#region "One material's cells as a mesh of its own, after splitMeshRegions") (`domain2`, `domain3`).  `-cellZonesOnly` keeps one
  region per material: `fluid`, `steel`, `insulation`
  (`docs/integrations/openfoam.md`).
- **Wall types:** every boundary is a plain `patch` after `gmshToFoam`.
  The [interfaces between materials](glossary.md#material-interface "The face two touching materials share, conformal; a mappedWall pair after splitMeshRegions") are already coupled (`mappedWall`),
  but the walls need `type wall;` for wall functions.  **This step needs
  Python** (one line; hexmesh has no command for it yet).  It reads
  `line.roles.json` and retypes the walls of every region:

  ```bash
  python3 -c "from hexmesh.io.writers.openfoam_boundary import apply_boundary_roles_to_regions; apply_boundary_roles_to_regions('.', '../line.roles.json')"
  ```

  Or set `type wall;` by hand in `constant/<region>/polyMesh/boundary`
  for the patches the [roles file](glossary.md#roles-file "NAME.roles.json: each group's role, wall, open end or interface") calls `wall`.

From here the case needs its fields and properties per region; [Your
first simulation](first-simulation.md) shows a complete case, and the
[heated pipe validation case](../../validation/heated_pipe/README.md) a
multi-region one.

## 5. When it fails: reading an error

Every error names its cause and its fix, and, for a PCF problem, the
file and line.  Two common ones:

**A size missing from `sizes.json`:**

```
- `cli_spec_size_missing`: spec sizes.json has no entry for nominal size 0.05 m
  (it has 0.1, 0.08) Fix: add an entry for nominal 0.05 to sizes.json
```

**A gap in the isometric**, here an end point moved by 5 mm:

```
- `network_disconnected`: component 2 (PIPE PIPE_2 at [1.105 0.3 0.], gap.pcf:25):
  starts 0.005 m from the open end of component 1 (TEE TEE_1 at [1.1 0. 0.],
  gap.pcf:19); the network must be one connected piece.
```

`gap.pcf:25` is the component's line in the file.  Ends closer than the
snap tolerance are joined: by default 0.11" (2.79 mm), just above the
weld root gap PCF exports leave between components.  Ends further apart
are an error, because a real gap in a plant line shouldn't be meshed
over.  The
tolerance, and how to change it: [plant data](plant-data.md#how-ends-are-connected-the-snap-tolerance).

`--debug` adds the traceback, and `--json` gives the same result as JSON
([the hexmesh command](cli.md)).

---

**Next:** [Your first simulation](first-simulation.md) · [Back to the guide](../GUIDE.md)
