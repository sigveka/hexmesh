# From our validation: what to watch

What the validation cases taught about meshing for each kind of flow: the traps, and the settings that passed.

hexmesh's validation cases ([validation/](../../validation)) found these
traps.  Each one is something a user would meet too.

| Trap | You see |
|---|---|
| [Wall functions and refined(k)](#wall-functions-and-refinedk) | a wall-function convergence study won't converge, or its friction drifts |
| [Keep the wall cell out of the buffer layer](#keep-the-wall-cell-out-of-the-buffer-layer) | the friction reads high, with the first cell's centre at y⁺ 8–12 |
| [A steady solver that stalls isn't proof of unsteady flow](#a-steady-solver-that-stalls-isnt-proof-of-unsteady-flow) | `simpleFoam`'s residuals sit on a plateau |
| [Different steady algorithms, different answers on a coarse mesh](#different-steady-algorithms-different-answers-on-a-coarse-mesh) | a 3 % spread in a loss coefficient between algorithms |
| [About order 1 next to sloped walls, in OpenFOAM](#about-order-1-next-to-sloped-walls-in-openfoam) | order about 1, not 2, at a tee, reducer, transition or miter |
| [Wyes don't fully refine](#wyes-dont-fully-refine) | low order at a wye's split |
| [potentialFoam in thin wall cells](#potentialfoam-in-thin-wall-cells) | `simpleFoam` blows up in its first steps |
| [A decomposed periodic precursor that never stops](#a-decomposed-periodic-precursor-that-never-stops) | a precursor on several processes runs to its last iteration |

## Wall functions and refined(k)

*Symptom:* a convergence study
with wall functions that won't converge, or converges to the wrong
friction.  *Cause:* `refined(k)` splits every cell, the wall cell too,
so the first-cell y⁺ falls as 1/k and each level runs a different
near-wall model.  In the bend case y⁺ went 23, 11.6, 7.8 at k = 1, 2, 3,
and the pipe friction drifted from McKeon by +0.6 %, +6.1 %, +9.0 %.
*What to do:* build each level yourself with the same `first_cell=`,
and [`n_arc`](glossary.md#n_arc "Cells per quarter of the circumference, the same in every layer"), [`n_radial`](glossary.md#n_radial "Cells across one layer") and the axial counts × k.  Held that way, the
bend's y⁺ stayed at 23.2 and 23.3 and its friction within +0.8 %
([turbulent_bend](../../validation/turbulent_bend/RESULTS.md)).

```python
def level(k, first=1e-3):
    spec = PipeSpec(n_arc=8 * k).core("fluid", radius=0.05, n_radial=1 + 7 * k,
                                     first_cell=first)
    asm = Assembly(spec, direction=[1, 0, 0], up=[0, 0, 1])
    asm.add(Straight(1.0, n_layers=20 * k))
    return asm
```

The levels don't nest, so use the representative cell size
h = (V/N)^(1/3) for the GCI.

## Keep the wall cell out of the buffer layer

With Spalding's wall
function and k-ω SST, the bend's precursor read the pipe friction high
whenever the first cell's centre sat at y⁺ 8–12: +9.0 % at 7.8, +6.1 %
at 11.6, +5.9 % at 12.0, against +0.55 % at 23.2.  *What to do:* size
`first_cell=` so the centre is at y⁺ ≳ 20 (a cell about 50 viscous
units high), or resolve the wall (y⁺ ≲ 1) with a low-Reynolds
treatment ([turbulent_bend](../../validation/turbulent_bend/RESULTS.md)).

## A steady solver that stalls isn't proof of unsteady flow

*Symptom:* `simpleFoam` never meets `residualControl`; its residuals sit
on a plateau, and the quantity you want (here the bend's loss
coefficient K) depends on the start and the relaxation (0.227–0.271).
SIMPLEC did the same.  *How to tell:* run `pimpleFoam` time-accurately
from the stalled state.  On the bend at 450 k cells it settled to a
steady flow (K constant to 1e-6 over a flow-through), so the plateau
was the solver's.  *What to do:* keep `pimpleFoam` running to that
steady state; it cost about 5 h on 4 processes here, and much more on
a finer mesh ([turbulent_bend](../../validation/turbulent_bend/RESULTS.md)).

## Different steady algorithms, different answers on a coarse mesh

On one 59 k-cell bend mesh, four algorithms each converged, to K
0.2201 (`pimpleFoam`, time-accurate), 0.2223 (SIMPLE), 0.2257 (local
time-stepping) and 0.2269 (SIMPLEC): a 3 % spread, with ddtCorr on (the
default).  Switching pimpleFoam's `ddtCorr` off moved K by 3.4 % on its
own and widened the spread, so it isn't the cause.  *What to do:* in a
convergence study, use one algorithm and one `ddtCorr` setting at every
level, and count the spread as a solver-side uncertainty.

## About order 1 next to sloped walls, in OpenFOAM

*Symptom:* a
convergence study at a tee, reducer, transition or miter shows order
about 1, not 2.  *Cause:* OpenFOAM's `fixedValue` wall gradient has no
non-orthogonal correction, so it is first order next to a sloped or
kinked wall at any refinement.  On the same meshes, code_saturne holds
order 1.85–2.0 (tee: OpenFOAM 1.03, code_saturne 1.97).  *What to do:*
expect it; it isn't the mesh
([code_saturne's MMS](../../validation/exports/code_saturne/RESULTS.md)).

## Wyes don't fully refine

`refined(k)` caps a wye's `n_split`
(`refined`'s docstring), so the split [region](glossary.md#region "One material's cells as a mesh of its own, after splitMeshRegions") keeps its cells and a
study's order there stays low: 0.27–0.51 at k 2 → 4, in both codes
([mms](../../validation/mms/RESULTS.md)).

## potentialFoam in thin wall cells

*Symptom:* `simpleFoam` blows
up in its first steps.  *Cause:* on a fine bend mesh with thin wall cells,
`potentialFoam` gave velocities of 2.7 × 10⁴ m/s there.  *What to do:*
start from rest (U = 0 inside, the profile at the inlet), which worked.

## A decomposed periodic precursor that never stops

*Symptom:* a
fully developed pipe on several processes runs to its last iteration.
*Cause:* the cross-flow velocity components, zero on average, floored
their residuals at 2–5 × 10⁻⁷ on 4 processes, above a `residualControl`
of 10⁻⁷.  *What to do:* run the small precursor on one process (it
converged in 3245 steps), or leave Uy and Uz out of `residualControl`.

---

**Next:** [Examples](examples.md) · [Back to the guide](../GUIDE.md)
