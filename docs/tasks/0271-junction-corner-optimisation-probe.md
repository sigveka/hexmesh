# 0271 — Probe: do optimised block corners lift the junctions' worst cells?

- **Status:** ready (after 0268 and 0269; doesn't block 1.0)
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

## Questions for design

## Outcome
