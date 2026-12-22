# 0258 — gmsh 5: the suite passes on 5.x and on 4.12.1

- **Status:** ready (before 1.0; first: it blocks every code promotion)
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

## Questions for design

## Outcome
