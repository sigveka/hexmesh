# Validation cases

Meshes from hexmesh solved with OpenFOAM and compared with a reference.  Each case is judged by grid convergence against gates set in advance.  Cases are grouped by their reference: V1 exact solutions (code verification), V2 high-fidelity simulations, V3 experiments, V4 correlations and standards.

Each case lives in `validation/<case>/`: `case.json` gives its category, references, tags, status and gates; `README.md` describes it; `RESULTS.md` holds the measurements; an optional `figure.png` is shown here.

## V1: exact solution (code verification)

### Heated multi-layer pipe with laminar flow (full CHT)

**Status:** ✅ accepted.  **Reference:** exact: fully developed $\mathrm{Nu} = 48/11$ (uniform flux), radial conduction through the shells.  **Last run:** 2026-10-31.

**Result:** Nu extrapolated +0.08 % from 48/11; shell ΔTs within 0.001 %

Tags: `laminar`, `flow`, `cht`, `section:circle`, `layers`, `straight`, `OpenFOAM v2406 (docker)`.

Gates: checkMesh: Mesh OK per region, every level; energy balance: within 0.1 % at every level; extrapolated $\mathrm{Nu}$: within 1 % of $48/11$; extrapolated solid $\Delta T$s: within 0.5 %.

<p><picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/heated_pipe/img/k1-dark.png"><img src="../../validation/heated_pipe/img/k1.png" width="68%" alt="Heated multi-layer pipe with laminar flow (full CHT), mesh at k1"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/heated_pipe/img/k1_section-dark.png"><img src="../../validation/heated_pipe/img/k1_section.png" width="29%" alt="Heated multi-layer pipe with laminar flow (full CHT), the mesh's cross-section at k1"></picture></p>

<picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/heated_pipe/figure-dark.png"><img src="../../validation/heated_pipe/figure.png" width="70%" alt="Heated multi-layer pipe with laminar flow (full CHT): the gated quantities against cell size, with the gate bands"></picture>

Case: `validation/heated_pipe/`: [the case](../../validation/heated_pipe/README.md), [its results](../../validation/heated_pipe/RESULTS.md), [its data (`case.json`)](../../validation/heated_pipe/case.json).

### Solid rod with uniform heat generation

**Status:** ✅ accepted.  **Reference:** exact: $T(r) = T_w + \dfrac{S_u\,(R^2 - r^2)}{4\,D_T}$.  **Last run:** 2026-11-02.

**Result:** centre ΔT extrapolated within 0.01 % (uniform and graded cells)

Tags: `conduction`, `section:circle`, `straight`, `OpenFOAM v1912 (native)`.

Gates: extrapolated centre excess $\Delta T_0$: within 0.1 % of exact.

<p><picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/heated_rod/img/uniform-1-dark.png"><img src="../../validation/heated_rod/img/uniform-1.png" width="68%" alt="Solid rod with uniform heat generation, mesh at uniform-1"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/heated_rod/img/uniform-1_section-dark.png"><img src="../../validation/heated_rod/img/uniform-1_section.png" width="29%" alt="Solid rod with uniform heat generation, the mesh's cross-section at uniform-1"></picture></p>

<picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/heated_rod/figure-dark.png"><img src="../../validation/heated_rod/figure.png" width="70%" alt="Solid rod with uniform heat generation: the gated quantities against cell size, with the gate bands"></picture>

Case: `validation/heated_rod/`: [the case](../../validation/heated_rod/README.md), [its results](../../validation/heated_rod/RESULTS.md), [its data (`case.json`)](../../validation/heated_rod/case.json).

### Conduction through a heated multi-layer cylinder

**Status:** ✅ accepted.  **Reference:** exact: piecewise radial conduction through rod, steel and insulation.  **Last run:** 2026-10-28.

**Result:** temperatures extrapolated within 0.001 %; second order in every region

Tags: `conduction`, `section:circle`, `layers`, `straight`, `OpenFOAM v1912 (native)`.

Gates: checkMesh: Mesh OK, every region, every level; energy balance through every interface and the outer wall: $\le 10^{-8}$ (relative; measured $5 \times 10^{-12}$ to $1.2 \times 10^{-9}$); extrapolated $T_0$, $T(r_1)$, $T(r_2)$: within 0.1 % of exact; L2 order per region: $2 \pm 0.2$.

<p><picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/layered_conduction/img/k1-dark.png"><img src="../../validation/layered_conduction/img/k1.png" width="68%" alt="Conduction through a heated multi-layer cylinder, mesh at k1"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/layered_conduction/img/k1_section-dark.png"><img src="../../validation/layered_conduction/img/k1_section.png" width="29%" alt="Conduction through a heated multi-layer cylinder, the mesh's cross-section at k1"></picture></p>

<picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/layered_conduction/figure-dark.png"><img src="../../validation/layered_conduction/figure.png" width="70%" alt="Conduction through a heated multi-layer cylinder: the gated quantities against cell size, with the gate bands"></picture>

Case: `validation/layered_conduction/`: [the case](../../validation/layered_conduction/README.md), [its results](../../validation/layered_conduction/RESULTS.md), [its data (`case.json`)](../../validation/layered_conduction/case.json).

### Manufactured solutions for conduction on every fitting

**Status:** ✅ accepted.  **Reference:** manufactured: $T_m = \sin(a x + 0.3)\,\sin(b y + 0.7)\,\sin(c z + 1.1)$, source $S = (a^2 + b^2 + c^2)\,T_m$.  **Last run:** 2026-11-23.

**Result:** L2 error falls on all 16 fittings; 5 converge at the straight's order, the rest reported

Tags: `conduction`, `section:circle`, `section:rect`, `layers`, `straight`, `bend`, `miter`, `spline`, `profiled-reducer`, `transition`, `tee`, `duct-tap`, `wye`, `stack-changes`, `projection`, `OpenFOAM v2406 (docker)`.

Gates: volume-weighted L2 error of T, every case: falls with refinement (orders reported, not gated).

<p><picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/mms/img/straight-dark.png"><img src="../../validation/mms/img/straight.png" width="68%" alt="Manufactured solutions for conduction on every fitting, mesh at straight"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/mms/img/straight_section-dark.png"><img src="../../validation/mms/img/straight_section.png" width="29%" alt="Manufactured solutions for conduction on every fitting, the mesh's cross-section at straight"></picture></p>

<picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/mms/figure-dark.png"><img src="../../validation/mms/figure.png" width="70%" alt="Manufactured solutions for conduction on every fitting: the gated quantities against cell size, with the gate bands"></picture>

Case: `validation/mms/`: [the case](../../validation/mms/README.md), [its results](../../validation/mms/RESULTS.md), [its data (`case.json`)](../../validation/mms/case.json).

### Laminar Hagen–Poiseuille pipe

**Status:** ✅ accepted.  **Reference:** exact: $u = 2\bar{U}\left(1 - r^2/R^2\right)$, $\Delta p = 32\,\mu \bar{U} L / D^2$.  **Last run:** 2026-10-26.

**Result:** Δp and u_max extrapolated within 0.05 % of Poiseuille at the realised flow (+0.049 %, −0.009 %)

Tags: `laminar`, `flow`, `section:circle`, `straight`, `OpenFOAM v1912 (native)`.

Gates: extrapolated $\Delta p$ and $u_\mathrm{max}$, against Poiseuille at the realised flow (decision 0063): within 0.1 %; fine-level |error|, at the realised flow: < 1 %; error over levels: decreases monotonically; $u_\mathrm{max}$ observed order: $\ge 1.5$.

<p><picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/poiseuille/img/coarse-dark.png"><img src="../../validation/poiseuille/img/coarse.png" width="68%" alt="Laminar Hagen–Poiseuille pipe, mesh at coarse"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/poiseuille/img/coarse_section-dark.png"><img src="../../validation/poiseuille/img/coarse_section.png" width="29%" alt="Laminar Hagen–Poiseuille pipe, the mesh's cross-section at coarse"></picture></p>

<picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/poiseuille/figure-dark.png"><img src="../../validation/poiseuille/figure.png" width="70%" alt="Laminar Hagen–Poiseuille pipe: the gated quantities against cell size, with the gate bands"></picture>

Case: `validation/poiseuille/`: [the case](../../validation/poiseuille/README.md), [its results](../../validation/poiseuille/RESULTS.md), [its data (`case.json`)](../../validation/poiseuille/case.json).

### Laminar flow in rectangular ducts (aspect ratios 1, 2, 4)

**Status:** ✅ accepted.  **Reference:** exact: Fourier series for fully developed flow in a rectangle; $f\,\mathrm{Re}$ checked against Shah & London (1978).  **Last run:** 2026-11-04.

**Result:** f·Re extrapolated within 0.011 % at aspect ratios 1, 2 and 4 (H section)

Tags: `laminar`, `flow`, `section:rect`, `straight`, `OpenFOAM v2406 (docker)`.

Gates: Cartesian control: extrapolated $f\,\mathrm{Re}$ and $u_c$, every aspect ratio: within 0.1 % of exact; Cartesian control: finest-level |error|: < 1 %; Cartesian control: observed order: $2 \pm 0.2$, status converging (else the setup is suspect); hexmesh H section (the accepted hexmesh result, task 0084): extrapolated $f\,\mathrm{Re}$ and $u_c$, every aspect ratio: within 0.1 % of exact; hexmesh H section: finest-level |error|: < 1 %; hexmesh H section: observed order: $2 \pm 0.2$, status converging; hexmesh O-H levels: reported against the control, not gated (decision 0015 amendment 2).

<p><picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/rect_duct/img/h_ar1_k1-dark.png"><img src="../../validation/rect_duct/img/h_ar1_k1.png" width="68%" alt="Laminar flow in rectangular ducts (aspect ratios 1, 2, 4), mesh at h_ar1_k1"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/rect_duct/img/h_ar1_k1_section-dark.png"><img src="../../validation/rect_duct/img/h_ar1_k1_section.png" width="29%" alt="Laminar flow in rectangular ducts (aspect ratios 1, 2, 4), the mesh's cross-section at h_ar1_k1"></picture></p>

<picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/rect_duct/figure-dark.png"><img src="../../validation/rect_duct/figure.png" width="70%" alt="Laminar flow in rectangular ducts (aspect ratios 1, 2, 4): the gated quantities against cell size, with the gate bands"></picture>

Case: `validation/rect_duct/`: [the case](../../validation/rect_duct/README.md), [its results](../../validation/rect_duct/RESULTS.md), [its data (`case.json`)](../../validation/rect_duct/case.json).

### Womersley flow (pulsatile laminar pipe flow)

**Status:** ✅ accepted.  **Reference:** exact: Womersley profile and pressure gradient, the inlet of Varghese et al. 2007 eq. 2.1 ($\alpha = 7.5$, $A = 0.667$, $\mathrm{Re} = 600$); inlet waveform and phases $t/T = 0.09 + k/6$ [Varghese et al. 2007] (secondary).  **Last run:** 2026-10-30.

**Result:** profile error at most 0.31 % of u_c at every phase

Tags: `laminar`, `transient`, `flow`, `section:circle`, `straight`, `OpenFOAM v2406 (docker)`.

Gates: max profile error, finest level, every phase: $\le 1$ % of $u_c$; extrapolated within 0.3 %; axial pressure gradient, finest level: amplitude within 1 %, phase within 2°; time-step study: time error below space error at the finest level (or the split reported); periodicity: phase values change < 0.1 % between periods; periods reported.

<p><picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/womersley/img/k1-dark.png"><img src="../../validation/womersley/img/k1.png" width="68%" alt="Womersley flow (pulsatile laminar pipe flow), mesh at k1"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/womersley/img/k1_section-dark.png"><img src="../../validation/womersley/img/k1_section.png" width="29%" alt="Womersley flow (pulsatile laminar pipe flow), the mesh's cross-section at k1"></picture></p>

<picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/womersley/figure-dark.png"><img src="../../validation/womersley/figure.png" width="70%" alt="Womersley flow (pulsatile laminar pipe flow): the gated quantities against cell size, with the gate bands"></picture>

Case: `validation/womersley/`: [the case](../../validation/womersley/README.md), [its results](../../validation/womersley/RESULTS.md), [its data (`case.json`)](../../validation/womersley/case.json).

## V2: high-fidelity simulation

### Smooth cosine constriction, Re = 500

**Status:** ✅ accepted.  **Reference:** DNS, Part 1: centreline velocity and reattachment (Purdue CFD Lab database) [Varghese et al. 2007].  **Last run:** 2026-11-27.

**Result:** reattachment 10.97 D vs the database's 11.03 D (−0.5 %)

Tags: `laminar`, `flow`, `section:circle`, `straight`, `profiled-reducer`, `OpenFOAM v2406 (docker)`.

Gates: reattachment, by $u(0.48\,D) = 0$ and by wall shear stress: within 5 % of the DNS's $11.03\,D$; centreline velocity, $x/D = -2 \ldots 15$: within 2 % of the DNS peak.

<picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/stenosis/img/flow_k2-dark.png"><img src="../../validation/stenosis/img/flow_k2.png" width="70%" alt="Smooth cosine constriction, Re = 500: the flow on a plane through the geometry, level k2"></picture>

*The flow on a plane through the geometry, level k2.*

<p><picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/stenosis/img/k2-dark.png"><img src="../../validation/stenosis/img/k2.png" width="68%" alt="Smooth cosine constriction, Re = 500, mesh at k2"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/stenosis/img/k2_section-dark.png"><img src="../../validation/stenosis/img/k2_section.png" width="29%" alt="Smooth cosine constriction, Re = 500, the mesh's cross-section at k2"></picture></p>

<picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/stenosis/figure-dark.png"><img src="../../validation/stenosis/figure.png" width="70%" alt="Smooth cosine constriction, Re = 500: the gated quantities against cell size, with the gate bands"></picture>

Case: `validation/stenosis/`: [the case](../../validation/stenosis/README.md), [its results](../../validation/stenosis/RESULTS.md), [its data (`case.json`)](../../validation/stenosis/case.json).

### Pulsatile flow through the cosine constriction (Varghese et al., Part 2)

**Status:** ✅ accepted.  **Reference:** DNS, Part 2: axial velocity profiles at six phases, x/D -2 ... 15 (Purdue CFD Lab database, Axi_puls) [Varghese et al. 2007].  **Last run:** 2026-10-31.

**Result:** throat peak at peak flow −1.3 % from the DNS; the five flow features of its §3.1 as in the DNS

Tags: `laminar`, `transient`, `flow`, `section:circle`, `straight`, `profiled-reducer`, `OpenFOAM v2406 (docker)`.

Gates: throat centreline velocity at peak flow (p2, $x = 0$): within 5 % of the DNS, and above $3.65\,u_c$; flow features of the paper's §3.1 (jet in acceleration, post-stenotic separation in late deceleration, upstream separation at $-1\,D$ and $-2\,D$, no permanent recirculation, laminar and axisymmetric): present, as in the DNS.

**Note:** Inlet: eq. 2.1 of the paper (Womersley), as stated.  The database's own x = -2D profiles differ from it by up to 0.145 u_c at the phases their flow rates give.  So the station-by-station profile RMS is reported, not gated.

<p><picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/stenosis_pulsatile/img/coarse-dark.png"><img src="../../validation/stenosis_pulsatile/img/coarse.png" width="68%" alt="Pulsatile flow through the cosine constriction (Varghese et al., Part 2), mesh at coarse"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/stenosis_pulsatile/img/coarse_section-dark.png"><img src="../../validation/stenosis_pulsatile/img/coarse_section.png" width="29%" alt="Pulsatile flow through the cosine constriction (Varghese et al., Part 2), the mesh's cross-section at coarse"></picture></p>

<picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/stenosis_pulsatile/figure-dark.png"><img src="../../validation/stenosis_pulsatile/figure.png" width="70%" alt="Pulsatile flow through the cosine constriction (Varghese et al., Part 2): the gated quantities against cell size, with the gate bands"></picture>

Case: `validation/stenosis_pulsatile/`: [the case](../../validation/stenosis_pulsatile/README.md), [its results](../../validation/stenosis_pulsatile/RESULTS.md), [its data (`case.json`)](../../validation/stenosis_pulsatile/case.json).

### Fully developed turbulent pipe flow, k-ω SST

**Status:** ✅ accepted.  **Reference:** El Khoury et al. 2013 (data on Zenodo, doi:10.5281/zenodo.7352880); McKeon et al. 2005 (secondary).  **Last run:** 2026-11-06.

**Result:** f within 2.5 % of McKeon et al. at three Re; within 3.3 % with wall functions

Tags: `rans:kOmegaSST`, `flow`, `section:circle`, `straight`, `OpenFOAM v2406 (docker)`.

Gates: friction factor $f$, wall-resolved, finest level (Re_b 19 000, 37 700, 10⁵): within 3 % of McKeon et al. eq. 3.5; friction factor $f$, Spalding wall functions (`nutUSpaldingWallFunction`), Re_b 19 000, 37 700, 10⁵: within 5 % of McKeon et al. eq. 3.5; mesh convergence of $f$ and $U_c/U_b$ (wall-resolved, Re_τ 550, k = 1, 2, 4): Richardson status converging; order, extrapolation and GCI reported; reported, not gated: $U_c/U_b$ against the DNS (3 % comparison, missed: k-ω SST's wake); u⁺(y⁺) against the DNS; the `nutkWallFunction` and `nutUWallFunction` variants: reported.

<p><picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/turbulent_pipe/img/lowre_550-dark.png"><img src="../../validation/turbulent_pipe/img/lowre_550.png" width="68%" alt="Fully developed turbulent pipe flow, k-ω SST, mesh at lowre_550"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/turbulent_pipe/img/lowre_550_section-dark.png"><img src="../../validation/turbulent_pipe/img/lowre_550_section.png" width="29%" alt="Fully developed turbulent pipe flow, k-ω SST, the mesh's cross-section at lowre_550"></picture></p>

<picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/turbulent_pipe/figure-dark.png"><img src="../../validation/turbulent_pipe/figure.png" width="70%" alt="Fully developed turbulent pipe flow, k-ω SST: the gated quantities against cell size, with the gate bands"></picture>

Case: `validation/turbulent_pipe/`: [the case](../../validation/turbulent_pipe/README.md), [its results](../../validation/turbulent_pipe/RESULTS.md), [its data (`case.json`)](../../validation/turbulent_pipe/case.json).

Planned:

| Task | Status |
|---|---|
| [0180: Validation (V2): turbulent rectangular ducts against the KTH DNS, with a volunteer card](../tasks/0180-validation-kth-duct-dns.md) | ready (1.x, decision [0076](../decisions/0076-kth-duct-not-a-1-0-criterion.md); 2026-12-12: Q1 answered: set A is SST, with a bounded LienCubicKE trial; then set B) |

## V3: experiment

### Laminar flow in a helical pipe (the SIET coil)

**Status:** ✅ accepted.  **Reference:** De Amicis et al. 2014 (the SIET coil; Ito (1959) as their eq. 2; Fig. 12 digitised in data/).  **Last run:** 2026-11-18.

**Result:** f within 0.6 % of Ito at n_arc 24 (Re 1800 to 3000), converging at order 1.8 to 1.9; GCI at most 1.4 %

Tags: `laminar`, `flow`, `section:circle`, `straight`, `spline`, `OpenFOAM v2406 (docker)`.

Gates: the spline's distance from the exact helix (32 points per turn): within 0.1 % of $d$; Darcy friction factor $f$, finest level, at Re 1800, 2400 and 3000: within 5 % of Ito (1959); mesh convergence of $f$ at each Re (n_arc 12, 16, 24): Richardson status converging; GCI reported; reported, not gated: the digitised measured points (Fig. 12); f per pair of consecutive turns: reported.

<picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/helical_pipe/img/flow_re1800_n8-dark.png"><img src="../../validation/helical_pipe/img/flow_re1800_n8.png" width="70%" alt="Laminar flow in a helical pipe (the SIET coil): the flow on a plane through the geometry, level re1800_n8"></picture>

*The flow on a plane through the geometry, level re1800_n8.*

<p><picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/helical_pipe/img/n12-dark.png"><img src="../../validation/helical_pipe/img/n12.png" width="68%" alt="Laminar flow in a helical pipe (the SIET coil), mesh at n12"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/helical_pipe/img/n12_section-dark.png"><img src="../../validation/helical_pipe/img/n12_section.png" width="29%" alt="Laminar flow in a helical pipe (the SIET coil), the mesh's cross-section at n12"></picture></p>

<picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/helical_pipe/figure-dark.png"><img src="../../validation/helical_pipe/figure.png" width="70%" alt="Laminar flow in a helical pipe (the SIET coil): the gated quantities against cell size, with the gate bands"></picture>

Case: `validation/helical_pipe/`: [the case](../../validation/helical_pipe/README.md), [its results](../../validation/helical_pipe/RESULTS.md), [its data (`case.json`)](../../validation/helical_pipe/case.json).

### Equal-diameter 90° tee: loss coefficients, k-ω SST

**Status:** ⚠️ missed.  **Reference:** Štigler et al. 2014.  **Last run:** 2026-11-28.

**Result:** ξ_MGb 0.459 against 0.437 measured (gate 0.025); ξ_PG 0.605 against 0.50 missed (gate 0.03), at every level; whether the gap is the model and set-up or the mesh is open: y+ fell with each level, and the finer levels with the wall cell held fixed are not yet run

Tags: `rans:kOmegaSST`, `flow`, `section:circle`, `straight`, `tee`, `OpenFOAM v2406 (docker)`.

Gates: geometry coefficients ξ_PG (eq. 15) and ξ_MGb (eq. 16) at γ = 90°, configurations Div a, Com a, Div c, Com c, q = 0.2, 0.4, 0.6, 0.8, 1.0 (40 values, 20 flow points), finest level, Re 10⁵ on the combined branch; each branch's pressure carried to the centre along the solution's own gradient (a line through the stations 10–18 D), as the paper's CFD does (§3); the developed McKeon gradient, the experiment's way, reported beside it: each value within u_measured + T of the measured point (reference/stigler_2014.csv), where T is the largest |CFD − measured| of the paper's own CFD over the five q: Div a ξ_PG 0.02, ξ_MGb 0.015; Com a ξ_PG 0.055, ξ_MGb 0.035; Div c ξ_PG 0.30, ξ_MGb 0.03; Com c ξ_PG 0.07, ξ_MGb 0.02. The case passes when every value passes; the pass count per curve is reported; mesh convergence of ξ_PG and ξ_MGb at q = 0.6, Div a and Com a (refined(k), three levels): Richardson status converging; order, extrapolation and GCI reported; Reynolds dependence at Div a, q = 0.6: Re 5 × 10⁴ and 2 × 10⁵: reported (the paper gives no Re; 10⁵ is the task's choice); reported, not gated: realizable k–ε with wall functions at one level (their model); the 45° points (no equal lateral in hexmesh); cells, wall time and peak memory per level (finest under about 6 GB): reported.

**Note:** At the finest level (k = 3) one quantity passes and one misses.  ξ_MGb passes: 0.459 against 0.437 measured, inside its gate of 0.025.  ξ_PG misses: 0.605 against 0.50, 0.105 off, against a gate of 0.03.  The pass is narrow: ξ_MGb's extrapolated value, 0.468, would be 0.006 outside its band, and it moves away from the measurement as the mesh is refined.  Only one of the gates' 20 flow points is stored, the dividing flow (Div a) at q = 0.6; the other splits and the combining flow are still to run.

<picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/junction_loss/img/flow_fixed_div_a_q0.6_k1-dark.png"><img src="../../validation/junction_loss/img/flow_fixed_div_a_q0.6_k1.png" width="70%" alt="Equal-diameter 90° tee: loss coefficients, k-ω SST: the flow on a plane through the geometry, level fixed_div_a_q0.6_k1"></picture>

*The flow on a plane through the geometry, level fixed_div_a_q0.6_k1.*

<p><picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/junction_loss/img/tee-dark.png"><img src="../../validation/junction_loss/img/tee.png" width="68%" alt="Equal-diameter 90° tee: loss coefficients, k-ω SST, mesh at tee"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/junction_loss/img/tee_section-dark.png"><img src="../../validation/junction_loss/img/tee_section.png" width="29%" alt="Equal-diameter 90° tee: loss coefficients, k-ω SST, the mesh's cross-section at tee"></picture></p>

<picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/junction_loss/figure-dark.png"><img src="../../validation/junction_loss/figure.png" width="70%" alt="Equal-diameter 90° tee: loss coefficients, k-ω SST: the gated quantities against cell size, with the gate bands"></picture>

Case: `validation/junction_loss/`: [the case](../../validation/junction_loss/README.md), [its results](../../validation/junction_loss/RESULTS.md), [its data (`case.json`)](../../validation/junction_loss/case.json).

### Laminar flow in a 90° square-duct bend, Re 790

**Status:** ✅ accepted.  **Reference:** Taylor et al. 1981 (NASA CR-3367, Table I).  **Last run:** 2026-11-06.

**Result:** peak velocity at the measured position at six stations; peak U/V_c converging (GCI ≤ 0.05 %)

Tags: `laminar`, `flow`, `section:rect`, `straight`, `bend`, `OpenFOAM v2406 (docker)`.

Gates: matched inlet (a plug 12.6 $D_h$ upstream, the length fitted to the X_H = −0.50 profile alone): peak $U/V_c$ on the symmetry plane at θ = 60° and 77.5°, k = 1, 2, 3: Richardson status converging; GCI reported; matched inlet, finest level: the peak's gapwise position on the symmetry plane at every station from X_H = −0.25 on (its outward shift through the bend): at the measured gapwise point; reported, not gated: X_H = −0.50 (the calibration station); $U/V_c$ RMS difference per station (5 % comparison, floor: the upstream mismatch); the rig inlet (plug at 7.5 $D_h$) as a sensitivity run: reported.

<picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/square_bend/img/flow_matched_k2-dark.png"><img src="../../validation/square_bend/img/flow_matched_k2.png" width="70%" alt="Laminar flow in a 90° square-duct bend, Re 790: the flow on a plane through the geometry, level matched_k2"></picture>

*The flow on a plane through the geometry, level matched_k2.*

<p><picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/square_bend/img/k1-dark.png"><img src="../../validation/square_bend/img/k1.png" width="68%" alt="Laminar flow in a 90° square-duct bend, Re 790, mesh at k1"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/square_bend/img/k1_section-dark.png"><img src="../../validation/square_bend/img/k1_section.png" width="29%" alt="Laminar flow in a 90° square-duct bend, Re 790, the mesh's cross-section at k1"></picture></p>

<picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/square_bend/figure-dark.png"><img src="../../validation/square_bend/figure.png" width="70%" alt="Laminar flow in a 90° square-duct bend, Re 790: the gated quantities against cell size, with the gate bands"></picture>

Case: `validation/square_bend/`: [the case](../../validation/square_bend/README.md), [its results](../../validation/square_bend/RESULTS.md), [its data (`case.json`)](../../validation/square_bend/case.json).

### Taylor bubble rising in stagnant liquid

**Status:** ⚠️ missed.  **Reference:** PIV and shadowgraphy in stagnant glycerol–water: U_B and the film thickness (Table 1) [Nogueira et al. 2006]; the conference version of the same measurements [Nogueira et al. 2004] (secondary); the Froude-number correlation for U_B, shown beside [Viana et al. 2003] (secondary).  **Last run:** 2026-12-11.

**Result:** film thickness within 3 % of the measured at k = 2; rise speed 8–10 % slow, beside Viana's correlation

Tags: `laminar`, `transient`, `vof`, `flow`, `multiphase`, `section:circle`, `straight`, `OpenFOAM v2406 (docker)`.

Gates: rise speed $U_B$, μ = 0.200 and 0.043 Pa s, at the finest level: within 5 % of the measured; film thickness $\delta$ in the developed film, the same cases: within 10 % of the measured; axisymmetry: the spread of the α = 0.5 radius around the tube: below one radial cell.

<picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/taylor_bubble/figure-dark.png"><img src="../../validation/taylor_bubble/figure.png" width="70%" alt="Taylor bubble rising in stagnant liquid: the gated quantities against cell size, with the gate bands"></picture>

Case: `validation/taylor_bubble/`: [the case](../../validation/taylor_bubble/README.md), [its results](../../validation/taylor_bubble/RESULTS.md), [its data (`case.json`)](../../validation/taylor_bubble/case.json).

### Turbulent flow in a 90° bend, k-ω SST, against the PTB LDA

**Status:** 🔄 in progress.  **Reference:** Straka et al. 2020 (LDA, PTB Berlin; the profiles as Ekat et al. 2023 Fig. 3 gives them); Ekat et al. 2023 (secondary).  **Last run:** 2026-11-21.

**Result:** two levels, time-accurate to steady: at 450 k cells within 0.060–0.096 U_b RMS of the LDA at six planes, peaks on the measured side; K 0.262 (Ito 0.263); level 3 left for volunteers

Tags: `rans:kOmegaSST`, `flow`, `section:circle`, `straight`, `bend`, `OpenFOAM v2406 (docker)`.

Gates: axial velocity $w/W_{vol}$ on the horizontal line through the axis, at the six LDA planes (2.43 to 30.82 D after the bend), finest level: RMS difference over the 19 LDA points of each plane within 0.10; the side of the peak of $w$ at each plane, finest level: the measured side (the outer wall); reported, not gated: the bend's loss coefficient K with GCI (k = 1, 2, 3); the peak $w$ at 2.43 D and 10.7 D with GCI; Ekat et al.'s own k-ω SST RMS per plane beside ours: reported.

**Note:** K is not mesh-converged yet: it rises from 0.220 at level 1 to 0.262 at level 2, so the match with Ito's 0.263 needs level 3 (open to volunteers) before it means anything; with two levels there is no GCI.  The gated levels are time-accurate runs carried to a steady plateau; the flow picture is a steady RANS run of the fixed-wall level 1, not a gated level.

<picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/turbulent_bend/img/flow_fixed_k1-dark.png"><img src="../../validation/turbulent_bend/img/flow_fixed_k1.png" width="70%" alt="Turbulent flow in a 90° bend, k-ω SST, against the PTB LDA: the flow on a plane through the geometry, level fixed_k1"></picture>

*The flow on a plane through the geometry, level fixed_k1.*

<picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/turbulent_bend/figure-dark.png"><img src="../../validation/turbulent_bend/figure.png" width="70%" alt="Turbulent flow in a 90° bend, k-ω SST, against the PTB LDA: the gated quantities against cell size, with the gate bands"></picture>

Case: `validation/turbulent_bend/`: [the case](../../validation/turbulent_bend/README.md), [its results](../../validation/turbulent_bend/RESULTS.md), [its data (`case.json`)](../../validation/turbulent_bend/case.json).

### Thermal mixing in a T-junction (Vattenfall)

**Status:** 🔄 in progress.  **Reference:** the benchmark specification: geometry, flow rates, the measured inlet profiles [OECD Nuclear Energy Agency 2009]; the measured PIV velocities and thermocouple temperatures downstream, digitised from its figures [Smith et al. 2011]; the mesh resolution, the set-up and the run length [Kuczaj and Komen 2008] (secondary).  **Last run:** 2026-12-13.

**Result:** k = 1 (0.29 M cells) run here and reported; the gates are judged at k = 2, a run open to volunteers and not yet done

Tags: `transient`, `les:WALE`, `flow`, `section:circle`, `straight`, `tee`, `OpenFOAM v2406 (docker)`.

Gates: G1: mean U at 1.6 D, horizontal and vertical lines, at k = 2: at least 80 % of the points on each line within 2 × their plotted bar; G2: mean T* at the readable thermocouples, at k = 2: at least 80 % within 2 × the plotted bar (±0.06; ±0.09 at 180°); G3: RMS T* where the measured RMS is at least 5 × its bar (18 of 19), at k = 2: at least 80 % within a factor 2 of the measured.

<picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/vattenfall_tee/figure-dark.png"><img src="../../validation/vattenfall_tee/figure.png" width="70%" alt="Thermal mixing in a T-junction (Vattenfall): the gated quantities against cell size, with the gate bands"></picture>

Case: `validation/vattenfall_tee/`: [the case](../../validation/vattenfall_tee/README.md), [its results](../../validation/vattenfall_tee/RESULTS.md), [its data (`case.json`)](../../validation/vattenfall_tee/case.json).

## V4: correlation or standard

_No cases yet._

## Export checks

Does a mesh arrive intact and usable in another code?  One consumer per export format, coarse to medium meshes, exact-answer problems only; each check passes or fails, with no V-category.  Each lives in `validation/exports/<consumer>/`.

| Check | Format | Consumer | Checks | Status |
|---|---|---|---|---|
| [code_saturne: the .unv export checked end to end](../../validation/exports/code_saturne/README.md) | `.unv` I-DEAS universal: datasets 2411, 2412, 2477 (Hex8) | code_saturne 9.2.0 | import: the preprocessor's cells and hexa8 equal cell_count(), every group by name with its size: the equal tee and each Poiseuille level (recheck); groups, cell types and counts on the written file (tests/io_formats/test_unv.py); exact: laminar Poiseuille at Re 100: dp/dx between 15 D and 25 D within 2 % of 32 nu U_b / D^2 at the finest level; order: the Δp error's order over k = 1, 2, 3 reported (Richardson) | ✅ passes |
| [FEniCSx: second-order export checked end to end](../../validation/exports/fenicsx/README.md) | `.msh` 4.1 (Hex8, Hex27) | FEniCSx (dolfinx) v0.11.0 | import: dolfinx's cell count equals cell_count() at every level (recheck); cell types and group names on the written file (tests/io_formats/test_export_formats.py); exact: the manufactured solution: relative L2 and H1 errors reported per level; no absolute tolerance, the order gate is on these errors; order: L2 order of Q2 on the Hex27 mesh, Dirichlet and Neumann, every pair of levels: >= 2.7 on straight, bend and tee | ✅ passes |
| [Nek5000: the second-order export checked end to end](../../validation/exports/nek/README.md) | `.msh` gmsh MSH 2.2 ASCII, read by Nek5000's gmsh2nek (Hex27) | Nek5000 v19.0 | import: gmsh2nek's hexahedra and Nek's elements equal cell_count(), all right-handed, the wall group by name and tag, every periodic face mapped, no vanishing Jacobian, at each mesh (recheck); groups, Hex27 and Quad9 on the written MSH 2.2 (tests/io_formats/test_export_formats.py); exact: the start-up of Poiseuille flow at t = 2: u_c and U_b within 0.1 % of the exact series at the finest Hex27 level; order: the errors against polynomial order N = 3 to 9 on two meshes reported (spectral, then the geometry's floor), and against the same meshes with straight edges | ✅ passes |
| [SU2: the .su2 export checked end to end](../../validation/exports/su2/README.md) | `.su2` SU2 native ASCII (NDIME 3, VTK cell types) (Hex8) | SU2 v8.6.0 | import: SU2's hexahedra equal cell_count(), every boundary group a marker by name, every volume element correctly oriented, at each level (recheck); markers, cell types and counts on the written file (tests/io_formats/test_export_formats.py); exact: laminar Poiseuille at Re 100: Δp between 15 D and 25 D, and u on the axis at 20 D, each within 2 % of Poiseuille at U_b at the finest level; order: the errors' order over k = 1, 2, 3 reported (Richardson) | ✅ passes |

### code_saturne: the .unv export checked end to end

**Status:** ✅ passes.  **Last run:** 2026-11-20.

**Result:** code_saturne 9.2.0 reads every cell and group of the .unv; laminar Poiseuille Δp converges at order 2.05 to +0.18 %

<p><picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/exports/code_saturne/img/pipe-dark.png"><img src="../../validation/exports/code_saturne/img/pipe.png" width="68%" alt="code_saturne: the .unv export checked end to end, mesh at pipe"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/exports/code_saturne/img/pipe_section-dark.png"><img src="../../validation/exports/code_saturne/img/pipe_section.png" width="29%" alt="code_saturne: the .unv export checked end to end, the mesh's cross-section at pipe"></picture></p>

<picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/exports/code_saturne/figure-dark.png"><img src="../../validation/exports/code_saturne/figure.png" width="70%" alt="code_saturne: the .unv export checked end to end: the gated quantities against cell size, with the gate bands"></picture>

Check: `validation/exports/code_saturne/`: [the case](../../validation/exports/code_saturne/README.md), [its results](../../validation/exports/code_saturne/RESULTS.md), [its data (`case.json`)](../../validation/exports/code_saturne/case.json).

### FEniCSx: second-order export checked end to end

**Status:** ✅ passes.  **Last run:** 2026-11-23.

**Result:** Q2 on Hex27 converges at L2 order 2.78–2.98 on the straight, bend and tee; on Hex8, with the exact wall's flux, 2.0–2.6

<p><picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/exports/fenicsx/img/tee-dark.png"><img src="../../validation/exports/fenicsx/img/tee.png" width="68%" alt="FEniCSx: second-order export checked end to end, mesh at tee"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/exports/fenicsx/img/tee_section-dark.png"><img src="../../validation/exports/fenicsx/img/tee_section.png" width="29%" alt="FEniCSx: second-order export checked end to end, the mesh's cross-section at tee"></picture></p>

<picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/exports/fenicsx/figure-dark.png"><img src="../../validation/exports/fenicsx/figure.png" width="70%" alt="FEniCSx: second-order export checked end to end: the gated quantities against cell size, with the gate bands"></picture>

Check: `validation/exports/fenicsx/`: [the case](../../validation/exports/fenicsx/README.md), [its results](../../validation/exports/fenicsx/RESULTS.md), [its data (`case.json`)](../../validation/exports/fenicsx/case.json).

### Nek5000: the second-order export checked end to end

**Status:** ✅ passes.  **Last run:** 2026-12-14.

**Result:** Nek5000 v19.0 reads every Hex27 element, boundary and periodic face through gmsh2nek; the start-up of Poiseuille converges spectrally in N to the geometry's error, order 4 in h with curved edges (u_c −3.3e-6)

<p><picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/exports/nek/img/pipe-dark.png"><img src="../../validation/exports/nek/img/pipe.png" width="68%" alt="Nek5000: the second-order export checked end to end, mesh at pipe"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/exports/nek/img/pipe_section-dark.png"><img src="../../validation/exports/nek/img/pipe_section.png" width="29%" alt="Nek5000: the second-order export checked end to end, the mesh's cross-section at pipe"></picture></p>

<picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/exports/nek/figure-dark.png"><img src="../../validation/exports/nek/figure.png" width="70%" alt="Nek5000: the second-order export checked end to end: the gated quantities against cell size, with the gate bands"></picture>

Check: `validation/exports/nek/`: [the case](../../validation/exports/nek/README.md), [its results](../../validation/exports/nek/RESULTS.md), [its data (`case.json`)](../../validation/exports/nek/case.json).

### SU2: the .su2 export checked end to end

**Status:** ✅ passes.  **Last run:** 2026-11-23.

**Result:** SU2 v8.6.0 reads every hexahedron and marker of the .su2; laminar Poiseuille Δp and u_max converge at order 2.02 to +0.26 %

<p><picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/exports/su2/img/pipe-dark.png"><img src="../../validation/exports/su2/img/pipe.png" width="68%" alt="SU2: the .su2 export checked end to end, mesh at pipe"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/exports/su2/img/pipe_section-dark.png"><img src="../../validation/exports/su2/img/pipe_section.png" width="29%" alt="SU2: the .su2 export checked end to end, the mesh's cross-section at pipe"></picture></p>

<picture><source media="(prefers-color-scheme: dark)" srcset="../../validation/exports/su2/figure-dark.png"><img src="../../validation/exports/su2/figure.png" width="70%" alt="SU2: the .su2 export checked end to end: the gated quantities against cell size, with the gate bands"></picture>

Check: `validation/exports/su2/`: [the case](../../validation/exports/su2/README.md), [its results](../../validation/exports/su2/RESULTS.md), [its data (`case.json`)](../../validation/exports/su2/case.json).

## Coverage

Which hexmesh features each case exercises. Marks: ✅ accepted, ⚠️ missed, 🔄 in progress, 📋 planned; planned cases are named by task.  Rows marked *(none)* have no validation case, existing or planned.

| Feature | Cases |
|---|---|
| `section:circle` | ✅ heated_pipe (V1) · ✅ heated_rod (V1) · ✅ helical_pipe (V3) · ⚠️ junction_loss (V3) · ✅ layered_conduction (V1) · ✅ mms (V1) · ✅ poiseuille (V1) · ✅ stenosis (V2) · ✅ stenosis_pulsatile (V2) · ⚠️ taylor_bubble (V3) · 🔄 turbulent_bend (V3) · ✅ turbulent_pipe (V2) · 🔄 vattenfall_tee (V3) · ✅ womersley (V1) |
| `section:rect` | ✅ mms (V1) · ✅ rect_duct (V1) · ✅ square_bend (V3) · 📋 task 0180 (V2) |
| `layers` | ✅ heated_pipe (V1) · ✅ layered_conduction (V1) · ✅ mms (V1) |
| `straight` | ✅ heated_pipe (V1) · ✅ heated_rod (V1) · ✅ helical_pipe (V3) · ⚠️ junction_loss (V3) · ✅ layered_conduction (V1) · ✅ mms (V1) · ✅ poiseuille (V1) · ✅ rect_duct (V1) · ✅ square_bend (V3) · ✅ stenosis (V2) · ✅ stenosis_pulsatile (V2) · ⚠️ taylor_bubble (V3) · 🔄 turbulent_bend (V3) · ✅ turbulent_pipe (V2) · 🔄 vattenfall_tee (V3) · ✅ womersley (V1) · 📋 task 0180 (V2) |
| `bend` | ✅ mms (V1) · ✅ square_bend (V3) · 🔄 turbulent_bend (V3) |
| `elbow` (none) | — |
| `miter` | ✅ mms (V1) |
| `spline` | ✅ helical_pipe (V3) · ✅ mms (V1) |
| `reducer` (none) | — |
| `profiled-reducer` | ✅ mms (V1) · ✅ stenosis (V2) · ✅ stenosis_pulsatile (V2) |
| `transition` | ✅ mms (V1) |
| `switch` (none) | — |
| `tee` | ⚠️ junction_loss (V3) · ✅ mms (V1) · 🔄 vattenfall_tee (V3) |
| `duct-tap` | ✅ mms (V1) |
| `wye` | ✅ mms (V1) |
| `closure` (none) | — |
| `stack-changes` | ✅ mms (V1) |
| `projection` | ✅ mms (V1) |

*Background:* [decision 0012](../decisions/0012-openfoam-validation-cases.md) (the cases) · [decision 0015](../decisions/0015-exact-straight-slabs-and-convergence-studies.md) (grid convergence) · [decision 0057](../decisions/0057-two-kinds-validation-and-export-checks.md) (export checks) · [decision 0050](../decisions/0050-documents-as-units.md) (this page).

---

Generated from each case's `case.json` and `results.json` on every build of the gallery (`python3 docs/gallery/build.py`, any mode); the newest run shown is from 2026-12-14.
