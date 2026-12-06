# 0068 — `write_openfoam_case` leaves the 1.0 promise: deprecated now, removed before 1.0

- **Status:** accepted (2026-12-06, the user: "Show the template",
  "Deprecate, drop from 1.0")
- **Date:** 2026-12-06
- **Tasks:** 0218 (answered), 0220
- **Relates to:** [0053](0053-api-hardening-before-freeze.md) (API changes
  before the freeze; its precedent for removing promised names),
  [0067](0067-docs-paths-to-first-use-and-diagrams.md) (*Your first
  simulation*)

## Context

Task 0218 step 1 (the coding session, 2026-12-05) tried
`hexmesh.io.write_openfoam_case` as the start of *Your first simulation*.
- **The elbow** (fluid only, `simpleFoam`, v2406 in Docker): it writes
  `controlDict`; schemes with `divSchemes default none` and no entries;
  a solution with no `p` and no `SIMPLE`; an always-written
  `regionProperties` and `system/fluid/`.  Nothing goes in `0/`, and
  there are no transport or turbulence files.  `simpleFoam` stops on
  `0/p`.
- **The insulated tee:** `chtMultiRegionFoam` stops on `constant/g`,
  with every region's fields and properties missing behind it.
- **What the function is:** a scaffold from before `Assembly` ("from a
  Network's regions").  It is in `docs/api-1.0.json` and `hexmesh.io`'s
  `__all__`, but not described in API.md.  Nothing in hexmesh calls it,
  and its only test checks line endings
  (`test_case_files_have_lf_line_endings_on_any_platform`).
- **What works:** 7 files, 52 lines (`controlDict`, `fvSchemes`,
  `fvSolution`, `transportProperties`, `turbulenceProperties`, `0/U`,
  `0/p`) on hexmesh's patch roles.  `checkMesh` says "Mesh OK" and
  `simpleFoam` converges in 95 iterations (2 s).

From 1.0, a promised name can't be removed or changed until 2.0 (README
*Stability*).  0.8 is the release candidate.

## Options

### The page
- **A. Show the template in full; no API change (chosen).**  The
  multi-region part links the heated-pipe validation case.
- **B. A new `write_simple_case(case, *, inlet_velocity, nu)`:** new
  API, which invites turbulence, CHT and other solvers next.
- **C. Fix `write_openfoam_case` in place:** its output and signature
  change.

### The function
- **D. Deprecate now, remove before 1.0 (chosen).**
- **E. Keep it promised, documented as a scaffold, until 2.0.**
- **F. Fix it before 1.0:** needs a design for its physical inputs.

## Decision (accepted: A and D)

1. ***Your first simulation* shows the case files** (the 7-file
   template) in full.  hexmesh writes the mesh and the patch roles; the
   reader owns the case.  The page doesn't mention `write_openfoam_case`.
2. **`write_openfoam_case` is deprecated now:**
   - calling it warns (`DeprecationWarning`), saying it writes a
     directory skeleton, not a runnable case, and pointing to *Your
     first simulation*;
   - it leaves `docs/api-1.0.json` and `hexmesh.io`'s `__all__` in the
     same change, so it is no longer promised;
   - the CHANGELOG notes this under the next release's *Deprecated*;
   - it is removed before 1.0, marked **Breaking**, as decision 0053
     removed names before the freeze ("no users yet, so no deprecation
     period is needed" holds the same way; the warning is a courtesy for
     the one release between).
3. **What it did that matters is kept:** LF line endings for files
   OpenFOAM reads (decision 0039).  The line-endings test moves to
   whatever hexmesh still writes for OpenFOAM (`roles.json` and the
   conversion's files), or is dropped, with the reason, if nothing
   writes text that OpenFOAM's shell reads.
4. **No case-writing API before 1.0.**  If one is wanted later, it is a
   decision of its own, with the physics inputs designed (option B's
   questions).

## Consequences

- **Task 0218** continues at once with option A (its *Questions for
  design* answered).  **Task 0220** does the deprecation and, before 1.0,
  the removal.
- `hexmesh.io` keeps `read_recipe` as its only promised name.
- **1.0:** one name fewer in the promise; the 1.0 checklist (decision
  0042) gains "`write_openfoam_case` removed".
- **Future expansions:** the simulation suite (0030) would bring its
  own case writing, designed then; the agent SDK (0019) doesn't use this
  function.  0018, 0021, 0035: none.

## Verified vs. assumed

- **Verified:**
  - 0218 step 1's runs (the coding session, 2026-12-05, v2406 in
    Docker; numbers in 0218's *Agent notes*);
  - the function's place in `docs/api-1.0.json` and `hexmesh.io.__all__`;
  - its only test (`tests/io_formats/test_openfoam_output.py`);
  - no caller in `hexmesh/`, `tests/` or `validation/` besides that test
    (grep, 2026-12-06).
- **Assumed:** that no outside user depends on it.  hexmesh isn't on
  PyPI, and decision 0053 recorded no users on 2026-11-16.
