# 0254 — Example: a `Switch`, so every fitting has a picture

- **Status:** ready (not blocking 1.0)
- **Decision:** none new: an example within today's fittings, proposed
  by task [0233](0233-api-reference-review-fixes.md) (its *Outcome*:
  the Fittings page's table has a thumbnail for every fitting but
  `Switch`, which no example uses).  The section layouts:
  [decision 0036](../decisions/0036-cartesian-rectangular-section.md).
- **Depends on:** none.  Not alongside another task that regenerates
  the gallery (0240, 0251, 0252, 0253): take turns.
- **Blocks:** none.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  The user (2026-12-15) asked for 0233's follow-up as its own
task.  `Switch` changes a rectangular duct between the O-H and H
layouts.  Every other fitting has an example and a thumbnail; a reader
of the Fittings page can't see what a switch looks like or when to use
one.  `Transition` and the duct taps embed a switch, so users rarely
need one by hand: the example should show the case where they do.

**Where.**  `hexmesh/examples/sections/` (a new module, e.g.
`duct_switch.py`; sections is where `rect_duct` and `lagged_duct` live:
say if fittings fits better), the examples registry and
`tests/data/examples_*.json`, `docs/gallery/build.py` (`CATEGORIES`,
the entry; a close-up of the switch's pillow), `docs/gallery/FEATURES.md`
(generated), the Fittings page's table (`docs/api/fittings.md`: the
thumbnail), the `Switch` reference entry (a link to the example),
`CHANGELOG.md`.

**Building the gallery** (from task 0244): `build.py` refuses
uncommitted changes in `hexmesh/`, `pyproject.toml` or
`docs/gallery/*.py` (unless `--allow-dirty`), so commit the code first,
then build.  Run it in `--only` parts, with `--jobs 1`.

**Do.**
1. **Find the case first.**  Read `switch.py`, `Transition` in `fittings.py`, the duct
   taps and `docs/guide/sections.md`: when does a user add a `Switch`
   themselves, rather than get one inside a `Transition` or a tap?
   Write the answer in two sentences under *Agent notes*, and put it in
   the example's docstring and in the `Switch` reference entry ("when to
   use it").  If there's no real case, say so under *Questions for
   design* before building (design then decides whether `Switch` stays
   public; it is in `api-1.0.json`).
2. **The example:** a short rectangular duct network built around that
   case: an H run, a `Switch` to O-H, the stretch that needs O-H, and
   (if the case allows) a `Switch` back, with a graded H wall
   (`first_cell=`) on one side so the switch's `outlet` parameter shows
   too.  Keep it small (a features example, like `rect_duct`).
3. **Pictures:** the overview, the two end sections side by side (H and
   O-H), and a close-up of the switch's pillow (the cap block), so the
   change of layout is visible.
4. **The Fittings page:** the table's `Switch` row gets its thumbnail;
   the entry links the example.
5. **The usual for an example:** `CATEGORIES`, the GUIDE's *Examples*
   table if features are listed there, the registry and its test data,
   the gallery's metrics, `python3 -m hexmesh.examples.sections.<name>`
   runs.
6. CHANGELOG *Unreleased*: one line.

**Accept.**
- The example builds and meshes all-hex, its `cell_count()` equals the
  meshed count, and it appears on the Features page with its pictures.
- Every fitting in the Fittings page's table has a thumbnail.
- The `Switch` entry and the example say when to add one by hand.
- The examples tests, the docs tests and the fast suite pass.

## Agent notes

## Questions for design

## Outcome
