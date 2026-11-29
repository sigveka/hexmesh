## Cells: example

| fitting | type      | cells |
|--------:|-----------|------:|
|       0 | Straight  |   512 |
|       1 | Tee       | 1 168 |
|       2 | Bend      |   384 |
|       3 | Straight  |   384 |
|         | **total** | 2 448 |

Exact, before meshing.  Doubling every density parameter gives 8× the cells.

**Next:**
- `hexmesh preview example --out view.png`: see it
- `hexmesh build example --out mesh.msh`: mesh it
