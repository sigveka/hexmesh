# Running studies

Many variants of one network from one study file: preflight, mesh and run, then aligned arrays to analyse.

`hexmesh.study` turns one study file into many variants.  It checks them
all in seconds without GMSH, meshes them in parallel processes, and
records everything in one manifest.

<picture><source media="(prefers-color-scheme: dark)" srcset="../gallery/img/study_bend_sweep-dark.png"><img src="../gallery/img/study_bend_sweep.png" alt="Nine meshes in a 3 by 3 grid: a straight, a bend and a straight, with bend radii 0.15, 0.2 and 0.3 m down the rows and angles 45, 60 and 90 degrees across the columns; 768 cells each."></picture>

*The study file below, meshed: one variant per cell of its grid
(`docs/gallery/guide_figures.py`).*

```json
{
  "template": {"python": "bends:build"},
  "sampling": {"grid": {"radius": [0.15, 0.2, 0.3], "angle": [45, 60, 90]}},
  "budget":   {"max_cells_variant": 100000},
  "output":   "out"
}
```

`bends.py`, next to the study file, has `build(params) -> Assembly`.  A
JSON template instead is a saved network with `"$name"` placeholders.

```bash
hexmesh study run study.json --stage preflight   # check only
hexmesh study run study.json --jobs 4            # then mesh
hexmesh study status study.json
hexmesh study export study.json                  # aligned arrays
```

- **Preflight** builds and validates every variant and counts its cells.
  If any variant fails, it reports which one and why, and meshes nothing
  (`--keep-going` meshes the rest).
- **Mesh** writes `out/variants/<hash>/`, named by a hash of the
  parameters.  A variant that is already meshed is skipped, so a re-run
  after adding rows meshes only the new ones.
- **Manifest:** `out/study.csv` and `out/study.json`, one row per
  variant.
  - Each row records its status, cells, quality, times, errors and a
    **topology key**.
  - Variants with the same key have identical node numbering and hex
    connectivity: geometry-only variants line up node for node.
  - `export` writes one `out/aligned/<key>.npz` per key (coordinates per
    variant, shared connectivity), for surrogate models.
- **Case and run** (optional, `"format": "openfoam"`):
  - a `case` block names an OpenFOAM case template without a mesh;
    each variant gets a copy, with the mesh converted, patches retyped
    and `$name` tokens replaced by its parameters;
  - a `run` block gives a command (e.g. `./Allrun`), `cores_per_job`,
    and a `post(case, params) -> dict` function whose result goes in the
    manifest.
- `--jobs` defaults to 1.  On a shared machine, mind the other runs: the
  run stage refuses while other pytest or OpenFOAM runs are active,
  unless `--force`.

Schema and options: [the API reference](../api/study-runner.md#study-runner-hexmeshstudy).  For a
convergence study with wall functions, read [From our
validation](what-to-watch.md#from-our-validation-what-to-watch) first.

## Many assemblies at once, by hand

gmsh isn't thread-safe, so neither is `to_mesh`.  To mesh many
assemblies at once, use processes, one build per worker; a `Mesh` stays
in its process, so return what it wrote, or its arrays:

```python
from concurrent.futures import ProcessPoolExecutor

def mesh_one(radius):
    asm = Assembly(pipe, direction=[1, 0, 0], up=[0, 0, 1])
    asm.add(Bend(radius=radius, angle=90, n_layers=12))
    with asm.to_mesh() as mesh:
        mesh.write(f"bend_{radius}.msh")
        return radius, mesh.cell_count, mesh.check_quality("scaled_jacobian").ok

if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=4) as pool:
        for radius, cells, ok in pool.map(mesh_one, [0.15, 0.2, 0.3]):
            print(radius, cells, ok)
```

`hexmesh study`, above, does this for you, with a manifest.

---

**Next:** [The `hexmesh` command](cli.md) · [Back to the guide](../GUIDE.md)
