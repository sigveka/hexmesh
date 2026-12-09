# Studies

## Study runner (`hexmesh.study`)

One study file gives many variants (decision 0025).  Usage is in
[the guide](../guide/studies.md).

**Study file** (JSON; paths relative to it; every key but `template` is
optional):

| key | value |
|---|---|
| `template` | `{"python": "module:function"}`: `function(params: dict) -> Assembly`, imported from the study file's directory; or `{"json": "path"}`: a `to_dict()` description with `"$name"` placeholders |
| `parameters` | fixed values, in every variant |
| `sampling` | one of `{"table": {"rows": [...]}}`, `{"table": {"csv": "path"}}`, `{"grid": {name: [values]}}` (Cartesian product, first name slowest), `{"lhs": {"ranges": {name: [lo, hi]}, "n": N, "seed": S}}` (Latin hypercube) |
| `budget` | `max_cells_variant` (each variant's `validate(max_cells=…)`), `max_cells_total` |
| `output` | output directory (default `study`) |
| `jobs` | mesh processes at once (default 1; `--jobs` overrides) |
| `format` | `"msh"` (`Assembly.write`) or `"openfoam"` (`write_openfoam`, with its `.roles.json`) |
| `walls_by_fitting` | passed to the mesh writer |
| `case` | `{"template": "dir", "split_regions": false}`: an OpenFOAM case without a mesh, copied per variant (needs `"format": "openfoam"`) |
| `run` | `{"command": "./Allrun", "cores_per_job": 1, "post": "module:function", "timeout": 3600}` (needs `case`) |

- A variant's parameters are `parameters` updated by one sample.  Its
  directory is `output/variants/<hash>/`, where the hash is taken over
  the canonical parameters (sorted keys; `90.0` and `90` are the same).
- **JSON placeholders** replace the whole value; there are no expressions,
  and `"$$x"` is the literal `"$x"`.  A placeholder with no parameter, or
  a parameter that no placeholder uses, is a `StudyError`.

**Stages.**
- **preflight**: in-process, no GMSH.  For every variant: build,
  `validate()`, `cell_count()`, the topology key, and quality warnings
  (`Assembly.warnings`).  Then the total budget.
- **mesh**: one subprocess per variant, at most `jobs` at once.
  - Writes `mesh.msh`, `network.json`, `params.json` and `result.json`.
  - `result.json` holds: cells predicted and meshed, `all_hex`, min SICN,
    min scaled Jacobian and its fitting, mesh time, group roles.
  - Skips a variant whose mesh and result exist and whose
    `network.json` is unchanged.
  - A crash is recorded as `mesh_failed`, with the error.

- **case**: for every meshed variant, `variants/<hash>/case`.
  - A copy of the template, with its `$name` tokens replaced by the
    variant's parameters.
  - The mesh converted (`gmshToFoam`, then `splitMeshRegions -cellZones`
    with `split_regions`) and its patches retyped from the role manifest.
  - Whole tokens only: `$D` is a placeholder, `$Dmax` another name, and
    `$$` a literal `$`.
  - OpenFOAM's own references are left alone: a keyword defined on
    another line of the same file (`$internalField`), or `$FOAM_…` /
    `$WM_…`.
  - Any other unknown `$name` fails the case with an error naming the
    file.
  - Redone when the network, the template's files or the parameters
    change.
- **run**: `command` runs in each ready case with the OpenFOAM
  environment, at most `jobs` at once.
  - `jobs × cores_per_job` must not exceed the machine's cores.
  - Output goes to `case/log.run`.
  - Then `post(case_path, params) -> dict` gives the variant's `result`;
    in `study.csv` its keys become `result.<key>` columns.
  - A non-zero exit, a timeout or a failing `post` is recorded as
    `run_failed`, not raised.
  - Redone only when the case or the command changes.
  - It refuses while another session's pytest, `*Foam` or `mpirun`
    processes run (`hexmesh.study.other_runs`), unless `--force`.

**Statuses:**
- `checked`: preflight passed, not meshed.
- `preflight_failed`, `meshed`, `mesh_failed`.
- `case_ready`, `case_failed`.
- `done`, `run_failed`.

**OpenFOAM helpers** (`hexmesh.study.openfoam`, shared with the
validation scripts):
- **Promised for 1.0** (`__all__`, decision 0069): the five the guide
  uses.
  - `set_runner(spec)`: where commands run (the runners below).
  - `foam(cmd, case, *, log, mounts=())`: run a command in the case's
    directory, its output to `case/log`.  Returns its standard output;
    a failure raises `FoamCommandFailed` (a `StudyError` and a
    `RuntimeError`).
  - `convert(case, msh, *, split_regions=False,
    keep_orientation=False)`: `gmshToFoam`, then the walls retyped from
    `<msh>.roles.json`.  Returns the retyped patches.
    - `split_regions` runs `splitMeshRegions -cellZonesOnly`, one region
      per material.  `-cellZones` would name each piece of a material in
      pieces `domainN` (task 0222).
    - `keep_orientation=True` runs `gmshToFoam -keepOrientation`.
      gmshToFoam's own orientation test flips valid, strongly warped
      hexes inside out (wye junctions, task 0074), so pass it when the
      worst scaled Jacobian is positive.
  - `check_mesh(case, region=None)`: `checkMesh`, as a dict with
    `mesh_ok`, `cells_foam`, `max_non_orthogonality`, `max_skewness`
    and `max_aspect_ratio`.
  - `would_invert(msh)`: how many hexes of an MSH 2.2 file gmshToFoam's
    test would flip.  Needs neither OpenFOAM nor gmsh.
- **Not promised**, shared with the validation scripts and the study:
  `header`, `run_solver`, `runner`, `have_openfoam`;
- readers: `read_points`, `read_faces`, `read_labels`, `read_zone`,
  `read_internal`, `read_patch_faces`, `read_patch_values`;
- `latest_time`, `face_geometry` / `cell_geometry` (OpenFOAM's own
  constructions) and `substitute_case`.
- runners (`set_runner`, or `HEXMESH_OPENFOAM`): `native` (sources
  `HEXMESH_OPENFOAM_RC`, default `/usr/share/openfoam/etc/bashrc`),
  `path` (OpenFOAM already in the environment, e.g. after a cluster's
  `module load`), `docker:<image>` and `apptainer:<image>` (Apptainer or
  Singularity; unverified until a first run).  `openfoam_version()`
  reports the runner's version; `require_version(required,
  allow_other=False)` raises `openfoam_version_mismatch` on another one.

Post-processing works from ASCII case files.  Function objects abort on
v1912 here (`docs/integrations/openfoam.md`).

**Topology key**: a hash, in creation order, over:
- every interface's connectivity: its port signature without the grading
  floats `radial_grading` and `arc_bump`;
- every fitting's type, ports and integer counts, as resolved
  (`n_layers`, `n_cuts`, a tee's `n_run`…), with its stack changes.

Equal keys mean node-aligned meshes: the same node tags and hex
connectivity.  `export` checks this when it reads the meshes back.

**Manifest**:
- `output/study.csv`: hash, status, parameters, cells, `cells_meshed`,
  `min_sicn`, `min_sj`, `min_sj_fitting`, times, topology, warnings,
  error.
- `output/study.json`: the same rows, the study file, and the versions
  of hexmesh, gmsh and Python.

**Aligned export** (`export`): `output/aligned/<key>.npz` holds
- `coords` (variants × nodes × 3, in node-tag order);
- `hexes` (node indices);
- `node_tags`;
- `variants` (hashes).

**Python:**

```python
from hexmesh.study import load_study, run, status, export
study = load_study("study.json")
rows = run(study, jobs=2)        # stages up to the study's last; PreflightFailed on failures
```
