# 0263 — What gmsh 5's automatic sweeps mesh as hex, and what WHY.md says

- **Status:** done (design session, 2026-12-23)
- **Decision:** [0082](../decisions/0082-gmsh-5-before-1-0.md) (gmsh 5
  before 1.0); asked by the user, 2026-12-23 ("write the WHY.md
  research task and do the task").
- **Depends on:** —

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  gmsh 5.0.0 (2026-12-18) adds "automatic extruded meshes of
swept volumes and automatic transfinite constraints" and "extruded
meshes of pipes" (its changelog).  `docs/WHY.md` tells CFD engineers
what hexmesh does that other routes don't.  It says straight runs and
bends are easy to sweep, and that junctions and conformal CHT layers
are where other routes fail.  If plain gmsh 5 now meshes some of that
as all-hex by itself, WHY.md should say so, and say where hexmesh still
differs.

**Where.**  Scratch scripts only (this session's scratchpad), on the
gmsh 5.0.0 wheel; `docs/integrations/gmsh.md`; `docs/WHY.md`.

**Do.**
1. **Read the API:** `setExtrudedAutomatic` (new in 5.0),
   `setTransfiniteAutomatic` (in 4.x already), `occ.addPipe` with
   `numElements`.
2. **Try each on the cases WHY.md speaks of,** with the plain gmsh 5
   API and no hexmesh:
   - a straight pipe and a 90° bend (a pipe along a line and an arc);
   - the same bend with fluid, steel and insulation as fragmented
     regions;
   - an equal tee and a reducing tee (two cylinders fused or
     fragmented), with each tool applied to all volumes.
3. **Record per case:** the element types per volume, which volumes
   were swept, the cell count, min scaled Jacobian
   (`getElementQualities`, `minSJ`), whether shared faces are
   conformal (`removeDuplicateNodes` changes nothing), and how much the
   user had to set up by hand (the source surface's quad mesh, the
   O-grid if any).
4. **Compare with WHY.md's claims** and change the page where it is
   wrong or now incomplete.  Record the tool behaviour in
   `docs/integrations/gmsh.md`.

**Accept.**
- *Outcome* has step 3's table and the scripts' gist.
- WHY.md is right about plain gmsh 5, in what it says and what it
  leaves out.

**Out of scope.**  Using these features inside hexmesh (a separate
question, for design, if the results suggest one).

## Agent notes

- Done by the design session at the user's request; no hexmesh code
  changed.  Scripts in the session's scratchpad (deleted after); the
  table is in `docs/integrations/gmsh.md`, *gmsh 5.0.0's automatic
  sweeps*.
- A test run of the coding session's was going at the time; cell
  counts and quality don't depend on load, and no timings are
  reported.

## Questions for design

## Outcome

- **Pipes and bends:** `setExtrudedAutomatic` sweeps a cylinder and a
  bend (`addPipe` along line + arc + line) as hexes, with ~2 % prisms
  from the 4 triangles the quad algorithm leaves in the source.  gmsh
  min SJ 0.215, set by the unstructured quad cross-section.
- **Layers:** three fragmented layers sweep conformally on a straight,
  and on a bend built by `extrude` + `revolve` + `extrude` (9 volumes,
  16566 hex, 132 prism, min SJ 0.170).  `addPipe` of the fragmented
  profile fails (`Could not find extruded vertex`), whichever trihedron.
- **Tees:** fused, all tets and pyramids.  Cut into arms and a
  junction block, the arms sweep and the junction gets tets and
  pyramids; the reducing tee (r/R 0.5) has an inverted cell (min SJ
  −0.161).  `setTransfiniteAutomatic` refuses the tee; `Recombine3DAll`
  makes no hexes in the junction; all-hex subdivision gives 572248
  hexes with min SJ −3.97.
- **hexmesh on the same measure** (4.12.1 and 5.0.0 alike): bend 0.809,
  insulated pipe 0.813, equal tee 0.575, tee 0.566, all hex.
- **WHY.md:** the "straight runs and bends" point now says gmsh 5 does
  it automatically, layers included, with the quality difference; a
  new point under *Junctions* says gmsh 5's sweeps leave the junction
  to tets and pyramids.  hexmesh's case is unchanged: all-hex
  junctions and layers through them.
- **Follow-up:** none proposed.  Nothing here suggests using these
  tools inside hexmesh: they don't reach junctions, and hexmesh's own
  sweeps are already exact and structured.
