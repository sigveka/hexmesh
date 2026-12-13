# 0120 — Validation: the Vattenfall T-junction (thermal mixing), stage (a): case, mesh, data and volunteer card

- **Status:** in progress (2026-12-13: k1 stored, the card listed; left: the push and the tag `volunteer-5`, with the user's OK)
- **Decision:** [0012](../decisions/0012-openfoam-validation-cases.md), amendment 2026-11-09; [0044 — Volunteer runs](../decisions/0044-volunteer-runs.md)
- **Depends on:** 0119 (the volunteer tool).  Category V3.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  A turbulent T-junction against measurements, on a fitting
hexmesh builds today (a 90° tee, r/R ≈ 0.71).  The LES is too heavy for
this machine, so it is prepared here and offered as a volunteer run.

**Sources** (`docs/papers/`, all local): the specification
`oecdnea_2009.pdf` (geometry, Table A4 inlets, Table A5 thermocouples,
the upstream LDV tables), the report `smith_and_mahaffy_etal_2011.pdf`
(the comparisons, participants' meshes in Table 7), and
`kuczaj_and_komen_2008.pdf` (resolution).

**Where.**  `validation/vattenfall_tee/` (README, `case.json`,
`run.py`, `data/`, `volunteer.json`); `docs/RESEARCH.md` §7 (design
moves the findings there).

**Do.**
1. **Reference data into `data/`:**
   - the upstream LDV tables from the specification, as CSV (the inlet
     profiles), scaled to the benchmark's flow rates as the
     specification says;
   - the downstream measurements: look for tables (report, appendices,
     the specification's data list, the NEA pages).  If only figures,
     digitise the report's measured points (velocity at 1.6, 2.6, 3.6,
     4.6 D; the thermocouples' mean and RMS), with the digitising
     method and its uncertainty recorded.
2. **The case:** the rig's geometry from the specification (lengths,
   positions of the measuring planes), built with hexmesh's `Tee`;
   inlets from the LDV profiles; water properties from Table A2;
   pimpleFoam with a passive or Boussinesq temperature as the
   specification's buoyancy discussion supports (say which, and why).
3. **The mesh, sized by Kuczaj & Komen:** about 3–4 mm mean cell size
   in the mixing region (λ/3 with λ ≈ 10 mm), wall cells for wall
   functions at y+ ≈ 30, coarser upstream.  Report cells per level for
   three levels (e.g. 8, 4, 3 mm) and compare with the report's Table 7.
4. **A timing run here** (the 4 mm level, Docker runner, 4–8
   processes): enough steps to measure seconds per step and the time
   step (CFL as the specification or Kuczaj & Komen used), then scale to
   30 s physical time.  Measure peak memory and disk.  Delete the run.
5. **Proposed gates, for design** (under *Questions for design*, not
   fixed here): which quantities (mean and RMS velocity at which
   stations; mean and RMS wall temperature at which thermocouples), and
   which band (e.g. against the measurement's uncertainty, or the
   spread of the report's best LES).  Design fixes them before the card
   is offered.
6. **The volunteer card** for the 4 mm LES (decision 0044): every
   requirement measured or labelled as scaled from step 4.  Not listed
   in VOLUNTEERS.md until design has fixed the gates.
7. **Optional, cheap:** a steady RANS on the 4 mm mesh against the mean
   velocity at 2.6 D, reported only (RANS is known to miss the mixing
   fluctuations).

**Accept.**
- `data/` holds the inlet tables and the downstream reference, with
  provenance.
- The mesh levels' cell counts and quality (min SJ, non-orthogonality)
  are reported; the tee's warnings, if any, listed.
- The card's requirements are measured or scaled with the method
  stated; proposed gates are under *Questions for design*.
- No LES run kept; disk freed.
- (Decision 0074, 2026-12-12: 0120 is the case's 1.0 criterion; 0202 isn't.)
  The case is `in progress`.  Its README and RESULTS.md each say once:
  k1 is stored and compared with G1–G3, *reported, k1; the gates are
  judged at k2*; k2 waits on a volunteer run (link to the card).  A k1
  miss is reported and doesn't make the case `missed` (0073 rule 1).
- (Decision 0074, item 1; moved here from 0202's step 1.)  After k1 has
  run through the card's path: `volunteer.draft.json` becomes
  `volunteer.json`, it is listed in `VOLUNTEERS.md`, and a new shared
  tag, `volunteer-5`, goes on the `main` commit that carries it, with the
  user's OK (task 0206's rule: one tag for every open level; move every
  card and the page to it, `TAG_READY` False until the tag exists).  The README and RESULTS.md link to the listed card.

**Out of scope.**  The LES itself (stage (b), a volunteer run); the
dead-leg benchmark (after equal tees); conjugate heat transfer through
the Plexiglas (adiabatic walls, as Kuczaj & Komen).

## Agent notes

**2026-12-11–12 (coding session).**

**Step 1, the data** (`validation/vattenfall_tee/data/`, its README has
the provenance and method):
- The upstream LDV tables (specification Appendix, Figs. A5–A7) as CSV:
  `inco_ldv.csv`, `inco_uw.csv`, `inco_wall.csv`, `inho_ldv_u.csv`,
  `inho_ldv_w.csv`.  Two slips in the source are recorded in the README:
  the zcl table's column headed U/Ubulk-ycl, and xcl-hot's W/Ucl
  repeating wrms.
- No downstream tables exist in the report, the specification or the
  NEA pages; the report's figures were digitised (circle templates,
  error-bar midpoints where markers cover them):
  `downstream_velocity.csv` (mean U at 1.6 and 4.6 D on both lines,
  mean W at 1.6 and 4.6 D vertical, RMS v at 1.6 D horizontal; the
  figures show no 2.6 or 3.6 D) and `downstream_temperature.csv` (mean
  and RMS T*, 24 stations each; 8 not readable under other markers, 2
  uncertain).
- Digitising error: velocity median 0.0012 Ubulk between the duplicate
  figures (p95 0.006), temperature ±1 px (0.0004–0.0013 T*); both well
  under the measurements' bars.
- Vattenfall R&D permitted citation with acknowledgement
  (NEA/CSNI/R(2011)5 §2.2); the README carries it.

**Step 2, the case** (`problem.json`, `mesh.py`, `openfoam.py`):
- **Geometry:** origin at the axes' crossing; the cold inlet at
  x = −3 D2 and the hot at z = 3.1 D1 (the LDV planes), the outlet
  22 D2 downstream (Kuczaj & Komen's 25 D2 rig).  One `Tee`
  (r/R = 0.714) with three `Straight` legs.
- **Temperature: Boussinesq, not passive.**  The report reads the top
  thermocouples' slow approach to the mixed T* as stratification
  overcome by turbulence (§5.5, "stability imparted to the flow stream
  due to stratification").  Δρ/ρ = 0.5 %, bulk Richardson number 0.007:
  weak, but acting over 20 D.  v2406 has no incompressible transient
  Boussinesq solver, so `buoyantPimpleFoam` with the `Boussinesq`
  equation of state; constant properties at the mixed 25.8 °C (Table A2
  interpolated).
- **LES:** WALE, `cubeRootVol`; Spalding wall function, adiabatic walls.
- **Inlets:** the LDV profiles made axisymmetric (both lines, both sides
  averaged in 0.05 R bins, zero at the wall), scaled to 9.0 and 6.0 l/s
  exactly on the discrete faces; no perturbation (Kuczaj & Komen: the
  mixing, not the inflow, makes the turbulence).
- **Start:** the bulk velocity in each leg, not still water: the
  impulsive start reached Courant 1.9 in step 1.
- Three findings, recorded in `docs/integrations/openfoam.md`:
  - the native v1912 blows up at step 2 (its known non-orthogonal-mesh
    defect); the case runs on v2406;
  - v2406 diverged in 3 steps until `dpdt no;` (∂p/∂t in the energy
    equation; ruled out WALE, gravity and the mesh, with incompressible
    `pimpleFoam` running the same case);
  - `postProcess -dict` needs `-fields` to sample.
- **A sizing slip, fixed:** the tee's turning station is at R + r/2 =
  95 mm, so `branch_length = 2r` left a 5 mm branch run of 1 mm layers,
  which checkMesh passes.  They weren't the start-up blow-up's cause
  (it stayed after the fix), but they waste the branch's cells.  The
  branch run is now r long above the station.

**Step 3, the mesh levels** (n_arc = 12 k on the main pipe; wall cell
0.60 mm, y+ = 30 at the outlet's friction velocity; radial growth ≤
1.3, 12 radial cells; axial cell = wall-arc cell downstream, 1.5× in
the inlet legs):

| level | wall-arc cell | mean cell* | cells | min SJ | max non-orth. | max skewness | mesh time, peak |
|---|---|---|---|---|---|---|---|
| k1 | 9.2 mm | 5.8 mm | 288 432 | 0.386 | 57.3° | 2.52 | 1.4 min, 0.35 GB |
| k2 | 4.6 mm | 3.4 mm | 1 389 312 | 0.386 | 59.7° | 2.06 | 5.4 min, 1.5 GB |
| k3 | 3.05 mm | 2.5 mm | 3 643 488 | 0.386 | 60.5° | 1.54 | 15.5 min, 3.9 GB |

\* (section area × axial cell / cells per section)^(1/3) downstream.
- Against Kuczaj & Komen's meshes (8, 6, 4, 3, 2 mm: 0.16, 0.33, 0.95,
  2.1, 7.3 M cells over the same 3.5 m): k1 ≈ their 6 mm, k2 between
  their 4 and 3 mm, k3 between 3 and 2 mm.  The report's Table 7
  participants used 0.28–70 M cells.
- The tee warns at k1 and k2 that its *predicted* non-orthogonality is
  70.8°/71.0° (above `OUTLINE_NONORTH_WARN`); checkMesh measures
  57–61°.  No warning at k3.
- checkMesh `-allGeometry` flags 16 thin wall cells at the cold inlet
  (determinant < 0.001: 0.6 × 9 × 14 mm), harmless: the solver runs.

**The driver** (`run_draft.py`, `quantities.py`): draft, as
`kth_duct`'s, so the folder isn't a case until the gates are fixed.
Stages mesh, setup, run (0.5 s chunks, each decomposed, solved and
reconstructed, so a stop loses at most one chunk; resumes from the
latest time), extract (`fieldAverage` from the settling time; the
averaged U, U'U', T, T'² on the four PIV stations' two lines and at the
24 thermocouples), evaluate (differences against `data/`, no gates).
`k1_smoke` (0.5 s, averaged from 0.3 s) ran every stage: 644 steps,
1.54 s per step at 4 processes, Δt 8.0e-4 s at Courant 0.8.

**Step 4, the timing run** (k2, Docker v2406, 4 processes, desktop,
2026-12-12; the case deleted):
- 6.38 s per step over 36 repeated 104-step chunks from t = 0.2 s
  (spread ±0.6 %), 6.57 s over the first 624; Δt 4.8e-4 s at Courant
  0.8; 18 s per chunk to decompose and reconstruct.
- 30 s of flow: 63 000–67 000 steps, **about 120 h at 4 cores**.  The
  time step was measured before the mixing developed.
- Memory 2.24 GB (one `docker stats` reading at t = 0.2 s, not a metered
  peak: the script that metered it was stopped, below); disk 0.9 GB
  during a chunk; prepare 9.6 min (mesh 5.4, setup 4.2).
- **A driver bug, found and fixed in this run:** the run was asked to
  stop at 0.25 s, between the 0.1 s writes, so each chunk ended unwritten
  and restarted from 0.2 s; it repeated 36 times (7 h) before I stopped
  it.  `openfoam.run` now refuses an end that isn't a multiple of the
  write interval, and stops when a chunk writes no later time.  The
  repeats gave the spread above.

**Step 6, the card:** `volunteer.draft.json` (k2), every number
measured or labelled with its scaling.  The file name keeps it out of
the volunteer tool and VOLUNTEERS.md (`cards()` globs
`*/volunteer.json`); offering it means renaming it, `run_draft.py` →
`run.py` with `case.json`, a tag, and the gates.

**Step 7 (RANS):** not done; optional, and the time went to the LES
chain.

## Questions for design

**Q1. The gates (step 5).**  Decision 0073's rule 2: gate only against a
reference that resolves the gate.  What the data resolves, from
`data/` (the plotted error bars against each quantity's range):

| quantity | points | range | bar (median) | range / bar |
|---|---|---|---|---|
| mean U, 1.6 D, horizontal | 36 | 0.73–1.36 Ubulk | 0.074 | 8.5 |
| mean U, 1.6 D, vertical | 34 | −0.41–1.40 | 0.057 | 32 |
| mean U, 4.6 D, horizontal | 39 | 0.94–1.13 | 0.076 | 2.6 |
| mean U, 4.6 D, vertical | 30 | 0.87–1.21 | 0.073 | 4.7 |
| mean W, 1.6 D, vertical | 33 | −0.09–0.06 | 0.020 | 7.3 |
| mean W, 4.6 D, vertical | 30 | −0.03–0.04 | 0.021 | 3.2 |
| RMS v, 1.6 D, horizontal | 37 | 0.00–0.31 | 0.031 | 10 |
| mean T*, thermocouples | 21 readable of 24 | 0.005–0.60 | 0.03 (0.044 at 180°) | 20 |
| RMS T*, thermocouples | 19 readable | 0.002–0.19 | 0.0036–0.0065 (14 read) | > 30 |

The digitising adds 0.001–0.006 Ubulk and ≤ 0.0013 T*, well under the
bars.  Rule 2 asks the reference's uncertainty to sit well inside the
band, so each proposed band is twice the bar, and the check is recorded
per gate.  Proposal, each at k2:
- **G1:** mean U at 1.6 D, both lines: mean |ours − measured| over the
  points within 0.15 Ubulk horizontal, 0.11 vertical (2 × the median
  bar; the profiles span 8.5 and 32 bars, so the band resolves their
  shape).
- **G2:** mean T* at the readable thermocouples: within 2 × the plotted
  bar (±0.06, ±0.09 at 180°) at ≥ 80 % of them (the T* range is 20
  bars).
- **G3:** RMS T* at the thermocouples where the measured RMS is at least
  5 × its bar: 13 of the 14 with a bar read, and the 5 without one (at
  0° and at 2 D, 90°), which clear 5 × 0.0065, the largest bar read; 18
  of the 19 in all.  Within a factor 2 of the measured at ≥ 80 % of
  them.  The one left (2 D, 180°: 0.0021 ± 0.0036) is reported.
- **Reported, not gated:** U and W at 4.6 D (2.6–4.7 bars across the
  profile: nearly flat at the bar's scale, so a 2-bar band doesn't
  resolve it), and RMS v at 1.6 D (one line; reported until a level
  pair shows how it converges).

Options for the band: (a) from the measurement's bars, as above; (b)
from the spread of the report's best submissions (not digitised; each
figure carries four submissions, which could be); (c) the wider of the
two.  I recommend (a): it rests on the reference's own resolution, as
rule 2 asks, while (b) gates on other codes' errors.  The factors (2 ×
bar, 80 %, factor 2 on RMS) are proposals for design to set.

**Q2. One level or more.**  A single volunteer level gives no order of
convergence.  k3 (3.6 M cells) would cost about 2.6× the cells and
half the time step: ≈ 5× k2, 600 h at 4 cores.  Kuczaj & Komen found
4 mm (between our k2 and k3) mesh-independent for the means.  Proposal:
offer k2 only, gate it as one level, and say so; k1 (≈ 16 h at 4
cores, 288 k cells, between their 8 and 6 mm) could be run here as a
coarse comparison if design wants a pair.

**Answers (the design session, 2026-12-12; the user: "Point by point",
"k1 here, k2 volunteer").**
- **Q1: (a), the bands from the measurement's own bars,** with G1 judged
  point by point.  The gates, fixed before any result (decision 0073
  rule 2; record the check per gate in RESULTS.md):

  | Gate | Quantity, at k2 | Pass |
  |---|---|---|
  | G1 | mean U at 1.6 D, horizontal and vertical lines | each point within 2 × its own plotted bar, at ≥ 80 % of the points on each line |
  | G2 | mean T* at the readable thermocouples | within 2 × the plotted bar (±0.06; ±0.09 at 180°), at ≥ 80 % of them |
  | G3 | RMS T* where the measured RMS is ≥ 5 × its bar (18 of 19) | within a factor 2 of the measured, at ≥ 80 % of them |

  - G1 point by point, not the profile's mean error: the horizontal
    profile spans 0.63 Ubulk, so a mean error of 0.15 would pass a
    wrong shape.  Where a point's bar wasn't read, use the line's
    median bar and say so.
  - **Reported, not gated:** U and W at 4.6 D, W at 1.6 D, RMS v at
    1.6 D, and RMS T* at 2 D, 180°.  The report's best submissions are
    a reported comparison (option b), not a band.
  - The factors (2 × bar, 80 %, factor 2) are as proposed.
- **Q2: k1 here, k2 the volunteer level.**
  - **k1 runs here, in this task** (about 16 h on 4 cores), through the
    card's own path (`prepare`, run, `recheck`), so the pipeline and the
    card are tested before a volunteer spends about 120 h.
  - Store k1's values as a level, and check free disk first.  Delete the
    run afterwards and keep the numbers.
  - **The gates are judged at k2 only** (task 0202), as one level.  The
    k1 → k2 change is reported, with no order or GCI.  Cite Kuczaj &
    Komen's mesh independence at about 4 mm (decision 0012, amendment
    2026-11-09).  If k1 already misses a gate, report it, but k2 decides.
  - No k3 card.

## Outcome

k1 is stored and compared with G1–G3 (reported; the gates are judged
at k2).  The k2 card is offered.  Left: the push, and the tag
`volunteer-5` on the `main` commit that carries this, with the user's
OK; then `TAG_READY` is set True.

**k1** (2026-12-12/13, `python3 -m validation run vattenfall_tee
--level k1 --np 4 --store --runner docker:opencfd/openfoam-default:2406`,
the card's path): 288 432 cells; 30 s of flow, the last 25 averaged;
36 190 steps, mean Δt 8.3e-4 s at Courant 0.8 (8.2–8.5e-4 through the
developed mixing, so the k2 card's start-of-run step holds); 1.34 s
per step; 13.8 h of wall time on 4 processes, including mesh and
setup.  The run directory is deleted.

| Gate | k1 | |
|---|---|---|
| G1 mean U, 1.6 D, horizontal | 75 % of 36 within 2 × their bar | miss |
| G1 mean U, 1.6 D, vertical | 56 % of 34 | miss |
| G2 mean T* | 90 % of 21 (both misses at 2 D: 0° cool, 90° warm) | pass |
| G3 RMS T* | 100 % of 18 (0° is 1.4–1.6 × the measured, 2–8 D) | pass |

Reported only: at 4.6 D, U is within 2 × the bar at 100 % (h) and 93 %
(v) of the points; RMS T* at 2 D, 180° is 0.032 against 0.002.

**Files** (`validation/vattenfall_tee/`):
- `data/`: the inlet tables and the digitised downstream reference,
  with `README.md` (provenance, permission, method, uncertainty).
- `problem.json`, `mesh.py`, `openfoam.py`, `quantities.py` (the gates),
  `run.py` (the driver; `recheck` judges at k2 and reports the finest
  stored level otherwise; `recompute` re-judges the temperature rows
  for the volunteer tool's `check`).
- `case.json` (in progress, V3, the gates G1–G3), `results.json` (k1),
  `RESULTS.md`, `README.md`, `figure.png`, `gates.svg`, `img/sketch.svg`.
- `volunteer.json`: the k2 card, listed in `validation/VOLUNTEERS.md`.

**Elsewhere:**
- Every card, `VOLUNTEERS.md`, the README's clone comment and
  `test_volunteer.py` move to `volunteer-5`; `volunteer-4` joins
  `OLD_TAGS`; `TAG_READY` is False until the tag exists.
- `validation/case.schema.json`: the regime tag `les:<model>`.
- `validation/tools/plots.py` (the case's figure), `recheck.py` (the
  case), `tests/validation_suite/test_validation_stages.py` (`PORTED`).
- `validation/tools/sheet.py`: a `≥ X %` gate reads the value's
  percentage.  It read the smallest number, so "100 % of 18" against
  "≥ 80 %" showed 4.4 × the band.  `≥ 1.5` (poiseuille) reads as
  before.
- Generated: `validation/README.md`, the gallery pages, the README's
  gallery line, `hexmesh/agent/validation.json`.
- `docs/integrations/openfoam.md`: `buoyantPimpleFoam` + Boussinesq
  needs `dpdt no;` (v2406); `postProcess -dict` needs `-fields`.

**A fix in the front door.**  `python3 -m validation run --store` made
its store after the stages, so the store's clock gave k1 a wall time of
0.0002 s.  No level had been stored this way before (none in any
`results.json` is under 5 s).  `validation/cli.py` now stores the
stamped stages' seconds (`_stages_s`; test
`test_a_stored_level_s_wall_time_is_its_stages`).  k1's stored value,
49 638 s, is from the run's start and end times (its stamps went with
the run directory).

**Tests** (the fast suite, in foreground batches, 2026-12-13): validation
suite 600 passed; agent 210; project 520 passed, 38 skipped; core 460;
fittings 483; interchange 115; io_formats 175 passed, 1 skipped;
assembly 2 444 passed, 14 skipped.  Not run here: the subsea_pipeline
example's msh round trip, over 10 minutes alone (no code it runs
changed).  ruff and mypy clean.

**Runs:** the k1 smoke run (0.5 s, every stage), the k2 timing run,
meshes k1–k3, and k1.  All deleted; the job scratch peaked at about
1.5 GB.

**Follow-ups proposed:**
- The volunteer tool's `PeakMemory` belongs in `hexmesh.study` or
  `validation/tools`, so timing runs outside the tool can meter memory
  the same way (here one reading had to stand in).
- The tee could warn when `branch_length` leaves a branch run much
  shorter than `n_branch` cells of the section's size (the 1 mm layers
  above were silent).
- A profile figure for the PIV lines at 1.6 D: `results.json` keeps
  each line's summary only, so where along the line the k1 misses sit
  isn't recorded (task 0202, with k2).
