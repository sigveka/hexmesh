# 0210 — A reading map for human contributors in CONTRIBUTING.md

- **Status:** done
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

- The guide's entry page after 0205's split is `docs/GUIDE.md` (its
  learning path links the chapters), so the map links that, not a
  chapter.
- "That fitting's RESEARCH section" is given as three anchored links
  (§2 bends, §3 tees and laterals, §4 wyes) rather than a list of every
  section; §5 onward is reached from those.
- The case sheet is each case's `README.md` today (0199's sheets aren't
  written yet); every case folder has one.
- Entry modules checked against the tree and their docstrings.  `io`'s
  only writer module of its own is the OpenFOAM scaffolding; the mesh's
  names are written by `assembly/_output.py`, which the map doesn't need.
- The link test didn't cover CONTRIBUTING.md: added to `DOCS` in
  `tests/test_readme.py`, so its links and anchors are checked.

## Questions for design

## Outcome

Done 2026-11-30 (coding session).

- **Files:** CONTRIBUTING.md (*Where to start reading*: 38 lines, after
  the introduction: a reading table of 7 rows, what is history, a code
  map of 7 packages); `tests/test_readme.py` (CONTRIBUTING.md in the
  link test).
- **Tests:** `tests/test_readme.py` 27 passed; the link test's new case
  checks every link and anchor in CONTRIBUTING.md.
- **Surprises:** none.  `hexmesh/spec/` is an empty directory (only a
  stale `__pycache__`), left out of the map; untracked, so nothing to
  remove in git.
- **Follow-ups:** when 0199's case sheets exist, the validation row
  points at them.

