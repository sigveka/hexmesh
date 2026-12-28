# 0282 — Probe: the separation-plane wye on `n_outer = 8` ports

- **Status:** ready (after 1.0)
- **Decision:** [0091](../decisions/0091-separation-plane-wye-probe.md)
- **Depends on:** 1.0 (task [0236](0236-releases-0-9-and-1-0.md) part
  B); [0271](0271-junction-corner-optimisation-probe.md) and
  [0281](0281-wye-meshed-sj-reject.md) for the hub's numbers to compare
  against.
- **Blocks:** none (a later decision ships the layout, if it passes).

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  Today's wye hub tops out at a worst corner scaled Jacobian of
about 0.15–0.19, against 0.63–0.74 for Moola's wyes, and its crotch
fails `checkMesh` once refined (RESEARCH §4.5, §4.9, §7.21b).  The
published topology puts creases on block edges.  Decision 0043 closed it
only because an `n_outer = 4` port's core can't follow the midline
split; an `n_outer = 8` port already has that split.  Decision 0091
measures it.

**Where.**  A private module, `hexmesh/assembly/_wye_planes_probe.py`
(not exported), on the block-layout machinery the hub uses
(`blocks.py`: `BlockLayout`, `Spline`, `face_patches`); a benchmark,
`benchmarks/wye_planes.py` with its JSON; tests under `tests/fittings/`;
RESEARCH §4.11; `CHANGELOG.md`.  `wye.py` is unchanged.

**Do.**
1. **The topology on paper** (decision 0091, point 2), before any
   gmsh call: Decroocq's three half-planes through `CT0–X–CT1`, along
   `up` (RESEARCH §4.1).  List the blocks: each half of each branch's
   `n_outer = 8` section (its 2 core patches and 4 ring patches) swept
   to its half-plane, and the half-planes' own partition, which both
   sides must share.  Check every block has 6 faces (or 5) and every
   face is shared by at most two blocks.  If one doesn't, stop and ask
   under *Questions for design*.
2. **The geometry** (point 3): `X`, `SP`, `CT` and `AP` in closed form
   for a symmetric wye, Marcinnó's Hermite curves between anchors and
   ellipse quadrants on the dividing faces (RESEARCH §4.2), every
   crease a block edge.  Wall nodes projected as the hub's are
   (`TubeUnion`), so the kit's exact-wall checks apply.  No smoothing.
3. **Build** symmetric wyes of 60°, 90° and 120°, bare and with one
   shell, at `n_arc` 8 and 16, joined to `Straight`s on
   `n_outer = 8` specs.
4. **The gates** (point 4), each reported pass or fail:
   - worst corner scaled Jacobian ≥ 0.3 at `n_arc` 8 and 16; the trend
     to `n_arc` 32;
   - `checkMesh` (v2406) skewness under 4 at `n_arc` 16, at these
     angles and at 45°;
   - every wall node on the wall, no cell face across the crease;
   - all hex, conformal (`removeDuplicateNodes` removes nothing),
     `cell_count()` equal to the mesh.
5. **Also measure** (point 5): 30° and 45° (the same numbers); one
   unequal pair through Decroocq's X (say daughters of R and 0.7 R at
   ±40°); the build time against the hub's on the same case; and how
   the `n_outer = 8` partition's `sub_partition` corrections meet the
   junction's internal faces (any node they move, and by how much).
6. **Compare** with today's hub on the same specs (task 0268's and
   0276's benchmarks): min, mean and P10 corner SJ, skewness, `minSICN`,
   non-orthogonality, cells.
7. **Record** the table and what it shows in RESEARCH §4.11, and under
   *Outcome*: which gates pass, the topology as built, and what shipping
   it would take (`Tee` on `n_outer = 8` ports, DESIGN §7).

**Accept.**
- Step 1's block check, written down before the first mesh.
- The gate table of step 4 for the three angles, bare and shelled, at
  two densities, with the trend to 32.
- The comparison table of step 6.
- `docs/api-1.0.json` unchanged; `wye.py` unchanged; the gallery
  fingerprints unchanged.

**Out of scope.**  Shipping the layout or changing `Wye` (a later
decision); `Tee` on `n_outer = 8`; written nodes (task 0124); a rounded
crotch (decision 0045); n-furcations and crosses (RESEARCH §4.6).

## Agent notes

## Questions for design

## Outcome
