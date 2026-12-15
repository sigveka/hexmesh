## Advice: example (medium)

| fitting   | port |    Re | regime  | first cell (m) | class  |
|-----------|-----:|------:|---------|---------------:|--------|
| Straight0 |    0 |   499 | laminar |       0.004095 | medium |
| Tee1      |    0 |   499 | laminar |       0.004095 | medium |
| Bend2     |    0 | 249.5 | laminar |       0.004095 | medium |
| Straight3 |    0 | 249.5 | laminar |       0.004095 | medium |

### Resolution

- `n_arc` = 12
- `n_radial` = 6
- `radial_grading` = 1

Cells with this resolution: 46 224.

### Notes

- calibrated on developed laminar flow in straight runs; bends, junctions and switches may be less accurate at the same counts
- doubling every count (n_arc, n_radial, n_layers) doubles the cells in each direction: 8× the cells

**Next:**
- `hexmesh advise example --inputs inputs.json --out table.json`: keep the table, for apply
