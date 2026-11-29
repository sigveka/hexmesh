# 0210 — A reading map for human contributors in CONTRIBUTING.md

- **Status:** ready
- **Decision:** [0062](../decisions/0062-maintainability-before-1-0.md) (item 2)
- **Depends on:** none.  Coordinate with 0205 (the guide split), which
  changes the guide's links.
- **Blocks:** none.  Before 1.0.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  A human contributor faces 210 task files, 62 decisions and a
3 100-line RESEARCH.md beside DESIGN.md and API.md, with nothing to say
which few pages matter.

**Do.**
1. **A section near the top of CONTRIBUTING.md, "Where to start
   reading"**, as a table: page, what it gives you, when to read it.
   - **Read first:** README; DESIGN.md §§ 1–3 and the assembly rules; the
     guide's entry page; API.md, as a reference, not to read through.
   - **When you touch a fitting:** that fitting's RESEARCH section, and
     the integrations notes for gmsh.
   - **When you touch validation:** the case's sheet and `validation/README`.
2. **What is history:**
   - `docs/tasks/` and `docs/decisions/` are the project's record:
     read one when a commit or a page cites it;
   - RESEARCH.md is reference by section, not reading;
   - CLAUDE.md is for the AI sessions.
3. **A map of the code:** one line per package (`core`, `sections`,
   `assembly`, `interchange`, `study`, `agent`, `io`), naming the
   module to open first in each.  Check the names against the tree.
4. **Keep it to about one screen.**  Link, don't restate.
5. The docs site picks it up if CONTRIBUTING is on it.  The link test
   covers it.

**Accept.**
- A newcomer can tell from one screen what to read, in what order, and
  what to skip.
- The link test passes.

## Agent notes

## Questions for design

## Outcome
