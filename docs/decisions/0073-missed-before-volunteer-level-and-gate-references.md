# 0073 — A case may be `missed` before its volunteer level; a gate's reference must resolve the gate

- **Status:** accepted (2026-12-12, the user: "Record missed now", "No
  card for now", to task 0079's questions)
- **Date:** 2026-12-12
- **Tasks:** 0079
- **Amends:** [0012](0012-openfoam-validation-cases.md) (its note of
  2026-11-18, the status `missed`: "run to the end the task set")
- **Relates to:** [0015](0015-exact-straight-slabs-and-convergence-studies.md)
  (gates never loosened), [0042](0042-validation-before-1.0.md) (what
  counts as reported), [0044](0044-volunteer-compute.md) (volunteer levels)

## Context

Task 0079, the Taylor bubble, stored k = 1 and 2 (1.0 M cells, about 10 h
a case on 4 cores) and asks two questions.

| | μ = 0.200 Pa s | μ = 0.043 Pa s |
|---|---|---|
| U_B against the measured, k = 1 → k = 2 | −9.2 % → −9.7 % | −6.9 % → −8.1 % |
| U_B against Viana's correlation, k = 2 | −0.9 % | −3.7 % |
| Viana's correlation against the measured | −8.9 % | −4.6 % |
| δ against the measured, k = 2 | −3.1 % (gate 10 %) | 0.0 % |

- The U_B gate is 5 % of the measured, so both cases miss.  Refinement
  moves U_B away from the measured value.  At μ = 1.5 Pa s (reported,
  not gated) the simulation is −38 % and the correlation −40 %.
- k = 3 is a volunteer level: two runs of about 200 h on 4 cores and
  18 GB each.  It needs a resumable run and a `volunteer-5` tag first.
- **The reference.**  The design session read the journal version,
  Nogueira et al. (2006), *Chem. Eng. Sci.* 61, 845–857, Table 1
  (`docs/papers/nogueira_and_riethmuller_etal_2006.pdf`, local only):
  - all ten stagnant runs from μ = 0.002 to 0.111 Pa s give
    U_B = **0.197 m/s**.  Over that range Viana's correlation falls by
    about 5 % (0.190 to 0.182 m/s at D = 32 mm, σ 0.065 N/m);
  - the 2004 paper's co-current row at μ = 0.046 also reads 0.197.  The
    journal corrects it to 0.226, so the stagnant 0.197 is not a typo;
  - the text says only that the stagnant speeds "are in very good
    agreement with those proposed by White and Beardmore (1962)".  It
    gives no uncertainty.
  - So the measured U_B is one value, repeated, near the inviscid limit
    (Fr ≈ 0.35).  It can't resolve a 5 % difference.  The 0.188 m/s at μ = 0.200
    sits about 9 % above both the correlation and the simulation.
- **δ** is a per-run value (it varies with μ, as it should), and passes.

## Decision

1. **`missed` before the volunteer level.**  A case may be recorded
   `missed` from the levels run here, before a volunteer level, when
   both of these hold:
   - every stored level misses the gate;
   - from the second-finest stored level to the finest, the value moves
     away from the gate's band, or stays outside it by more than its
     change.
   - The volunteer level stays possible: a later result can reopen the
     case, which is then judged at its finest level, as decision 0015
     says.
   - RESULTS.md says which levels were run, the trend, and why the
     finest level wasn't.  0012's other conditions for `missed` hold:
     the miss explained in RESULTS.md and the README.
2. **A gate's reference must resolve the gate.**  For new cases, and
   for cases not yet finished:
   - a quantity is **gated** against a reference only if the reference
     gives it per run, with a stated uncertainty, or with a resolution,
     well inside the gate's band;
   - otherwise it is **reported** against that reference, not gated;
   - the task that sets the gates checks this, and says so under its
     gates;
   - in particular, a value repeated across runs where the physics says
     it changes is not resolved.
   - **Not retroactive to a result.**  0079's U_B gate stays as it was
     set and is recorded as missed (decision 0015: gates are never
     loosened to turn a miss into a pass).  The rule explains the miss
     there; it does not remove it.
3. **Task 0079:**
   - the case is `missed` on U_B at k = 2;
   - δ and axisymmetry pass;
   - Viana's correlation is a reported comparison: U_B within 1–4 % of
     it in the gated cases;
   - no GCI: two levels, so the k = 1 → 2 change is reported instead;
   - **no k = 3 card** and no `volunteer-5` tag for it now.  The
     driver's `VOLUNTEER_LEVELS` hooks stay.  A better U_B reference
     (per-run, with an uncertainty) would reopen it.

## Consequences

- **`validation/case.schema.json`**: the `missed` description gains
  "or before a volunteer level, decision 0073".  `test_validation_meta`
  is unchanged: it already checks that a `missed` case misses a gate.
- **Open validation tasks** (0120, 0180, 0202 and later) check their
  gated references against rule 2 before their gates are fixed.  Each
  records the check.
- **Decision 0042:** a `missed` case counts as reported, so 0079 counts
  toward 1.0.
- **Future expansions:**
  - vascular (0018), restrictions (0021), the simulation suite (0030)
    and multi-core sections (0035) gain validation cases under the same
    rule; it constrains their references, not their geometry;
  - agents (0019) read the status from `case.json` as before.

## Verified vs. assumed

- **Verified:**
  - the journal table's values (read 2026-12-12);
  - the stored levels' numbers (`validation/taylor_bubble/results.json`,
    RESULTS.md);
  - the U_B values against Viana, computed from the stored values.
- **Assumed:** that the repeated 0.197 is a nominal or averaged value,
  not ten identical measurements.  The paper doesn't say which.
  Either way it gives no per-run uncertainty, which is all rule 2 needs.
- **Not explained:** why the μ = 0.200 and μ = 1.5 measured speeds sit
  9 % and 60 % above the correlation.  Two candidates, both untested:
  - bubble expansion in the 4.5 m column, which pushes the liquid above
    upward;
  - the photocell timing.
