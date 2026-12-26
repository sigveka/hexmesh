# 0133 — Probe: two density changes meshed by gmsh (a +1-ring radial step, a ×2 nang slab), and a small nozzle

- **Status:** ready (after 1.0: not a 1.0 item, decision 0042; the user
  may release it earlier)
- **Decision:** [0003](../decisions/0003-drum-body-and-shell-nozzles.md) (proposed; note 2026-11-10), [0046](../decisions/0046-gmsh-meshes-hexmesh-corrects.md) (gmsh creates every element), [0018](../decisions/0018-future-vascular-networks.md) (prerequisite 5)
- **Depends on:** none in code.  Read RESEARCH §9.3–9.5 first.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  Decision 0003 can't choose between conformal transitions
(option A) and declared non-conformal breaks (option C) without numbers.
Two questions decide it: what quality an unsmoothed transition reaches
on hexmesh's structured O-H section, and whether gmsh can build one at a
practical cost.  A small nozzle on a vessel shell (decision 0003 case 3:
a tee with r/R 0.02–0.1) is the same size jump at one joint, so the same
numbers decide it too (added 2026-12-26, the user: "add the nozzle case
to 0133").  Like task 0117, this is a probe in a scratch module: no
library change, no API.

**Where.**  A probe script in the task's scratch area (not in
`hexmesh/`); results in this file and RESEARCH §9 (design session).

**Do.**
1. **Radial +1 ring.**  One straight slab, O-H section, `nang` 8, `nrad`
   4 at the inlet and 5 at the outlet: the new O-ring sheet enters at the
   outlet and ends inside the slab on the wall (a pillow / cleave,
   RESEARCH §9.5).  Built as ordinary transfinite blocks if the layout
   allows; otherwise say why.  Measure min SJ, min SICN and
   non-orthogonality against a plain `Straight` at `nrad` 4 and 5, for a
   slab of 1, 2 and 4 axial cells, and at `nrad` 8 → 9.
2. **Angular ×2.**  One slab from `nang` 8 to 16 using the parallel-sheet
   template (RESEARCH §9.3, `harris_and_benzley_etal_2004`), each
   transition cell a one-cell transfinite block, so gmsh creates every
   element (decision 0046).  Measure the same quality numbers, plus the
   OCC volume count, build time and memory, at `nang` 8 → 16 and
   16 → 32.  Run alone (CLAUDE.md, shared machine).
3. **Optional, if 1 or 2 fails:** the same slab as a declared
   non-conformal joint (two `Straight`s, `nang` 8 and 16, AMI in
   OpenFOAM v2406): `checkMesh` and a laminar Poiseuille flow, the
   pressure-drop error at the joint against a single-density run.  Note
   the disk used; delete the case after.
4. **A small nozzle** (decision 0003 case 3).  A main of the tank
   example's section (`applications.storage_tank`: 1.5 m bore, 10 mm
   steel, 100 mm insulation) with a radial branch of r/R 0.1 (a 150 mm
   bore) at 90°:
   - **conformal, today's `Tee`:** what `validate` predicts at r/R 0.1,
     0.2 and 0.3 and the main's `n_arc` 8, 16 and 24, and where it
     refuses (design measured 2026-12-26: refused up to r/R 0.21 at
     `n_arc` 24, warning to 0.55).  Mesh the smallest that builds and
     record its meshed min SJ, skewness and the cells around the
     nozzle's bore against the main's;
   - **with a density change:** if step 1 or 2 builds, whether a ×2
     slab on the branch (or on a patch of the main) brings r/R 0.1 into
     the tee's range, and at what cell cost;
   - **non-conformal** (required here, not optional): the nozzle pipe
     at its own density joined to the main's shell by a declared joint
     (AMI, OpenFOAM v2406), against a conformal reference at the
     smallest r/R that builds: `checkMesh`, and a laminar flow out
     through the nozzle, its flow and pressure-drop error at the joint.
     Note the disk used; delete the case after.
5. **Report** in *Outcome*: a table per variant (quality, build cost),
   and which of decision 0003's options the numbers favour, for density
   changes (case 4) and for small nozzles (case 3) separately.  No limits,
   no API: that's design's next step.

**Accept.**
- Steps 1–2 and 4 measured (or a stated reason a variant can't be
  built in gmsh); the scratch code kept with the task, not in the
  library.

**Out of scope.**  A fitting, API, schema; nozzles in a head (decision
0003 case 2, the axial one, is a separate, easier question); smoothing (DESIGN A2);
written elements (decision 0046 makes them opt-in only).

## Agent notes

## Questions for design

## Outcome
