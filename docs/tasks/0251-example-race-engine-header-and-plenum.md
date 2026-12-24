# 0251 — Examples: a race engine's 4-2-1 exhaust header and its intake plenum

- **Status:** done
- **Decision:** none new: a showcase within today's fittings, as tasks
  [0140](0140-rocket-injector-manifold.md) and
  [0152](0152-example-micromixer.md).  DESIGN §7 (junctions: no
  five-port junction, so 4-2-1, not 4-1).
- **Depends on:** none.  Not alongside another task that regenerates
  the gallery (0244, 0240): take turns, and rebase the gallery's
  generated files rather than merge them.
- **Blocks:** none.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  The user (2026-12-14) asked for another striking application
and chose a race car's exhaust header, with the intake plenum beside
it: the two ends of one engine.  The header shows what the gallery
lacks: hot, pulsating gas through a wound, equal-length network of
bends and wyes, in fluid, steel and heat-wrap regions (the
conjugate-heat-transfer story at 800 °C instead of the hero's water).
The plenum shows the rectangle-to-circle machinery no application
uses: a rectangular plenum with four round taps and transitions.
A race engine also reads well in the launch posts.

**Where.**  `hexmesh/examples/applications/exhaust_header.py` and
`intake_plenum.py` (new; or one module `race_engine.py` with two
networks, if the registry takes that: say which), the applications
package's docstring, `docs/gallery/build.py` (`CATEGORIES`, the
entries, a cut-away each), `docs/gallery/APPLICATIONS.md` (generated),
the GUIDE's *Examples* table, the example registry and
`tests/data/examples_*.json`, `CHANGELOG.md`.

**Building the gallery** (from task 0244, 2026-12-14): `build.py`
refuses uncommitted changes in `hexmesh/`, `pyproject.toml` or
`docs/gallery/*.py` (unless `--allow-dirty`), so commit the code first,
then build.  Run it in `--only` parts from one commit, with `--jobs 1`
(4 jobs double each example's time); a full run is over 10 minutes.

**Do.**
1. **One engine, shared dimensions.**  An illustrative 2-litre inline
   four: bore spacing, port sizes and runner lengths of the usual
   order (about 90 mm spacing; primaries about 40 mm bore; intake
   runners about 45 mm and 250 mm).  Put them in one place both
   networks read, and say in the docstring they are illustrative, not
   one engine's drawing.  No brand or car name.
2. **The 4-2-1 header.**
   - Four inlets named `cyl1`…`cyl4` on a line at the head flange,
     the exhaust ports' direction.
   - Primaries of **equal length** (within 1 %), wound to meet in
     pairs 1–4 and 2–3: `Bend`, `SplinePipe` and `Straight`.  Print the
     four lengths; a test checks they agree.
   - Two `Wye`s merge each pair (used backwards: the wye's inlet is the
     merged outlet), a `Reducer` after each up to the secondary bore;
     a third `Wye` merges the secondaries; a `Reducer` to the
     collector; a megaphone (a `Reducer` cone or a profiled sweep) and
     a short tail; outlet `tail`.
   - Layers: fluid, a steel wall (about 1 mm) and a heat wrap.  The
     wye's shell rule (T ≤ 0.65·R·tan(angle/2), `limits`) decides the
     merge angle: 45° allows about 0.27 R, 30° only 0.17 R.  Choose
     the narrowest angle the chosen wrap passes, and say in the
     caption that real collectors merge narrower (15–30°).  If the
     wrap only fits at a blunt angle, stop the wrap before the wyes
     (a layer-stack change in a straight, if one is supported there;
     else ask under *Questions for design*).
   - Name the groups: `cyl1`…`cyl4`, `tail`, the walls by region.
3. **The intake plenum.**
   - A rectangular plenum (the H layout) with a round throttle inlet:
     a circle-to-rectangle `Transition` from the throttle body
     (`throttle`).
   - Four runners leaving one wide face through `DuctTap`s (round
     taps), one after another along the plenum, at the bore spacing;
     each runner a `Straight` and a `Bend` to the head, ending in an
     outlet `port1`…`port4`.  A bellmouth inside the plenum is out of
     scope (it would need the tap to reach into the plenum).
   - Layers: what `DuctTap` supports today (fluid only, or fluid and
     an aluminium wall); say which under *Agent notes*.
   - The plenum's closed ends: `Closure`.
4. **Pictures.**  For each: the gallery's overview, the inlet section,
   and a cut-away (the header's at a wye, the regions coloured; the
   plenum's along the taps).  A flow picture is welcome but not
   required: if one is made (a few cycles of pulsating hot flow in
   the header, or steady intake flow), it goes in the entry as "an
   illustration, not a validation result", as the hero; keep the
   numbers, delete the run (disk space).
5. **The usual for an application:** `CATEGORIES["applications"]`,
   the GUIDE's *Examples* table, the registry and its test data, the
   gallery's metrics (cells, worst cell, build time), `python3 -m
   hexmesh.examples.applications.<name>` runs.
6. CHANGELOG *Unreleased* (Docs or Added, as the earlier examples):
   one line.

**Accept.**
- Both examples build and mesh all-hex, pass `checkMesh` (the
  examples' usual check) and appear in the gallery with their
  pictures and numbers.
- The header's four primaries agree in length within 1 %; a test.
- The header has fluid, steel and wrap regions (or says where the wrap
  stops and why); the plenum's runners meet it through round duct taps.
- The captions say what's illustrative and that the merges are blunter
  than a real collector's.
- The examples tests, the docs tests and the fast suite pass.

## Agent notes

- **Where:** two modules, `exhaust_header.py` and `intake_plenum.py`,
  and the engine's dimensions in `applications/_engine.py`, which
  both import.  The registry lists modules, and an underscore module
  isn't an example (`test_every_example_is_listed`), so no registry
  change was needed for the shared one.
- **Built from the tail (step 2):** an assembly grows from its first
  port, so the header starts at the megaphone's open end and splits
  toward the head.  Each wye is used backwards.
- **Equal primaries (step 2):** routing four spline primaries to the
  ports and tuning their lengths gave tight bends or pipes too close
  together.  So each primary is now its wye's daughter, a bend back to
  vertical, a vertical, a 90° bend toward the head and a straight in.
  Each daughter's length puts it on its port's row; the verticals
  absorb the height.  The 2–3 wye sits nearer the head (84 mm), and
  raising the 1–4 wye by d shortens its primaries by d.  So
  `_secondary_14` solves one straight in closed form, and the four
  agree to rounding (797.465 mm each, wye centre to port).  The rows
  are 90 mm apart in y and the two wyes' planes 84 mm apart in x, so
  no two pipes (48 mm across with the wrap) touch.  No `SplinePipe`
  is left in the header.
- **The merge angle (step 2):** 1 mm steel and 3 mm wrap pass the shell
  rule at 40°, the narrowest wye with shells (4 mm against 4.7 mm).
  At 40° `checkMesh` failed one check: 24 faces in the crotches skewed
  past 4 (max 4.37).  At 45° it says "Mesh OK" (max skewness 3.65).
  45° it is, and the docstring says so.  The wrap runs the whole way.
- **Wall groups (step 2):** the boundary groups are the open ends per
  region (`gas_cyl1`, `steel_cyl1`, `wrap_cyl1`, …), the
  interfaces `interface_gas_steel` and `interface_steel_wrap`, and the
  outer wall `wrap_wall`.  The gas's wall is the gas–steel interface.
- **The plenum (step 3):** an O-H rectangle, not H.  The H layout puts a
  20 mm switch leg at each of a duct tap's main ports, and with them
  each tap took 233 mm of plenum, against the 90 mm bore spacing.  The
  O-H section takes `run_length = 45 mm`, so four taps sit 90 mm
  apart.  Duct taps are single-layer, so the plenum is air alone.
- **`Closure` (step 3)** closes a loop between two existing ports; it
  doesn't cap a duct.  The plenum's far end is a short straight whose
  end face is the wall group `air_plenum_end`.
- **checkMesh (Accept):** `gmshToFoam -keepOrientation` then
  `checkMesh` in the 2406 image, through `hexmesh.study.openfoam`
  (`convert`, `check_mesh`).  Header: "Mesh OK", 130 944 cells, max
  non-orthogonality 79.8°, skewness 3.65, aspect 17.3; gmshToFoam's
  own orientation test would flip 4 valid hexes, hence
  `-keepOrientation`.  Plenum: "Mesh OK", 47 296 cells, 68.6°,
  skewness 1.42, aspect 9.0.

## Questions for design

## Outcome

- **Files:** `hexmesh/examples/applications/exhaust_header.py`,
  `intake_plenum.py` and `_engine.py` (new); the applications
  package's docstring; `hexmesh/examples/__init__.py` (`CATEGORIES`);
  `docs/guide/examples.md`; `tests/data/examples_built.json`;
  `tests/project/test_examples.py` (2 new tests);
  `tests/assembly/test_second_order.py` (the header in `WYES`); the
  gallery's generated pages, metrics and 12 pictures; `CHANGELOG.md`.
- **Gallery numbers:** header 130 944 cells, min SICN 0.073, min SJ
  0.133 (a wye), max aspect 16.1, built in 34.9 s; plenum 47 296
  cells, min SICN 0.228, min SJ 0.322 (a tap), aspect 6.9, 10.2 s.
- **Tests:** the new tests, every test parametrised over the two
  examples (17), and the docs tests (624) pass.
- **Accept:** both mesh all-hex and pass `checkMesh` (above); the four
  primaries agree to rounding, and a test allows 1 %; fluid, steel and
  wrap regions all the way; the runners leave through round duct taps;
  the captions say what is illustrative and that the merges are
  blunter than a real collector's.
- **Not done:** no flow picture (step 4 made it optional).
- **Surprises:** the shell rule's narrowest angle (40°) still fails
  `checkMesh`'s skewness with a 4 mm shell on a 20 mm pipe.  A
  question for design if 40° should be possible: the rule may want a
  skewness term.
- **CI:** run 51618712732 on `next` at f21fd97, gate green (both macOS
  jobs got no runner and weren't counted); the docs run 51618712928
  green; `main` promoted to f21fd97 on 2026-12-24.
