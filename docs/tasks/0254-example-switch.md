# 0254 — Example: a `Switch`, so every fitting has a picture

- **Status:** done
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

- **The case** (step 1).  A user adds a `Switch` by hand when a stretch
  of duct needs the O-H face throughout, such as several duct taps close
  together.  A tap on an H duct embeds a switch leg at each of its main
  ports, so on this 200 × 100 mm duct taps sit at least about 130 mm
  apart (`run_length` > 0.06), against 80 mm (> 0.035) on an O-H duct.
  Task 0251's intake plenum hit exactly this (233 mm per tap on H).
  `Transition` and the taps embed the switches they need everywhere
  else.  The example's docstring and the `Switch` entry say this, and a
  test checks it: the example's spacing passes on O-H and raises, naming
  the switch leg, on H.
- **The example** (`sections.duct_switch`): an H run, a `Switch` to O-H
  (`outlet=` the O-H spec, required from H), three round taps 90 mm
  apart, and a `Switch` back.  That switch's `outlet=` grades the H face
  to a 4 mm first cell, which makes its shortest length 85 mm
  (`switch.min_length`), against 25 mm for the ungraded one, so it is
  90 mm long.  Counts: 8 along each side, because a round tap needs equal
  counts per side.
- **Pictures, beyond the usual** (step 3): the gallery rendered only the
  inlet's section, and the O-H face here is in the middle of the
  network.  So `docs/gallery/build.py` gains a hook:
  `gallery_sections(asm)` returns `{label: interface}`, and each gets
  `img/<name>_section_<label>.png`, shown in a row under the pictures
  (`section_scene`, factored out of `faces`).  The example gives the O-H
  face after the first switch and the graded H face after the second.
  The cut-away cuts the first switch along y = 0, so the cap's 45°
  slants show where the ring sheets end.
- **My slip, as documented:** `add(interface, fitting)` branches and
  leaves the tail where it was.  In a first draft the tail was still the
  first switch's outlet after the taps, so an `add(Straight(...))` at the
  end failed (`interface … is already the inlet`).  The example keeps
  each result and passes it on.

## Questions for design

## Outcome

- **Files:** `hexmesh/examples/sections/duct_switch.py` (new);
  `hexmesh/agent/_describe.py` (the fix in *Surprises*); the
  sections package's docstring, `CATEGORIES` and the *Sections and
  transitions* family; the GUIDE's *Examples* row;
  `docs/gallery/build.py` (the `gallery_sections` hook);
  `docs/api/fittings.md` (the table's `Switch` thumbnail; the entry's
  *When to use it*, linking the example); `tests/data/examples_built.json`;
  `tests/project/test_examples.py` (two tests); CHANGELOG; the gallery:
  FEATURES, GALLERY, `metrics.json`, ten PNGs (0.9 MB).
- **Measurements:** 21 184 cells, predicted = meshed; 10 fittings
  (2 switches, 3 tees, 5 straights); min SICN 0.096, min SJ 0.146 (in a
  tap), max aspect 17.9; 4.5 s.  checkMesh (OpenFOAM 2406): Mesh OK,
  non-orthogonality 75.1° (the taps' predicted 75°, which they warn
  of), skewness 1.51, aspect 23.1.
- **Tests:** the example tests and the docs tests pass; the whole suite
  before the push.
- **Surprises:** a bug no example had reached: `hexmesh.agent`'s
  `describe` and `preview` took any fitting without a sweep path for a
  junction and read its `run_length`, so a standalone `Switch` raised
  `AttributeError`.  The suite's every-example tests caught it.  Fixed in
  `_describe.centreline`: a two-port fitting with neither is the
  straight run a switch is.
- **Follow-up, proposed:** none.
- **CI:** run 51774945576 on `next` at 5acb023, gate green (macOS 3.11
  got no runner and wasn't counted); the docs run 51774945583 green;
  `main` promoted to 5acb023 on 2026-12-25.
