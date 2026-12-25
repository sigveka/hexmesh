# Meshing and quality

Quality checks, what hexmesh changed in gmsh's mesh, and what a written
mesh carries: its recipe, its boundary roles and its physical groups.

The examples on this page start from a meshed tee:

```python
import numpy as np
from hexmesh import Assembly, PipeSpec, Session, Tee, hex_all_metrics
from hexmesh.io import read_recipe

pipe = PipeSpec(n_arc=8).core("fluid", radius=0.05, n_radial=4)
asm = Assembly(pipe, axial_cell=0.02)
asm.add(Tee(branch_radius=0.025, branch_length=0.2))
```

## Quality

### Assembly.check_quality

The mesh's quality per material, or per fitting, in the current
`Session`.

```python
Assembly.check_quality(
    quality_name: str = "minSICN", *,
    threshold: float | None = None,
    by: str = "material",
) -> QualityReport
```

```python
with Session():
    asm.mesh()
    report = asm.check_quality("scaled_jacobian", threshold=0.1, by="fitting")
    print(report)
    asm.write("tee.msh")
```

**Parameters**

| Name | Type | Default | Meaning |
|---|---|---|---|
| `quality_name` | `str` | `"minSICN"` | a GMSH element quality (`"minSICN"`, `"minSIGE"`, `"gamma"`, …) or a hex metric from `hexmesh.quality_hex.METRICS` (below) |
| `threshold` | `float \| None` | `None` | the bad limit; `None`: the metric's default |
| `by` | `str` | `"material"` | `"material"`, or `"fitting"`: one row per fitting, named `"#<index> <Type>"` (`#1 Tee`), so a failure names the fitting |

**Returns:** a [`QualityReport`](#qualityreport).

The hex metrics:

| Metric | Ideal | Better | Default bad limit |
|---|---|---|---|
| `scaled_jacobian` | 1 | higher | ≤ 0 (folded corner) |
| `nes` | 0 | lower | ≥ 1 (degenerate angle) |
| `mean_ratio_min`, `shape_regularity_knupp`, … | 1 | higher | ≤ 0 |
| `skewness` | 0 | lower | ≥ 1 |

Suggested targets; pass them as `threshold` to enforce them:

| Metric | Target |
|---|---|
| `scaled_jacobian` | > 0.6 |
| `nes` | < 0.5 |

**Details**

- **`scaled_jacobian`** is the minimum over the 8 corners of
  det(J)/(|e1||e2||e3|) (Knupp).  Verdict also counts a ninth Jacobian
  at the element centre.
- **`nes`** is the normalized equiangle skewness, max((θmax − 90°)/90°,
  (90° − θmin)/90°) over the 24 face angles (GAMBIT/Fluent EquiAngle
  skewness).
- SICN is aspect-sensitive: it rates long, thin cells as poor.  The two
  shape metrics are not, because a stretched box scores ideal.

**Background:** [RESEARCH §4.2](../RESEARCH.md).

### QualityReport

What `check_quality` returns.

**Parameters:** none; `check_quality` makes it.

```python
print(report.ok, report.worst_region.name)
```

| Member | Is |
|---|---|
| `regions` | one `RegionQuality` per group, each with `name`, `fitting`, `worst`, `best`, `mean_quality`, `n_bad` |
| `ok` | no bad element |
| `worst`, `worst_region` | the worst value, and the row holding it |
| `min_quality`, `total_elements`, `total_bad` | totals |
| `quality_name`, `threshold`, `higher_is_better` | as checked |
| `corrections` | what hexmesh changed in gmsh's mesh, per fitting name: a copy of [`Assembly.corrections`](#assemblycorrections) |

`print(report)` gives a table, then the corrections, one line per
fitting ("none" for most).

### Assembly.corrections

What hexmesh changed in gmsh's mesh.  gmsh creates every element;
hexmesh may only move nodes onto the exact geometry, and records each
move.

```python
print(asm.corrections["Tee0"]["wall_projection"]["nodes"])
```

After `mesh()`, `Assembly.corrections` holds an entry for **every**
fitting name (its label, or `<Type><index>`).  A move is recorded as
`{nodes, largest_move, largest_move_radii, largest_move_edges}`: the
count, and the largest move absolute, in local wall radii and in local
edge lengths; or `"none"`.

| Key | Is |
|---|---|
| `fitting`, `type` | the fitting's index and class |
| `wall_projection` | the wall nodes moved onto the analytic wall between surface and volume meshing.  The local edge length is the shortest edge of the node's wall quads before the move.  `largest_move` and `largest_move_radii` equal `projection_report`'s `move` and `ratio` |
| `second_order_arc_nodes` | at `order=2`, a bend's high-order nodes between stations placed on its arcs.  The wall radius is the section's outer one, the local edge length the shortest edge of the node's hexes |
| `second_order_wall_nodes` | at `order=2`, the high-order wall nodes placed on the wall.  A bend's wall node is placed on its arc, then on the wall: each entry measures its own step |
| `sub_partition` | on an `n_outer = 8` fitting, the nodes of its partitioned faces (ports and stations) set to the 4-corner face's.  The wall radius is the face's outer extent, the local edge length the shortest edge of the 4-corner patch's grid |
| `elements_written` | elements hexmesh wrote instead of gmsh (rule 3); 0 in every build |

**Limits**

| Check | Value |
|---|---|
| a node counts as moved above | `limits.CORRECTION_MIN_MOVE` (1e-9) wall radii |
| gmsh's sub-patch fill misses the 4-corner mesh by | up to ~1e-4 R (`sub_partition`) |

The CLI's `build` result carries the same record (`corrections`).  The
large-move warning is `wall_projection_moves_node`.

**Background:** decision [0046](../decisions/0046-gmsh-meshes-hexmesh-corrects.md); tasks [0088](../tasks/0088-n-outer-sub-partition.md), [0123](../tasks/0123-report-what-hexmesh-changed.md), [0130](../tasks/0130-record-bend-arc-placement.md).

### Assembly.notices

Facts that aren't faults, so they aren't warnings.

```python
print(asm.notices)
```

`validate()` collects them in `Assembly.notices`, as `HexmeshNotice`
objects with the fields of `HexmeshError` (`code`, `where`, `value`,
`to_dict()`); they are never raised or issued through `warnings`.  The
CLI's `validate` result lists them under `notices`.

| Code | States |
|---|---|
| `elements_written_by_hexmesh` | a fitting whose elements hexmesh writes ("N elements written by hexmesh, not generated by gmsh"); no fitting sets it |

**Background:** task [0124](../tasks/0124-wye-written-nodes-opt-in.md).

### hex_all_metrics

Element-level hex metrics (warping, skewness, scaled Jacobian, …) of
one hex, from `hexmesh.quality_hex`; `HexVolumeQuality` holds them per
element of a volume.

```python
hex_all_metrics(
    verts: np.ndarray,
) -> dict[str, float]
```

```python
cube = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0],
                 [0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]], dtype=float)
print(hex_all_metrics(cube)["skewness"])          # 0.0
```

**Parameters**

| Name | Type | Default | Meaning |
|---|---|---|---|
| `verts` | `np.ndarray` | required | the hex's 8 vertices, `(8, 3)` |

**Returns:** metric name → value.

### irregular.irregular_lines

**Not promised for 1.0** (task 0269): import it from
`hexmesh.assembly.irregular`; it is in no `__all__` and not in
`docs/api-1.0.json`.  Where each fitting's irregular edges are, joined
into lines, with the worst cell next to each.  Inside the mesh an edge
is regular with 4 cells round it, on the boundary with 2.  The CLI's
`hexmesh irregular NET` prints it.

```python
irregular.irregular_lines(
    asm, *,
    points: bool = False,
) -> JSONObject
```

```python
from hexmesh.assembly.irregular import format_markdown, irregular_lines

fresh = Assembly.from_dict(asm.to_dict())      # the tee, unmeshed
with Session("irregular"):
    fresh.mesh()
    report = irregular_lines(fresh)
tee = report["fittings"][0]
print(tee["worst"]["touches"])            # the lines its worst cell touches
print(format_markdown(report)[:60])
```

**Parameters**

| Name | Type | Default | Meaning |
|---|---|---|---|
| `asm` |  | required | meshed (`mesh()` or `write()`), in its `Session`; else `no_mesh_yet` |
| `points` | `bool` | `False` | also give each line's points, in order |

**Returns:** a dict: `fittings`, one entry per fitting (`index`, `name`,
`type`, `cells`, `lines`, `worst`); `edges` and `irregular_edges`,
counts over the mesh; `seconds`.  A line has:
- `id` (`"<fitting>.<k>"`), `cells_around` and `regular`;
- `where` (`"inside"` or `"boundary"`);
- `edges`, `length`, `ends` and `closed`;
- `worst`: the lowest corner scaled Jacobian of a cell sharing a vertex
  with the line, and its centre.

A fitting's `worst` also has `touches`, the ids of the lines its worst
cell shares a vertex with.  A boundary edge of one cell, where a wall
meets an open end, is a corner and is left out.

**Background:** task [0269](../tasks/0269-irregular-edge-report.md).

## The `.msh` recipe block

Every `.msh` that `write` or `write_openfoam` produces carries a
`$Comments` block right after `$EndMeshFormat`, so the mesh says how to
rebuild itself (`hexmesh.io.writers.msh_comments`):

```text
$Comments
<the hexmesh logo>
generated by hexmesh 0.4.0 (gmsh 4.12.1, MSH 4.1 ASCII)
write: write dim=3 walls_by_fitting=False
hexmesh-recipe-begin
{"format":"hexmesh.assembly","version":4,...}      (to_dict(), compact JSON, 200 characters a line)
hexmesh-recipe-end
$EndComments
```

- No timestamp, host, user or path, so the same assembly and options
  give the same bytes: write → `Assembly.from_msh` → write is
  byte-identical.
- An assembly `to_dict` can't describe (a fitting type it doesn't know)
  writes `recipe: not serialisable (<reason>)` instead, with no warning.
- gmsh and `gmshToFoam` skip the block.  gmsh keeps it on re-save, but
  moves it and breaks long lines; `read_recipe` reads it either way.
- Readers ignore lines they don't know, so later lines can be added.
- The writer helpers `Assembly` uses: `block(...)`, `insert(path,
  lines)`, `msh_format(path)`.

**Background:** decision [0038](../decisions/0038-mesh-files-carry-their-recipe.md).

### read_recipe

The recipe of a written `.msh`.

```python
read_recipe(
    path: str | os.PathLike[str],
) -> JSONObject | None
```

```python
recipe = read_recipe("tee.msh")
print(recipe["format"], recipe["version"])        # hexmesh.assembly 4
```

**Parameters**

| Name | Type | Default | Meaning |
|---|---|---|---|
| `path` | `str \| os.PathLike[str]` | required | the `.msh` file |

**Returns:** the lines between the markers, joined and parsed as JSON;
`None` when there is no block or no recipe.  It reads the file in
binary, only up to the block's end.  Also `hexmesh.io.read_recipe`.

## OpenFOAM boundary roles

`write_openfoam` writes a manifest, `<stem>.roles.json`, beside the mesh
(`hexmesh.io.writers.openfoam_boundary`):

```json
{"format": 1,
 "groups": {"fluid": "volume", "fluid_inlet": "open_end", "fluid_wall": "wall",
            "interface_fluid_steel": "interface"},
 "not_written": ["interface_fluid_steel"]}
```

- **`groups`** gives each physical group's role, taken from the network
  graph, never from the name.
- **`not_written`** lists groups in the manifest that `write_openfoam`
  left out of the `.msh`.

| Function | Does |
|---|---|
| `apply_boundary_roles(case_dir, roles, region=None)` | retypes `constant[/<region>]/polyMesh/boundary` in place (plain Python, atomic write): `wall` patches get `type wall;` and `inGroups 1(wall);`; `open_end` patches stay `patch`; `mappedWall` patches are untouched.  Patches missing from the manifest are left alone, with one warning naming them.  *roles* is the manifest dict or its path.  Returns the retyped patch names |
| `apply_boundary_roles_to_regions(case_dir, roles)` | the same for every `constant/<region>` after `splitMeshRegions`, or for `constant/polyMesh` if there are no regions.  Returns region → retyped names |
| `retype_boundary_text(text, groups)` | the text transformation: `(new_text, retyped, unknown)` |
| `roles_path(msh)`, `write_roles(path, groups, not_written)`, `read_roles(path_or_dict)` | manifest helpers |

## Physical groups

The naming convention is in
[the guide](../guide/solvers.md#physical-groups).  It follows from the
graph (rule A7):

| Group | For |
|---|---|
| the material's name | each material's volume |
| `<layer>_<patch>` | each open interface |
| `interface_<inner>_<outer>` | each material interface |
| `<outermost>_wall` | the outer wall |
