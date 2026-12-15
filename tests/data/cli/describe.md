## Network: example

- 4 fittings, 3 open ends, 2 448 cells
- extent 0.728 × 0.15 × 0.4 m
- centreline 1.214 m of fluid circle r=0.05

### Fittings

|   # | name      | type     | length (m) | cells |
|----:|-----------|----------|-----------:|------:|
|   0 | Straight0 | Straight |        0.4 |   512 |
|   1 | Tee1      | Tee      |      0.278 | 1 168 |
|   2 | Bend2     | Bend     |     0.2356 |   384 |
|   3 | Straight3 | Straight |        0.3 |   384 |

### Open ends

| name       | position (m)     | facing     |
|------------|------------------|------------|
| inlet      | (0, 0, 0)        | (-1, 0, 0) |
| main_end   | (0.728, 0.15, 0) | (0, 1, 0)  |
| branch_end | (0.489, 0, 0.4)  | (0, 0, 1)  |

### Junctions

|   # | type | centre (m)    | angles |
|----:|------|---------------|--------|
|   1 | Tee  | (0.489, 0, 0) | 90°    |

**Next:**
- `hexmesh preview example --out view.png`: draw it
- `hexmesh estimate example`: count its cells
