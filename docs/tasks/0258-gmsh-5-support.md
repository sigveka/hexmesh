# 0258 — gmsh 5: the suite passes on 5.x and on 4.12.1

- **Status:** done (2026-12-23)
- **Decision:** [0082](../decisions/0082-gmsh-5-before-1-0.md)
- **Depends on:** —
- **Blocks:** promoting any code commit to `main`;
  [0236](0236-releases-0-9-and-1-0.md) part B.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  gmsh 5.0.0 (PyPI, 2026-12-18) fails 187 tests on every CI
job that installs it.  Run 51075202120 (161cc84) shows this; only the
4.12.1 reference job passed.  The errors are tuples where arrays were
(`.reshape`), MSH 4.2 as the new default, and `Volume 4 does not
exist` in H-layout cases.  Decision 0082, *Context*, has the table.

**Where.**  `hexmesh/_gmsh.py` (or wherever the shared gmsh leaf
lives), every `gmsh.model.mesh.get*` call site in `hexmesh/` and
`tests/`, the writers in `hexmesh/assembly/_output.py` and
`hexmesh/io/`, the H layout in `hexmesh/sections/`, `pyproject.toml`,
`noxfile.py`, `.github/workflows/tests.yml`,
`docs/integrations/gmsh.md`, `CHANGELOG.md`.

**Do.**
1. **Reproduce and record first.**  Make a scratch venv with gmsh
   5.0.0 (check `df -h .` first; the wheel is large).  Then:
   - confirm the three assumptions in decision 0082 (*Verified vs.
     assumed*): which API returns changed type, and whether this is
     documented (`help(gmsh.model.mesh.getNodes)` and gmsh's
     changelog in the wheel or at gmsh.info);
   - find the cause of *Volume 4*;
   - check whether a plain `pip install hexmesh==0.9.0` plus the
     README's example fails for a user.
   Record version, evidence and date in `docs/integrations/gmsh.md`
   at once, before fixing.  If *Volume 4* turns out to be an OCC
   change that alters geometry (not just numbering), write it under
   *Questions for design* and stop.
2. **One adapter** (decision 0082 point 1).  Arrays from gmsh come
   back as NumPy arrays through `_gmsh`, for both majors.  Every call
   site in `hexmesh/` uses it, and so do the tests' helpers (the
   conformance kit's `_nodes` and `_boundary_faces`).  An
   architecture test keeps direct `gmsh.model.mesh.get*` calls that
   reshape out of the fittings.
3. **Explicit formats** (point 2).  Every writer that relies on a gmsh
   default sets it and restores it: the MSH 4.1 export, the recipe's
   binary block, and any other the failures name.
4. **The *Volume 4* fix,** as step 1 found it.  No entity tag is
   hard-coded where gmsh may number differently.
5. **Both majors pass locally:** the full fast suite under 4.12.1 (the
   apt gmsh here) and under 5.0.0 (a nox session next to
   `tests_gmsh412`, e.g. `tests_gmsh5`), and `tools/local_check.py`
   under 4.12.1.
6. **Moved nodes** (point 6).  Write every example's mesh
   (`python3 -m hexmesh.examples.<category>.<name>`) under 4.12.1 and
   5.0.0 and compare: byte-identical, or the largest node
   displacement relative to the pipe radius.  Put the numbers in
   *Outcome*, and in the CHANGELOG if nodes move.
7. **The bound** (point 5): `gmsh>=4.12,<6` in `pyproject.toml`; the
   install pages that name gmsh versions say 4.12 and up, and 5.
   Propose a scheduled non-gating CI job on gmsh's newest release under
   *Agent notes*, with its cost.  Don't add it without design's OK.
8. **`docs/integrations/gmsh.md`:** 5.0.0 in *Versions* as tested; the
   "not pinned" note replaced.

**Accept.**
- CI on `next`: every test job green, the 4.12.1 reference job and the
  newest-gmsh jobs alike.
- The new nox session passes locally; so does the architecture test of
  step 2.
- `docs/integrations/gmsh.md` records step 1's findings with evidence.
- *Outcome* gives step 6's comparison, and whether 0.9.0 installs were
  broken for users.  If they were, the CHANGELOG's *Unreleased* says
  that 0.9.0 needs `gmsh<5`.

**Out of scope.**  A 0.9.1 release (the user: none).  Dropping gmsh
4.x (decision 0082 option C, rejected).

## Agent notes

- **Step 1's three assumptions** (decision 0082, *Verified vs. assumed*);
  details and evidence in `docs/integrations/gmsh.md`, *gmsh 5.0.0: what
  changed for hexmesh*:
  - *Tuples:* a documented gmsh 5 API change, but in one function only.
    `getElementFaceNodes` lost its face-type argument and returns
    `(nodeTags, faceSizes)`.  4.x's behaviour is the new
    `getElementFaceNodesByType`.  `getNodes`, `getElements` and
    `getElementQualities` return what 4.12.1 returns.  hexmesh had one
    call, in the conformance kit.
  - *Volume 4:* not entity numbering and not OCC.  The same call's `4`
    (the face type in 4.x) is read as an entity tag in 5.0, and the
    H-layout straights have no volume 4.  So no question for design.
  - *Users:* 0.9.0 still works on gmsh 5.0.  The README's insulated tee
    meshes (13 164 cells) and `write_openfoam` writes MSH 2.2.  Only
    `write()` to `.msh` changes, to 4.2.  So the CHANGELOG has no
    "0.9.0 needs gmsh<5" line; it says what differs.
- **Step 2, narrowed.**  The adapter is `hexmesh._gmsh.face_nodes`,
  for the one changed getter.  `ADAPTED` in `_gmsh.py` lists the
  getters whose signature differs between majors.  The architecture
  test forbids those names outside `_gmsh.py`, in `hexmesh/`, `tests/`,
  `validation/`, `tools/` and `docs/gallery/`.  I didn't wrap
  `getNodes`/`getElements`: they don't differ, and the reshapes on
  them work on both.
- **Step 3, how.**  `write()` caps the revision rather than setting it:
  `_gmsh.msh_version()` writes `min(option, 4.1)` and restores the
  option.  A caller's older revision is kept (the Nek export and
  several tests set 2.2), and gmsh 5's 4.2 default becomes 4.1.  This
  also covers gmsh started by the caller's own code, where a
  Session-time default would not apply (the `gmsh_session` fixture
  showed it).  The cost: `write()` can't produce 4.2; `gmsh.write` can.
  `write_openfoam` already set 2.2.
- **Step 5:** `tests-gmsh5` in `noxfile.py`, pinned to 5.0.0, in the
  default sessions.
- **Step 7, the badge and doctor.**  `tools/badges.py` now reads
  `>=4.12,<6` as "4.12 – 5".  `hexmesh doctor` checks the upper bound
  too (`GMSH_BELOW = 6`, "supported: 4.12 to 5.x").
- **Step 7, the proposed job** (not added; design's call): a weekly
  scheduled workflow, not in the gate.  One ubuntu job installs
  `pip install --pre --upgrade gmsh` and runs the fast suite.
  Cost: one job of about 35 minutes a week, about 150 runner-minutes a
  month on the free Linux runners.  It would have caught 5.0.0 on its
  first Monday instead of at the next push.  It would also see gmsh 6
  before users of a released hexmesh do, while `<6` keeps them safe.

## Questions for design

## Outcome

- **CI:** run 51180244419 on `next` (6280715) is green on every job, gmsh 5.0.0 and the 4.12.1 job included (the macOS jobs had no runner twice and passed on rerun).  `main` was promoted to 6280715 on 2026-12-23.
- **Files:** `hexmesh/_gmsh.py` (`face_nodes`, `ADAPTED`,
  `MSH_VERSION`, `msh_version`); `hexmesh/assembly/_output.py` (`write`
  under `msh_version`); `hexmesh/assembly/assembler.py` (`write`'s
  docstring); `hexmesh/agent/cli.py` (`doctor`: 4.12 to 5.x);
  `pyproject.toml` (`gmsh>=4.12,<6`); `noxfile.py` (`tests-gmsh5`);
  `tools/badges.py` and `docs/badges/gmsh.svg` ("4.12 – 5"); `README.md`
  (the badge's alt text); `docs/guide/install.md`; `CONTRIBUTING.md`;
  `docs/integrations/gmsh.md` (Versions, the pin note, the 5.0.0
  findings, the MSH default); `CHANGELOG.md`; tests:
  `test_fitting_conformance.py` (the kit uses `face_nodes`),
  `test_msh_recipe.py` (the plain write at 4.1; a new cap test, 3
  cases), `test_architecture.py` (the adapter rule and a planted test),
  `tests/agent/test_cli.py` (doctor's range, 4 cases).
- **Tests, gmsh 5.0.0** (the `tests-gmsh5` venv), the whole fast suite
  in batches: core, agent, interchange and validation_suite 1485 passed
  (3 skipped); fittings and assembly 2927 passed (14 skipped);
  io_formats 198 passed (35 of them round trips); project 741 passed
  (31 skipped).  0 failures; the 187 CI failures are gone.  The nox
  session's default junction tests: 263 passed in 3 min.
- **Tests, gmsh 4.12.1:** the areas changed (conformance kit, blocks,
  io_formats) 723 passed (1 skipped); agent and project 962 passed (39
  skipped).  The rest of the fast suite passed on this tree's parent
  earlier the same day.  `tools/local_check.py`: every step passes (a–e
  with the system Python, 251 s; s/l/t with ruff 0.17.6 and mypy 2.4.1).
- **Step 6, moved nodes** (all 35 examples, written under 4.12.1 and
  5.0.0): none byte-identical (they never were across versions).  Node
  and cell counts and node tags are the same everywhere.  The largest
  node displacement, relative to the inlet's core radius:
  - 22 examples at rounding (≤ 1e-11);
  - 12 with tees, wyes or plates at 0.07–0.4 % (`fittings.tee` 0.17 %,
    `idealised_aorta` 0.36 %);
  - `hvac_branched` 7.5 % (11 mm at r = 0.15 m), at its duct taps.

  On four of them (`hvac_branched`, `tee`, `insulated_tee`,
  `idealised_aorta`), gmsh 4.15.2 gives the same nodes as 5.0.0 to
  7e-13 of the radius.  So all the movement is the OCC 7.6.3 → 7.8
  difference CI's newest-gmsh job already had, not gmsh 5.  The
  CHANGELOG says so.
- **0.9.0 for users:** not broken.  On gmsh 5 its `write()` gives MSH
  4.2 (FEniCSx reads 4.1); the CHANGELOG says to install `gmsh<5` beside
  0.9.0 if a reader needs 4.1.
- **Surprise:** gmsh 5.0.0's wheel, with OCC 8 by its changelog, meshes
  like 4.15.2's OCC 7.8.1 to rounding.
- **Follow-ups (proposed):** the weekly newest-gmsh job (*Agent
  notes*).
