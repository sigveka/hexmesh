# 0089 — Before 1.0: report `checkMesh`'s skewness, probe the wye's crotch wall, advise the least-squares gradient

- **Status:** accepted (2026-12-25, the user: "write the before-1.0
  ones as a decision and tasks")
- **Date:** 2026-12-25
- **Tasks:** [0275](../tasks/0275-checkmesh-skewness-report.md),
  [0276](../tasks/0276-wye-crotch-wall-probe.md),
  [0277](../tasks/0277-least-squares-gradient-advice.md)
- **Builds on:** RESEARCH §7.21 (measured 2026-12-25), §7.14 (manufactured
  solutions)
- **Relates to:** [0042](0042-road-to-1-0.md) (what 1.0 promises),
  [0043](0043-wye-layout-redesign.md) (wye layouts measured for
  non-orthogonality), [0028](0028-multi-layer-junctions.md) (multi-layer junctions; the
  wye's shell rule is task 0053's)

## Context

RESEARCH §7.21 found:

1. **`checkMesh`'s skewness covers boundary faces, and past 4 it prints
   "Failed 1 mesh checks".**  Its two definitions (interior and
   boundary faces) are reproduced in Python to `checkMesh`'s printed
   digits, in v1912 and v2406 (`docs/integrations/openfoam.md`).
2. **Wyes below 90° fail it at their crotch's outer wall as `n_arc`
   rises:**
   - 45°, shelled: 3.65 at `n_arc` 8, 5.56 at 12, 5.95 at 16;
   - 45°, bare: 4.55 at 16;
   - 60°, shelled: 4.35 at 16;
   - 90° passed at both densities.
   Shells make it worse, but bare wyes fail too, so the shell rule
   (`WYE_SHELL_TAN_FACTOR`) isn't the cause.  The exhaust header passes
   at its shipped density; `refined(2)` would fail.
3. **hexmesh's measures can't see it.**  The corner scaled Jacobian
   doesn't change with `n_arc` (0.133 at 45°), and per cell it has no
   relation to boundary skewness (rank correlation −0.22 to 0.15).  It
   does track non-orthogonality (0.76–0.92).
4. **Shape measures don't predict error, and the gradient scheme
   matters:** OpenFOAM's Gauss gradient loses its order on skewed
   cells, and least squares keeps it (Syrakos et al.).  Hexmesh's own
   manufactured solutions agree (§7.14):
   - the miter's order recovers with least squares (1.14 → 1.67);
   - the tee's improves (1.06 → 1.30, shelled; 1.07 → 1.51, bare).

A user who refines a wye, runs `checkMesh` and reads "Failed" will
blame hexmesh, and hexmesh's own report says nothing.

## Options

### A. Docs only
Explain it in *What to watch*.  The report still says nothing, and the
crotch isn't understood.

### B. Report, probe, advise (chosen)
- `hexmesh` computes `checkMesh`'s skewness from the meshed cells and
  warns before the user runs OpenFOAM.
- A probe finds why the crotch's wall cells degrade with `n_arc`, and
  measures fixes; a later decision adopts one.
- The guide advises the least-squares gradient on junction-heavy
  meshes, with hexmesh's own numbers.

### C. B, and change the wye now
Change the crotch layout before the probe says what works.  Guessing,
and a template change this close to 1.0 is a risk.

## Decision

Option B.

1. **The skewness report** (task 0275):
   - a function computing `checkMesh`'s skewness per face, interior and
     boundary, from hex coordinates.  It goes in `hexmesh.quality_hex`,
     beside `max_non_orthogonality`, outside the 1.0 promise;
   - `Assembly.mesh()` warns when the max passes 4, naming the fitting
     and whether the faces are interior or boundary, with a hint (for a
     wye: lower `n_arc` or a wider angle, RESEARCH §7.21);
   - `hexmesh check` shows it beside the existing quality line;
   - the threshold, 4, is OpenFOAM's, not a hexmesh limit: a named
     constant in `quality_hex` (`CHECKMESH_SKEWNESS_MAX`), stating where
     it comes from.
2. **No change to the 1.0 promise:** `docs/api-1.0.json` lists every
   code and every registered limit (`schema/x-limits`), and between
   0.9.0 and 1.0.0 it changes by fixes only (task 0236 step 6).  So the
   warning uses the existing code `fitting_quality_warning`, and no
   limit is registered.  After 1.0 a dedicated code and limit may be
   added (STABILITY: codes are only added).
3. **The probe** (task 0276): a private module, as `_wye_probe.py`; no
   change to `wye.py`.
   - Which crotch cells fail, and why their skewness grows with
     `n_arc`.
   - Candidate fixes, each measured at `n_arc` 8, 12 and 16:
     - the crotch's wall-node spacing;
     - `n_split`;
     - the crotch corner placement (`_W_OFFSET`, `_BULGE`, `_KINK`);
     - task 0271's corner optimisation, if it is done by then.
   - A recommendation.  Changing the template needs a decision.
4. **The advice** (task 0277): a *What to watch* entry with §7.14's
   numbers and Syrakos's result, and the scheme line to use.  The
   validation cases keep their schemes: their published results stay
   as they are.

## Consequences

- Tasks 0275, 0276 and 0277, before 1.0; 0236 part B waits for them.
- The exhaust header's docstring and gallery entry keep their claim
  ("Mesh OK" at the shipped density).  Task 0275's warning makes the
  limit visible when a user refines it.
- The 1.0 posts (task 0241) must not claim `checkMesh` passes at any
  density for wyes below 90°.
- No DESIGN.md change.
- **Future expansions:**
  - Decision 0018 (vascular): bifurcations are wyes, so the probe's
    result matters there most.
  - Decision 0019 (agent SDK): the warning is structured (fitting,
    value, face kind), so an agent can act on it.
  - Decision 0030 (simulation suite): the study runner can record max
    skewness per variant beside min SJ.
  - Decisions 0021 and 0035: none.

## Verified vs. assumed

- **Measured (RESEARCH §7.21, 2026-12-25):** the table of wyes, tees
  and a bend; the reproduction against `checkMesh` v1912 and v2406;
  the rank correlations.
- **Read:** the abstracts or conclusions of Diskin and Thomas, Syrakos
  et al. and Cortellessa et al.
- **Assumed:** that boundary skewness at the crotch costs little
  accuracy (OpenFOAM's wall gradient uses the normal component only).
  This is reasoning, not measured.  Also assumed: that the crotch's
  growth with `n_arc` comes from the wall cells thinning relative to
  their faces; the probe checks it.
