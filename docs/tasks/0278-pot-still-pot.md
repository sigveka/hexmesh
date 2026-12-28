# 0278 — The pot still gains its pot: a dished bottom, a body and a domed shoulder below the swan neck

- **Status:** done (2026-12-28; CI run 52262711009 green at d7f79a6, promoted)
- **Decision:** none new: an example built from decision
  [0087](../decisions/0087-public-head-and-vessel-examples.md)'s public
  `Head` and today's `Reducer`, as task
  [0253](0253-example-pot-still.md) built the rest.
- **Depends on:** [0273](0273-public-head-and-vessel-examples.md) (the
  public `Head` and `Assembly.prepend` of a head).  Not alongside
  another task that regenerates the gallery: take turns, as
  [0251](0251-example-race-engine-header-and-plenum.md) says.
- **Blocks:** 0236 part B.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  The user (2026-12-25) asked for the pot still example to have
its pot: a squat copper pot with a domed top, the kind whose silhouette
whisky bottles copy, below the swan neck.  Today the network starts at
the neck's top and the docstring says "the pot itself is left out".  The
user chose a generic shape with illustrative dimensions and no
distillery named.

**Where.**  `hexmesh/examples/applications/pot_still.py`, its gallery
entry and cut-away in `docs/gallery/build.py`,
`docs/gallery/APPLICATIONS.md` (generated), the example registry and
`tests/data/examples_*.json`, the GUIDE's *Examples* table if its line
changes, `CHANGELOG.md`.  Use the public API only; building the gallery
as task 0253 says (commit first, `--only`, `--jobs 1`).

**Do.**
1. **Illustrative dimensions** (say so in the docstring; no distillery
   or brand named): a pot about 1.6 m across with a body about 0.8 m
   tall, a dished bottom, and a domed shoulder rising into the swan
   neck's 250 mm bore.  The swan neck, lyne arm and worm stay as they
   are, so the vapour path keeps its numbers.
2. **The bottom:** a `Head` closing the pot, by `asm.prepend(Head(…))`
   (task 0273), with the dished profile that passed task 0270 (2:1
   ellipsoidal, or 0273's fallback).  The network then has one open
   port, `spirit`; the `neck` inlet name goes, and the parts get labels
   (`pot`, `shoulder`, `neck`) so the gallery and tests can find them.
3. **The shoulder,** from the pot's radius to the neck's, about 6.4 : 1.
   `Reducer`'s cone keeps the copper 3 mm at both ends; a `Profile`
   scales every radius, the copper too, so it can't.  So:
   - measure first, at the example's density, a chain of 3 or 4 cone
     `Reducer`s approximating the dome (the wall turning from nearly
     radial at the body to nearly axial at the neck), against one
     cone: min scaled Jacobian, max non-orthogonality, and `checkMesh`'s
     skewness (task 0275's report, if it has landed);
   - choose the steepest outer segment that stays inside the existing
     quality limits, and record the table and the choice in *Outcome*.
     If no chain of cones near a dome passes, report it and use the
     gentlest shoulder that does; if even that needs a change to
     `Reducer`, stop and ask under *Questions for design*.
4. **The body:** a `Straight` of the pot's spec between the bottom and
   the shoulder.
5. **Cells:** keep the whole network under about 150 000 (it is
   92 352 today); the pot's wide section at `n_arc` 8 is coarse, which
   the docstring says.
6. **The gallery:** the entry's picture shows the whole still, pot to
   spirit outlet; a cut-away by region through the pot and shoulder
   showing vapour and copper; light and dark pictures; cell count, min
   SICN and `checkMesh` (record the result here).
7. **Tests:** the example's registry entry and data updated; a test that
   the network has exactly one open port (`spirit`) and that the pot,
   shoulder and neck are labelled.

**Accept.**
- The example builds all hex and conformal (`removeDuplicateNodes`
  removes nothing), with one closed outer copper wall from the pot's
  bottom to the spirit outlet; `cell_count()` before meshing matches the
  mesh.
- `checkMesh`: Mesh OK.
- The shoulder measurement table and the choice in *Outcome*.
- The tests above, and the record and docs-form tests.
- Nothing from this task in `docs/api-1.0.json`.

**Out of scope.**  The liquid charge and a free surface; heating coils
or a steam jacket; a boil ball or lamp glass in the neck; the worm tub's
water (still a pipe in a tank); nozzles in the pot (decision 0003);
naming any distillery.

## Agent notes

- **The shoulder's shape,** as step 3 words it: the wall nearly radial
  at the pot and nearly axial at the neck, so the outer cone is the
  flattest.  Cones of equal length, their wall angles off the axis
  evenly from the outer cone's to 20° at the neck.
- **"The existing quality limits"** for a `Reducer`: `mesh()` checks
  none on a cone.  An 85° cone meshed to a scaled Jacobian of 0.086,
  85° non-orthogonality and skewness 3.7 with no warning.  So the
  choice used the limits by value: non-orthogonality under
  `OUTLINE_NONORTH_WARN` (70°), scaled Jacobian over `PREDICTED_SJ_WARN`
  (0.3), skewness under 4.
- **Labels are unique**, so the shoulder's cones are `shoulder_1` to
  `shoulder_4`; the head is `bottom`, the swan neck's reducer `neck`.
- **`write_centrelines`** raised a `KeyError` on any network whose inlet
  a head closes (since task 0273's `prepend`).  It now refuses a `Head`
  by name, as it does a `Closure`; its writer test moved to
  `district_heating`, and a test checks the refusal on the pot still.

## Questions for design

None.

## Outcome

Done 2026-12-28.

**The shoulder (step 3):** the pot alone (head, body, shoulder, a stub
of neck) at the example's density (`n_arc` 8, `n_radial` 3 + 1 copper),
meshed; the shoulder's cells, and the whole pot's skewness:

| shoulder | height (m) | min SJ | max non-orth | skewness |
|---|---|---|---|---|
| one cone (54° off the axis) | 0.50 | 0.590 | 53.3° | 1.42 |
| 3 cones, outer 85° | 0.52 | 0.086 | 85.0° | 3.69 |
| 3 cones, outer 80° | 0.57 | 0.172 | 80.0° | 3.05 |
| 3 cones, outer 75° | 0.62 | 0.257 | 74.9° | 2.60 |
| 3 cones, outer 70° | 0.68 | 0.339 | 69.9° | 2.24 |
| 3 cones, outer 65° | 0.74 | 0.419 | 64.9° | 1.95 |
| 3 cones, outer 60° | 0.80 | 0.496 | 59.9° | 1.69 |
| 4 cones, outer 85° | 0.52 | 0.086 | 85.0° | 3.64 |
| 4 cones, outer 80° | 0.57 | 0.172 | 80.0° | 2.92 |
| 4 cones, outer 75° | 0.62 | 0.257 | 74.9° | 2.56 |
| 4 cones, outer 70° | 0.68 | 0.339 | 69.9° | 2.23 |
| 4 cones, outer 65° | 0.74 | 0.419 | 64.9° | 1.90 |
| 4 cones, outer 60° | 0.80 | 0.496 | 59.9° | 1.68 |

The worst cell is the outer cone's, and its non-orthogonality is the
cone's wall angle, at any count of cones.  **Chosen: four cones, outer
70°**, the flattest inside the limits.  Four cones look more like a dome
than three, for the same quality.

**The example:** 99 328 cells (92 352 before), all hex;
`cell_count()` equals the mesh; `removeDuplicateNodes` removes nothing;
one copper wall from the bottom to the spirit outlet.  Min SICN 0.018,
in the outer cone's copper (3 mm thick, about 100 mm across); its scaled
Jacobian is 0.339.  Per part, min scaled Jacobian: `bottom` 0.577, `pot`
0.773, the shoulder 0.339 to 0.755, the rest as before (0.770 or
above).  `mesh()` gives no warning.  **`checkMesh`** (v2406): Mesh OK,
max non-orthogonality 69.91, max skewness 2.14, max aspect ratio 24.4.

**Files:** `hexmesh/examples/applications/pot_still.py`;
`hexmesh/interchange/importers/centrelines.py` (the `Head` refusal);
`tests/project/test_examples.py` (one port, the labels);
`tests/interchange/test_centrelines.py` (the writer test moved; the
refusal); `tests/assembly/test_second_order.py` (the example joins
those refused at `order=2`: a `Head` refuses it since task 0273);
`tests/data/examples_built.json`; the gallery (pictures,
`metrics.json`, `APPLICATIONS.md`, `FEATURES.md`, `GALLERY.md`,
`README.md`'s date); `docs/guide/centrelines.md`; `CHANGELOG.md`.
Nothing in `docs/api-1.0.json`.

**Proposed follow-up:** `mesh()` checks no quality limit on a
`Reducer`'s cone; a steep cone reaches a scaled Jacobian of 0.086 and
85° non-orthogonality without a warning.  The meshed tiers could cover
it, as they do junctions.
