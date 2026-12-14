# 0079 — Wall functions in `advise` after 1.0, with theme G: Spalding only, the wall cell held across levels, junctions warned

- **Status:** accepted (2026-12-14, the user: "yes, write 0080 and
  answer 0188"; numbered 0079, the next free decision number); its
  task is written after 1.0, with theme G's
- **Date:** 2026-12-14
- **Tasks:** none yet
- **Amends:** [0040](0040-user-agents-network-design-and-resolution.md)
  (settled item 1: `wall-function` no longer waits; it comes with theme G)
- **Relates to:** [0078](0078-after-1-0-flexibility-modularity-studies.md)
  (theme G), [0053](0053-api-hardening-before-freeze.md) (the freeze:
  additive only), [0075](0075-no-runs-beyond-this-machine-before-1-0.md)
  (the tee's level 2 in 1.x), [0058](0058-diagnosis-ladder-and-user-hints.md)
  (hints from validation)

## Context

Decision 0040 shipped `advise` with `wall-resolved` only: `"wall-function"`
is an error (`advice_wall_function_unsupported`) until a validated
turbulent case could calibrate it (task 0049).  The input already carries
the field, so accepting it later changes no interface.

Task 0188's step 5 asked for the evidence once 0050 and 0186 reported.
Its *Questions for design* (2026-12-14) gathers it:

| Case | Wall cell | y⁺ (first cell) | f against reference |
|---|---|---|---|
| Straight pipe, 0049 (Spalding) | fixed | 48 | −0.37 / −2.04 / −3.27 % at Re 19 000 / 37 700 / 10⁵ (McKeon) |
| Straight pipe, 0049 (`nutk`, `nutU`) | fixed | 46–48 | −5 to −7 % |
| Bend, 0050 | fixed at 1.95 mm | 23.2 / 23.3 | +0.55 / +0.77 % at k = 1, 2 |
| Bend, 0050 | split by `refined(k)` | 23 / 11.6 / 7.8 | +0.6 / +6.1 / +9.0 % |
| Tee, 0186 | fixed, level 1 | 23.5 | +1.91 %; level 2 is 1.x (0075) |

RESEARCH has 0049's table (§ turbulent pipe) and the bend's precursors.
Two findings shape the answer:
1. **Spalding's wall function holds friction to a few percent at y⁺
   ≈ 23–50** in a pipe and a bend; `nutk` and `nutU` read 5–7 % low.
2. **The wall cell must not be refined with the rest.**  `refined(k)`
   halves `first_cell`, which pushes the cell centre into the buffer
   layer (y⁺ 8–12), where f reads 6–9 % high.  A convergence study with
   wall functions has to hold `first_cell` and refine the rest.  That is
   a rule for studies, and theme G (0078) is where `hexmesh.study`
   learns to judge convergence.

What isn't known: whether a junction's loss coefficients converge with
the wall cell held.  The tee's level 2 would show it, and it needs more
than this machine (0075).

## Options

### A. Keep the refusal until the tee's level 2

Simplest; nothing changes.  But the pipe and the bend are settled, and
users with high-Re industrial networks, where y⁺ ≈ 1 is out of reach,
get no advice at all.

### B. Accept wall functions in a 1.x task on its own

The advisor change is small.  But on its own it advises a first cell
that the study runner then splits with `refined(k)`, which is the 0050
trap.

### C. Accept them with theme G

The advisor sizes the wall cell; theme G's study levels hold it.  Both
land together, so no path advises wall functions and then refines them
wrong.

## Decision

**C.**

1. **After 1.0, in theme G** (0078), in the same task as G's level
   builder or the one after it.  Not for 1.0: nothing in 1.0 depends on
   it.
2. **An additive input** (0053's freeze): `{"treatment":
   "wall-function", "y_plus": …}` sizes `first_cell` so the cell centre
   sits at the requested y⁺, through `first_cell_for_y_plus`.
   - **Default and validated range: y⁺ 25–50.**  25 is the default.
   - **Below 20: refused**, naming the buffer-layer finding (0050).
   - **Above 50: a warning**: 0040's nominal 30–100 is validated only
     to 48.
   - The error code `advice_wall_function_unsupported` goes; a
     y⁺-range code takes its place for the refusal.
3. **Spalding only.**  The advice names `nutUSpaldingWallFunction`
   and says why (`nutk` and `nutU` read 5–7 % low, 0049).
4. **Levels hold the wall cell.**  A study built from wall-function
   advice keeps `first_cell` fixed across levels and refines the rest;
   `refined(k)` on such a spec says so (0188's step 6 left this
   warning open for exactly this case).
5. **Junctions: a warning, not a refusal.**  Advice for a network with
   a tee, wye or lateral says that loss coefficients with wall functions
   aren't validated yet (the tee's level 2, 0186, 1.x).  The warning
   goes when 0186's level 2 reports, or stays with the result stated.

## Consequences

- **DESIGN.md:** none.
- **Decision 0040:** settled item 1 is amended by this record.
- **Task 0188:** its question answered (this record); no change to 0188.
- **Tasks:** one, written with theme G's after the 1.0 tag.  It needs:
  the advisor input and its range rules; the level rule in
  `hexmesh.study`; the junction warning; the GUIDE's *Wall functions
  and refined(k)* updated to point at the advisor; the agent skill and
  manifest; tests on the range edges and on a study that keeps
  `first_cell`.
- **Easier:** high-Re networks get sizing advice; the y⁺ lesson moves
  from prose into the tool.
- **Harder:** the advisor names one OpenFOAM wall function; a second
  solver adapter (0030) has to map it.
- **Future expansions:**
  - agent SDK (0019): one more accepted input and two structured codes;
    no schema break;
  - simulation suite (0030): the level rule belongs to G's study engine
    and serves it; the wall-function name is solver-specific, so it
    sits in the OpenFOAM adapter's vocabulary, not the mesh's;
  - vascular networks (0018): laminar, untouched;
  - flow restrictions (0021): an orifice's separated flow is outside
    any wall function's validity; the junction-style warning extends to
    restrictions when they come;
  - pipe-in-pipe (0035): each fluid layer's wall is sized the same way;
    untouched otherwise.

## Verified vs. assumed

- **Checked (2026-12-14):** `hexmesh/agent/_advise.py` refuses
  `wall-function` with `advice_wall_function_unsupported`;
  `first_cell_for_y_plus` exists there; RESEARCH's table for 0049
  (Spalding −0.37 / −2.04 / −3.27 %, `nutk` about −7 %, `nutU` −5 to
  −7 %, y⁺ 46–48).  The 0050 and 0186 figures are as task 0188 states
  them.
- **Assumed:** that the y⁺ in these tables is the first cell centre's
  (the task writing the code checks the convention); that 25–50 carries
  over to other geometries without a junction; that G's level builder
  can hold `first_cell` without a new spec field.
