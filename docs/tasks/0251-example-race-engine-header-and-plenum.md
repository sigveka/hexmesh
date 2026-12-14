# 0251 — Examples: a race engine's 4-2-1 exhaust header and its intake plenum

- **Status:** ready (not blocking 1.0; best before the 1.0 posts,
  [0241](0241-launch-posts.md))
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

## Questions for design

## Outcome
