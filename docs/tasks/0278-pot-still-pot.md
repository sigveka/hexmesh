# 0278 — The pot still gains its pot: a dished bottom, a body and a domed shoulder below the swan neck

- **Status:** ready (after 0273; before 1.0)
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

## Questions for design

## Outcome
