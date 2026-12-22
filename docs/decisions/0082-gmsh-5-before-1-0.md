# 0082 — gmsh 5 supported before 1.0, next to gmsh 4.12 and up

- **Status:** accepted (2026-12-22, the user: "Support gmsh 5 before
  1.0", over capping the requirement at `<5`; then "keep the <6 cap,
  no 0.9.1")
- **Date:** 2026-12-22
- **Tasks:** [0258](../tasks/0258-gmsh-5-support.md),
  [0260](../tasks/0260-weekly-newest-gmsh-job.md),
  [0261](../tasks/0261-duct-tap-plates-across-occ.md)
- **Amends:** [0042](0042-road-to-1-0.md): a new exit criterion (gmsh
  5 works).

## Context

gmsh 5.0.0 was uploaded to PyPI on 2026-12-18 (PyPI's JSON for
`gmsh/5.0.0`).  `pyproject.toml` requires `gmsh>=4.12` with no upper
bound, and CI installs what `pip` picks.  The green runs of 2026-12-15
had 4.15.x.  Run 51075202120 on `next` (161cc84, 2026-12-22) installed
5.0.0 in every test job but the reference job, which pins 4.12.1
(task 0145).  The reference job passed.  The other five that ran
(Ubuntu, Windows and macOS; Python 3.11 and 3.15) each failed **the
same 187 tests**, with 5145–5148 passing.  One macOS job never got a
runner.

**The failures, by error** (counted over the five failed jobs' logs,
so each count is five times the per-job count):

| Error | Count | Where |
|---|---|---|
| `'tuple' object has no attribute 'reshape'` | 865 | arrays from `gmsh.model.mesh` (`getNodes`, `getElementFaceNodes`): the conformance kit, `tests/assembly/test_fitting_conformance.py:600-608`, `tests/fittings/test_blocks.py` |
| `not ASCII .msh 4.1: ['4.2', '0', '8']` | 30 | `tests/io_formats/test_export_formats.py`: the default MSH version is now 4.2 |
| `Exception: Volume 4 does not exist` | 25 | `gmsh.py:4813`, in H-layout conformance cases (`h-1-straight`, `h-1-rolled-90`, …): an entity numbering or OCC change |
| other assertions | 15 | `tests/io_formats/test_msh_recipe.py` (block layout, binary marker), the MSH 4.1 reader's lost-group message |

At first sight the earlier report of "a macOS exception" looked like one
platform's problem.  It isn't: the *Volume 4* failure happens on all
five jobs.

**Who is hit:**
- **Users today:** a fresh `pip install hexmesh` of 0.9.0 gets gmsh
  5.0.0.  Its arrays come back as tuples wherever hexmesh's own code
  reshapes them, so meshing fails.  The test failures suggest this; it
  isn't yet confirmed outside the tests.
- **The project:** `main` moves only to a commit CI passed (decisions
  0052, 0066).  Until full runs pass, no code commit can be promoted.
  Record-only and docs pushes still can.

**1.0's mesh promise** (decision 0042 promise 3) is per gmsh version:
byte-identical for the same description, hexmesh version, gmsh version
and system.  A mesh that differs between gmsh 4.x and 5.0 breaks no
promise.  But the conformance kit's rules (DESIGN §8) must hold on
both, and users should know if 5.0 moves nodes.

## Options

### A. Cap at `<5` now, support 5 in 1.x
One line, CI green again at once, and a 0.9.1 to protect new installs.
But 1.0 would ship on a gmsh that is already one major behind, with
new users pinned to the old one.

### B. Support gmsh 5 before 1.0 (chosen)
hexmesh 1.0 works with gmsh 4.12 and up, and with 5.x; CI tests both.
The size of the work is unknown until measured, so the 1.0 date may
move, and `main` stays where it is for code until it's done.

### C. Require gmsh 5
Simpler code, but it drops every system gmsh 4.x (Ubuntu's apt
packages are 4.12; the reference job exists for them, task 0145).

## Decision

**B.**  hexmesh 1.0 supports gmsh `>=4.12` and 5.x:
1. **One place adapts gmsh's returns.**  Arrays from gmsh go through
   hexmesh's `_gmsh` module (the shared leaf, DESIGN §3.1) as NumPy
   arrays, whatever the gmsh version returns.  There are no
   version checks scattered through the fittings.
2. **Every file hexmesh writes sets its format explicitly.**  Where a
   writer relies on gmsh's default (`Mesh.MshFileVersion`, binary or
   ASCII), it sets the value and restores the old one, as the MSH 2.2
   writer already does (`assembly/_output.py`).  The default changing
   again doesn't change hexmesh's output.
3. **The *Volume 4* failure is understood before it is fixed.**  An
   entity-numbering or OCC change could also affect fittings the tests
   don't reach.  The finding goes to `docs/integrations/gmsh.md`.
4. **CI tests both:** the reference job keeps 4.12.1, the others take
   the newest gmsh.
5. **An upper bound at the next major: `gmsh>=4.12,<6`** (the user
   confirmed it, 2026-12-22).  After 1.0, a new gmsh major that breaks hexmesh would break users
   of a released version, as 5.0 did to 0.9.0.  A tested major is
   added in a 1.x minor release.  This doesn't stop CI from seeing a
   new major early: a scheduled, non-gating job on gmsh's newest
   release, pre-releases included, is the task's to propose.
6. **Moved nodes are reported.**  The examples' meshes under 4.12.1
   and 5.0.0 are compared.  If nodes move, the CHANGELOG says so,
   with the size; it isn't a break (promise 3 is per gmsh version).

## Consequences

- **DESIGN.md:** none.  The conformance rules (§8) are unchanged and
  must hold on both majors.
- **Decision 0042:** an exit criterion added: the full suite passes on
  gmsh 4.12.1 and on 5.x.
- **Tasks:** [0258](../tasks/0258-gmsh-5-support.md), first in the
  order because it blocks every code promotion.  Task 0236 part B
  depends on it.
- **Users of 0.9.0** stay broken on a fresh install until 1.0 carries
  the fix: **no 0.9.1** (the user, 2026-12-22).  A user who meets it
  can install `gmsh<5` themselves.  The 1.0 CHANGELOG says so.
- **`docs/integrations/gmsh.md`:** its *Versions* table gets 5.0.0,
  and its "not pinned" note is replaced by the bound of point 5.
- **Harder:** two gmsh majors to keep passing.  Point 1 keeps the
  difference in one module.
- **Future expansions:** none affected.  0030's generator layer gets
  a sturdier gmsh boundary from point 1.

## Verified vs. assumed

- **Verified (2026-12-22):** the upload date (PyPI); the versions per
  job (each job's *Versions* step); the counts and messages above
  (`gh run view 51075202120 --log-failed`); `pyproject.toml`'s
  `gmsh>=4.12`; that the MSH 2.2 writer sets and restores
  `Mesh.MshFileVersion` (`assembly/_output.py:187-189`).
- **Assumed:**
  - that the tuple returns are a gmsh 5 API change (not, say, NumPy
    missing in its wheel);
  - that *Volume 4* is an entity-numbering change;
  - that a plain `pip install hexmesh` fails for users, inferred from
    the tests.
  Task 0258 checks all three first.
- **Checked by task 0258 (2026-12-22):** all three were wrong, and
  harmlessly so.  The tuples are a gmsh 5 API change in one function:
  `getElementFaceNodes` lost its face-type argument and returns
  `(nodeTags, faceSizes)`; the other getters return what 4.12.1 does.
  *Volume 4* is the same call: the old face-type `4` is read as an
  entity tag, and an H straight has no volume 4.  No entity numbering
  or OCC change.  0.9.0 works on gmsh 5; only its `write()` to `.msh`
  gives MSH 4.2.  Point 3 is answered and point 1 narrowed to the one
  getter (`hexmesh._gmsh.face_nodes`).  Evidence in
  `docs/integrations/gmsh.md`, *gmsh 5.0.0: what changed for hexmesh*.
- **Follow-ups, the user 2026-12-22:** point 5's weekly job is
  accepted (task 0260, before 1.0).  Point 6 found that nodes moved
  up to 7.5 % at `hvac_branched`'s duct taps, from OCC 7.6 to 7.8
  rather than from gmsh 5; task 0261 takes it up after 1.0.
