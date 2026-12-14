# 0080 — The user guide before 1.0: a promise first, one way in, a way out when stuck, the first case to copy

- **Status:** accepted (2026-12-14, the user: "yes, write the decision
  and the docs task")
- **Date:** 2026-12-14
- **Tasks:** [0243](../tasks/0243-user-guide-before-1-0.md)
- **Amends:** [0067](0067-docs-paths-to-first-use-and-diagrams.md)
  (the guide's entry page) and
  [0070](0070-docs-visual-first-reader-grouping.md) (the README as a
  front page)
- **Relates to:** [0077](0077-reach-at-1-0.md) (reach at 1.0: the posts
  send newcomers to these pages), [0068](0068-write-openfoam-case-out-of-1-0.md)
  (no case writer), [0042](0042-road-to-1-0.md)

## Context

On 2026-12-14 the user asked the design session how enticing and how
easy to follow the user guide is for people.  The design session read
the README, `docs/GUIDE.md`, the four learning-path pages in full, and
skimmed the eleven other chapters (about 16 000 words).  It checked the
first pages' numbers against the code: the quick start's 6528 cells,
the first simulation's 4992, and the README tee's 13 164 are exact.

**What works, and stays:** a four-step path that ends with a converged
run; *Your first simulation* with every case file, the command, and
what a converged run prints; cell counts and quality you can check; the
annotated cross-section; *What to watch*, from validation, as
"you see / why / what to do"; honest limitations; the `hexmesh` start
screen.

**What gets in the way:**

| Finding | Where | Kind |
|---|---|---|
| The glossary's *interface* hover text defines the fittings' interface where the page means a material one (fluid against steel); the glossary has no material entry | `sections.md:67`, `solvers.md:78`, `first-simulation.md:240` | wrong |
| "0.8 is the release candidate" | README, *Stability* | stale |
| Five ways in on one screen: a diagram, a table that repeats it, the learning path, a chapter table, a 20-row "I want to…" table | `GUIDE.md` | choice before starting |
| The guide opens with a definition; the case for hexmesh is a three-row table at the end of *Your first network*, with an unsourced "5–10× fewer cells"; `WHY.md` isn't on the path | `GUIDE.md`, `first-network.md` | no promise |
| No word on where to ask when stuck (Discussions and the issue forms exist since 0237) | the guide | no way out |
| Seven case files typed by hand from the page | `first-simulation.md` | friction |
| The 1.5 GB OpenFOAM image unmentioned on the page that pulls it | `first-simulation.md` | surprise |
| No time per step; "Read it first" on page 3 of the path | `GUIDE.md`, `first-network.md` | small |
| Terms used without a word on them (`n_split`, "the 70°/80° tiers", R·tan(angle/2)); an ASCII sketch under the real figure | `limitations.md`, `sections.md` | density |

The 1.0 posts (0241) send first-time readers to exactly these pages.

## Options

### A. Fix only the wrong and stale lines

The two wrong lines are cheap.  The way in and the missing promise stay
as they are, for the readers the posts bring.

### B. The fixes, the way in, the promise, the copyable case, before 1.0

One docs task, after 0233.  No code, no new pages; the reference
chapters are touched only where a term is used without a word on it.

### C. B and a rewrite of the reference chapters

The reference chapters are correct; their density is the cost of
precision.  A rewrite before the tag risks errors for little gain.

## Decision

**B.**

1. **A promise first.**  The guide's opening, and the README's lines
   under the title, say in one or two sentences what hexmesh saves: a
   junction network with walls and insulation, meshed all-hex from a
   short script in seconds, where hand blocking takes hours per
   junction (`WHY.md`'s claim, with its evidence linked).  `WHY.md`
   goes on the learning path as an optional step 0.  The "5–10× fewer
   cells" row is sourced or goes.
2. **One way in.**  `GUIDE.md` keeps the learning path on top, each
   step with its time; then "I want to…"; then the chapters.  The
   diagram that repeats the "start with" table goes; the table stays
   once.  The README keeps its *Get started* table (0070).
3. **A way out when stuck.**  The guide's entry page and the end of
   each learning-path page name Discussions (Q&A) for questions and the
   issue forms for a network that won't mesh.
4. **The first case to copy.**  The seven files of *Your first
   simulation* also live as a folder in the repository, linked from the
   page (copy or download), and a test keeps folder and page identical.
   The page still shows each file: it teaches the case.  This is not
   0068's case writer: static files, one case, no API.
5. **Words that mean one thing.**  The glossary gets a *material
   interface* entry; pages that mean it link it.  A term in a reader
   page is either common CFD usage or linked to where it is explained.
6. **The try-it notebook (0239)** heads the learning path when it
   lands, as "no install".
7. **The reference chapters stay as they are,** beyond item 5 and the
   ASCII sketch going.

## Consequences

- **DESIGN.md:** none.
- **Task 0243:** the items above; before 1.0, so 0236 part B depends
  on it.  0239 places its badge; 0243 puts the notebook on the path if
  0239 is done first, or 0239's step 3 does.
- **Easier:** a newcomer from a post reads why, starts at once, can
  copy the first case, and knows where to ask.
- **Harder:** one more pair to keep in step (the case folder and the
  page), held by a test; the promise sentence must stay true as numbers
  change, so it cites `WHY.md` rather than repeating its figures.
- **Future expansions:** none affected.  Vascular networks (0018),
  flow restrictions (0021), the suite (0030) and pipe-in-pipe (0035)
  add chapters later under the same entry page; the agent SDK (0019)
  keeps its own front door (`hexmesh manifest`).

## Verified vs. assumed

- **Checked (2026-12-14, at 8036f32):** the three cell counts (pure
  Python, from the checkout); the hover texts at the three lines named;
  the glossary's 19 entries (no material interface); the README's
  "0.8" line; the `hexmesh` start screen; `WHY.md`'s blocking claim
  ("hours of manual blocking" per junction); no Discussions link in
  `docs/guide/` or `GUIDE.md`.
- **Assumed:** that readers from the posts follow the path rather than
  the gallery (no analytics); that the "5–10×" row has no measurement
  behind it in RESEARCH (to be checked by the task, which sources it or
  removes it).
