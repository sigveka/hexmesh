# 0273 — A public `Head`, and two insulated storage vessels in the gallery

- **Status:** ready (after 0270; before 1.0)
- **Decision:** [0087](../decisions/0087-public-head-and-vessel-examples.md)
- **Depends on:** [0270](0270-head-prototype.md) (the template and its
  numbers).  Not alongside another task that regenerates the gallery:
  take turns, as [0251](0251-example-race-engine-header-and-plenum.md)
  says.
- **Blocks:** 0236 part B.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  The user asked for storage vessels: a sphere and a cylinder
with heads, both insulated.  Task 0270 builds a head privately; decision
0087 makes it public, outside the 1.0 promise, so the vessels can be
gallery examples.

**Where.**  `hexmesh/assembly/head.py` (new: the fitting, from
`_head_probe.py`; delete the probe or keep it as the measurement script,
say which), `hexmesh/assembly/__init__.py` and `hexmesh/__init__.py`
(exports), `Assembly.prepend` in `hexmesh/assembly/assembler.py`,
`docs/STABILITY.md` (the not-promised tier), the agent manifest
(`hexmesh/agent/_manifest.py`), `hexmesh/examples/applications/`
(`storage_sphere.py`, `storage_tank.py`, or one module with two
networks: say which), `docs/gallery/build.py` and
`docs/gallery/APPLICATIONS.md` (generated), the GUIDE's *Examples*
table, the example registry and `tests/data/examples_*.json`,
`docs/guide/` (a short *Heads* section on the fittings page), tests
under `tests/fittings/`, `CHANGELOG.md`.

**Do.**
1. **The fitting** (decision 0087, points 1–2): `Head(profile, …)` with
   the profiles that passed task 0270.  `validate()` rejects a failing
   profile (naming it and the limit), a port other than circular O-H
   with `n_outer` 4, and a profile that won't fit the port.  It has
   `cell_count()`, `to_dict`/`from_dict`, and the conformance kit's
   exact-wall checks.
   The inner block's height count is `ceil(n_arc / 2)` scaled by the
   block's height over the hemisphere's 0.424 R, at least 1, as
   decision 0087's second note says (`n_height` overrides).  Report
   `minSICN` beside the corner scaled Jacobian for each profile.
2. **Ends** (point 3): `asm.add(outlet, Head(…))` and
   `asm.prepend(Head(…))` (task 0270 builds `prepend`'s change).  An
   assembly with no open port validates, builds and exports: walls, material interfaces and volumes, with no
   `open_end` group.  If allowing that touches more than the checks
   that require an open port, stop and ask under *Questions for design*.
3. **Layers** (point 4): each layer a constant-thickness offset of the
   profile, wall nodes on the exact offset curve.  The conformance kit
   checks every wall and interface node of the head against its
   surface.
4. **Outside the promise** (point 5): STABILITY lists `Head`;
   `git diff v0.9.0 -- docs/api-1.0.json` shows nothing from this task;
   the manifest lists it (marked not promised if the manifest can).
5. **The storage sphere:** two hemispherical heads on the equator
   interface, three layers: fluid, steel, insulation.  Take a plausible
   size (say a 4 m pressurised sphere, 25 mm steel, 100 mm mineral
   wool) and keep it under about 150 000 cells.
6. **The insulated tank:** a horizontal cylinder (say 1.5 m across,
   4 m between seams), 2:1 ellipsoidal heads (or the fallback of
   decision 0087 point 6), 10 mm steel, 100 mm insulation, the same
   budget.
7. **The gallery:** an entry each, with a cut-away by region showing
   all three layers through a head, light and dark pictures, cell
   count, min SICN, and `checkMesh` (record the result here).  Each
   docstring states the physics it suits (a closed tank cooling
   through its insulation; stratification) without running it.
8. **Docs:** a short *Heads* section in the fittings guide: profiles,
   both ends, the closed network, "not promised".

**Accept.**
- Both examples build all hex and conformal (`removeDuplicateNodes`
  removes nothing), with one closed outer wall and the expected
  material interfaces; `cell_count()` before meshing matches the mesh.
- Exact walls: the kit's checks pass on both.
- `checkMesh`: Mesh OK for both.
- The tests above, and the record and docs-form tests.
- Nothing from this task in `docs/api-1.0.json`.

**Out of scope.**  Nozzles in heads or shells; legs and supports;
heads on rectangular or `n_outer` 8 ports; a head part in the
interchange model; DESIGN.md (the design session edits it after).

## Agent notes

## Questions for design

## Outcome
