# 0283 — Probe: a placement rule for the reducing tee's station corners

- **Status:** ready (after 1.0)
- **Decision:** none new: a measurement.  Changing `tee.py` on its
  result needs a decision.
- **Depends on:** 1.0 (task [0236](0236-releases-0-9-and-1-0.md) part
  B); [0271](0271-junction-corner-optimisation-probe.md) (the optimised
  corners this rule should match).
- **Blocks:** none.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  Task 0271 moved the junctions' free block corners before gmsh
and found one steady gain: the reducing tee's.  Its meshed corner scaled
Jacobian went 0.258 → 0.396 at r/R 0.5 and 0.441 → 0.555 at r/R 0.8, at
every `n_arc` (RESEARCH §4.10).  The optimiser moved every run-station
corner (`Sa`, `Sd`) its full reach, 0.2–0.24 R, away from the main's
axis, and barely moved the branch's own corners (`Z`).  It stopped at its
limit, so a closed-form rule may gain as much or more, at no run-time
cost and with the template's symmetry.  The optimiser is too slow for
`mesh()` (40–350 s a junction).

**Where.**  A benchmark, `benchmarks/tee_stations.py` with its JSON; any
probe code in a private module (`hexmesh/assembly/_tee_station_probe.py`,
not exported), which overrides the station geometry of `tee.py` (`ci`,
`si`, `zq` in `_TeeGeometry`; `_lay_stations`) without editing it;
tests under `tests/fittings/`; RESEARCH §4.10 (a dated addition);
`CHANGELOG.md`.  `tee.py` is unchanged.

**Do.**
1. **The knobs**, as task 0276 did for the wye: the stations' level-0
   core square, its half-size (today `ci` across and `si` below) and its
   lift (`zq`, today `si`), each as a fraction of R; and, if 0271's
   moves call for it, a separate top and bottom half-size.  Write down
   the range of each before the first mesh, and what stays fixed (ports,
   walls, shells, the branch corners `Z`).
2. **Sweep** r/R 0.3, 0.5, 0.7, 0.8 and 0.9 (and the equal tee, 1.0, as
   a check), bare and with two shells, at `n_arc` 8 and 16 and one
   layer, with the trend to 32 for the best setting.  Record meshed
   corner SJ (min, P10), `minSICN`, `checkmesh_skewness` and
   non-orthogonality, and every refused or failed fill (0271's r/R 0.5
   with shells failed in OCC: "Could not create line").
3. **Compare** with today's placement and with 0271's optimised corners
   on the same specs.
4. **A rule:** one closed form in r/R (and the shell stack, if it
   matters) that keeps at least 0271's gain at every r/R and density.
   Say whether it holds for an offset tee (task 0061's `offset`) and
   a lateral (`Tee(angle=…)`), or limit it to the plain reducing tee.
5. **Record** the tables in RESEARCH §4.10, and under *Outcome*: the
   rule, its gain, any case it loses, and what adopting it would change
   (the gallery fingerprints, `examples_built.json`).

**Accept.**
- Step 1's knobs and ranges, written before the first mesh.
- The sweep table of step 2, bare and shelled, at two densities, with
  the trend to 32.
- A rule, or a reason there is none.
- `docs/api-1.0.json` unchanged; `tee.py` unchanged; the gallery
  fingerprints unchanged.

**Out of scope.**  Adopting the rule in `tee.py` (a later decision);
the wye (decisions 0090, 0091; task 0282); the equal tee beyond a check
(0271: +4–6 %); the duct tap; an optimiser in `mesh()`.
