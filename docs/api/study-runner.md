# Studies

## Study runner (`hexmesh.study`)

One study file gives many variants; the runner checks, meshes, sets up
and runs them in stages, and writes a manifest.  Usage is in
[the guide](../guide/studies.md).

The example on this page writes a study of a straight pipe at two
lengths:

```python
import json
from hexmesh import Assembly, PipeSpec, Straight
from hexmesh.study import export, load_study, run, status

asm = Assembly(PipeSpec(n_arc=4).core("fluid", radius=0.01, n_radial=2))
asm.add(Straight(0.1, n_layers=4))
template = asm.to_dict()
template["edges"][0]["fitting"]["length"] = "$L"           # a placeholder
with open("pipe.json", "w") as f:
    json.dump(template, f)
with open("study.json", "w") as f:
    json.dump({"template": {"json": "pipe.json"},
               "sampling": {"grid": {"L": [0.1, 0.2]}}}, f)
```

### The study file

JSON; paths relative to it; every key but `template` is optional.

| Key | Value |
|---|---|
| `template` | `{"python": "module:function"}`: `function(params: dict) -> Assembly`, imported from the study file's directory; or `{"json": "path"}`: a `to_dict()` description with `"$name"` placeholders |
| `parameters` | fixed values, in every variant |
| `sampling` | one of `{"table": {"rows": [...]}}`, `{"table": {"csv": "path"}}`, `{"grid": {name: [values]}}` (Cartesian product, first name slowest), `{"lhs": {"ranges": {name: [lo, hi]}, "n": N, "seed": S}}` (Latin hypercube) |
| `budget` | `max_cells_variant` (each variant's `validate(max_cells=…)`), `max_cells_total` |
| `output` | output directory (default `study`) |
| `jobs` | mesh processes at once (default 1; `--jobs` overrides) |
| `format` | `"msh"` (`Assembly.write`) or `"openfoam"` (`write_openfoam`, with its `.roles.json`) |
| `walls_by_fitting` | passed to the mesh writer |
| `layout` | `"fixed"`: every variant must keep the first one's topology key; preflight checks it before meshing.  **Not promised for 1.0** |
| `case` | `{"template": "dir", "split_regions": false}`: an OpenFOAM case without a mesh, copied per variant (needs `"format": "openfoam"`) |
| `run` | `{"command": "./Allrun", "cores_per_job": 1, "post": "module:function", "timeout": 3600}` (needs `case`); `"warm_start": true` chains the warm start (not promised for 1.0) |

- A variant's parameters are `parameters` updated by one sample.  Its
  directory is `output/variants/<hash>/`, where the hash is taken over
  the canonical parameters (sorted keys; `90.0` and `90` are the same).
- **JSON placeholders** replace the whole value; there are no
  expressions, and `"$$x"` is the literal `"$x"`.  A placeholder with no
  parameter, or a parameter that no placeholder uses, is a `StudyError`.

### load_study

Reads a study file.

```python
load_study(
    path: str | os.PathLike[str],
) -> Study
```

```python
study = load_study("study.json")
```

**Parameters**

| Name | Type | Default | Meaning |
|---|---|---|---|
| `path` | `str \| os.PathLike[str]` | required | the study file |

**Returns:** a `Study`, its fields the file's keys.

**Raises:** `StudyError` for a placeholder with no parameter, or a
parameter no placeholder uses.

### run

Runs the stages up to *stage*, writes the manifest, and returns the rows.

```python
run(
    study: Study,
    stage: str | None = None, *,
    jobs: int | None = None,
    keep_going: bool = False,
    log: Callable[[str], object] | None = None,
    force: bool = False,
) -> list[JSONObject]
```

```python
rows = run(study, "preflight")
print([r["status"] for r in rows])         # ['checked', 'checked']
```

**Parameters**

| Name | Type | Default | Meaning |
|---|---|---|---|
| `study` | `Study` | required | from `load_study` |
| `stage` | `str \| None` | `None` | the last stage to run, one of `STAGES`; `None`: the study's last |
| `jobs` | `int \| None` | `None` | processes at once, over the study's `jobs` |
| `keep_going` | `bool` | `False` | don't raise `PreflightFailed` when a variant fails preflight |
| `log` | `Callable[[str], object] \| None` | `None` | called with each progress line |
| `force` | `bool` | `False` | run while another session's runs are active |

**Returns:** one row per variant: the manifest's columns.

**Raises**

| Error | When |
|---|---|
| `PreflightFailed` | a variant fails preflight, after the manifest is written; not with `keep_going` |

**The stages** (`STAGES`), in order:

| Stage | Does |
|---|---|
| `preflight` | in-process, no GMSH.  For every variant: build, `validate()`, `cell_count()`, the topology key, and quality warnings (`Assembly.warnings`).  Then the total budget |
| `mesh` | one subprocess per variant, at most `jobs` at once; writes `mesh.msh`, `network.json`, `params.json` and `result.json` |
| `case` | for every meshed variant, `variants/<hash>/case`: a copy of the template with its `$name` tokens replaced, the mesh converted and its patches retyped |
| `run` | `command` in each ready case with the OpenFOAM environment, at most `jobs` at once |

**Statuses**

| Status | After |
|---|---|
| `checked`, `preflight_failed` | preflight |
| `meshed`, `mesh_failed` | mesh (a crash is recorded, with the error) |
| `case_ready`, `case_failed` | case |
| `done`, `run_failed` | run |

**Details**

- **mesh.**  `result.json` holds: cells predicted and meshed,
  `all_hex`, min SICN, min scaled Jacobian and its fitting, mesh time,
  group roles.  A variant whose mesh and result exist and whose
  `network.json` is unchanged is skipped.
- **case.**  The mesh is converted (`gmshToFoam`, then
  `splitMeshRegions -cellZones` with `split_regions`) and its patches
  retyped from the role manifest.
  - Whole tokens only: `$D` is a placeholder, `$Dmax` another name, and
    `$$` a literal `$`.
  - OpenFOAM's own references are left alone: a keyword defined on
    another line of the same file (`$internalField`), or `$FOAM_…` /
    `$WM_…`.
  - Any other unknown `$name` fails the case with an error naming the
    file.
  - Redone when the network, the template's files or the parameters
    change.
- **run.**  `jobs × cores_per_job` must not exceed the machine's cores.
  Output goes to `case/log.run`.  Then `post(case_path, params) -> dict`
  gives the variant's `result`; in `study.csv` its keys become
  `result.<key>` columns.  A non-zero exit, a timeout or a failing
  `post` is recorded as `run_failed`, not raised.  Redone only when the
  case or the command changes.  It refuses while another session's
  pytest, `*Foam` or `mpirun` processes run (`hexmesh.study.other_runs`),
  unless `force`.

**The manifest**

| File | Holds |
|---|---|
| `output/study.csv` | hash, status, parameters, cells, `cells_meshed`, `min_sicn`, `min_sj`, `min_sj_fitting`, times, topology, warnings, error |
| `output/study.json` | the same rows, the study file, and the versions of hexmesh, gmsh and Python |

**Background:** decision [0025](../decisions/0025-study-runner.md).

### status

Counts the variants by status.

```python
status(
    study: Study,
) -> Counter
```

```python
print(status(study))                       # Counter({'checked': 2})
```

**Parameters**

| Name | Type | Default | Meaning |
|---|---|---|---|
| `study` | `Study` | required | from `load_study` |

### export

Writes the meshed variants' nodes, aligned, one file per topology key.

```python
export(
    study: Study,
) -> dict[str, Path]
```

**Parameters**

| Name | Type | Default | Meaning |
|---|---|---|---|
| `study` | `Study` | required | a study whose variants are meshed |

**Returns:** topology key → the file written.  `output/aligned/<key>.npz`
holds:

| Array | Is |
|---|---|
| `coords` | variants × nodes × 3, in node-tag order |
| `hexes` | node indices |
| `node_tags` | the node tags |
| `variants` | the variants' hashes |

**The topology key** is a hash, in creation order, over:

- every interface's connectivity: its port signature without the grading
  floats `radial_grading` and `arc_bump`;
- every fitting's type, ports and integer counts, as resolved
  (`n_layers`, `n_cuts`, a tee's `n_run`…), with its stack changes.

Equal keys mean node-aligned meshes: the same node tags and hex
connectivity.  `export` checks this when it reads the meshes back.

### One mesh layout: the check and the warm start

**Not promised for 1.0** (decision
[0084](../decisions/0084-shape-variants-one-mesh-layout.md)): importable
and documented, outside `__all__` and `docs/api-1.0.json`.  They may
change in a 1.x release.

- **`"layout": "fixed"`** in the study file.  Preflight then compares
  every checked variant's topology key with the first one's.  On a
  difference it raises a `StudyError` (`topology_key_mismatch`) before
  any meshing: the message names the first variant that differs and
  each parameter whose value differs, and `value` lists those
  parameters.  Without the setting, `run` reports how many topology
  groups the study has.
- **`warm_start(study, source, target)`** (in `hexmesh.study`), and
  `hexmesh study warm-start study.json SOURCE TARGET`: copy the
  finished variant *source*'s latest fields into *target*'s initial
  time.  Each is a hash from the manifest, or a unique prefix.  Returns
  the fields copied.  It refuses (`topology_key_mismatch`) when the two
  keys differ, before reading either case.
- **`"warm_start": true`** in the `run` block: the variants of each
  topology key run one after another, in the study's order, each warm
  started from the last one done before it.  Different keys run in
  parallel, up to `jobs`.  `run.json` records `warm_start_from` and the
  fields copied, or `warm_start_error` (the run then starts cold).

**`hexmesh.study.openfoam.warm_start(source, target)`** does the copy:

- only `internalField`: the target keeps its own boundary conditions,
  so a parameter in them (an inlet velocity) keeps its value;
- every field file in the target's initial time (`controlDict`'s
  `startFrom`) that the source's latest time also has, with the same
  `class`;
- it refuses when the two cases' `owner`, `neighbour`, `faces` or
  `boundary` patches differ (`topology_key_mismatch`), when the source
  has no time after its initial one (`study_not_run`), and for a binary
  field (`openfoam_output_unparsable`).

A run command that restores the initial time (`cp -r 0.orig 0`) undoes
the warm start.  `mesh_order_differs(a, b)` and `initial_time(case)` are
its helpers.

### Other names

| Name | Is |
|---|---|
| `Study` | a loaded study file: its keys as fields |
| `STAGES` | `("preflight", "mesh", "case", "run")` |
| `preflight(study)`, `case_stage(study, rows, *, jobs=None)`, `run_stage(study, rows, *, jobs=None, force=False)` | the stages one at a time |
| `variant_hash(params, length=12)`, `canonical(obj)` | the variant hash, over the canonical parameters |
| `topology_key(asm, length=12)` | the topology key |

## OpenFOAM helpers (`hexmesh.study.openfoam`)

Shared with the validation scripts.  Post-processing works from ASCII
case files.  Function objects abort on v1912 here
([the OpenFOAM note](../integrations/openfoam.md)).

**Promised for 1.0** (`__all__`): the five the guide uses.

| Function | Does |
|---|---|
| `set_runner(spec)` | where commands run (the runners below) |
| `foam(cmd, case, *, log, mounts=())` | runs a command in the case's directory, its output to `case/log`.  Returns its standard output; a failure raises `FoamCommandFailed` (a `StudyError` and a `RuntimeError`) |
| `convert(case, msh, *, split_regions=False, keep_orientation=False)` | `gmshToFoam`, then the walls retyped from `<msh>.roles.json`.  Returns the retyped patches |
| `check_mesh(case, region=None)` | `checkMesh`, as a dict with `mesh_ok`, `cells_foam`, `max_non_orthogonality`, `max_skewness` and `max_aspect_ratio` |
| `would_invert(msh)` | how many hexes of an MSH 2.2 file gmshToFoam's test would flip.  Needs neither OpenFOAM nor gmsh |

- `convert`'s `split_regions` runs `splitMeshRegions -cellZonesOnly`, one
  region per material.  `-cellZones` would name each piece of a material
  in pieces `domainN`.
- `convert`'s `keep_orientation=True` runs `gmshToFoam
  -keepOrientation`.  gmshToFoam's own orientation test flips valid,
  strongly warped hexes inside out (wye junctions), so pass it when the
  worst scaled Jacobian is positive.

**Not promised:** `header`, `run_solver`, `runner`, `have_openfoam`;
the readers `read_points`, `read_faces`, `read_labels`, `read_zone`,
`read_internal`, `read_patch_faces`, `read_patch_values`;
`latest_time`, `face_geometry` / `cell_geometry` (OpenFOAM's own
constructions) and `substitute_case`; `warm_start`, `mesh_order_differs`
and `initial_time` ([the warm start](#one-mesh-layout-the-check-and-the-warm-start)).

**Runners** (`set_runner`, or `HEXMESH_OPENFOAM`):

| Runner | Runs |
|---|---|
| `native` | sources `HEXMESH_OPENFOAM_RC`, default `/usr/share/openfoam/etc/bashrc` |
| `path` | OpenFOAM already in the environment, e.g. after a cluster's `module load` |
| `docker:<image>` | in Docker |
| `apptainer:<image>` | in Apptainer or Singularity; unverified until a first run |

`openfoam_version()` reports the runner's version;
`require_version(required, allow_other=False)` raises
`openfoam_version_mismatch` on another one.

**Background:** decision [0069](../decisions/0069-no-code-path-follow-ups.md); tasks [0074](../tasks/0074-validation-mms-conduction.md), [0222](../tasks/0222-openfoam-helpers-promised-cellzonesonly.md).
