## Advice: example (coarse)

| fitting   | port |        Re | regime    | first cell (m) | class  |
|-----------|-----:|----------:|-----------|---------------:|--------|
| Straight0 |    0 |  4.99e+04 | turbulent |      3.896e-05 | coarse |
| Tee1      |    0 |  4.99e+04 | turbulent |      3.896e-05 | coarse |
| Bend2     |    0 | 2.495e+04 | turbulent |      3.896e-05 | coarse |
| Straight3 |    0 | 2.495e+04 | turbulent |      3.896e-05 | coarse |

### Resolution

- `n_arc` = 6
- `n_radial` = 27
- `radial_grading` = 0.8364

Cells with this resolution: 161 136.

### Notes

- calibrated on developed laminar flow in straight runs; bends, junctions and switches may be less accurate at the same counts
- doubling every count (n_arc, n_radial, n_layers) doubles the cells in each direction: 8× the cells
- turbulent wall-resolved resolution: no validated case yet; the core counts reuse the laminar calibration

Wrote the resolution table to `table.json`.

**Next:**
- `hexmesh apply example --table table.json --out net-resolved.json`: write it into the description
