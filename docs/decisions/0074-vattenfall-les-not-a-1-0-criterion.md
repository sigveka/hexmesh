# 0074 — The Vattenfall LES does not hold 1.0

- **Status:** accepted (2026-12-12, the user: "I do not want it to block
  1.0")
- **Date:** 2026-12-12
- **Tasks:** 0202, 0120
- **Amends:** [0042](0042-road-to-1-0.md) (its note of 2026-11-28: "1.0
  waits on a volunteer's run"); [0059](0059-after-1-0-roadmap.md) (open
  item 1)
- **Relates to:** [0044](0044-volunteer-runs.md) (volunteer levels),
  [0073](0073-missed-before-volunteer-level-and-gate-references.md)
  (`missed` before the volunteer level)

## Context

Decision 0042's note of 2026-11-28 puts three new validation cases with
results before 1.0.  The Vattenfall T-junction has two stages:

- **stage (a), task 0120:** the case, meshes, data, the card, and k1 run
  here (about 16 h on 4 cores), stored as a level;
- **stage (b), task 0202:** the gated level, k2, an LES of about 120 h on
  4 cores, run by a volunteer or on the maintainer's own hardware.
  Task 0120's Q2 judges the gates G1–G3 at k2 only.

So 1.0's date hangs on a run nobody in the project controls.  The note
says so ("the one item here outside the project's control") but sets no
limit.  The other two cases (0079, 0180) run here.

Decision 0042 already has a precedent: its choice 2 ("the helical pipe
doesn't hold 1.0").  If the hardware isn't there, 1.0 ships with that
case marked in progress, and documented as such.

## Options

### A. Keep 0202 as a 1.0 criterion
The three cases all have gated results at 1.0.  But 1.0 waits for a
volunteer, perhaps for months, with every other criterion met.

### B. A deadline, then fall back
Wait until a fixed date, then ship without the LES.  This gives the same
result as C, only later, and the date would be a guess.

### C. 0202 leaves 1.0's criteria now (chosen)
1.0 ships with the Vattenfall case `in progress`.  Stage (a) is done and
k1 is stored and reported.  The card is offered, and the case says that
the gated level waits for its run.  0202 stays open and lands in 1.x
whenever someone runs it.

## Decision

**C**, following the helical pipe's precedent.

1. **Stage (a) stays a 1.0 criterion:** task 0120 finishes before 1.0.
   That means the case, data, meshes, k1 stored through the card's own
   path, and the card offered in `VOLUNTEERS.md` with its tag.
2. **Stage (b), task 0202, is not a 1.0 criterion.**  It stays `ready`
   and is done whenever a volunteer, or the maintainer's hardware, runs
   k2.  It is 1.x work.  It changes no API, so it's additive under 1.0's
   promise.
3. **At 1.0 the case is `in progress`.**  The case's README and
   RESULTS.md say this, in one place each:
   - k1 is stored and compared against G1–G3, labelled *reported, k1;
     the gates are judged at k2*;
   - k2 is the gated level, and waits on a volunteer run (link to the
     card).
   The gates aren't loosened, and k1 isn't promoted to the gated level.
4. **k1 can't make the case `missed`.**  Decision 0073's rule 1 asks for
   every stored level to miss with refinement moving away.  One level
   can't show a direction.  So a k1 miss is reported, and the case stays
   `in progress`.
5. **The scorecard and case sheet** (task 0199) show the case as in
   progress, like the other in-progress cases.  0202's step 4 replaces
   the sheet when k2 lands.

## Consequences

- **DESIGN.md:** none.
- **Decision 0042:** a note (2026-12-12): the Vattenfall LES is no longer
  a 1.0 criterion, and stage (a) still is.  1.0 no longer depends on
  anything outside the project's control except the hardware for the
  tee's rerun (0186), which is the maintainer's own.
- **Decision 0059:** a note under open item 1.
- **Task 0202:** *Blocks* goes from 1.0 to none.  Its status says 1.x.
  Its steps are unchanged.
- **Task 0120:** an acceptance line for item 3 (the README and RESULTS
  wording at `in progress`).  The tasks index roadmap drops 0202 from
  the before-1.0 list.
- **Harder:** 1.0's validation tables carry one case without a gated
  result.  Readers see that it is in progress and why.
- **Future expansions:** none is affected.  This is a release criterion,
  not a design rule: the vascular networks (0018), the agent SDK (0019),
  the flow restrictions (0021), the simulation suite (0030) and
  pipe-in-pipe (0035) are untouched.

## Verified vs. assumed

- **Checked:**
  - 0042's note and choice 2;
  - 0120's Q2 answer (gates at k2 only, k1 stored here);
  - 0073's rule 1;
  - the schema's statuses, which include `in progress`;
  - in-progress cases already in the suite (the turbulent bend, the
    Taylor bubble until 0079's steps).
- **Assumed:** k1 finishes and stores cleanly in 0120 (it hasn't run
  yet).  0199's sheet and scorecard handle an in-progress case with one
  stored level as they handle the others (not checked for a one-level
  case).
