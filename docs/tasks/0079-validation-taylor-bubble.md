# 0079 — Validation (V3): a Taylor bubble rising in stagnant liquid (VOF)

- **Status:** done (2026-12-13: recorded `missed` on U_B at k = 2, decision 0073)
- **Decision:** [0012 — OpenFOAM validation cases](../decisions/0012-openfoam-validation-cases.md) (V3; `multiphase` tag, amendment 2026-11-01); judged per [0015](../decisions/0015-exact-straight-slabs-and-convergence-studies.md) as amended; [0073](../decisions/0073-missed-before-volunteer-level-and-gate-references.md) (`missed` before the volunteer level)
- **Category:** V3 (experiment: Nogueira et al. 2004; V4 correlation, Viana et al. 2003, secondary)
- **Features:** `section:circle`, `straight`
- **Depends on:** the shared OpenFOAM helpers and the Docker runner.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  This is hexmesh's first multiphase case.  It is
interface-resolving (VOF, `interFoam`), so there are no closure models
and the result tests the mesh.  Structured hexes aligned with the pipe
should keep the interface sharp, and the falling film between bubble
and wall is thin.  This is where hexmesh should show.

**References** (RESEARCH §7.10; PDFs in `docs/papers/`).
- **Primary, V3:** [`nogueira_and_riethmuller_etal_2004`], Table 1.
  - 32 mm tube, aqueous glycerol, stagnant liquid.
  - Rise velocity UB timed by photocells; film thickness δ.
- **Secondary, V4:** [`viana_and_pardo_etal_2003`].  The universal
  correlation Fr(R, Eo), with its constants in RESEARCH §7.10.
  Implement it in the driver and check it against the paper's limiting
  forms.
- **Known discrepancy:** at μ = 1.5 Pa s the two references differ by
  40 %.  Run that case, report it, and don't gate on it.

**Where.**  `validation/taylor_bubble/` (`run.py`, `README.md`,
`RESULTS.md`, `case.json`, `meshes()`), v2406.  Add the `multiphase`
physics tag and the `vof` regime tag to `validation/case.schema.json`.

**Do.**
1. **Geometry and mesh.**
   - A vertical `Straight` of diameter 32 mm and length about 20 D,
     both ends closed (wall patches).
   - Grade the radial cells to the wall (`first_cell`).  The film is
     δ/D = 0.075–0.161 in the gated cases: put at least **8 cells
     across the film** at the finest level, and state the count at
     each level.
   - Axial cells uniform over the bubble's path.
2. **Cases** (Table 1, stagnant):
   - **gated:** μ = 0.200 and 0.043 Pa s (Re_UB 37 and 177: laminar,
     axisymmetric);
   - **reported:** μ = 1.5 Pa s (the discrepancy) and μ = 0.109.
   - Not water (μ = 0.001): its wake is turbulent and 3-D.  A follow-up
     with LES, if wanted.
   - Densities and viscosities from Table 1.
   - **Surface tension:** take it for the glycerol fraction that gives
     each viscosity (from property tables; state the source).  Then
     show the result is insensitive: one run at ±10 % σ.  At Eo ≈ 190
     it should change UB by ≪ 1 %.
3. **Initial state.**
   - Gas: a cylinder of length 3 D with a hemispherical cap, its
     radius leaving a film of roughly the expected δ, near the bottom.
     Liquid elsewhere.  Use `setFields` or a field written by Python.
   - Check that the result doesn't depend on bubble length: one run at
     5 D.
4. **Solver.**
   - `interFoam`, laminar, gravity along the axis.
   - MULES with `cAlpha 1`; maxCo and maxAlphaCo of about 0.2 (say
     which).
   - Record the settings, and any version quirk, in
     `docs/integrations/openfoam.md`.
5. **Measure** once the rise is steady (the nose velocity constant
   within 0.5 % over 2 D of travel):
   - **UB** from the nose position (the α = 0.5 crossing on the axis)
     against time;
   - **δ**: the α = 0.5 radius in the developed film (where the film
     thickness has stopped changing), as D/2 − r;
   - the **bubble shape** (the α = 0.5 contour of the nose), compared
     with Dumitrescu's inviscid profile as plotted by Nogueira et al.
     (qualitative);
   - **axisymmetry:** the spread of the α = 0.5 radius around the
     circumference.
6. **Convergence:** three levels; GCI on UB and δ for the two gated
   cases.
7. **A volunteer card** (decision 0044; the user, 2026-11-18: every
   case that can use more hardware is a volunteer case).  Run here the
   levels that fit, and measure seconds per step and the time to a
   steady rise.  Offer the finest level, or any level that would take
   more than about 12 h here, as a volunteer level.  Its requirements
   are *estimated* from the measured runs, by cells and time step.
   Give the driver the `prepare`/`run`/`collect` hooks, and do a dry run
   here on the coarsest level through `check`.

**Accept** (V3 gates, provisional; report and don't tune if missed):
- **UB** within **5 %** of Nogueira's measured value for μ = 0.200 and
  0.043 Pa s, at the finest level, with GCI reported.  Viana's
  prediction shown beside it.
- **δ** within **10 %** of the measured value for the same cases.
- The bubble stays axisymmetric: the α = 0.5 radius spread is below one
  cell at the finest level.
- `case.json` (V3; tags `laminar`, `transient`, `vof`, `multiphase`,
  `section:circle`, `straight`); RESULTS.md; *Outcome* table for
  RESEARCH §7.10.

**Out of scope.**
- The co-current cases (the next step: an inlet flow, UB = c·UL + Fr√(gD));
- water and turbulent wakes;
- Bugg & Saad's local PIV (paywalled, digitising needed);
- Euler–Euler bubbly flow (planned separately).

## Agent notes

- **Surface tension** (step 2), `mesh.sigma`: the glycerol mass fraction
  w from Table 1's ρ (ideal mixing of the pure volumes, ρ 1258.02 and
  997.05), the mole fraction x, then σ = 72.76 − 9.04 x mN/m at 20 °C:
  the fit in arXiv:0812.4361 (Fig. 2a) of Morrow's data (U.S. DOE report
  DE-FC26-03NT15408).  σ = 66.5 (μ 0.200), 68.6 (0.043), 63.7 (1.5,
  pure glycerol by its density), 67.3 mN/m (0.109); Eo 176–199.
- **Viana's correlation** (`correlation.py`): reproduces the paper's
  large-R form to 4 digits (Eo 20–1000, R = 10⁵) and its small-R form
  within 0–4 % (Eo 50–1000, R = 1; the abstract's form is a rounded fit),
  and RESEARCH §7.10's table: Fr 0.306, 0.336, 0.129, 0.324 against
  the measured 0.336, 0.352, 0.214, 0.352.
- **Mesh** (`mesh.py`): the O-H circle, n_arc 8, ring 8 cells graded to
  a 0.2 mm wall cell; 400 uniform layers (D/20) over 20 D; refined(k).
  Cells 128 000 (k = 1), 1.02 M (k = 2), 8.19 M (k = 4).  Across the
  film (measured on the nodes): 2.40 mm, 5 cells at k = 1; 3.84 mm, 6
  to 7.  So ≥ 20 at k = 4.
- **Solver**: v2406 interFoam, laminar, damBreak's schemes and
  solvers (p_rgh GAMG), `cAlpha 1`, maxCo = maxAlphaCo = 0.2; closed
  tube, every patch noSlip and fixedFluxPressure, pRefCell 0.  The
  initial α from Python (cell centres as OpenFOAM computes them): the
  gas cylinder 3 D long, radius R − δ_measured, its tail 1 D above the
  bottom, a hemispherical cap.  α on the axis every 5 ms.
- **Coarse trial (k = 1, μ = 0.043, 4 cores):** 0.5 s per step;
  Δt 0.45 ms at the start, 0.12 ms once the film plunges into the wake
  (the radial wall cells, 0.2 mm, set it).  The nose is steady from
  0.06 s (0.3 D of travel): U_B 0.183–0.184 m/s over 3.4 D (measured
  0.197; −6.6 %).  So a run needs 0.6 s, not the tube's length.
- **k = 1, μ = 0.043, to 0.6 s** (3646 steps, 1963 s on 4 cores, 74 MB):
  U_B 0.1839 m/s (halves of the last 2 D within 0.27 %; −6.7 %);
  δ 2.66 mm on the plateau 5.3–6.1 D (+10.9 %); the α = 0.5 radius
  spread 0.30 mm, against a radial cell of 1.0 mm there; the liquid
  volume constant to 9 digits.
- **The developed film** (step 5) is where δ has stopped changing: the
  layers within 5 % of the least δ below the nose.  Not the bubble's
  middle: below 4.6 D the wake narrows the bubble (δ 6–11 mm by the
  equivalent radius), and a window between nose and tail took that in
  (5.7 mm).
- **k = 1, μ = 0.200, to 0.6 s** (2871 steps, 1608 s; Δt 0.21 ms at the
  end): U_B 0.1707 m/s (−9.2 %; Viana −8.9 %), steady over 3.1 D;
  δ 3.74 mm on the plateau 4.5–6.2 D (−2.5 %); spread 0.21 cells;
  liquid volume drift 1.3e-7.
- **Bubble length (step 3): δ needs a 5 D bubble.**  k = 1, μ = 0.043,
  started 5 D long instead of 3 D: U_B 0.1835 m/s (3 D: 0.1839,
  −0.2 %), but δ 2.45 mm (3 D: 2.66; measured 2.40, +2.3 %).  The
  film along the bubble, δ in mm at a distance below the nose:

  | below the nose (D) | 0.5 | 1.0 | 1.5 | 2.0 | 2.5 | 3.0 | 3.5 | 4.0 |
  |---|---|---|---|---|---|---|---|---|
  | 3 D bubble | 3.39 | 2.82 | 2.63 | 2.78 | 5.67 | 8.96 | 10.6 | 10.5 |
  | 5 D bubble | 3.39 | 2.81 | 2.60 | 2.50 | 2.46 | 2.44 | 2.45 | 2.99 |

  The film settles 2.5–3.5 D below the nose; a 3 D bubble's wake starts
  at 2–2.5 D, before it does.  So every level starts 5 D long
  (`BUBBLE`), the length check is a 7 D bubble (`mu0043_k1_b7`), and
  μ = 0.200 at k = 1 runs again at 5 D.  The σ ± 10 % checks ran on 3 D
  bubbles: they test U_B, which the length doesn't change.
- **k = 1, μ = 0.200, 5 D bubble** (3378 steps, 1865 s): U_B 0.1707 m/s
  (3 D: 0.1707; −9.2 %), δ 3.73 mm on the plateau 4.6–8.2 D (−3.0 %;
  3 D: 3.74 mm, −2.5 %), spread 0.23 cells, liquid volume drift 4e-7.
  At μ = 0.200 the 3 D bubble's film had already settled: the 5 D bubble
  moves δ by 0.5 %, against 8 % at μ = 0.043.
- **Length check, 7 D bubble** (k = 1, μ = 0.043; 4753 steps, 2494 s):
  U_B 0.18348 m/s (5 D: 0.18348), δ 2.41 mm on the plateau 5.5–9.3 D
  (+0.6 %; 5 D: 2.45 mm, +2.3 %).  From 5 D to 7 D δ moves 1.6 %, from
  3 D to 5 D 8 %: 5 D is long enough at k = 1, with δ's length error
  about 1.6 % beside the mesh's.
- **Reported cases at k = 1, 5 D bubbles** (2026-12-10):
  - μ = 0.109 (3548 steps, 1796 s; another job's evaluation ran beside
    it for some minutes): U_B 0.1784 m/s (−9.4 %; Viana −7.7 %), δ 3.17 mm
    on 5.2–8.1 D (−3.2 %), spread 0.09 cells.
  - μ = 1.5, to 0.6 s by mistake (`problem.json` says 1.0 s): the nose
    speed is 0.0746 m/s within 0.3 % from 0.2 s on, but 0.6 s is only
    1.35 D of travel, short of the 2 D window.  Against the measured
    0.120 m/s that is −38 %, and Viana's correlation says −40 %: the
    simulation sides with the correlation, not the measurement (the
    discrepancy the task names).
  - μ = 1.5 again, to 1.0 s (2223 steps, 1119 s; Δt 0.36 ms at the
    end): U_B 0.0748 m/s over the last 2 D (−37.6 %; Viana −39.7 %), δ
    5.23 mm on 3.8–7.4 D (+1.8 %), spread 0.07 cells.  Not steady by
    the 0.5 % rule: the speed creeps up, 0.0747 m/s over 0.2–0.5 s,
    0.0748 over 0.5–0.8 s, 0.0754 over 0.8–1.0 s (+1 % in all).  That
    doesn't touch the finding: the simulation's U_B is Viana's within
    a few percent and 38 % below the measured one, while δ matches the
    measured film.
- **k = 2, μ = 0.200, 5 D** (1.02 M cells, 4 processes; 7803 steps,
  36 178 s = 10.0 h, 4.2 s a step; Δt 0.08 ms falling to 0.025 ms once
  the film reaches the wake, 0.038 ms at the end; setup 8 min; peak
  interFoam RSS 2.3 GB summed): U_B 0.1698 m/s (−9.7 %; k = 1 −9.2 %;
  Viana −8.9 %), δ 3.72 mm on 4.3–8.3 D (−3.1 %; k = 1 −3.0 %), spread
  0.22 cells, liquid volume drift 4e-6.  Refinement moves U_B away from
  the measured value: the 5 % gate looks set to miss at k = 3 too, with
  the simulation beside Viana's correlation (report, don't tune).
- **k = 2, μ = 0.043, 5 D** (8027 steps, 38 392 s = 10.7 h, 4.6–5.2 s a
  step; Δt 0.098 ms falling to 0.054 ms; setup 6 min; peak RSS 2.3 GB;
  503 MB on disk, as μ = 0.200's): U_B 0.1810 m/s (−8.1 %; k = 1
  −6.9 %; Viana −4.6 %), δ 2.400 mm on 4.6–7.5 D (+0.0 %; k = 1
  +2.3 %), spread 0.22 cells, liquid volume drift 1.3e-6.
- **k = 1 → 2, both gated cases:** δ converges onto the measured film
  (μ = 0.043: +2.3 % → 0.0 %; μ = 0.200: −3.0 % → −3.1 %), and U_B moves
  away from the measured rise speed by 0.5–1.2 points (μ = 0.200
  −9.2 → −9.7 %, μ = 0.043 −6.9 → −8.1 %).  Both gated U_B already miss
  the 5 % gate at k = 2.  At μ = 0.200 the simulation sits on Viana's
  correlation; at μ = 0.043 it is 3.5 points below it.  Cost k = 1 → 2:
  steps ×1.9–2.3, seconds a step ×8.4–10, wall time ×19–23.
- **Step 4's record:** `docs/integrations/openfoam.md`, *interFoam: a
  rising Taylor bubble in a closed tube* (settings, the time step's
  limit, cost at k = 1, conservation; no version quirk found).
- **Step 7, the hooks** (2026-12-10): the driver has `VOLUNTEER_LEVELS`
  (`mu0200_k3`, `mu0043_k3`), `check_level` and `recompute`.  On the
  μ = 0.200, 5 D run, the driver's own `extract` and `evaluate` give a
  `level.json` whose every recomputed number (cells, R, Eo, the errors
  against the measured values and Viana's, the spread in cells) matches
  to 1e-12.  The card (`volunteer.json`) waits for k = 2: its k = 3
  estimates scale from k = 2's measured cost and memory.  The dry run
  through `check` needs the card and `run.py`.
- **Nose shape** (step 5, qualitative; `plots/shape.png`, μ = 0.200,
  k = 1, 5 D): the equivalent radius follows Dumitrescu's inviscid
  profile over the first 0.3 R below the nose, then turns down sooner
  and levels at the measured film (r/R 0.76), where the inviscid film
  goes on to 0.91: the viscous film is thicker.
- **Geometry sketch:** `img/sketch.svg` drawn.  It labels the ends
  `inlet` and `outlet`, the patch names; the case makes both walls, and
  the README must say so.
- **Surface tension ± 10 % (step 3):** k = 1, μ = 0.043, 3 D bubbles.
  σ is the least certain property (the glycerol mixtures' σ isn't in
  the papers; `sigma(name)` estimates it).

  | σ | U_B (m/s) | change | against Viana's correlation at that σ |
  |---|---|---|---|
  | 0.9 σ | 0.18473 | +0.47 % | −4.55 % |
  | σ | 0.18386 | | −4.56 % |
  | 1.1 σ | 0.18321 | −0.35 % | −4.57 % |

  U_B moves by under half a percent, and the error against Viana's
  correlation doesn't move: the simulation follows the correlation's σ
  dependence.  So σ's uncertainty is not what sets the −4.6 % at k = 1.

- **The case, 2026-12-11.**  `validation/taylor_bubble/` is a case:
  `run.py` (renamed from `run_draft.py`), `case.json`, `results.json`,
  `RESULTS.md`, `README.md`, `figure.png`, `gates.svg` and
  `img/sketch.svg`.
  - The schema has the `vof` regime and `multiphase` physics tags
    (`validation/case.schema.json`).
  - `plots.taylor_bubble` draws U_B's and δ's errors per level, with no
    order slopes (a measurement isn't exact).
  - The case is added to `recheck.CASES`, `plots.CASES` and the stages
    test's `PORTED`.
  - The gallery, README, summary (`hexmesh/agent/validation.json`) and
    sheets are regenerated.
- **Levels stored by adoption** (the user, 2026-12-11).  The six runs
  (μ = 0.200 and 0.043 at k = 1 and 2; μ = 1.5 and 0.109 at k = 1) ran
  through the scratch trial script, not the driver.  The driver's
  `mesh` and `setup` stages, run fresh on `mu0043_k1`, write a case
  that is byte-identical to the trial's: points, faces, boundary,
  `alpha.liquid`, `U`, `p_rgh` and every dictionary.  Only
  `decomposeParDict` differs, which the run stage writes.
  - For each run, the driver's own `extract`, `evaluate` and `plot`
    computed the values, which went into `results.json` through
    `Store.put`.
  - `wall_s` is the solver's ClockTime, and `cores` is 4.
  - Every value matches the trial evaluations above.
  - RESULTS.md says how the levels were made.
- **Reported cases at k = 1 only** (the user, 2026-12-11): the driver
  drops `mu1500_k2`, `mu0109_k2` and the trial levels (`_b7`, `_s110`,
  `_s090`; their results are above).  `mesh.CASES`'s unused `levels`
  field now says (1, 2, 3) and (1,).
- **The volunteer card is written but not committed.**  Two things must
  come first:
  - **The run must resume.**  The controlDict writes the fields only at
    the end time (`writeInterval {end}`, `startFrom startTime`).  A
    k = 3 level is 180–200 h, and a stop loses all of it.  It should
    write every 0.05–0.1 s with `purgeWrite 2` and start from
    `latestTime`, and the run stage should pick it up.
  - **A new volunteer tag.**  `volunteer-4` predates the case.  The
    volunteer page teaches one tag
    (`test_card_note_and_the_page_say_the_same`), so every card moves
    to `volunteer-5` at once, as they did to `volunteer-4`.  That needs
    the other cases' fingerprints checked at the new tag.
  - The card's numbers, scaled from the k = 1 and k = 2 runs:
    - 8 192 000 cells;
    - 16 000–18 000 steps at about 40 s each on 4 cores, 180–200 h;
    - prepare about 1 h;
    - 18 GB memory;
    - 4 GB disk.
  - The dry run through `check` (step 7) waits for the card.

## Questions for design

1. **U_B misses, and refinement moves it away.**  At k = 2, U_B is
   −9.7 % (μ = 0.200) and −8.1 % (μ = 0.043) against Nogueira's
   measured values, against a 5 % gate.  From k = 1 to 2 it moved
   0.5–1.2 points further off.
   - δ passes (−3.1 %, 0.0 %), and the bubble stays axisymmetric
     (0.22 cells).
   - Viana's correlation is also below the measurement (−8.9 %,
     −4.6 %), and σ ± 10 % and a 7 D bubble don't move U_B.
   - At μ = 1.5 the simulation is 3.4 % above Viana's correlation and
     37.6 % below the measurement.
   - So the simulation sides with the correlation against the measured
     rise speeds.
   - Options:
     - (a) keep the gates, run k = 3 through volunteers, and record a
       miss if it misses;
     - (b) record the case as `missed` from k = 1–2 now, with the miss
       explained.  The schema's `missed` asks for a case "run to the
       end", so this needs design's word;
     - (c) revisit the gate's reference: Nogueira's photocell U_B
       against Viana's correlation, which agree within 5 % only at
       μ = 0.043.
   - A sweep of the solver settings is not proposed: the task says
     report, don't tune.

   **Answer (the design session, 2026-12-12; the user: "Record missed
   now").  (b), by
   [decision 0073](../decisions/0073-missed-before-volunteer-level-and-gate-references.md).**
   - **The reference doesn't resolve the gate.**  The journal version,
     Nogueira et al. (2006), *Chem. Eng. Sci.* 61, 845–857, Table 1,
     gives U_B = 0.197 m/s for all ten stagnant runs from μ = 0.002 to
     0.111 Pa s.  Viana's correlation falls about 5 % over that range.
     The 2004 paper's co-current 0.197 at μ = 0.046 is 0.226 in the
     journal, so the stagnant 0.197 is not a typo.  The paper gives no
     uncertainty.  It is local only, in
     `docs/papers/nogueira_and_riethmuller_etal_2006.pdf` (git-ignored).
   - **The gate stays, and the case is `missed` on U_B at k = 2**
     (0073 rule 1: both levels miss, and the value moves away).  Decision
     0015 holds: no re-gating against Viana.
   - Viana's correlation is a reported comparison.  At k = 2, U_B is
     −0.9 % (μ = 0.200) and −3.7 % (μ = 0.043) against it.  At μ = 0.043
     it moved from −2.4 % at k = 1.  Say so: the simulation agrees with
     the correlation, it doesn't converge onto it.
   - (c) is the rule for future cases (0073 rule 2), not a re-gate here.
2. **Is k = 3 worth asking for?**  Two levels of about 200 h on
   4 cores, with 18 GB of memory each, for a gate that k = 1–2 already
   says will miss.  If yes, the resumable run and the `volunteer-5`
   tag above come first.  That is a coding task, with the user's OK
   for the tag.

   **Answer (the user, 2026-12-12: "No card for now").**  No k = 3
   card, no `volunteer-5` tag for it, no resumable-run work.  Keep
   `VOLUNTEER_LEVELS`, `check_level` and `recompute`.  A per-run U_B
   reference with an uncertainty would reopen the case.

**Steps after the answers** (design, 2026-12-12):
1. `case.json`: status `missed`, the headline as now.  RESULTS.md and the
   README:
   - the status;
   - the gates table at k = 2 with the verdicts;
   - the reference finding above, citing the 2006 paper;
   - the Viana comparison, as reported;
   - why there's no k = 3 and no GCI, with the k = 1 → 2 change instead.
2. `docs/references.bib`: an entry for the 2006 paper,
   `nogueira_and_riethmuller_etal_2006` (*Chem. Eng. Sci.* 61(2),
   845–857).  Its Table 1 is the reference of record; the 2004 entry
   stays for the conference version.  Point `case.json`'s source there.
3. `validation/case.schema.json`: the `missed` description adds "or
   before a volunteer level (decision 0073)".
4. The README's case table, the gallery and the docs pick up
   **⚠️ missed** as they do for 0162.
5. Disk: delete the trial runs' scratch when the stored values are
   final (the numbers are in `results.json`).

## Outcome

Done 2026-12-13: the case is `missed` on U_B at k = 2 (decision 0073
rule 1), with the reference finding and the Viana comparison.  The
steps after the answers:
1. **`case.json`:** status `missed`; the primary reference is the 2006
   paper (Table 1), the 2004 conference paper secondary.  RESULTS.md and
   the README: the status; the gates at k = 2 with their verdicts (and
   the misses as `recheck` names them, which the meta test requires of
   a `missed` case); the reference finding, citing the 2006 paper; the
   Viana comparison as reported (−0.9 %, −3.7 %; −2.4 % at k = 1 for
   μ = 0.043); why no k = 3 and no GCI, with the k = 1 → 2 change.  The
   README's volunteer paragraph for k = 3 is gone.
2. **`docs/references.bib`:** `nogueira_and_riethmuller_etal_2006`
   (*Chem. Eng. Sci.* 61(2), 845–857), title and authors from the
   paper's first page.
   - **Checked against its Table 1:** every value `mesh.CASES` holds
     (μ, ρ, U_B, δ for the four cases) agrees, except T for μ = 0.200:
     20.4 °C in 2006, 20.0 °C in 2004.  `CASES` now carries 20.4; T is
     recorded, not used (the properties come from μ and ρ), so no
     result changes.
3. **`validation/case.schema.json`:** `missed` reads "run to the end or
   before a volunteer level (decision 0073)".
4. **Generated:** the sheet, the figure (caption: "Missed: …; no k = 3"),
   `gates.svg`, the sketch (it hashes `mesh.py`), `validation/README.md`,
   the README's case table, the gallery (⚠️ 2 missed, 🔄 2 in progress),
   `hexmesh/agent/validation.json`.
5. **Disk:** no trial scratch is left on this machine (searched the
   session scratchpads and job folders); the numbers are in
   `results.json`.

**Tests:** validation suite 600 passed; the README, docs-form, gallery
and checkout tests 155 passed.  ruff and mypy clean.

