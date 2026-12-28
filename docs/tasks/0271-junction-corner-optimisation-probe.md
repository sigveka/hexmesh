# 0271 — Probe: do optimised block corners lift the junctions' worst cells?

- **Status:** done (2026-12-27; CI run 52214063772 green at e32a19d, promoted)
- **Decision:** none new: a measurement.  Changing a template on its
  result needs a decision.  The idea is classy_blocks' `Optimizer`
  (RESEARCH §15).
- **Depends on:** [0268](0268-junction-benchmark-against-moola.md) (the
  junction numbers), [0269](0269-irregular-edge-report.md) (where the
  worst cells sit).
- **Blocks:** none.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  The worst cells of a hexmesh network sit in its junctions
(the tee about 0.57, the wye about 0.5).  The tee, wye and tap templates
place their interior block corners by closed-form rules.  classy_blocks
moves block vertices, each clamped (free, along a line, on a surface),
to improve cell quality.  DESIGN rules out smoothing mesh nodes after
gmsh; moving a few block corners before gmsh, by a deterministic rule,
is a different thing.  `BlockLayout.corner_jacobians` already scores
every block corner before meshing, and `cube.orient` already optimises
the junction cube's rotation deterministically.  This probe measures
what the rest is worth.

**Where.**  A private probe module under `hexmesh/assembly/` (like
`_wye_probe.py`: not exported, not in `__all__`), a script and its JSON
results, RESEARCH §4.4 or §15 (the result), `CHANGELOG.md`.  No change to
`tee.py`, `wye.py` or `duct_tap.py`.

**Do.**
1. **Which corners may move:** for the tee, the equal tee, the wye and
   the duct tap, list each template's interior block corners: on no
   interface (port face) and on no wall.  Port faces and walls stay
   fixed, so conformity and exact walls are untouched.  Say per template
   how many corners are free, and whether any should move only along a
   line or on a surface (a symmetry plane, say).
2. **The objective:** maximise the smallest block-corner scaled
   Jacobian (`corner_jacobians`), with a tie-break on the mean.  A
   deterministic start (today's positions) and method (as `cube.orient`:
   a fixed grid, then Nelder–Mead), so one input gives one output.
   **Start with the wye's hub** (design review of task 0268,
   2026-12-25): every wye's worst cell, at 60° to 120°, is in the hub
   between station `Sa` and the front face `F`, 0.6–1.0 R from the
   centre, on the two irregular edges where the hub's five blocks meet;
   its minimum (0.16 at 60° and 90°, 0.117 at 120°, against Moola's
   0.63–0.74) is the same at `n_arc` 4, 8 and 16.  So the hub corners
   at those two edges are the first to free, and the wye is where a
   gain matters most; the equal tee already matches Moola (0.58 against
   0.60).
   Moving only `_F_FRACTION` and `_IN_MARGIN` (design, 2026-12-26;
   [RESEARCH §4.9](../RESEARCH.md#49-can-todays-wye-be-improved-design-session-measured-2026-12-26))
   gains at most a quarter (0.156 → 0.185 at 60°, 0.117 → 0.147 at
   120°): the worst cell moves between the hub's blocks.  Report whether
   freeing every corner does better than that.
3. **Measure** on task 0268's cases and on two more (a reducing tee at
   r/R 0.5 and 0.8; a wye at 45°): the mesh's corner scaled Jacobian
   (minimum, mean, P10, by `quality_hex`) before and after, the time the
   optimisation takes, and whether the worst cell is still at the
   irregular line 0269 names.
4. **Report** in *Outcome*: the gain per template, the cost, and a
   recommendation (adopt in a template, adopt as an option, or drop).

**Accept.**
- Before-and-after numbers for every case of step 3, the same twice in a
  row (deterministic).
- No change to any interface face or wall node (check node for node at
  the ports).
- No change to the shipped templates.

**Out of scope.**  Moving mesh nodes after gmsh; changing a template's
topology; sweeps (their sections are fixed by the O-H layout).

## Agent notes

- **Step 2's objective changed, with a second one added** (2026-12-27).
  Raising the smallest block-corner scaled Jacobian lowered the meshed
  minimum on every wye (60°: 0.156 → 0.108), and with no limit on the
  move the wall projection folded.  So the probe also optimises the
  predicted cells (`BlockLayout.cells()` on the `n_arc` 4 layout, only
  the blocks round the corner, its curved edges blended along), and
  caps each move at 0.25 × the corner's shortest block edge.  Both
  objectives are measured in every case.
- **"Free"**: on no port face, on no face used by one block or on a
  `walls` level, not a bound point, on no arc edge.  The rest stay put,
  so port and wall nodes match (checked: 0.0 in every mesh).
- **Step 3's duct tap:** its free corners are listed and its predicted
  cells optimised (below), but it isn't meshed: it isn't in task 0268's
  cases or step 3's.

## Questions for design

## Outcome

Done 2026-12-27.  The full numbers are in RESEARCH §4.10.

**Files:** `hexmesh/assembly/_corner_probe.py` (private: not exported,
not in `__all__`); `benchmarks/corner_probe.py` and
`benchmarks/corner_probe.json`; `tests/assembly/test_corner_probe.py`
(3 tests, 12 s, no gmsh); RESEARCH §4.10; `CHANGELOG.md`.  No template
changed.

**Free corners (step 1):** wye 16 (`F`, `Sa`, `SL`, `SR`); equal tee 20;
reducing tee 12 (`Sa`, `Sd`, `Z`); duct tap 28 with a rectangular branch,
24 with a round one (its 4 arc corners stay).

**Measured (step 3):** 15 geometries (the 30° wye with shells is
refused), each at `n_arc` 4, 8 and 16, before and after both
objectives.  Every optimisation gave the same corners twice in a row,
to the bit.  No port or wall node moved in any mesh.
- Block-corner objective: worse on every wye at every `n_arc` (45°:
  0.133 → 0.080); small gains on the tees (r/R 0.5: 0.258 → 0.364).
- Predicted-cells objective, one layer, `n_arc` 4 / 8 / 16:
  - wye 60°: 0.156 → 0.209 / 0.200 / 0.162;
  - wye 90°: 0.164 → 0.208 / 0.206 / 0.080;
  - wye 120°: 0.117 / 0.117 / 0.060 → 0.162 / 0.161 / projection folds;
  - equal tee: 0.577 / 0.511 / 0.399 → 0.591 / 0.531 / 0.423;
  - tee r/R 0.5: 0.258 → 0.396 at every `n_arc`;
  - tee r/R 0.8: 0.441 → 0.555 at every `n_arc`.
- With shells: tee r/R 0.8 0.441 → 0.507; tee r/R 0.5's moved fill
  fails in OCC ("Could not create line"); the wyes as without shells,
  down to 0.021 for the 120° wye at `n_arc` 16.
- Optimising the wyes on `n_arc` 8 cells doesn't help at 16 (90°: 0.084;
  60°: 0.098).
- Duct tap, predicted cells only: 0.373 → 0.484 (rectangular branch),
  0.404 → 0.421 (round).
- The worst cell stays on up to three irregular edges (task 0269's).

**Cost:** 40–350 s per junction (4–6 sweeps); meshing it takes 2–16 s.

**Recommendation (step 4):**
- **Wyes: drop.**  The gain doesn't survive density, because the cells
  it optimises aren't projected onto the wall.  It beats §4.9's two
  knobs only at `n_arc` 4 and 8.  The wye's ceiling stays its hub
  topology (§4.9).
- **Reducing tees: adopt as a rule, not an optimiser** (a decision's
  call).  Every run-station corner (`Sa`, `Sd`) moved its full reach,
  0.2–0.24 R, away from the axis (towards the branch for the four
  under it), and the branch's own corners barely moved.  A symmetric
  placement rule, the stations' core square larger and raised, could
  take the gain (r/R 0.5: +53 %) at no cost.  The optimiser stopped at
  its limit, so the rule may gain more.  Shells need care: the r/R 0.5
  tee with shells failed to fill.
- **Equal tee:** +4–6 %, not worth a change.
- **As an option in `mesh()`:** no; too slow.

**Proposed follow-up:** a probe of a reducing tee's station placement
(size and lift of `Sa`/`Sd`'s core square as knobs, like task 0276's),
with and without shells, at r/R 0.3–0.9.  Then a decision whether the
tee template takes the rule.

**Surprise:** block-corner quality, the template's own pre-mesh measure
(`corner_jacobians`), is a poor guide to
where the meshed minimum goes once corners move: it rose as the mesh
fell.

## Design review (2026-12-28)

Accepted as built.  The wyes drop the optimiser, as recommended: the
ceiling is the hub's topology (RESEARCH §4.9; decision 0091, task
[0282](0282-separation-plane-wye-probe.md), which now records in §4.11).
The proposed reducing-tee follow-up is task
[0283](0283-reducing-tee-station-placement-probe.md), after 1.0: a
closed-form station rule, measured; adopting it in `tee.py` needs a
decision.  No optimiser in `mesh()`.
