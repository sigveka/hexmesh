# 0213 — One validation driver interface: the shared parts once, all 14 drivers ported

- **Status:** ready (after 0198; the tee's driver after 0186's level 2)
- **Decision:** [0062](../decisions/0062-maintainability-before-1-0.md) (item 5);
  [0060](../decisions/0060-validation-readable-and-solver-neutral.md) (the stages)
- **Depends on:** 0198 (the stage pipeline, proved on Poiseuille).
- **Blocks:** none.  Before 1.0.  0199 and 0200 gain from it; coordinate
  the order with them.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  14 drivers define `meshes`, `run_level`, `recheck`,
`write_case`, `results`, `table` and `analyse` by convention, with no
shared interface.  Task 0208's fix had to be made in seven of them, and
the tee repeated the bend's record-order bug.

**Do.**
1. **The interface:** a typed `Protocol` (or a small base class; say
   which and why) in `validation/tools`.
   - Its methods are 0198's stages: mesh, setup, run, extract, evaluate,
     plot.
   - It declares the case's levels and its gates.
   - A driver supplies only what is its own: geometry, boundary
     conditions, sampling, the quantity and its reference.
2. **The shared parts, once:**
   - the chunked transient run: resume, the record written before
     tidying, `housekeeping.tidy`;
   - level bookkeeping and the run state;
   - `recheck`;
   - result tables and `results.json`;
   - OpenFOAM version and Docker selection, which stays where 0203 put it.
3. **Port all 14 drivers,** one per commit, the cheapest first.
   - Port the tee (`junction_loss`) only after 0186's level 2 has
     finished and its results are stored.
   - A driver that can't fit without distortion is recorded with the
     reason, under *Questions for design*.
4. **Behaviour preserved,** checked after each port:
   - `python3 -m validation recheck <case>` gives the stored numbers;
   - the mesh fingerprints (format 2) of each level are unchanged;
   - the cheapest level of each case, where it runs in minutes, still
     runs to the same verdict.  No long reruns.
5. **Volunteers:**
   - `volunteer.py` and the cards use the interface;
   - contributions from older tags are still checked;
   - check that tagged clones aren't affected.  They run their own code.
6. **Report:** each driver's lines before and after, and the shared
   module's.  CONTRIBUTING's *Run a validation case*, and `validation/README`
   on how to add a case, are rewritten for the interface.  CHANGELOG.

**Accept.**
- All 14 drivers, or all but recorded exceptions, use the interface.
- `recheck` and the fingerprints are unchanged for every case.
- Adding a case is documented against the interface.

## Agent notes

## Questions for design

## Outcome
