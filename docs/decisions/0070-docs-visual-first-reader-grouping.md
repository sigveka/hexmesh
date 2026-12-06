# 0070 — User docs: figures, lists and tables before prose; the site grouped by reader; a *Concepts* page

- **Status:** accepted (2026-12-06, the user: "we should favor using
  figures and illustrations over dense text.  Humans do better with
  visual explanations, lists and tables than reading large paragraphs",
  after the design session's assessment of `docs/`)
- **Date:** 2026-12-06
- **Tasks:** 0225
- **Amends:** [0067](0067-docs-paths-to-first-use-and-diagrams.md)
  (point 6: a diagram's surrounding text); the learning path in
  `docs/GUIDE.md`
- **Relates to:** [0049](0049-docs-site-from-markdown.md),
  [0065](0065-docs-site-visual-profile.md)

## Context

The design session read the user-facing docs (README, `docs/GUIDE.md`,
`docs/guide/`, the gallery, `docs/WHY.md`) and the site's sidebar
(`docs/site.py`), 2026-12-06.  The content is good; the order and the
form get in the way:

| Finding | Where |
|---|---|
| The sidebar mixes three audiences: *Decisions* (70 pages) and *Tasks* (226) beside *Guide chapters* | `docs/site.py` `TOP`, `GROUPS` |
| No one page gives the model behind hexmesh (a section, fittings joined at interfaces, fills) | spread over `WHY.md`, *Your first network*, `DESIGN.md` |
| *Your first simulation* is step 6, after three reference chapters | `GUIDE.md` learning path |
| GUIDE lists the chapters three times, and ends with a 20-row *Moved sections* table | `GUIDE.md` |
| User pages cite decisions and tasks mid-sentence | e.g. *Your first network*'s accuracy list |
| The README is 598 lines; *Install* starts at line 338 | `README.md` (0217 adds *Get started*) |
| Long paragraphs where a list, a table or a picture would do | throughout |

Tasks 0217 (paths, install, glossary) and 0219 (diagrams) fix part of
this.  This decision adds the rest, and a rule for the form.

## Decision

1. **Visual first, in user-facing pages.**  Applies to `README.md`,
   `docs/WHY.md`, `docs/GUIDE.md`, `docs/guide/*.md`, the gallery's
   index, `validation/README.md` and `CONTRIBUTING.md`'s first screen.
   Records (decisions, tasks, integrations, RESEARCH) are exempt.
   - **A concept gets a figure:** a diagram (0067's Mermaid rules), an
     annotated render, or a comparison of renders.  Gallery images are
     reused where they fit.
   - **Steps are numbered lists; options and comparisons are tables;
     facts are bullets.**
   - **Prose paragraphs are short:** about 60 words at most.
   - **Each guide chapter shows a figure or table in its first screen.**
   - **Figures are made by committed scripts** (the gallery's or their
     own), so they are rebuilt with the code they show.  Each has alt
     text, or `accTitle`/`accDescr`, that says what it shows.  Light
     and dark: a figure reads on both, or has two variants.
   - **Amends 0067 point 6:** the text around a diagram need not repeat
     it.  The alt text or `accDescr` carries its content for readers who
     can't see it.
   - **A test checks the form** on these pages: paragraph length, and a
     figure or table near the top of each chapter.  Exceptions are
     listed in the test, each with its reason.
2. **The site's sidebar is grouped by reader.**  No file moves (no
   links break):
   | Group | Pages |
   |---|---|
   | **Start** | Home, Get started, Why hexmesh, Concepts |
   | **Use** | the guide chapters, Examples (gallery), API, the CLI |
   | **Evidence** | Validation, the validation cases, the gallery's validation page |
   | **Project** (folded) | Design, Research notes, Decisions, Tasks, Integrations, Changes, Contributing |
3. **A *Concepts* page, "hexmesh in one picture"** (`docs/guide/concepts.md`):
   - what you describe: a cross-section, fittings, how they join;
   - what you get: regions, patches, an exact cell count;
   - topology versus density: what's fixed in a network, what you tune
     (CLAUDE.md's split, in reader's words);
   - figures: 0219's network-as-graph and pipeline diagrams, the
     annotated cross-section, one section at two densities side by
     side, and the 8× rule as a small table;
   - each term links the glossary (0217).
4. **The learning path:** install → concepts → first network → first
   simulation → the reference chapters (networks, sections, solvers,
   plant data, studies, CLI).
5. **GUIDE is the path table and *I want to…*.**  The chapter list
   goes; *Moved sections* becomes hidden anchors, so old links land.
6. **Records leave the running text of user pages.**  A section's
   decision, task and RESEARCH links go in one *Background:* line at
   its end.  *Your first network* keeps the script, its result and a
   picture; the pipeline table and accuracy notes go to a *How hexmesh
   meshes* section (0217 step 4 already moves them).
7. **The README becomes a front page,** after 0217's *Get started*:
   - hero, *Get started*, the ten lines, the gallery strip;
   - PCF, agents and validation as one short block each, with a picture
     or table and a link to their page;
   - the fittings table moves to `networks.md` (a thumbnail grid from
     the gallery's images); the long *One density per network*
     paragraph to `limitations.md`, with a one-line pointer.
   - Install, Stability, Documentation, Licence and Citing stay.

## Consequences

- **Task 0225**, after 0217 and 0219: the test, the sidebar, *Concepts*,
  the path, GUIDE, the *Background* lines, the README, and figures for
  each chapter's first screen.
- **0219's** diagrams 2 and 3 land on the *Concepts* page when 0225
  makes it; until then where 0219 says.
- **Cost:** figures need scripts and rebuilding; the gallery's build
  already renders images, so most reuse it.
- **Future expansions:**
  - vascular networks (0018): a concepts page helps a new audience; no
    constraint;
  - agent SDK (0019): agents read the same pages; tables and lists
    parse better than prose, and alt text carries what figures show;
  - flow restrictions (0021), simulation suite (0030), pipe-in-pipe
    (0035): new chapters follow the same rule; no constraint.

## Verified vs. assumed

- **Verified:** the counts and line numbers above (the tree on
  2026-12-06); the sidebar's groups in `docs/site.py`.
- **Assumed:** that 60 words is a workable limit.  Task 0225 measures
  how many paragraphs exceed it before rewriting, and may propose
  another number as a question for design.
