# 0076 — The KTH duct does not hold 1.0

- **Status:** accepted (2026-12-13, the user: "180 can be moved to after
  1.0")
- **Date:** 2026-12-13
- **Tasks:** 0180
- **Amends:** [0042](0042-road-to-1-0.md) (its note of 2026-11-28: three
  new validation cases before 1.0);
  [0075](0075-no-runs-beyond-this-machine-before-1-0.md) (its list of
  what's left for 1.0); [0059](0059-after-1-0-roadmap.md) (theme E,
  validation depth)
- **Relates to:** [0074](0074-vattenfall-les-not-a-1-0-criterion.md)
  (the Vattenfall LES out of 1.0)

## Context

Decision 0042's note of 2026-11-28 puts three new validation cases with
results before 1.0: the Taylor bubble (0079), the KTH duct (0180) and
the Vattenfall T-junction (0120, stage (a)).  On 2026-12-13:

- 0120 is done (k1 stored, the card on the tag `volunteer-5`);
- 0079 has a few steps left (decision 0073: record `missed` on U_B);
- 0180 hasn't run.  Its set A alone is three k-ω SST levels with a GCI,
  plus a bounded trial of LienCubicKE (about a day), then set B.  It's
  the largest piece of 1.0's remaining work, measured in days of runs on
  the project's one machine.

0180's task header already said "not a 1.0 criterion", but 0042's note
and 0075's list still counted it.  This record settles which is right.

## Options

### A. Keep 0180 before 1.0
Three new cases at 1.0, as the 2026-11-28 note asked.  1.0 waits on
several days of runs, which compete for the machine with every other
1.0 task.

### B. Set A only before 1.0
SST on three levels before 1.0; the trial and set B after.  Shorter,
but still days of runs, and the case would ship half-judged.

### C. 0180 leaves 1.0's criteria (chosen)
1.0 ships with two new cases (0079, 0120).  The KTH duct stays
`planned` in the validation table and lands in 1.x.

## Decision

**C.**

1. **Task 0180 is not a 1.0 criterion.**  It stays `ready`, with its
   steps and Q1's answer unchanged, and is done in 1.x.  It adds a case
   and changes no API, so it's additive under 1.0's promise.
2. **At 1.0 the KTH duct is `planned`**, as the README's table shows it
   today.  No result is claimed.  The committed draft
   (`validation/kth_duct/`, without `case.json`) stays.  It isn't a
   registered case, so no sheet, card or scorecard row is generated.
3. **1.0's new validation cases are 0079 and 0120 (stage (a)).**

## Consequences

- **DESIGN.md:** none.
- **Decision 0042:** a note (2026-12-13): 0180 is no longer a 1.0
  criterion.
- **Decision 0075:** a note (2026-12-13): 0180 leaves its "what's left
  for 1.0" list.
- **Decision 0059:** a note under theme E.
- **Task 0180:** its status says 1.x (decision 0076).  The tasks index
  roadmap moves it from the before-1.0 list to after 1.0.
- **Easier:** 1.0 no longer waits on days of runs on this machine.  Its
  remaining runs are 0079's and the tee's level-1 runs for 0199 and
  0200, which take hours.
- **Harder:** one case fewer at 1.0 than the user asked for on
  2026-11-27, and no rectangular-duct turbulence case.  Rectangular
  sections are validated by the laminar duct (`rect_duct`) and the
  square-duct bend (`square_bend`).
- **Future expansions:** none is affected.  This is a release criterion,
  not a design rule: the vascular networks (0018), the agent SDK (0019),
  the flow restrictions (0021), the simulation suite (0030) and
  pipe-in-pipe (0035) are untouched.

## Verified vs. assumed

- **Checked:**
  - 0042's note of 2026-11-28, and 0075's list;
  - 0180's header ("Blocks: none.  Not a 1.0 criterion");
  - the README's table, which shows the KTH duct as 📋 planned;
  - `validation/kth_duct/` has no `case.json`;
  - `rect_duct` and `square_bend` exist and are accepted cases.
- **Assumed:** none.
