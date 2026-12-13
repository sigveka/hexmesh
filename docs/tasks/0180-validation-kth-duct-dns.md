# 0180 — Validation (V2): turbulent rectangular ducts against the KTH DNS, with a volunteer card

- **Status:** ready (1.x, decision [0076](../decisions/0076-kth-duct-not-a-1-0-criterion.md);
  2026-12-12: Q1 answered: set A is SST, with a bounded LienCubicKE
  trial; then set B)
- **Decision:** [0012](../decisions/0012-openfoam-validation-cases.md)
  (V2); judged per [0015](../decisions/0015-exact-straight-slabs-and-convergence-studies.md);
  [0044](../decisions/0044-volunteer-runs.md) and
  [0055](../decisions/0055-cards-for-every-case-ci-without-openfoam.md)
  (the card; CI without OpenFOAM)
- **Category:** V2 (DNS: Vinuesa et al., KTH; KIT's square duct,
  Pinelli et al. 2010, as the second reference at AR 1)
- **Features:** `section:rect`, `straight`; the H and O-H layouts
  (decision 0036)
- **Depends on:** 0176 (card format).  The periodic set-up of
  `validation/turbulent_pipe/` (cyclic and `meanVelocityForce`).
- **Blocks:** none.  Not a 1.0 criterion (decision 0076).

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  The user (2026-11-18) asked for more high-fidelity
validations, with volunteer cards where data exist.  RESEARCH §7.16
(the survey) found the KTH duct DNS to be the open dataset that best fits
hexmesh: rectangular sections at six aspect ratios.  Its secondary flows
are set by the corner cells, so they test the duct mesh where RANS with
SST can't.

**Reference** (RESEARCH §7.16, and the KIT entry in §7.8).
- `https://www.mech.kth.se/~rvinuesa/DuctData/`: aspect ratios 1, 3, 5,
  7, 10, 14.4 at Re_τ 180 (1 and 3 also at 360).  Text `.prof` files of
  U, V, W and the six Reynolds stresses.  FTP, or the newer SharePoint
  folder.
- **Read first** and record in RESEARCH §7.16:
  - the papers the page names: the domain length, Re_b per case, the
    averaging time, and which quantities are on which coordinates;
  - the files' exact format, and how many are reachable today.  If the
    FTP and the SharePoint both fail, stop and write to *Questions for
    design*.
  - No licence is stated, so download at run time to
    `validation/kth_duct/data/` (git-ignored), as for the KIT data.
    Commit only a fetch script and checksums.

**Do.**
1. **The case** `validation/kth_duct/`, starting with **AR 1 and AR 3
   at Re_τ 180**:
   - a straight `section:rect` duct, periodic (cyclic inlet and outlet,
     `meanVelocityForce` at the DNS's Re_b), as turbulent_pipe;
   - the domain length from the paper;
   - the H layout (the rectangle's default), and the O-H layout at AR 1,
     as a mesh comparison.
2. **Level set A, here: Reynolds-stress RANS** (OpenFOAM v2406 `SSG`
   or `LRR`; say which, and why).  It is cheap, and a mesh test as far
   as the model allows:
   - three meshes with `refined(k)`, wall-resolved (y⁺ < 1), GCI on the
     friction factor and the secondary-flow peak;
   - SST on the finest mesh as a baseline.  It should show no secondary
     flow; say whether it does;
   - reported, not gated: RANS's own limits dominate.
3. **Level set B, volunteer: wall-resolved LES** at AR 1, Re_τ 180,
   and AR 3 if the card's numbers allow:
   - resolution from the literature for wall-resolved LES (Δx⁺, Δy⁺,
     Δz⁺, stated), two levels;
   - a timing run here: enough steps for seconds per step, the time
     step, and the averaging time to converge the secondary flow.
     Measure peak memory and disk; delete the run;
   - run the coarser LES level here if it fits in about 12 h.  Otherwise
     the card's requirements are *estimated* from the timing run.
4. **Proposed gates for B**, under *Questions for design*: which
   quantities, and which band.  Design fixes them before the card is
   offered (as 0120).  For example:
   - U along the wall bisector and the diagonal;
   - the secondary-flow peak (V, W);
   - u_rms along the bisector;
   - a band from the two DNS (KTH against KIT at AR 1) and the
     statistics' uncertainty.
5. **The card** (`card.json`, decision 0055):
   - set A's levels are "run here", and reproducible with
     `python3 -m validation run kth_duct`;
   - set B's levels are volunteer levels;
   - the hooks are `prepare`/`run`/`collect`;
   - a dry run through `check` on set A's coarsest level.
6. `case.json` (V2; tags `rans:SSG` or `rans:LRR` for set A, `les` for
   set B, `section:rect`, `straight`), RESULTS.md, and the *Outcome*
   table for RESEARCH §7.16.
7. **Later aspect ratios** (5, 7, 10, 14.4): only if A and B at AR 1 and
   3 go well.  List them as follow-ups with their estimated cost.  Don't
   run them here.

**Accept.**
- The data fetched and its provenance recorded.
- Set A run and reported, with GCI.
- The LES timing measured and the card written, its requirements labelled.
- Proposed gates under *Questions for design*.
- `python3 -m validation run kth_duct` reproduces set A's coarsest level.
- No OpenFOAM in CI (decision 0055).
- Disk freed.

**Out of scope.**  The ducts' entrance development (the DNS are
periodic); heat transfer; the KIT Reynolds-number sweep beyond its AR 1
check.

## Agent notes

- **The data (2026-12-08).**  The FTP serves every file
  (`ftp://ftp.mech.kth.se/pub/rvinuesa/DuctData/AR_<AR>_<Re>/`, names
  `<q>_<AR>_<Re>.prof.txt`); the SharePoint link wasn't needed.  AR 1
  and 3 at Re_τ 180: 21 files, 33 MB.  `validation/kth_duct/fetch.py`
  downloads them to `data/` (git-ignored) and checks each against
  `dns_files.json` (size and SHA-256, committed).
  - **Format:** `%` comment lines (Re_b, Re_τ and Cf from the
    perimeter-mean wall stress; Re_b,c, Re_τ,c and Cf,c on the
    centreplane), then one quadrant, symmetrised over the four.
    `zcoord`: u_τ/U_b along the wall y = −1 (row 0), then z from −AR to
    0; at AR 1 a third row repeats it as y.  `ycoord` (AR > 1): y from
    −1 to 0.  `U`, `V`, `W` and the six stresses: one row per y (279),
    one column per z (279 at AR 1, 384 at AR 3), over U_b (U_b²).
    Interpolated onto a smooth mesh, not the spectral-element grid.
  - **Checks:** U integrates to U_b = 1.0000 at both; AR 1's u_τ row
    gives Cf 0.00867 (header 0.0087).  AR 3's u_τ row is half the
    header's (mean 0.0326 against √(Cf/2) = 0.064): the evaluation uses
    the header's integral values, not that row.  Secondary-flow peak
    |(V, W)|/U_b: 0.0195 at AR 1 (y, z = −0.94, −0.58), 0.0222 at AR 3.
- **The papers** (Vinuesa, Schlatter & Nagib 2018, PRF 3, 054606, the
  accepted manuscript, Table I and §II–III):
  - L_x = 25h for every duct, Nek5000, N = 11; periodic in x.
  - Re_b,c kept at about 2800 by adjusting Re_b: AR 1 Re_b 2500 (Re_τ
    165, Re_τ,c 178); AR 3 Re_b 2581 (164, 179).
  - Resolution (on u_τ,c): Δx⁺ 2.0–9.9, Δy⁺ and Δz⁺ 0.09–4.8.
  - Averaging: AR 1 7158 h/U_b (510 h/u_τ,c), AR 3 5664 (393).  The
    secondary flow's energy converges after about 3000 h/U_b at every
    AR (their Fig. 5); converged ⟨K⟩ in the core window 3.0e-5 (AR 1),
    4.5e-5 (AR 3), Table II.
- **Set A's model: no Reynolds-stress model in v2406 gives it as
  specified.**  Every run: AR 1, Re_b 2500, the H section 40 × 40 at
  k = 1 (wall cell y⁺ 0.4–0.6), 80 × 80 at k = 2, steady simpleFoam,
  cyclic ends with `meanVelocityForce`.  Details and the solver
  settings in `docs/integrations/openfoam.md` (EBRSM, 2026-12-08).

  | model, start, level | iterations | Cf vs DNS | U_c/U_b (DNS 1.315) | secondary peak (DNS 0.0195) |
  |---|---|---|---|---|
  | k-ω SST, k = 1 | 30 000 | +3.6 % | 1.33 | none |
  | SSG, k = 1 | 2 965, converged | +142 % | 1.34 | 0.0096 |
  | EBRSM, `setTurbulenceFields`, k = 1 | 10 948, converged | +43 % | 1.18 | 0.0213 |
  | EBRSM, uniform start, k = 1 | 30 000, not converged | +5.8 % | 1.74 | 0.0194 |
  | EBRSM, uniform start, k = 2 | 30 000, not converged | +32 % | 1.49 | 0.0099 |

  - **SSG and LRR** are ε models without near-wall terms, made for wall
    functions; on the task's y⁺ < 1 meshes SSG converges to 2.4 times
    the DNS's Cf.
  - **EBRSM** (v2406, Manceau's elliptic blending) is made for y⁺ < 1.
    Its plane-channel tutorial, unchanged, gives Re_τ 387 at the DNS's
    395, and 169 at 180 with only ν changed (Cf −12 %).  In the duct
    it diverged with the tutorial's relaxation; with U 0.5, k/ε/f 0.3,
    R 0.2 it runs, but its state depends on the start and the level,
    and from the uniform start neither level met the residuals in
    30 000 iterations (the gradient drifting 1e-5 per 50).
  - Not tried: SSG/LRR on wall-function meshes (at Re_τ 165 the first
    cell at y⁺ 30 is 0.18 h, a few cells across the half-height);
    pseudo-transient EBRSM (pimpleFoam to a steady state).
- **In place** (committed 2026-12-08):
  - `validation/kth_duct/fetch.py` and `dns_files.json`;
  - `mesh.py`: AR 1 and 3, the H section graded to y⁺ 0.8 at the DNS's
    u_τ, `refined(k)` keeping the bump, so the wall cell falls as 1/k
    (40 × 40 and 120 × 40 at k = 1); the O-H at AR 1 (20 ring cells,
    grading 0.89: `first_cell=` is for circles only);
  - `openfoam.py` (EBRSM, SSG/LRR and SST set-ups), `quantities.py`
    (Cf from the momentum balance; the DNS's quadrant compared, the
    cells mirrored across both symmetry planes so the bisectors lie
    inside), `problem.json`, the sketch;
  - `run_draft.py`: the driver, passing `driver.problems`; named so
    that the case tools don't take the folder for a finished case
    until `case.json` and the results exist.  Rename it to `run.py`
    then.
## Questions for design

**Q1 (2026-12-08, coding session): set A's model.**  The task asks for
SSG or LRR on wall-resolved meshes (y⁺ < 1), three levels, GCI on Cf and
the secondary-flow peak.  Measured (Agent notes): SSG on such a mesh
converges to Cf +142 %; EBRSM, the one v2406 model made for y⁺ < 1,
gives no unique converged state in the duct.  Options:
- (a) **Set A becomes SST only**, reported as the baseline with no
  secondary flow (+3.6 % Cf at k = 1), with GCI on Cf and U_c/U_b; the
  secondary flow is judged only by set B (the volunteer LES).
  Cheap and converges; set A then tests the mesh, not the corner cells.
- (b) **SSG or LRR with wall functions**, as OpenFOAM intends them: the
  first cell at y⁺ 30–50, so the H section has only a few cells across
  each half-height at Re_τ 165, and a refined series can't keep y⁺ in
  the log layer (the wall cell shrinks as 1/k).  GCI would mix mesh
  and wall-function error.
- (c) **EBRSM made to converge:** pseudo-transient (pimpleFoam with a
  large time step) or a continuation from SST's field, then three
  levels if the answer is unique.  Uncertain: a few hours of trials,
  and it may still depend on the start.
- (d) **Set A at a higher Re** (the DNS's Re_τ 360 at AR 1 and 3),
  where EBRSM's tutorial is closest (Re_τ 387 at 395).  Same
  convergence question as (c).

Recommendation: (a) now, so that the card (set B) can go ahead; (c) as
a bounded follow-up (say a day of trials), recorded whatever it gives.

**Answer (the design session, 2026-12-12; the user: "SST + a
LienCubicKE trial").  (a) now, and a bounded trial of a model not listed:
`LienCubicKE`, instead of (c).**
- **Why LienCubicKE.**  v2406 ships it (incompressible RAS, checked
  2026-12-12 in `opencfd/openfoam-default:2406`).  It is Lien, Chen &
  Leschziner's (1996) cubic, non-linear, low-Re k-ε:
  - its damping functions are for wall-resolved meshes, the task's
    y⁺ < 1;
  - its cubic stress-strain terms give the normal-stress anisotropy that
    drives the corner secondary flow, which a linear model (SST) can't.
  - So unlike SST it can test the corner cells, and unlike SSG it is
    made for this mesh.  `ShihQuadraticKE` is high-Re (wall functions),
    so it doesn't fit.
- **Set A, now: SST** on three levels, GCI on Cf and U_c/U_b, the
  secondary flow reported as none.  The card (set B) goes ahead on it.
  Tags `rans:kOmegaSST` (and `rans:LienCubicKE` if step 2 below
  succeeds).
- **The trial, bounded to about a day of runs** (AR 1, k = 1 first):
  1. from SST's converged field, steady simpleFoam, the settings
     recorded;
  2. if it converges at k = 1 and k = 2 from two different starts to
     the same state (Cf and the secondary peak within 1 %), run k = 3:
     GCI on Cf and the secondary-flow peak, reported beside SST.  That
     makes set A a test of the corner cells;
  3. otherwise, record what it gave (the table above gains rows) and
     stop.  The secondary flow is then judged by set B only.
  - Record its behaviour in `docs/integrations/openfoam.md` either way.
  - EBRSM's (c) and (d) are not pursued.
- **Reported, not gated,** whatever the model (step 2's rule, and
  decision 0073 rule 2 doesn't apply: there is no gate).
- **Then step 3 (set B),** and its proposed gates under *Questions for
  design*, as the task says.

## Outcome
