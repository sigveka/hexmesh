# Results: Thermal mixing in a T-junction (Vattenfall)

**Status: in progress** (task 0120).  k1 is stored and compared with
G1–G3, *reported, k1; the gates are judged at k2*.  k2 (1.39 M cells)
waits on a volunteer run: [its card](../VOLUNTEERS.md).  At
k1 the wall temperature passes both temperature gates (mean T*: 19 of
21 stations; RMS T*: 18 of 18), and the mean velocity 1.6 D after the
tee misses G1 on both lines (75 % and 56 % of the points within the
band, against 80 %).  A k1 miss is reported; it doesn't make the case
`missed` (decision 0073 rule 1).

Run 2026-12-12/13: hexmesh f805074 + the task's uncommitted case code,
gmsh 4.12.1, OpenFOAM v2406 (`opencfd/openfoam-default:2406` in
Docker), `buoyantPimpleFoam` on 4 MPI processes, through `python3 -m
validation run vattenfall_tee --level k1 --store`.  30 s of flow, the
last 25 s averaged; 36 190 steps (mean Δt 8.3e-4 s at Courant 0.8),
1.34 s per step, 13.8 h of wall time.

References: the benchmark's specification [oecdnea_2009] (geometry, flow
rates, the measured inlet profiles) and its synthesis report
[smith_and_mahaffy_etal_2011] (the measured velocity and wall
temperature downstream, digitised from its figures: `data/README.md`).
The data are Vattenfall R&D's, cited with their permission.

## Levels

| Level | Cells | Wall-arc cell | Mean cell | min SJ | max non-orth. | Steps | Wall time (4 cores) |
|---|---|---|---|---|---|---|---|
| k1 | 288 432 | 9.2 mm | 5.8 mm | 0.386 | 57.3° | 36 190 | 13.8 h |
| k2 (volunteer) | 1 389 312 | 4.6 mm | 3.4 mm | 0.386 | 59.7° | ≈ 65 000 | ≈ 120 h (the card) |

k1 sits near Kuczaj & Komen's 6 mm mesh by cell count, k2 between their
4 and 3 mm meshes; they found 4 mm mesh-independent for the means
[kuczaj_and_komen_2008].  No order of convergence: k2 is the one judged
level (task 0120, design's answer to Q2).

## Gates (reported, k1; the gates are judged at k2)

Decision 0073 rule 2, the check per gate: each band is twice the
measurement's own plotted bar, and the reference spans many bars:

| Gate | Quantity | Pass | k1 | The reference resolves it |
|---|---|---|---|---|
| G1 | mean U at 1.6 D, horizontal | ≥ 80 % of the points within 2 × their bar | 75 % of 36: **miss** | the profile spans 8.5 median bars |
| G1 | mean U at 1.6 D, vertical | the same | 56 % of 34: **miss** | 32 bars |
| G2 | mean T* at the readable thermocouples | ≥ 80 % within 2 × the bar | 90 % of 21: pass | 20 bars |
| G3 | RMS T* where the measured RMS ≥ 5 × its bar | ≥ 80 % within a factor 2 | 100 % of 18: pass | each gated value is ≥ 5 bars |

Reported, not gated: U and W at 4.6 D, W at 1.6 D, RMS v at 1.6 D, and
RMS T* at 2 D, 180°.

## Findings

- **The wall temperature follows the measured mixing from 4 D on.**
  The two mean-T* misses are both at 2 D, where the hot jet first meets
  the wall: the top (0°) is cooler than measured (0.514 against 0.595)
  and the side (90°) warmer (0.185 against 0.109).  From 4 D on every
  station is within 2 × its bar.  The bottom (180°) stays cold to 4 D and
  approaches the mixed T* ≈ 0.4 by 20 D, as measured.
- **The RMS is high at the top.**  At 0°, ours is 1.4–1.6 times the
  measured RMS from 2 to 8 D, inside G3's factor 2 but always above.  At
  90°, 180° and 270° it is within 20 % at most stations.  At 2 D, 180°
  the measured RMS is 0.002 (± 0.004) and ours 0.032: not gated.
- **The velocity misses are at 1.6 D, not 4.6 D.**  Mean |ours −
  measured| is 0.09 Ubulk on the horizontal line and 0.12 on the
  vertical, but the largest differences are 0.48 and 0.78 Ubulk.  At
  4.6 D the profiles are within 2 × the bar at 100 % and 93 % of the
  points (reported).  So at 1.6 D a part of each profile is off by
  several bars while the rest agrees.  `results.json` keeps each line's
  summary, not its points, so where along the line isn't recorded; k2
  (4.6 mm cells) and a profile figure are task 0202's.
- **The time step held** at 8.2–8.5e-4 s through the developed mixing,
  as measured at the start; the k2 card's estimate assumed it.

<!-- graphs:start -->
## Graphs

<!-- Drawn from results.json by python3 -m validation.tools.plots; don't edit between the markers. -->

<picture><source media="(prefers-color-scheme: dark)" srcset="figure-dark.png"><img src="figure.png" width="100%" alt="Mean and RMS wall temperature T* along the pipe at the four thermocouple angles, ours against the measured."></picture>

Mean and RMS wall temperature T* along the pipe at the four thermocouple angles, ours against the measured.

<!-- graphs:end -->
