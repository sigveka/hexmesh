# 0186 — The tee benchmark with the wall cell fixed: is its order 1.9 a mesh convergence?

- **Status:** in progress, 1.x (2026-12-12, decision 0075: not before
  1.0; 2026-12-04: level 2 stopped at 1.22
  flow-throughs, 84.5 h; its state deleted; rerun from t = 0 on other
  hardware after 0213 ports the tee, sized from its first chunk, Q6;
  2026-11-30: Q5 answered, level 2 runs here
  capped at 100 h, started 00:16; 2026-11-29: Q4 answered by the user, the stop
  rule: ξ_MGb gated, ξ_PG reported; level 2 at Co 1; Q2 and Q3 answered and run; Q1 answered 2026-11-28, option A;
  level 3 moves to the volunteer card, task 0168)
- **Decision:** [0012](../decisions/0012-openfoam-validation-cases.md),
  judged per [0015](../decisions/0015-exact-straight-slabs-and-convergence-studies.md);
  follows task 0162
- **Depends on:** 0050 (its fixed-wall family, the way the levels are built).
- **Blocks:** 0187.  Not 1.0: decision [0075](../decisions/0075-no-runs-beyond-this-machine-before-1-0.md)
  (the level-2 rerun needs more hardware than the project has; 1.x).

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  Task 0050 found that `validation/junction_loss` doesn't hold its
wall cell fixed across levels.  `assembly()` sets `first_cell` at k = 1
and `refined(k)` splits the wall cell into k.  So y⁺ falls about 30 → 15
→ 10, and the wall function works in a different layer at each level.
The tee's "converges at order 1.9, so the mesh isn't the cause" (0162,
RESEARCH §7.2) mixes mesh refinement with a change of model.  The bend
at the same settings drifted its precursor f by +9 %.  The design
session's answer to 0050 Q2 wrongly cited the tee as already fixing the
wall cell.

**Do.**
1. **A fixed-wall family for the tee** at Div a, q 0.6, SST with Spalding
   (0162's main point):
   - build each level's section directly, as 0050 does: n_arc and
     n_radial scaled, the wall cell fixed at k = 1's height, axial counts
     × k;
   - **the wall cell's centre at y⁺ ≳ 20** (0050 Q4: at y⁺ 8–12, f is
     6–9 % high).  Check the precursor's f within 0049's 5 % at every
     level.  If k = 1's height puts the centre lower, fix it at 50
     viscous units as the bend did, and say so.
   - share 0050's level builder if it generalises.  Otherwise say why in
     *Agent notes*.
   - The level names must differ from 0162's, which stay in
     `results.json` as they are.
   - **The precursor on one process** (0050: decomposed, its residuals
     floor above residualControl).
2. **Record, per level:** the achieved first-cell y⁺ (mean and range on
   the walls), the precursor f against McKeon, ξ_PG and ξ_MGb with both
   pressure methods, and `wall_s` and `cores` (0185).
3. **Levels 1 and 2 here; level 3 goes to volunteers** (the user,
   2026-11-23).
   - **Method, as 0050 learned:** steady simpleFoam first, starting from
     rest, not potentialFoam.  If a level plateaus (residualControl not
     met, K moving with the start), switch to 0050's time-accurate run
     with its convergence stop (Q5's answer): ξ within 10⁻⁴ relative
     over one flow-through.  Use **one method for both levels**: if
     either needs it, both run time-accurately.  `ddtCorr` stays at
     its default; record it.
   - Report levels 1 and 2 with the change and no GCI, as the bend was
     reported.
   - **Level 3** isn't run here.  Task 0168's card offers it, with
     the method settled here, resumable and started from level 2 by
     `mapFields` (0190's machinery).
4. **Report** the change from level 1 to 2 against 0162's `refined(k)`
   levels, and whether the verdict changes.  Gates and verdict rules are
   unchanged: 0162's, judged at level 2, and the report says plainly
   that level 2 isn't the finest planned level.  The GCI comes when a
   volunteer's level 3 is merged.
5. **Also check:** do any other turbulent drivers refine with
   `refined(k)` after setting `first_cell`?  Grep for `first_cell` with
   `refined(`.  List them in the *Outcome* for design, without
   rerunning.
6. Update RESULTS.md, README row, figure, summary and gallery as 0162
   did.  RESEARCH §7.2 is the design session's.

**Accept.**
- Levels 1 and 2 of the fixed-wall family reported, with y⁺, f, the
  method and its convergence at each.
- The answer to "is the order a mesh convergence" stated, with the
  numbers.
- The list from step 5.

**Out of scope.**  Changing `refined(k)`'s behaviour (a library
question for design if step 5 finds it misleads users); level 3 and the
other 19 points of 0162's sweep (both in task 0168's card).

## Agent notes

- **The wall cell (step 1):** k = 1's height, `WALL_YPLUS` 30 viscous
  units, puts its centre at y⁺ 15, below 0050 Q4's ≳ 20.  So the family
  fixes it at **50 units** (`FIXED_YPLUS`), centre at y⁺ 25, as the bend
  did; both at McKeon's u_τ in the total branch.  Ring 8 cells (growth
  ≤ 1.3); level 1 54 848 cells, level 2 398 656 (0162's refined k = 1, 2:
  65 792, 526 336; unchanged by the refactor).
- **The builder:** `fixed_spec(k)` applies the bend's rule (n_arc and the
  radial cells outside the wall cell × k, axial × k) over the tee's own
  `wall_ring`.  Not shared with the bend: its `spec` is bound to the
  bend's ν and design u_τ, and the rule is two lines over each driver's
  ring search.  `assembly(k, re, family)`; `--family fixed_wall`; levels
  `fixed_*` (steady) and `transient_fixed_*` (time-accurate), so 0162's
  names stay.  0162's gates and GCI read only the refined levels
  (`_family`); `fixed_rows` reports the family's.
- **The precursor:** a periodic pipe R long on the level's section, at
  the total branch's U and Re, with the tee's own schemes, solution
  (plus `pRefCell`) and Spalding wall; one process; f against
  `turbulent_pipe.mckeon` (0049's 5 %).  Scratch check: k = 1 f +1.91 %,
  wall-cell y⁺ 23.5 (max 25.0), converged in 249; k = 2 +2.66 %, y⁺
  23.7, converged in 1 394.
- **The tee's own y⁺** (`wall_yplus`, as OpenFOAM's yPlus with ν_t from
  the wall function), per wall patch and overall, area-weighted.  At
  fixed k = 1 (steady): inlet straight 24.2 (20.7-33.9), tee 22.6
  (4.9-52.8), branch c 18.7, main outlet b 12.6 (2.3-27.9).  The 50 units
  are the total branch's; b carries 0.4 of the flow, so its wall cell
  sits near y⁺ 12, where 0050 Q4 found f 6-9 % high.  Reported, not
  changed: the task fixes the height by the total branch.
- **Steady first (step 3):** `fixed_div_a_q0.6_k1`, simpleFoam from rest,
  0162's settings (8 000 iterations, mean of the last 2 400, 12
  samples), 4 processes, 1 185 s: **plateau**.  U's initial residual
  flat at 5-7e-4 from iteration 800 to 8 000 (residualControl 1e-6);
  ξ_PG 0.6704 ± 0.0013, ξ_MGb 0.4483 ± 0.0003.  So both levels run
  time-accurately; the steady k = 1 is kept as the plateau's record, and
  level 2 isn't run steady.
- **The time-accurate run** (`--time-accurate`, the bend's Q5 method):
  simpleFoam from rest 2 000 iterations, then pimpleFoam from its fields
  (backward, the steady spatial schemes without `bounded`, PIMPLE 2 × 2,
  one non-orthogonal corrector, relaxation 1, Co 1, `ddtCorr` at v2406's
  default, on); SST with Spalding as the steady levels.  Chunks of half a
  flow-through (8.75 s: 25 D at 1 m/s in a, then 25 D at 0.4 m/s in b),
  p written 10 times a flow-through and both coefficients read from
  each; stop when both stay within 1e-4 relative over the last
  flow-through, else at 12.  Resumable from `transient/history.json`.
  The coefficients are the final fields'.
- **Step 5** (`first_cell` with `refined(`): only `turbulent_pipe` among
  the other RAS drivers, and only `lowre_550` (k = 1, 2, 4) refines: a
  wall-resolved cell at y⁺ 1, which splitting keeps in the viscous
  sublayer, so the model doesn't change.  Its wall-function cases run
  one level.  `turbulent_bend` already has its fixed-wall families
  (its `refined` family is kept as the first study).  `rect_duct`,
  `square_bend` and `heated_rod` set `first_cell` but are laminar.
- **Time-accurate level 1** (`transient_fixed_div_a_q0.6_k1`, stored
  with `converged: false`): the steady start (2 000 iterations, not
  converged), then 24 chunks to the 12-flow-through cap (105 s), 44 790
  steps, 1 865 a chunk; **6.1 h** on 4 processes (`wall_s` 21 862),
  13-20 min a chunk.  My estimate before the run (under 1 h) assumed it
  would settle in 2-4 flow-throughs, as the bend did.
- **It doesn't settle: it cycles.**  From the first flow-through on, both
  coefficients swing with a steady amplitude: ξ_PG 0.6503-0.6558 (band
  0.6-0.8 % a flow-through, no trend over 12), ξ_MGb 0.4498-0.4531 (band
  0.55-0.7 %).  The samples (0.875 s apart) peak at 0.377 Hz (2.65 s);
  that may be an alias of a faster cycle.  The 1e-4 stop is two orders
  away and doesn't approach it.
- **Its time mean is stable** (`time_mean`, samples after 2
  flow-throughs): ξ_PG 0.65315 ± 0.0016 (std), from 4 or 6
  flow-throughs 0.65310, 0.65305; halves -3.0e-4 apart.  ξ_MGb 0.45143
  ± 0.0011, halves -2.8e-4.  So 2 flow-throughs of settling and about 2
  of averaging fix the mean to ~3e-4.
- **Against the steady plateau at the same mesh** (`fixed_…_k1`):
  ξ_PG 0.6704 vs 0.6531 (steady +2.6 %); ξ_MGb 0.4483 vs 0.4514 (steady
  -0.7 %).  Unlike the bend, the plateau isn't the time-accurate flow's
  value: the steady solver averages a cycling flow differently.
- **Against 0162's refined k = 1** (wall cell at 30, centre y⁺ 15):
  ξ_PG 0.6718 (fixed steady -0.2 %), ξ_MGb 0.4383 (fixed steady +2.3 %).
- **Gates** (0162's, judged at level 2): level 1 is reported, not gated
  (`fixed_rows`).  For reference: ξ_PG 0.653 against 0.500 ± 0.030 would
  miss, as every SST level does; ξ_MGb 0.451 against 0.437 ± 0.025
  would pass.
- **Figure:** `plots.junction_loss` took every Div a SST level into the
  refined curve; it now takes only the refined steady ones and plots the
  fixed family as its own points (steady plateau, time mean ± std).
- **Stored here** (`results.json`): `fixed_div_a_q0.6_k1`,
  `transient_fixed_div_a_q0.6_k1` (with its ξ history, chunks and time
  mean); 0162's levels unchanged.  Figure and summary regenerated.  The
  run directories are deleted.

- **Q1's answer, implemented (2026-11-28):**
  - **every-step monitor:** the coefficients read p only through the layers either side of each
    station.  So those layers are cell zones (54 at level 1), averaged
    every step (`volFieldValue`), and `layer_coefficients` rebuilds both
    coefficients from them.  Checked against the full field at t =
    4.375 s: equal to 13 digits (0.6510385895838, 0.4496711006964).
  - **the average:** `fieldAverage` of p from 2 flow-throughs, the coefficients from pMean
    at each chunk's end.  The stop: both running means change by under
    1e-3 over the last flow-through, cap 8.
  - **batch means:** over half
    flow-throughs, not whole ones.  The stop came at 3.5 flow-throughs,
    1.5 averaged, so whole flow-throughs give one batch.  A half is about
    1.7 cycles, so the spread carries partial cycles: conservative.
  - Yesterday's run under 0050 Q5's stop is kept as `q5stop_fixed_div_a_q0.6_k1`
    (renamed from `transient_…`, which the method now uses).
- **Level 1, time mean** (`transient_fixed_div_a_q0.6_k1`, rerun because
  its directory was deleted and the check needs its state): the steady
  start, then 7 chunks, 13 075 steps at Co 1, 2.0 h on 4 processes.
  Stopped at 3.5 flow-throughs: changes 5.2e-4 (ξ_PG), 1.1e-4 (ξ_MGb).
  **ξ_PG 0.65314 ± 0.00019, ξ_MGb 0.45140 ± 0.00014** (pMean; batch-means
  uncertainty).  The every-step means agree to 1e-7, and yesterday's
  sampled mean (0.65315, 0.45143) to 2e-5: the stored mean didn't differ.
- **The cycle at Co 1** (every step, 2-3 flow-throughs): the spectrum
  peaks at **0.378 Hz (2.64 s), Strouhal 0.038** on D and U in a, so the
  0.875 s samples weren't aliased.  Band 1.0 % (ξ_PG), 0.78 % (ξ_MGb);
  std 0.0017, 0.0012.  ξ_PG also carries step-to-step jitter (median
  step change 2-9e-4; its mean-crossings count 15 Hz), ξ_MGb less.
- **The cycle check, Δt halved** (`check_co0.5`, from level 1's last
  state at 30.6 s, Co 0.5, 1.5 flow-throughs, 11 043 steps, 1.5 h;
  `extra.cycle_check`): window 35-43.75 s against the run's 17.5-26.25 s:

  | | Co 1 | Co 0.5 | change |
  |---|---|---|---|
  | frequency (Hz) | 0.378 | 0.393 | +3.8 % |
  | ξ_PG band | 1.00 % | 0.66 % | -33 % |
  | ξ_MGb band | 0.78 % | 0.83 % | +6 % |
  | ξ_PG mean | 0.6532 | 0.6781 | **+3.8 %** |
  | ξ_MGb mean | 0.4513 | 0.4533 | +0.4 % |

  The frequency holds; ξ_PG's band and mean don't.  The mean jumps
  within the first 2 s and is then flat: per quarter flow-through
  0.6747, 0.6783, 0.6782, 0.6780, 0.6781.  So it is a level set by Δt,
  not a drift.  By the answer's rule ("numerical if they move with Δt")
  this stops before level 2.
- **A possible cause, not tested:** ξ_PG at Co 0.5 (0.678) lies near the
  steady plateau (0.6704).  0050 suspected that OpenFOAM's face-flux
  interpolation depends on the relaxation and the time step (`ddtCorr`,
  on by default).  If so, the steady-transient gap at Co 1 may be partly
  this time-step dependence, and not the cycle.
- **Kept for the answer:** level 1's run and the check (170 MB in the
  coding session's scratch), so a further Δt or `ddtCorr` test can start
  from them.

- **Q2's tests (A; 2026-11-28/29):** each 1.5 flow-throughs from level
  1's state at 30.6 s, window 35-43.75 s, against the Co 1 run's
  17.5-26.25 s; 4 processes, one after another, 5.6 h in all
  (`extra.cycle_check`, keys `co0.5`, `co0.25`, `co0.5_noddtcorr`,
  `co1_noddtcorr`):

  | Co | ddtCorr | ξ_PG mean | ξ_PG band | peak (Hz) | ξ_MGb mean | ξ_MGb band |
  |---|---|---|---|---|---|---|
  | 1 | on | 0.6532 | 1.0 % | 0.38 | 0.4513 | 0.78 % |
  | 0.5 | on | 0.6781 | 0.66 % | 0.39 | 0.4533 | 0.83 % |
  | 0.25 | on | 0.7603 | 4.8 % | 21 | 0.4569 | 3.3 % |
  | 1 | off | 0.7743 | 14 % | 0.26 | 0.4529 | 2.8 % |
  | 0.5 | off | 0.7650 | 44 % | 3.4 | 0.4707 | 11 % |

  - **No Δt convergence:** ξ_PG rises as Δt falls, by 0.025 from Co 1 to
    0.5, then 0.082 from 0.5 to 0.25.  The Co 0.25 run's level is flat
    after 2 s (quarter means 0.7605, 0.7604, 0.7603, 0.7602, 0.7603),
    with a 21 Hz oscillation on it.  ξ_MGb moves only 1.2 % over the same
    range.
  - **ddtCorr off** is noisy at both Δt (median step-to-step change of ξ_PG
    2e-3 and 6e-3 against 2-6e-4 on), and its means wander by ±2 %
    between quarter flow-throughs.  Both sit near 0.77, as Co 0.25 does.
    So ddtCorr doesn't carry the whole dependence alone.
  - **Where it enters:** in every run the fluctuation is the **pressure
    level of branches a and c against b**.  Every station layer in a has
    the same std (Co 1: 0.0013; Co 0.25: 0.0033), as has every layer in c
    (0.0016-0.0019; 0.0031).  b, the pressure outlet, hardly moves (≤
    0.0005; ≤ 0.0001).  It isn't turbulence along the branches: the
    velocity-specified branches float against the pressure outlet.
    ξ_PG weights c heavily (q 0.6).  ξ_MGb has no c term (cos 90° = 0),
    and ξ_MGb is the coefficient that barely moves.
  - **A guess, not tested:** branch c is an outlet with a prescribed flow
    rate (`flowRateOutletVelocity`) and zeroGradient p, so its pressure
    level is fixed only through the junction.  If so, the mean that
    depends on Δt is the outlet condition's, not the flow's.
  - **Level-2 projection** (from level 1's chunks: 7.3× the cells, half
    the step, so about 14.5× per chunk): Co 1, ~3.9 h a chunk, ~7.7 h a
    flow-through, ~30 h to a 3.5-flow-through stop with the start; Co
    0.5, ~60 h; Co 0.25, ~120 h.
  - Level 1's run is kept (90 MB in the coding session's scratch); the
    checks' directories are deleted, and their numbers are stored.

- **Q3's test (A; 2026-11-29):** from level 1's state at 30.6 s, c's
  flow-rate outlet replaced by a pressure outlet at its time-mean
  pressure there (p −0.8627, pMean of the adjacent cells), c's flow
  logged every step; Co 1 and Co 0.25, 1.5 flow-throughs each
  (`extra.cycle_check`, `co1_pc`, `co0.25_pc`):

  | Co | c's flow / set (last quarter) | ξ_PG (window) | ξ_MGb |
  |---|---|---|---|
  | 1 | 1.20 (1.05, 1.13, 1.17, 1.19, 1.20, 1.20) | 0.793 | 0.447 |
  | 0.25 | 1.14 (1.02, 1.09, 1.12, 1.13, 1.14, 1.14) | 0.845 | 0.453 |

  - **The split didn't hold:** at the pressure that carried q 0.6 under the
    flow-rate condition, c takes 14-20 % more, still creeping after 13
    s.  So the ξ values aren't comparable with the q 0.6 runs, nor with
    the design session's 0.77.  They are computed with the nominal flows.
  - **The test's reading: inconclusive; the outlet isn't ruled out.**
    Both runs were still creeping at 13 s, so 1.20 against 1.14 may be
    two points on the way to one value, not a Δt effect.  And the
    flow-rate outlet's own time-mean adjacent pressure drove 20 % more
    flow than the flow it came from: that pressure isn't consistent with
    its flow.  This hints at a pressure artefact near the zeroGradient-p,
    fixed-flux outlet, which stays a suspect (the design session's
    reading, 2026-11-29; my first wording, "the outlet condition isn't
    the cause", overstated it).
  - Not retuned: hitting q 0.6 needs a pressure per Δt found by trial,
    each run slow to settle (over 13 s here), and it wouldn't change the
    reading.
  - The check directories are deleted; level 1's run is kept.
- **Level 2's first attempt (2026-11-29/30).**  It ran 6.1 h at Co 1
  (1 779 steps, Δt ≈ 9.1e-4 s, to t = 1.611 s of the first chunk's
  4.375 s), then stopped at 18:24 with nothing saved.  The cause: the
  coding session's harness ended its idle background shells under memory
  pressure (Firefox and three Claude sessions on 15 GB, 6.4 GB in swap),
  and pimpleFoam with them.  It wasn't OpenFOAM.
  - **The rate:** 8.3–20 s a step (13 on average), measured in 300-step
    stretches; the slow stretches overlap the coding session's test
    runs.  On 4 ranks, which is every physical core here.
  - **Projection at the quietest rate (8.3 s a step):** ~4 800 steps,
    about 11 h, per chunk.  That is ~77 h to the earliest stop (3.5
    flow-throughs, 7 chunks) and ~177 h to `TA_MAX` (8); 1.5× that at
    the mean rate.  The plan's 3.9 h a chunk scaled level 1's chunks by
    14.5×; the measured cost is about 2.8× that.
  - **Saves inside a chunk** (so a stop loses at most one save interval):
    `TA_SAVE` = 0.5 s simulated, the interval the chunk split evenly so
    its end is a write time, `purgeWrite 2`; `_recover` reconstructs the
    saves a stopped parallel run leaves in `processor*/` before
    `decomposePar -force` would discard them; a resumed chunk logs to
    `log.pimpleFoam.<n>r<k>`, and `chunk_record` sums the steps and
    clock time over its attempts (`attempts` in history.json).
    `tests/test_tee_resume.py`: 3 tests, with stand-ins for the solver.
  - Above 60 h, so it went to design first (the user, 2026-11-30), as
    Q5; answered the same night: 100 h here.
  - **The cap:** `--max-hours` sums the solver's clock time over every
    chunk and attempt, stopped ones included (`clock_used`).  Before each
    chunk the end is shortened, onto a save time, to what the time left
    reaches at the last chunk's rate, less 5 % (`capped_end`).  The
    result records `stopped` (`converged`, `max_flow_throughs` or
    `max_hours`), `clock_h` and `max_hours`.  Tested in
    `tests/test_tee_resume.py` (5 tests).
  - **Restarted 2026-11-30 00:16 CET** from the steady start (t = 0),
    with the cap at 100 h.  The first attempt's log is set aside
    (`log.pimpleFoam.0.lost-2026-11-29`): its 6.1 h are not counted
    against the cap, being spent before it was set.
  - **Second attempt lost to a reboot (2026-11-30 07:36 CET)**, about
    7 h in.  Its run folder, and level 1's kept run, were in the coding
    session's scratch under `/tmp`, which the reboot cleared, so there
    was no save to resume from.  Those hours aren't counted against the
    cap: no record of them survived.
  - **Restarted 2026-11-30 ~07:55 CET** from t = 0, in the repo's
    git-ignored `validation/junction_loss/work/`, detached from the
    session's shell (`setsid nohup`, output in `work/level2.out`), so
    neither the shell reaper nor a reboot loses the saves:
    `python3 validation/junction_loss/run.py --points div_a:0.6
    --levels 2 --family fixed_wall --time-accurate --max-hours 100
    --np 4 --keep-work`.  After a reboot, the same command resumes.

## Questions for design

- **Q1 (2026-11-28, coding session).  Level 1's time-accurate run cycles,
  so 0050 Q5's stop (ξ within 1e-4 over a flow-through) can't be met.
  How should the family's levels be run and read?**  Numbers in *Agent
  notes*.  Cost per flow-through: 0.5 h at level 1; level 2 about 7 h
  (7.3× the cells, half the step; an estimate, the level-1 one was off),
  so its 12-flow-through cap would be ~85 h on 4 cores.  Options:
  - **A. Time-accurate, time mean with a stop on the mean** (my
    recommendation): settle 2 flow-throughs, then average p every step
    (`fieldAverage`, no aliasing) and read the coefficients from pMean;
    stop when the running mean changes by under, say, 1e-3 relative over
    the last flow-through (level 1 meets that by ~4 flow-throughs), cap
    at 8.  Level 2: ~4-6 flow-throughs, ~30-40 h on 4 cores.  Level 3 for
    volunteers: roughly 30+ h a flow-through on 4 cores, so 16 cores and
    still days.  The gate reads the time mean.
  - **B. Steady, 0162's way:** the plateau's window mean at both levels
    (level 2 steady ~4-6 h).  Cheap, but at level 1 it sits 2.6 % above
    the time mean of ξ_PG, so it reads a solver artefact into the
    convergence study.
  - **C. Steady for the study, time-accurate level 1 as the bias
    estimate:** B, with the 2.6 % / 0.7 % reported as the steady
    method's uncertainty.
  - In every option, is the cycle physical (separation at the branch
    corner shedding at Re 10⁵) or numerical?  Not tested here.  A faster
    probe (p at the stations every step) would give its true frequency
    and a Strouhal number to compare.
  The task is blocked until this is answered; nothing else in it waits
  on a run.

  **Answer (the design session, 2026-11-28; the user: "I agree").  A,
  after a check of the cycle.**
  1. **First, the cycle, at level 1 (about 2 h):**
     - restart from the stored level 1's last state.  Write p at the
       stations every step, for one flow-through, for the true frequency
       and amplitude (no aliasing) and a Strouhal number on the branch
       diameter and U in a;
     - then the same with Δt halved (Co 0.5), for one flow-through after
       half a flow-through to adjust;
     - **physical** (in the URANS sense) if the frequency and the band
       change by under about 10 %.  Then go on.  **Numerical** if they
       move with Δt: stop and write it here, before level 2;
     - record the Strouhal number and both runs in *Agent notes*.
  2. **The levels:**
     - time-accurate as level 1, with `fieldAverage` of p every step
       from 2 flow-throughs;
     - the coefficients from pMean;
     - the stop: both running means change by under 1e-3 relative over
       the last flow-through, with a cap at 8 flow-throughs;
     - stored with the mean's statistical uncertainty (batch means over
       flow-throughs) beside the GCI, and `converged` read as "the mean
       met the stop".
     - Level 1 is rerun this way only if its stored time mean, taken from
       the sampled p, differs.  Its samples are 0.875 s apart over 10
       flow-throughs, so recompute from the check's every-step p if
       that's simpler.
  3. **Level 2:** the user accepts about 30–40 h on 4 cores here.
     - Resumable per chunk, as now.
     - Measure the first chunk and update the estimate in *Agent notes*.
       If it projects above 60 h, say so before going on.
  4. **The gate** reads the time mean.  The steady levels stay stored as
     the plateau's record, with the bias reported: ξ_PG +2.6 %, ξ_MGb
     −0.7 % at level 1.
  5. **The rule for the cases** (for 0188's hints, and RESEARCH §7.2):
     with SST on separated flow, the answer is the time-accurate mean.
     A steady plateau stands in for it only where a case shows the two
     agree, as the bend did (K 0.2623 against 0.2626).  The tee shows
     they can differ by 2–3 % with no warning from the residuals.
  6. **0168** (level 3 for volunteers) uses this method.  Its card
     states the cost as days on 16 cores, measured from level 2.

- **Q2 (2026-11-28, coding session).  ξ_PG's time mean depends on Δt:
  +3.8 % from Co 1 to Co 0.5 at level 1 (ξ_MGb +0.4 %), against a 0.03
  gate band and a 0.0002 statistical uncertainty.  The cycle's frequency
  holds (+3.8 %).  How to go on?**  Numbers in *Agent notes*.  Options,
  each from the kept level-1 state:
  - **A. Converge Δt first (my recommendation):** Co 0.25 at level 1
    (1.5 flow-throughs, ~3 h), and Co 0.5 with `ddtCorr false` (~1.5 h).
    If ξ_PG settles (Co 0.5 ≈ 0.25) and/or `ddtCorr` explains the shift,
    run the levels at the converged Co.  Level 2 at Co 0.5 doubles its
    cost, to ~60-80 h on 4 cores: over the 60 h limit.
  - **B. Richardson in Δt:** Co 1, 0.5 and 0.25 at level 1 only, and
    extrapolate; run level 2 at Co 1 and correct by level 1's Δt error.
    Cheaper, but it assumes the Δt error doesn't change with the mesh.
  - **C. Report ξ_PG's Δt dependence as an uncertainty**, and run level 2
    at Co 1 as planned (30-40 h).  The verdict doesn't flip: ξ_PG misses
    the gate (0.50 ± 0.03) at either Co, and ξ_MGb passes at either.
  Level 2 doesn't start until this is answered.

  **Answer (the user, 2026-11-28: "do A").**  The coding session runs, at
  level 1 from its kept state: Co 0.25 (ddtCorr on), and ddtCorr off at
  Co 0.5 and at Co 1 (the off case needs two Δt to say whether ddtCorr
  carries the dependence).  Then the levels at the Co the results
  support; a level 2 projected above 60 h is reported first.

- **Q3 (2026-11-29, coding session).  Δt doesn't converge ξ_PG at level
  1: 0.653, 0.678 and 0.760 at Co 1, 0.5 and 0.25.  The dependence is in
  the pressure level of the flow-rate branches (a and c) against the
  pressure outlet (b), and ξ_MGb hardly moves.  ddtCorr off is noisier
  and lands near 0.77.  How to go on?**  Numbers in *Agent notes*.
  - **A. Test the outlet condition first (my recommendation):** at
    level 1, Co 1 and 0.25, with c as a pressure outlet (p fixed at
    level 1's mean, so q stays near 0.6; q measured, not set).  If ξ_PG
    stops depending on Δt, the flow-rate outlet is the cause, and the
    levels run with that set-up.  About 4-5 h.
  - **B. Gate ξ_MGb only for the fixed-wall family, at Co 1**, and report
    ξ_PG with its Δt range (0.65-0.76) as unresolved.  Level 2 about
    30 h.
  - **C. The steady plateau** (0162's way) for both levels, with the
    time-accurate set as a reported spread.
  ξ_PG's verdict doesn't flip in any run (0.65-0.77 against 0.50 ±
  0.03).  ξ_MGb (0.437 ± 0.025, so 0.412-0.462) passes at Co 1 and in
  every ddtCorr-on run (0.451, 0.453, 0.457) and off at Co 1 (0.453); the
  noisy ddtCorr-off Co 0.5 run (band 44 %, means wandering ±2 %) reads
  0.471, outside.
  Level 2 waits.

  **Answer (the user, 2026-11-29: "option A").**  The coding session runs
  level 1 from its kept state, with c a pressure outlet at the run's
  time-mean pressure there (q measured every step), at Co 1 and Co 0.25.

- **Q4 (2026-11-29, coding session).  Q3's test is inconclusive: the
  outlet isn't ruled out, and its runs didn't settle.  The
  design session proposed a stop rule for this case (message,
  2026-11-29, waiting on the user's OK): gate ξ_MGb at Co 1, report
  ξ_PG's 0.65-0.77 range as unresolved with the cause so far, and move
  to 0187, where code_saturne is the cross-check.  Apply it?**  If so,
  level 2 runs at Co 1 (about 30 h), and the levels' ξ_PG is reported
  with the level-1 Δt range beside it.


  **Answer (the user, 2026-11-29: "Apply the stop rule").**
  - ξ_MGb is gated for the fixed-wall family at Co 1, judged at level 2.
  - ξ_PG is reported with every level-1 value and its condition, and not
    gated: 0.653, 0.678 and 0.760 with ddtCorr on at Co 1, 0.5 and 0.25;
    0.774 and 0.765 with it off at Co 1 and 0.5.  Q3's 0.793 and 0.845
    ran at the wrong split and are left out.  The cause so far:
    Δt-dependent, through the pressure level of the flow-rate branches;
    the outlet isn't ruled out.
  - Level 2 runs at Co 1 (projected ~30 h; the first chunk is measured).
  - Then 0187: code_saturne SST on the same mesh, with the same boundary
    pair at Co ≈ 1 and the Co 0.25 equivalent, reporting c's pressure
    level against b's (the design session, 2026-11-29).
  - Level 2 writes a mid-plane slice (VTK) for 0199's flow pictures.

- **Q5 (2026-11-30, coding session).  Level 2 projects ~77–177 h on this
  machine, against the 60 h rule and the plan's ~30 h.  How to go on?**
  Numbers in *Agent notes* (level 2's first attempt).  Options:
  - **A. Run it here anyway:** 3–7+ days on all 4 cores, resumable
    from saves.  It would need to run outside the coding session's
    background shells, or with the harness's memory reaper off, and the
    machine stays busy throughout.
  - **B. Cap it:** stop at the earliest rule (3.5 flow-throughs, ~77 h)
    and report the means' change there as the uncertainty, whether or
    not `TA_MEAN_TOL` is met.
  - **C. Move level 2 off this machine:** a volunteer level beside 0168's
    level 3, or a bigger machine; the card gives the measured cost.
  - **D. Gate ξ_MGb at level 1 only, with level 2 later:** report the
    time mean's level-1 values, and its Δt dependence for ξ_PG, as now.
  My lean: C, with B's cap written into the card.  ξ_MGb barely moves
  between levels at the steady plateau, and the verdict on ξ_PG doesn't
  hang on level 2.

  **Answer (the user, 2026-11-30, through the design session: "run it
  here, capped at 100 hours"; in the coding session's background shell,
  confirmed to the coding session).**  Run level 2 here, capped at 100 h
  of solver clock time.  If the earliest-stop rule isn't met by then,
  stop, keep the last save, and report the window reached with its
  uncertainty; ξ_MGb is judged on that.  A restart after the shell is
  killed resumes from the last save, and each one is noted here with the
  time lost; the 100 h counts the solver's time across restarts.

- **Q6 (2026-12-04, the design session).  Level 2 stopped at 1.22
  flow-throughs after 84.5 h (task 0199's table): about 69 h a
  flow-through on 4 cores here, so ~240 h to the earliest stop (3.5)
  and ~550 h to `TA_MAX` (8).  The 100 h cap can't reach the stop rule.
  Its state was deleted 2026-12-03 for disk space (the user); it is
  rerun from t = 0 on better hardware.  How is the rerun sized?**

  **Answer (the user, 2026-12-04: "measure, then ask").**
  1. **First, record the stop here** under *Agent notes*: the
     flow-throughs and clock time reached, the chunks' rates, why it
     ended (`work/level2.out` says "failed" after the second half
     flow-through, which took 173 400 s against the first's 52 515 s:
     find out why, if the log says), and the deletion.
  2. **The rerun uses the ported driver** (task 0213, Q2): it starts
     after the tee's port is pushed.
  3. **On the new machine,** run the first chunk (half a flow-through)
     and project the time to the earliest stop and to `TA_MAX` from it.
     Write the machine (cores, CPU) and the projection here, and ask the
     user for `--max-hours` before going on.  No fixed 100 h cap.
  4. **Q5's rule otherwise stands:** if the stop rule isn't met by the
     cap the user sets, keep the last save and report the window
     reached with its uncertainty; ξ_MGb is judged on that.

- **Q7 (2026-12-06, the design session, from task 0213's *Outcome*).  A
  `--max-hours` the user sets for the rerun (Q6) could stop before
  averaging starts (2 flow-throughs).  Then extract fails and nothing is
  stored.**

  **Answer (the design session, within Q5's rule; no new decision).**
  Before the rerun, make extract report a stopped run's state instead of
  failing:
  - the flow-throughs reached, the clock time, and why it stopped
    (`max_hours`);
  - whether averaging had begun, and if so the window and the running
    means with their batch uncertainty, `converged: false`;
  - nothing stored as a level unless averaging began.  Q5's "report the
    window reached" then holds for any cap, and a cap below 2
    flow-throughs is reported, not lost.
  - Test it with the stand-in solver from `tests/test_tee_resume.py`: a
    stop before 2 flow-throughs, and one after.
  - Under Q6 step 3, the projection tells the user the cap below which
    nothing would be stored.

## Outcome
