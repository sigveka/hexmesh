# 0063 — Gates judged at the conditions a run realised; `compare` takes whole series

- **Status:** accepted (2026-12-02, the user)
- **Date:** 2026-12-02
- **Tasks:** 0200 (its questions 1 and 2)

## Context

Task 0200 (decision 0060 point 4) ran Poiseuille's bundle in SU2 and
found two problems in how another solver is judged (the task's
*Questions for design*, commit fca2b89).

**1. The inlet.**  `problem.json` states Poiseuille's inlet as
"velocity, uniform: 0.005 m/s".
- SU2 is vertex-based.  The inlet's rim nodes belong to the no-slip
  wall, so the same words carry 15.9 %, 8.1 % and 5.5 % less flow at
  k = 1, 2, 3 (task 0183's `inlet_deficit`).  The shortfall shrinks at
  first order.
- At the flow it carries, SU2 is within 0.6 % (Δp) and 1.0 % (u_max) of
  Poiseuille at k = 1, and within 0.3 % at k = 3.
- The gates compare with the exact solution at the imposed velocity
  (`DP_EXACT`, `dp_err`).  Against that, SU2 reads −14 % at k = 1 and
  −5.3 % at k = 3.  The gates judge how the solver imposes the inlet,
  not whether it solves the problem.
- Our own runs have a smaller form of the same effect.  OpenFOAM imposes
  the velocity on the meshed inlet, which is 1.14 % smaller than πR² at
  the coarse level (0.28 % medium, 0.07 % fine; `area_err_signed`), so
  our flow is short by as much.

**2. `compare` and a series.**  Poiseuille's gates are over three levels:
extrapolated values, error over levels, observed order.  `compare` with
one level put the user's level in place of ours in our series.  The
series then mixed two solvers: SU2's coarse level made the extrapolated
Δp read "oscillatory, fail".

## Options

**Question 1:**
- **A. State the inlet as a flow rate,** and keep the gates at the exact
  solution.  Each code must find what imposes that flow.  SU2's uniform
  velocity inlet would need a scaled value, per level.
- **B. Judge another solver at the flow it realised,** and keep ours at
  the imposed velocity.  Nothing stored changes, but `compare`'s table
  puts two different quantities in one gate row.
- **C. One rule for every solver (chosen):** the gates are judged
  against the reference at the conditions the run realised, measured from
  the samples.  The problem states the intended conditions, and the
  realised ones are reported.

**Question 2:**
- **A. Whole series (chosen):** `compare` takes every level of a series
  and gives the series gates only when the series is complete.
- **B. One level, marked:** the user's level goes into our series as now,
  labelled "ours, with your level".

## Decision

**1. Gates are judged at the realised conditions (C).**
- **The rule, for every case and every solver, ours included:** a gated
  quantity is compared with the reference evaluated at the conditions
  the run realised: the flow rate and bulk velocity measured from the
  samples, not the value the boundary condition names.
- **The geometry stays as specified.**  The reference uses the case's
  geometry (Poiseuille: radius R), not the meshed one.  hexmesh is under
  test, so the error of its faceted boundary belongs in the verdict.
  Only the solver's realisation of the inlet is divided out.  The meshed
  area reference (`dp_ref_mesh`, decision 0015) stays as a diagnostic,
  not gated.
- **`problem.json` states the intended conditions** as physical
  quantities: the flow rate (or bulk velocity and Re) is what's intended,
  and "uniform velocity" names how our runs impose it.  The bundle's
  README says that the gates use the realised flow, and why: the rim
  nodes of a vertex-based code.
- **The realised conditions are reported for every level:** the flow
  rate, its error against the stated one (`q_err`), and Re.
- **Where the reference depends on Re** (the bend's K, the tee's loss
  coefficients), the realised Re is also gated on the levels that carry
  the case's gates.  It must be within 1 % of the stated value unless the
  case states another limit.  Poiseuille's
  normalised quantities don't depend on Re, so its `q_err` is reported,
  not gated.
- **Our stored levels are re-evaluated from their samples,** with no
  rerun.  Poiseuille at the realised flow, from the stored results
  (`dp`, `dp_err_mesh`, `area_err_signed`):

  | Level | Δp error today (exact at Ū) | Δp error at the realised flow, radius R |
  |---|---|---|
  | coarse | +0.451 % | +1.606 % |
  | medium | +0.207 % | +0.493 % |
  | fine | +0.104 % | +0.175 % |
  | extrapolated | +0.030 % | +0.048 % |
  | observed order | 1.25 | 1.81 |

  Every gate still passes.  The observed order rises because today's
  error mixes two second-order errors of opposite sign: the faceted
  area's flow shortfall and the discretisation error.  u_max at the
  realised flow: +0.21 %, +0.03 %, −0.002 %, order about 2.4 (from the
  stored `u_max_err_signed`).

**2. `compare` takes whole series (A).**
- `compare <case> --level L1 DIR1 --level L2 DIR2 …` takes one or more
  of the user's levels.  Each level is one of the bundle's meshes, so the
  refinement ratios come from `mesh.json`.
- **Our levels are never mixed with the user's.**  A series gate is
  judged on the user's levels alone, when the user gives every level that
  gate names.
- **With fewer levels,** `compare` gives each level's errors against the
  reference, with our same level's values beside them.  Each series gate
  it can't judge reads "not judged (needs …)", naming the missing
  levels.  The verdict is then "incomplete", not pass or fail.

## Consequences

- **DESIGN.md:** no change.  The rule lives in the validation README's
  "Run a case in your own solver" section and in each case's
  `problem.json` and gates.
- **Task 0200** is unblocked:
  - Poiseuille's gated quantities move to the reference at the realised
    flow, radius R.  `recheck`, the card's headline and `RESULTS.md`
    follow;
  - `compare` takes several levels as above.  SU2's three levels from
    task 0183's export check are the test;
  - the bend and the tee gate the realised Re (1 %).  If a stored level
    misses that limit, the task records it under *Questions for design*
    and doesn't widen the limit;
  - the bundle's README says what the gates use.
- **Decision 0015** (how convergence is judged) still holds.  Its
  meshed-area reference stays as a diagnostic beside the gated value.
- **Task 0201** (the other cases on stages, after 1.0): each converted
  case states its realised-conditions reference and whether Re is gated.
- **Harder:**
  - every case's `quantities.py` must compute the realised conditions
    from samples;
  - a solver that can't hold the flow within 1 % of the stated one fails
    a Re-sensitive case, even if it solves the flow it carries well.
    That is intended: it ran a different problem.
- **Future expansions:**
  - The simulation suite (0030) and its solver adapters gain a
    solver-neutral judging rule.
  - Flow restrictions (0021) are Re-sensitive (discharge coefficients):
    they gate the realised Re as above.
  - Vascular networks (0018): pulsatile cases realise a flow waveform,
    not a value.  The rule extends to it (judged at the realised
    waveform), and those cases state how.
  - The agent SDK (0019) and pipe-in-pipe (0035): not constrained.

## Verified vs. assumed

- **Measured:**
  - the SU2 numbers (task 0200 *Agent notes*; task 0183);
  - Poiseuille's re-evaluated errors and orders above, computed in the
    design session from the stored `results.json` at fca2b89.
    `q_out` isn't stored, so the realised flow is `dp_ref_mesh·(1 +
    area_err)²` with `dp_ref_mesh = dp / (1 + dp_err_mesh)`.  Task 0200
    computes it from the samples and must agree.
- **Assumed:**
  - that the bend's and the tee's stored levels hold their flow within
    1 %.  OpenFOAM's inlets there are fixed velocities on faceted
    sections too, so their shortfall is near Poiseuille's area error at
    the same density (0.28 % at k = 2, where the bend's gates are).  This
    is not checked; task 0200 checks it;
  - that SU2's series, judged on its own levels at the realised flow,
    passes Poiseuille's gates.  Its realised-flow errors are within
    1 %, but its observed order is not computed yet.
