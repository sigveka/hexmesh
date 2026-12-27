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
| [Junction cells want a least-squares gradient](#junction-cells-want-a-least-squares-gradient) | lower order, or noisier fields, at tees, miters and wyes than in the straights |
| [Wyes don't fully refine](#wyes-dont-fully-refine) | low order at a wye's split |
| [potentialFoam in thin wall cells](#potentialfoam-in-thin-wall-cells) | `simpleFoam` blows up in its first steps |
| [A decomposed periodic precursor that never stops](#a-decomposed-periodic-precursor-that-never-stops) | a precursor on several processes runs to its last iteration |
| [The worst cells sit on irregular edges](#the-worst-cells-sit-on-irregular-edges) | a fitting's worst cell in the quality report, and no idea why it is there |
| [See a fitting's blocks before meshing](#see-a-fittings-blocks-before-meshing) | a junction warns of low predicted quality, and you can't see which block |
| [checkMesh fails a narrow wye](#checkmesh-fails-a-narrow-wye) | `checkMesh` says "highly skew faces" and "Failed 1 mesh checks" |

## Wall functions and refined(k)

- **You see:** a convergence study with wall functions that won't
  converge, or converges to the wrong friction.
- **Why:** `refined(k)` splits every cell, the wall cell too.  The
  first-cell y⁺ falls as 1/k, so each level runs a different near-wall
  model.

| k | 1 | 2 | 3 |
|---|---|---|---|
| y⁺ in the bend case | 23 | 11.6 | 7.8 |
| pipe friction against McKeon | +0.6 % | +6.1 % | +9.0 % |

- **What to do:** build each level yourself, with the same
  `first_cell=` and [`n_arc`](glossary.md#n_arc "Cells per quarter of the circumference, the same in every layer"), [`n_radial`](glossary.md#n_radial "Cells across one layer") and the axial counts × k.
- **Held that way,** the bend's y⁺ stayed at 23.2 and 23.3 and its
  friction within +0.8 % ([turbulent_bend](../../validation/turbulent_bend/RESULTS.md)).
  The tee's first level built so (Re 10⁵, the cell 50 viscous units
  high) reads y⁺ 23.5 and its friction +1.9 % ([junction_loss](../../validation/junction_loss/RESULTS.md)).
  Whether its loss coefficients then converge needs its level 2, which
  is open.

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

With Spalding's wall function and k-ω SST, the bend's precursor read
the pipe friction high whenever the first cell's centre sat at y⁺ 8–12:

| first-cell y⁺ | 7.8 | 11.6 | 12.0 | 23.2 |
|---|---|---|---|---|
| pipe friction, high by | 9.0 % | 6.1 % | 5.9 % | 0.55 % |

- **What to do:** size `first_cell=` so the centre is at y⁺ ≳ 20 (a
  cell about 50 viscous units high);
- or resolve the wall (y⁺ ≲ 1) with a low-Reynolds treatment
  ([turbulent_bend](../../validation/turbulent_bend/RESULTS.md)).

## A steady solver that stalls isn't proof of unsteady flow

- **You see:** `simpleFoam` never meets `residualControl`; its
  residuals sit on a plateau.  The quantity you want (here the bend's
  loss coefficient K) depends on the start and the relaxation
  (0.227–0.271).  SIMPLEC did the same.
- **How to tell:** run `pimpleFoam` time-accurately from the stalled
  state.  On the bend at 450 k cells it settled to a steady flow (K
  constant to 1e-6 over a flow-through), so the plateau was the
  solver's.
- **What to do:** keep `pimpleFoam` running to that steady state.  It
  cost about 5 h on 4 processes here, and much more on a finer mesh
  ([turbulent_bend](../../validation/turbulent_bend/RESULTS.md)).

## Different steady algorithms, different answers on a coarse mesh

On one 59 k-cell bend mesh, four algorithms each converged, to a 3 %
spread in K, with `ddtCorr` on (the default):

| Algorithm | K |
|---|---|
| `pimpleFoam`, time-accurate | 0.2201 |
| SIMPLE | 0.2223 |
| local time-stepping | 0.2257 |
| SIMPLEC | 0.2269 |

- `ddtCorr` isn't the cause: switching it off in `pimpleFoam` moved K
  by 3.4 % on its own, and widened the spread.
- **What to do:** in a convergence study, use one algorithm and one
  `ddtCorr` setting at every level.  Count the spread as a solver-side
  uncertainty.

## About order 1 next to sloped walls, in OpenFOAM

- **You see:** a convergence study at a tee, reducer, transition or
  miter shows order about 1, not 2.
- **Why:** OpenFOAM's `fixedValue` wall gradient has no non-orthogonal
  correction.  So it is first order next to a sloped or kinked wall, at
  any refinement.
- **On the same meshes,** code_saturne holds order 1.85–2.0 (tee:
  OpenFOAM 1.03, code_saturne 1.97).
- **What to do:** expect it; it isn't the mesh
  ([code_saturne's MMS](../../validation/exports/code_saturne/RESULTS.md)).

## Junction cells want a least-squares gradient

- **You see:** lower order, or noisier fields, at tees, miters and wyes
  than in the straights.
- **Why:** OpenFOAM's `Gauss linear` gradient isn't consistent on
  skewed cells.  Syrakos et al. found it "zeroth-order accurate on
  general unstructured meshes", and least squares second order
  (*Physics of Fluids* 29, 127103, 2017).  A fitting's cells are skewed
  where its grid lines kink or bend into a branch.
- **hexmesh's manufactured solutions** (`laplacianFoam`, order of the
  fitting's L2 error from k = 2 to 4,
  [the MMS results](../../validation/mms/RESULTS.md#the-design-answers-checks-2026-11-07)):

  | fitting | `Gauss linear` | `pointCellsLeastSquares` |
  |---|---|---|
  | straight | 1.60 | 1.83 |
  | miter | 1.14 | 1.67 |
  | tee with shells | 1.07 | 1.51 |
  | tee | 1.06 | 1.30 |
  | transition | 0.97 | 1.24 |
  | reducer | 0.95 | 0.97 |

- **What to do:** on junction-heavy meshes, set
  `gradSchemes { default pointCellsLeastSquares; }`, the scheme
  measured.  `leastSquares`, the cheaper variant over face neighbours,
  wasn't measured.
- **What it won't fix:** the reducer gains nothing, and the tee and
  transition stay below the straight.  Their remaining error is the
  wall gradient's next to a sloped wall
  ([About order 1 next to sloped walls](#about-order-1-next-to-sloped-walls-in-openfoam)),
  which no gradient scheme removes.  The wyes weren't measured with it:
  their split region doesn't refine
  ([Wyes don't fully refine](#wyes-dont-fully-refine)).

## Wyes don't fully refine

`refined(k)` caps a wye's `n_split`
(`refined`'s docstring), so the split region keeps its cells and a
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

## The worst cells sit on irregular edges

- **You see:** a fitting's worst cell in the quality report, and
  refining doesn't lift it.
- **Why:** it sits on an irregular edge.  Inside a mesh, four cells
  meet round a regular edge, and two on the boundary.  Where a
  fitting's block template puts three or five, the cells must bend to
  fit.  The template fixes those edges, not the geometry, so refining
  keeps them.
- **What to do:** see where they are, with `hexmesh irregular`, and
  judge the worst cell beside them.  To move them, use another fitting
  or other counts.

<picture><source media="(prefers-color-scheme: dark)" srcset="../gallery/img/irregular_lines_tee-dark.png"><img src="../gallery/img/irregular_lines_tee.png" alt="The example network's equal tee with the cells in front of the main's mid-plane cut away.  Blue tubes mark the lines where 3 cells meet round an edge: the O-H core's four corners, along the main and up the branch.  Two short orange tubes mark lines where 5 cells meet: edges of the junction cube.  A label marks the worst cell, scaled Jacobian 0.58, touching lines 1.5 and 1.7."></picture>

```console
$ hexmesh irregular example
```

The report lists each fitting's lines.  For each line it gives:
- its id;
- the cells round it, with the regular count in brackets;
- whether it lies inside or on the boundary;
- its edges, length and two ends;
- the worst cell next to it.

The first line under each fitting names its worst cell and the lines it
touches.  In the example's tee that is lines 1.5 and 1.7, one of the
two 5-cell lines.  Add `--json` for agents.

Edges of one cell on the
boundary, where a wall meets an open end, are corners, not irregular.
In Python, `irregular_lines(asm)` from `hexmesh.assembly.irregular`
gives the same report after `asm.mesh()`.  Neither is promised for 1.0.

## See a fitting's blocks before meshing

- **You see:** a junction warns of a low predicted scaled Jacobian, or
  you want to know why it is blocked as it is, before a meshing run.
- **Why:** hexmesh lays out every fitting's blocks before gmsh runs.
  The predicted quality is their corners'.
- **What to do:** write the blocks and open them in ParaView.  Colour
  by `min_sj`, each block's worst corner.  The check names the worst
  block; change a count or an angle and check again, in seconds.

```console
$ hexmesh check net.json --blocks blocks.vtk
```

<picture><source media="(prefers-color-scheme: dark)" srcset="../gallery/img/tee_blocks-dark.png"><img src="../gallery/img/tee_blocks.png" alt="The tee example's junction blocks before meshing, those in front of the main's mid-plane cut away, each shrunk a little so the blocks stand apart, coloured from red (worst corner scaled Jacobian 0) to blue (1).  The blocks along the main and up the branch are blue or green; at the saddle where the branch meets the main, yellow blocks.  A label marks the worst, the tee's block 15, at 0.32."></picture>

Each block is one cell with straight edges: its corners are exact, its
curved edges are not drawn.  A sweep shows one block per section patch
between its stations.  The cell data:
- `fitting`, `fitting_name`, `type`: the fitting, its index and type;
- `part`, `part_type`, `block`: for a fitting built of parts (a tee on
  a rectangular main, a transition to an H face), the part, then the
  block's index in it;
- `material`, `material_id`: the layer it is in;
- `counts`, `cells`: its cell counts along its three directions, and
  their product;
- `min_sj`: its worst corner's scaled Jacobian, as `validate()`
  predicts it.

gmsh doesn't run.  Add `--json` for the file and the worst block.  The
option is not promised for 1.0.

## checkMesh fails a narrow wye

- **You see:** OpenFOAM's `checkMesh` prints "highly skew faces" and
  "Failed 1 mesh checks" on a mesh with a wye.
- **What it measures:** how far a face's centre is from where the line
  between the two cell centres crosses it, over the face's size.  On a
  boundary face, the cell centre's offset along the face.  Past 4,
  `checkMesh` fails the mesh.
- **Why a wye:** its crotch pinches the wall cells, and their skewness
  grows as the angle narrows and as the mesh is refined.  The corner
  scaled Jacobian barely changes, so hexmesh's quality limits can't
  see it.
- **hexmesh warns:** `mesh()` measures `checkMesh`'s skewness on every
  face, and past 4 warns (`fitting_quality_warning`), naming the
  fitting.  `hexmesh build` gives the largest beside its quality line.
- **What to do:** a wider wye, or a lower `n_arc`.  Measured with a 1 mm
  wall and 3 mm of wrap on a 20 mm radius (`n_radial` 4); the largest
  skewness, on the crotch's wall:

  | wye | `n_arc` 8 | `n_arc` 12 | `n_arc` 16 |
  |---|---|---|---|
  | 40° | **4.37** | | |
  | 45° | 3.65 | **5.56** | **5.95** |
  | 60° | 2.43 | | **4.35** |
  | 90° | 1.36 | | 2.41 |

  Without the shells, 45° gives 2.43 at `n_arc` 8 and **4.55** at 16.
  Tees and bends stay below 2.5.  `checkMesh` failed the
  `junction_walls` example's bare 30° wye at `n_arc` 8 (4.53), so the
  example now uses 45° (3.27).

*Background:* [research notes §7.21](../RESEARCH.md#721-cell-quality-checkmesh-and-solution-error-surveyed-and-measured-2026-12-25-design-session) · [decision 0089](../decisions/0089-checkmesh-skewness-and-gradients.md)

---

**Next:** [Examples](examples.md) · [Back to the guide](../GUIDE.md)
