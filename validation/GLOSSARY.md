# Validation glossary

The words the validation cases use, in plain terms.  Each case's sheet
links its terms here; hovering a term there shows the first sentence.

**Contents:** [Gate](#gate) · [Miss](#miss) · [V1–V4](#v1v4) ·
[Level](#level) · [refined(k)](#refinedk) ·
[Fixed-wall family](#fixed-wall-family) · [Observed order](#observed-order) ·
[Richardson extrapolation](#richardson-extrapolation) · [GCI](#gci) ·
[Oscillatory convergence](#oscillatory-convergence) · [y⁺](#y) ·
[Wall functions](#wall-functions) · [Bulk velocity](#bulk-velocity) ·
[Realised flow](#realised-flow) · [Precursor](#precursor) ·
[Flow-through](#flow-through) ·
[Steady plateau and time mean](#steady-plateau-and-time-mean) ·
[Samples](#samples) · [Stages](#stages) · [Export check](#export-check)

## Gate

A pass/fail limit on a result, written down before any run.  Every case
states its gates in its `case.json` (for example "the extrapolated
pressure drop within 0.1 % of the exact value").  A gate is fixed: if a
case doesn't meet it, the case is reported as a [miss](#miss); the mesh
or the gate isn't adjusted until it passes.  Changing a gate is a design
decision, recorded with its reason.

## Miss

A gate that a case doesn't meet.  A miss is a result, not a failure of
the project: it says where hexmesh's meshes, the solver setup or the
model fall short, and by how much.  It stays in the case's results with
the reason, if one is known.

## V1–V4

How strong a case's reference is, strongest first:

| | Reference | Example |
|---|---|---|
| V1 | an exact solution of the same equations | laminar pipe flow (Poiseuille) |
| V2 | a high-fidelity simulation (DNS) | turbulent pipe flow against a DNS |
| V3 | an experiment | a 90° bend against laser measurements |
| V4 | a correlation or a design standard | none yet; the bend's loss coefficient against Ito's correlation is reported beside its V3 gates |

A V1 case tests the mesh and the numerics alone.  At V3 and V4 the
turbulence model and the measurement's own uncertainty enter too, so a
gate there is wider.

## Level

One mesh of a case, from coarse to fine.  A case runs on several levels
so that we can see the answer settle as the cells get smaller.  Each
finer level has about 8 times the cells of the one before (twice the
cells along each direction, in three directions), and costs at least 8
times as much to run.

## refined(k)

The usual way to make level *k*: every cell count of level 1 multiplied
by *k* (cells around the pipe, across it and along it).  The cell size
shrinks as 1/k, the cell count grows as k³.  The structure of the mesh
stays the same, so the levels differ in resolution alone.

## Fixed-wall family

A set of levels in which the cell next to the wall keeps the same
thickness while the rest of the mesh is refined.  It is used with
[wall functions](#wall-functions), which need the first cell at a
similar [y⁺](#y) on every level: under refined(k) that cell would get
thinner with each level, and the wall model would change along with the
mesh.

## Observed order

How fast the error falls as the cells get smaller, measured from the
results themselves.  Order 2 means halving the cell size divides the
error by 4; order 1, by 2.  The schemes used here are nominally second
order, so an observed order near 2 says the levels are fine enough for
the error to behave as the theory says (the "asymptotic range").  It
needs three levels whose differences shrink steadily.

<picture><source media="(prefers-color-scheme: dark)" srcset="img/glossary-richardson-dark.png"><img src="img/glossary-richardson.png" alt="Three levels&#x27; values against cell size, the extrapolated value at zero
cell size and the GCI band around the finest level&#x27;s
value"></picture>

## Richardson extrapolation

An estimate of the answer an infinitely fine mesh would give, from three
levels: if the differences between levels shrink at a steady
[observed order](#observed-order), the remaining error of the finest
level can be estimated and taken off.  Gates are often on this
extrapolated value, because it says whether the mesh converges to the
right answer, not only whether one mesh is close.  It needs the three
levels to be [converging](#oscillatory-convergence).

## GCI

The grid convergence index: an error band on the finest level's answer,
from the same three levels as the
[Richardson extrapolation](#richardson-extrapolation) (Celik et al.
2008).  It is the estimated error with a safety factor of 1.25.  With
two levels, or levels that aren't converging, there is no GCI.

## Oscillatory convergence

The levels' answers go up, then down (or down, then up) as the mesh gets
finer, instead of settling from one side.  Then there is no
[observed order](#observed-order) and no extrapolation; what can be said
is that the answer lies within the range of the levels' values, and
that range is reported.  The other cases: *converging* (the differences
shrink with the same sign), *diverging* (they don't shrink), and *zero
difference* (two levels agree exactly).

<picture><source media="(prefers-color-scheme: dark)" srcset="img/glossary-oscillatory-dark.png"><img src="img/glossary-oscillatory.png" alt="A converging series settling from one side, and an oscillatory one
crossing back and forth"></picture>

## y⁺

The distance of the first cell's centre from the wall, measured in the
thickness of the thin layer next to the wall where viscosity dominates
(ν/u_τ, with u_τ the friction velocity).  y⁺ ≈ 1 resolves that layer;
y⁺ of 30 to a few hundred leaves it to a
[wall function](#wall-functions).

## Wall functions

A model of the flow between the wall and the first cell, used instead of
resolving it: from the velocity in the first cell, the log law gives the
wall shear stress.  It saves many cells in turbulent flow, but holds only
when the first cell sits at a suitable [y⁺](#y), which is why the
[fixed-wall family](#fixed-wall-family) exists.

## Bulk velocity

The flow rate divided by the pipe's cross-section area, written U_b (and
w_vol in the bend's measurements): the average speed of the flow.  The Reynolds number and the loss
coefficients are based on it.

## Realised flow

The flow rate a run actually carried, measured from its samples, as
against the one it was set up for.  A solver's inlet can deliver slightly
more or less than intended, so a result is compared with the reference at
the realised flow, and the realised Reynolds number is itself checked
against the intended one.

## Precursor

A short pipe with periodic ends on the same cross-section, run first to
give a turbulent case fully developed inflow: its velocity profile
becomes the inlet of the case itself.  Its friction factor is checked
against McKeon et al.'s correlation for smooth pipes, so the inflow is
known to be right before the case is judged.

## Flow-through

The time the flow takes to cross the case once at the
[bulk velocity](#bulk-velocity): its length over U_b.  Time-accurate runs
are measured in flow-throughs: how long they ran, when averaging
started, and over how much of a flow-through the stop rule looked.

## Steady plateau and time mean

Two ways to get one answer from a flow that may never be perfectly
still.  A *steady plateau*: the run's quantities stop changing (within a
stated band) over a stated time, and the final state is the answer.  A
*time mean*: the quantities are averaged over a window after the start-up
has washed out, and the average is the answer.  A case says which of the
two its gates take; when a run reaches a plateau, the two agree.

## Samples

The numbers a solver hands to the evaluation: values at named places
(planes, slabs of cells, the inlet's faces), in CSV files whose columns
`problem.json` names.  Everything after the samples is the same for every
solver, so another code's samples get the same evaluation and verdict as
ours ([how to run a case in your own solver](MAINTAINING.md#run-a-case-in-your-own-solver)).

## Stages

The six steps a case's level runs in: *mesh* (hexmesh builds it),
*setup* (the solver's case), *run* (the solver), *extract* (the
[samples](#samples)), *evaluate* (the level's quantities) and *plot*.
Only setup, run and extract are the solver's.

## Export check

A check that a mesh written in another format arrives intact and usable
in another code (code_saturne, SU2, FEniCSx): the right cells, the named
groups, and a simple flow that gives the expected answer there.  It tests
the export, not the other code's accuracy; its results are listed apart
from the validation cases.
