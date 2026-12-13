# 0075 — No run beyond the project's machine holds 1.0

- **Status:** accepted (2026-12-12, the user: "Exclude the heavy
  simulation runs from 1.0 (i do not have the hardware)")
- **Date:** 2026-12-12
- **Tasks:** 0186, 0187, 0188, 0199, 0200
- **Amends:** [0042](0042-road-to-1-0.md) (its notes of 2026-11-21 and
  2026-11-28); [0058](0058-diagnosis-ladder-and-user-hints.md) (rule 4,
  the tee's ladder before 1.0)
- **Follows:** [0074](0074-vattenfall-les-not-a-1-0-criterion.md) (the
  Vattenfall LES), which this generalises

## Context

1.0's remaining criteria include runs that don't fit the project's
machine (8 cores, runs on 4):

- **0186, the tee's fixed-wall level 2:** stopped here at 1.22 of the
  3.5 flow-throughs its stop rule needs, after 84.5 h; about 240 h here
  to the earliest stop.  The plan was a rerun "on other hardware".
- **0187, the tee's diagnosis ladder, steps 2–4** (decision 0058): run
  at 0186's mid level, so it waits on that rerun.
- Through those two: the tee's parts of **0199** (its flow picture),
  **0200** (its bundle) and **0188** (its hint), which wait on 0186 and
  0187.

The user doesn't have the hardware.  Decision 0074 already moved the
Vattenfall LES, the other run of this kind, out of 1.0.

The rest of 1.0's runs fit here: 0120's k1 (16 h, running), 0180 (SST on
three levels, a LienCubicKE trial bounded to about a day), 0189 (the
Nek check, which stops at about a day), 0079 (only records left).

## Options

### A. Wait for hardware
1.0 has no date.

### B. Runs beyond this machine leave 1.0 (chosen)
1.0's validation is what this machine can run.  What needs more is
offered or planned for 1.x, and the pages say so.

### C. Drop the tee's open questions altogether
The question 0186 asks (is 0162's order 1.9 a real mesh convergence?)
stays open and matters.  Dropping it would hide it.

## Decision

**B.**

1. **The rule.**  A run is a 1.0 criterion only if it fits the project's
   machine: about two days or less on 4 cores, and within its disk.
   Runs beyond that are 1.x work.  Where a case has a volunteer card,
   they are offered on it.  The gates aren't loosened, and no level is
   promoted to stand in for a missing one.
2. **Out of 1.0:**
   - **0186's level-2 rerun**;
   - **0187** (the tee's ladder steps 2–4; it runs at level 2);
   - **0168** (the tee's volunteer card), already after 0186;
   - **0202** (decision 0074).
   Their task files keep their steps.
3. **The tee at 1.0** stays as reported:
   - 0162's `missed` on ξ_PG (0.605 against 0.50), with its levels;
   - 0186's fixed-wall level 1, stored and reported;
   - one paragraph in its README and RESULTS.md: whether 0162's order
     1.9 is a mesh convergence or a change of wall layer (y⁺ fell as
     1/k) is open.  The fixed-wall level 2 and the diagnosis that answer
     it need more hardware than the project has, and come in 1.x.
4. **The tee's parts that stay in 1.0 use level 1**, which is cheap (its
   steady run takes minutes; its time-accurate run 6.1 h):
   - **0199's flow picture:** a steady fixed-wall level-1 run, sliced as
     0199's other pictures were (the run to scratch, the numbers checked
     against the stored ones, the run deleted);
   - **0200's tee bundle and `compare`:** on fixed-wall level 1;
   - **0188's hints:** finished without the tee's diagnosis, and a hint
     is added when 0187 lands.
5. **Decision 0058's ladder still applies to every case.**  Only the
   tee's steps 2–4 move.  Its rule 4 for 1.0 becomes:
   - the tee's step 1 reported at level 1, and open at level 2;
   - the bend reported (done);
   - the Nek export check (0189);
   - the hints (0188).

## Consequences

- **DESIGN.md:** none.
- **Decisions 0042 and 0058:** a note on each.
- **Tasks:**
  - 0186 and 0187: *Blocks* goes from 1.0 to none; status "1.x, needs
    more hardware than the project has";
  - 0199, 0200, 0188: their tee parts as in item 4;
  - the index and its roadmap updated.
- **What's left for 1.0:** 0120, 0079, 0180, 0189, 0188, 0199, 0200,
  0220 step 4, and the documentation tasks.
- **Harder:**
  - 1.0 ships with the tee's main open question unanswered, and says so;
  - a reader who wants the fixed-wall answer waits for 1.x or a
    volunteer.
- **Future expansions:** none is affected.  This is a release criterion:
  the vascular networks (0018), the agent SDK (0019), the flow
  restrictions (0021), the simulation suite (0030) and pipe-in-pipe
  (0035) are untouched.

## Verified vs. assumed

- **Checked:**
  - from 0186's task file: level 2's 84.5 h to 1.22 flow-throughs, about
    240 h to the earliest stop, level 1's 6.1 h time-accurate run and
    its stored steady and time-mean values;
  - 0187 runs at 0186's mid level;
  - from 0199's step 4: other cases' pictures were made by cheap runs to
    scratch;
  - 0058 rule 4's list.
- **Assumed:**
  - a steady fixed-wall level-1 run, sliced, takes minutes, as 0186's
    `fixed_div_a_q0.6_k1` did;
  - level 1's bundle reproduces its stored values;
  - 0180's set A fits two days here (its trial is bounded to about a
    day; the three SST levels haven't been timed).

## Note (2026-12-13): 0180 leaves the list

Decision [0076](0076-kth-duct-not-a-1-0-criterion.md) takes the KTH duct
(0180) out of 1.0.  What's left for 1.0 is now: 0079, 0189, 0188, 0199,
0200, 0220 step 4, and the documentation tasks (0120 is done).
