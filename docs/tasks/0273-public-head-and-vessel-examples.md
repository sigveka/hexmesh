# 0273 — A public `Head`, and two insulated storage vessels in the gallery

- **Status:** done (2026-12-26; CI run 51978994797 green at e80edcd, promoted)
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
   block's height over the hemisphere's 0.424 R, at least 2, as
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

- **The probe is deleted**, not kept: `Head` replaces it, and git
  history keeps it at 9fe0370 (RESEARCH §14.4 says so).
  `benchmarks/head.py` replaces its benchmark.  The squash/fit
  comparison stays in §14.4 as task 0270 measured it.
- **Profile names are `Drum`'s** (`equipment.HEADS`): `"ellipsoidal_2_1"`,
  not decision 0087's `"ellipsoidal"`.  Point 1 also asks for the crown
  and knuckle radii "as `Drum`'s profiles", and one name per head across
  the library avoids an alias.  Like `Drum`, a torispherical head
  needs both radii, as lengths, with no default.
- **One version ships:** task 0270's fitted inner block.  No `top` or
  `inner` options.
- **The height count resolves when the head is added** (an input field,
  as a sweep's `n_layers`).  With the floor of 2, a count computed later
  wouldn't scale: `refined(2)` gave 5.9× the cells, not 8×.  Resolved,
  the saved form carries the number, and `refined(k)` multiplies it.
- **Exact walls in closed form** (`HeadWall`).  A convex curve's offset
  lies at a constant distance along its normal.  So a point's nearest
  offset point is its nearest meridian point moved out by the offset:
  - a circle (hemisphere; a torispherical head's crown and knuckle,
    split by the line through both centres);
  - Newton's method on the ellipse's parameter.

  The conformance kit measures with the same projectors, which are
  exact.  The unit tests check them against the meridian and its normal.
- **Quality tiers:** `validate()` uses the layout's corner estimate
  (`corner_jacobians`), as the equal tee does.  It underestimates the
  torispherical head (0.443 predicted, 0.557 meshed), so it errs on the
  safe side.  The scaled Jacobian can't see a flat inner block, so a
  head too shallow for one is rejected separately: `MIN_INNER_HEIGHT`,
  0.05 R, a module constant.  A `limits` entry would change the schema's
  `x-limits`, and so `api-1.0.json`.
- **Codes are reused**, so `CODES` is unchanged:
  - `section_not_supported` for the port;
  - `fitting_invalid` for the radii and a shallow head;
  - `option_invalid` for the profile name;
  - `predicted_sj_below_minimum` for the reject tier.
- **Outside `api-1.0.json`** (step 4):
  - `Head` is imported in `hexmesh` and `hexmesh.assembly` but not
    listed in `__all__`, and it isn't in the `Fitting` union.
  - It is in `FITTING_TYPES`, for `to_dict`.  The schema is built from
    that registry, and the inventory records the schema.  So the schema
    marks unpromised fittings `"x-promised": false`
    (`intent.NOT_PROMISED_FITTINGS`), and `tools/api_inventory.py`
    leaves such definitions, and references to them, out of its copy.
  - The manifest's support matrix lists `Head` with `"promised": false`.
  - `add`'s overloads and `prepend`'s annotation name `Head`, so a type
    checker accepts it.  The inventory doesn't record annotations, so the
    API page's signature blocks change and `api-1.0.json` doesn't.
- **Closed networks** needed no check removed: nothing in `validate`,
  `build`, `mesh` or the writers requires an open port.  Two things
  changed besides:
  - `add(fitting)` at the tail with a no-outlet fitting closes the tail.
    It used to fail on `outlets[0]`.
  - `hexmesh describe` draws a head's axis from its port to its depth, and
    says "None: the network is closed" instead of an empty table.
- **Second order:** only a hemispherical head.  Over the benchmark's
  pipes and drums (`n_arc` 8 and 16, 1-3 layers), a torispherical head
  inverts some second-order hexes at every count (16-128 per head), and
  a 2:1 ellipsoidal head at `n_arc` 8 with 2-3 layers (8).  The
  `storage_tank` example inverts 128.  As for the wye, `mesh(order=2)`
  rejects the others before meshing (`second_order_limitation`,
  `second_order_unsupported`).  The whole suite's order-2 example test
  found this.
- **The examples are one module each**: `storage_sphere.py` and
  `storage_tank.py`.  Both are at `n_arc` 24, graded towards the wall
  (`radial_grading` 0.9).  The sphere's cut-away takes a quarter out,
  and the tank's half.

## Questions for design

None.  Two choices above are worth a look:
- `"ellipsoidal_2_1"` instead of the decision's `"ellipsoidal"`;
- the inventory leaving `"x-promised": false` schema definitions out.

## Outcome

- **Files:**
  - `hexmesh/assembly/head.py` (new: `Head`, `Meridian`, `HeadWall`).
  - Exports in `hexmesh/__init__.py` and `hexmesh/assembly/__init__.py`.
  - `hexmesh/assembly/intent.py`: the registry, `NOT_PROMISED_FITTINGS`,
    refining `n_height`.
  - `hexmesh/assembly/_graph.py` (the tail); `hexmesh/assembly/assembler.py`
    (overloads, `prepend`'s annotation, the docstrings).
  - The agent: `_schema.py`, `_probe.py`, `support.json`, `_describe.py`,
    `cli.py`.  Also `tools/api_inventory.py`.
  - Examples: `storage_sphere.py` and `storage_tank.py`, in the registry
    and `tests/data/examples_built.json`.
  - Tests: `tests/fittings/test_head.py` (21), five `head-` cases in the
    conformance kit, two in `tests/project/test_examples.py`.
  - Docs: `benchmarks/head.py` with `head.json`, RESEARCH §14.5,
    STABILITY, *Building networks* (a *Heads* section), the GUIDE's task
    table, `docs/api/network.md`, `docs/guide/examples.md`, the
    gallery's pages and pictures, and `CHANGELOG.md`.
  - Deleted: `hexmesh/assembly/_head_probe.py`, its test,
    `benchmarks/head_probe.py` and its JSON.
- **The fitting** (step 1): all three profiles ship.  Worst corner SJ
  (minSICN beside it, one layer):

  | Profile | `n_arc` 8 | `n_arc` 16 |
  |---|---|---|
  | hemispherical | 0.577 (0.568) | 0.577 (0.568) |
  | 2:1 ellipsoidal | 0.577 (0.568) | 0.577 (0.568) |
  | torispherical, ASME F&D | 0.557 (0.431) | 0.557 (0.359) |

  The benchmark's 30 cases are all hex, conformal, closed and equal to
  their `cell_count()`.  Wall nodes end within 7.5e-16 R of their
  surfaces; before projection they're up to 0.039 R off.
- **Ends and the closed network** (step 2): `add`, `prepend`, a drum and
  a sphere.  Both validate, build, save, reload, mesh and export (`.msh`
  and `write_openfoam`).  Their groups are one outer wall, the material
  interfaces and the volumes, and no `open_end`.  `check`, `estimate`
  and `describe` work on a closed description.
- **The vessels** (steps 5–7):

  | Example | cells | min SICN | `checkMesh` | max non-orth. | max skewness | max aspect |
  |---|---|---|---|---|---|---|
  | `storage_sphere` (4 m, 25 mm steel, 100 mm wool) | 89 856 | 0.197 | Mesh OK | 45.5° | 0.75 | 7.9 |
  | `storage_tank` (1.5 × 4 m, 2:1 heads, 10 mm steel, 100 mm insulation) | 130 176 | 0.260 | Mesh OK | 49.4° | 0.85 | 8.5 |

  The sphere's min SICN is in its 25 mm steel (12.5 mm cells, about 130 mm
  wide); its liquid's is 0.27.
- **`docs/api-1.0.json`:** unchanged (`tools/api_inventory.py --check`).
- **Surprises:**
  - The closed-form projection is about ten times faster than the
    probe's polyline: 35 s for 30 cases, against 7 minutes for 21.
  - The floor of 2 broke `refined(k)`'s 8×, until the count resolved on
    `add`.
  - At order 2, the non-hemispherical heads invert (see the notes), so
    only hemispherical heads mesh at order 2.
  - The schema builder gave any field named `profile` `Reducer`'s
    `Profile` object.  A `str`-typed one now stays a string.
- **Follow-ups:**
  - DESIGN §6 and §8, as decision 0087 says (the design session's).
  - A head on an `n_outer` 8 port, or with a nozzle, is out of scope.
  - Second order on 2:1 ellipsoidal and torispherical heads: probably
    curvature-aware high-order node placement, as with the wye's creases.

