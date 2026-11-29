# 0062 — Maintainability before 1.0: lint, a reading map, types, the long geometry functions, one validation driver interface

- **Status:** accepted
- **Date:** 2026-11-29
- **Tasks:** 0209, 0210, 0211, 0212, 0213

## Context

The design session assessed the code base's maintainability at babe7aa
(2026-11-29).  What it measured:
- **Size:** the library is 31 200 lines in 124 files, the validation
  suite 16 400 in 35, and the tests 23 600 lines with 1 336 tests.
- **Structure is in good shape:** the deviations table (DESIGN §9) is
  empty; there are no TODO or FIXME markers; 12 of 2 178 functions run
  over 120 lines.
- **Nothing machine-checks style or types.**  Ruff runs with every lint
  rule off (`--select E902`), only to catch syntax newer than the Python
  floor (task 0194).  There is no type checker, although 79 % of the
  library's functions annotate their return.
- **The long functions are in the busiest files.**  The six longest
  geometry functions are `connect_aligned` (234 lines), `PipeSpec.core`
  (215), `_build._place` (192), the tee's `layout` (179), `read_pcf`
  (164) and the wye's `_layout` (156).  In the 90 days before the
  assessment, `assembler.py` changed in 60 commits, `tee.py` in 43 and
  `fittings.py` in 42.  54 % of the library's functions have a
  docstring.
- **The validation drivers share a shape by convention only.**  14
  drivers define the same functions (`meshes`, `run_level`, `recheck`,
  `write_case`, `results`, …), with no shared interface.  The largest is
  1 618 lines.  Task 0208's fix of the clean-up and the record order had
  to be made in seven drivers, and the tee had the bend's bug.
- **There's a lot to read:** 210 task files, 62 decisions and a
  3 100-line RESEARCH.md, beside DESIGN.md and API.md.  Nothing tells a
  human contributor which few pages matter.

The user (2026-11-29) chose all five remedies the assessment proposed,
all before 1.0, in this order: lint, a reading map, types, the long
functions, the validation drivers.

## Options

### A. All five before 1.0 (chosen)
1.0 promises stability.  It is cheaper to tighten the code before that
promise, while only two sessions and the user change it, than after.
Costs some weeks before 1.0.

### B. Lint and the reading map before 1.0; the rest in 1.x
Faster to 1.0.  But the refactors in 1.x then risk breaking a promised
API, and the drivers' repetition keeps costing every fix.

### C. Nothing more before 1.0
Rejected.  The process keeps the code healthy only while it is followed.
Machine checks hold whoever contributes.

## Decision

A, in the user's order:

1. **Lint with a ratchet** (task 0209).  Ruff with pyflakes (`F`) and
   bugbear (`B`) on the library, the validation suite, tools and tests,
   in CI and in `tools/local_check.py`.  Findings at the start are fixed,
   or listed per file in `pyproject.toml` with a reason.  That list only
   shrinks.  The syntax guard at the Python floor stays.  Import sorting
   and formatting are not adopted: they churn every file and find no
   bugs.
2. **A reading map** (task 0210): a section in CONTRIBUTING.md naming the
   few pages a human contributor reads first, and which documents are
   history (tasks, decisions, most of RESEARCH).
3. **Types** (task 0211): mypy in CI, starting with the modules behind
   the public API (`hexmesh.core`, `hexmesh.sections`, `hexmesh.spec`,
   `hexmesh.assembly`), widened by a module list in `pyproject.toml`
   that only grows.  gmsh has no stubs and is typed as `Any`.
4. **The long geometry functions** (task 0212): the six above split into
   named steps, each with a docstring.  Behaviour preserved, shown by the
   test suite and by unchanged mesh fingerprints (format 2, task 0207)
   of every shipped example.
5. **One validation driver interface** (task 0213): a typed interface
   for a case driver, built on 0198's six stages.  The shared parts
   (chunked transient runs with the record written before tidying,
   level bookkeeping, recheck, tables) live once in `validation/tools`.
   All 14 drivers ported.  Behaviour preserved: `recheck` gives the
   stored numbers, and the mesh fingerprints are unchanged.

**What doesn't count as done:** a rule switched off to make the build
green without a listed reason, or an `Any` or `type: ignore` without a
comment.

## Consequences

- **DESIGN.md:** no change.  The gates live in `pyproject.toml`, CI and
  CONTRIBUTING.md.
- **Decision 0042:** 1.0 also needs 0209–0213 (a note on 0042).
- **Order and conflicts:**
  - 0209, 0210 and 0211 touch many files lightly.  Run each when the
    other session has no uncommitted edits in the files it touches.
  - 0212 comes after 0211, so the types guard the refactor.
  - 0213 comes after 0198, which defines the stages, and ports the tee's
    driver only after 0186's level 2 finishes.
- **Harder:** a new driver must fit the interface; a new module must
  pass lint, and mypy once it is listed.
- **Future expansions:**
  - The agent SDK (0019) gains from typed public modules.
  - The simulation suite (0030) and other solvers (0060) gain from one
    driver interface.
  - Nothing in vascular networks (0018), flow restrictions (0021) or
    pipe-in-pipe (0035) is constrained.

## Verified vs. assumed

- **Measured at babe7aa:** line counts, function lengths, docstring and
  annotation shares, churn, the shared driver function names, and ruff's
  configuration.
- **Not yet measured:** how many ruff and mypy findings there are.  The
  tasks measure them first.
- **Assumed:** that the driver interface can absorb all 14 drivers
  without changing any result.  0213 proves it with `recheck` and the
  fingerprints, and records any driver that can't fit.
