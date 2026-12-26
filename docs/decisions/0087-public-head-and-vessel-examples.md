# 0087 — A public `Head` before 1.0, outside the promise, and two insulated vessels

- **Status:** accepted (2026-12-24, the user: insulated storage vessels,
  a sphere and a cylinder with heads; "Public Head, before 1.0")
- **Date:** 2026-12-24
- **Tasks:** [0273](../tasks/0273-public-head-and-vessel-examples.md)
- **Builds on:** [0086](0086-head-prototype.md) (the prototype; this
  decision replaces its "a public API is not in scope" for the cases
  below)
- **Settles in part:** [0003](0003-drum-body-and-shell-nozzles.md),
  case 1 (a single-port fitting that caps an O-grid cylinder).  Its
  cases 2 to 4 stay proposed.
- **Relates to:** [0006](0006-layer-stack-changes-in-sweeps.md) (layers
  and walls), [0015](0015-exact-straight-slabs-and-convergence-studies.md)
  (exact walls), [0017](0017-wye-junction-prototype.md) (quality
  limits), [0042](0042-road-to-1-0.md) (what 1.0 promises)

## Context

The user asked for examples of storage vessels: a sphere, and a
cylinder with heads, both insulated.  Neither exists: a network ends at
an open port, and `Drum` only places nozzles.  Task 0270 builds a head
as a private prototype (`_head_probe.py`), and decision 0086 left the
public fitting to a later decision.  The gallery's examples use only
public names, so the examples need that decision now.

Three facts settle most of it:

- **Two ends exist already.**  `Assembly.add` attaches a fitting to an
  outlet, and `Assembly.prepend` puts one upstream of the inlet.  A head
  at either end closes the network there; no new graph concept is
  needed.
- **A sphere is two heads on one face.**  RESEARCH §14.1: the
  cubed-sphere ball cut through its centre gives the O-H face.  Build
  an assembly whose start interface is the equator, prepend one
  hemispherical head and add the other.  That isn't "joining two
  outlets head-on" (DESIGN §8): one head ends upstream of the
  interface, the other downstream of it.
- **1.0 can still grow outside its promise.**  The rule used for
  decisions 0084 and 0085: new names go in STABILITY's "importable but
  not promised" tier and stay out of `docs/api-1.0.json`, so 0236's
  "fixes only since 0.9.0" holds for promised names.

## Options

### A. Public `Head` before 1.0, outside the promise (chosen)
After task 0270's numbers, `Head` is exported, listed as not promised,
and the two vessels go into the gallery.

### B. Examples after 1.0
Keep 0086 as written.  The examples wait for a public `Head` decided
after 1.0.

### C. Probe scripts only
The vessels as scripts beside the probe: meshes and numbers, no gallery
entry.  Shows nothing to a reader.

## Decision

Option A, the user's choice.

1. **The fitting:** `Head(profile, *, …)` in `hexmesh.assembly` and
   `hexmesh`, with profile `"hemispherical"`, `"ellipsoidal"` (2:1) or
   `"torispherical"` (crown and knuckle radii as `Drum`'s profiles in
   `equipment.py`), on an O-H port with `n_outer` 4.  The template is
   task 0270's: six blocks per layer, including whatever version that
   task found passes (straight or curved radial lines; a curved inner
   block).
2. **Which profiles ship:** only those whose worst cell passes decision
   0017's limits in task 0270's table.  A profile that fails is
   rejected by `validate()`, naming the profile and the limit.  Its
   number goes in RESEARCH §14.4.
3. **Ends:** `asm.add(outlet, Head(…))` closes an outlet;
   `asm.prepend(Head(…))` closes the inlet.  An assembly with no open
   port (a closed vessel) is valid: it has walls, material interfaces
   and volumes, and no `open_end` groups (DESIGN A7).
4. **Layers:** every layer of the port's stack continues through the
   head, as a shell of constant thickness: each layer's outer surface is
   the offset of the profile by the layer's thickness.  Real vessels
   have walls of constant thickness, and the offsets meet the
   cylinder's layers exactly at the seam.  A sphere's offset is a
   sphere and a torisphere's a torisphere with larger radii.  A 2:1
   ellipse's offset is not an ellipse: nodes go on the exact offset
   curve (decision 0015).
5. **Outside the promise:** `Head` goes in STABILITY's "importable but
   not promised" tier, and nothing goes in `docs/api-1.0.json`.  It
   saves and loads with the assembly (`to_dict`).  The agent manifest
   lists it, and it is marked as not promised if the manifest can mark
   that.  The interchange model (decision 0032) gets no head part yet.
6. **The examples:** two applications in the gallery, each fluid, steel
   wall and insulation, closed, with a cut-away by region:
   - a **storage sphere** (two hemispherical heads);
   - an **insulated storage tank**: a cylinder with 2:1 ellipsoidal
     heads, or torispherical if the ellipsoid fails point 2,
     hemispherical if both do.
7. **Not in scope:** nozzles in a head or a shell (decision 0003 cases
   2 and 3); a head on a rectangular or `n_outer` 8 port; supports and
   legs; a sphere with no equator interface.

- **Note (2026-12-26, design answer to task 0270's question 1):** point
  3 is option A of that question.  `Assembly.prepend` accepts a fitting
  with no outlet, placed with its frame reversed so it closes the start
  interface; its signature is unchanged.  No new `Assembly` method
  before 1.0: `Assembly` is promised, and a method such as
  `cap(iface, fitting)` (option B) would change `docs/api-1.0.json`.
  Capping an open end elsewhere (a blind tee's run, RESEARCH §14.3
  point 5) waits for a 1.x decision.  The sphere needs no more: its
  equator is the start interface, `asm.add(start, Head(…))` closes one
  side and `asm.prepend(Head(…))` the other, each interface in one role
  per side as `_check_degree` requires.
- **Note (2026-12-26, design answer to task 0270's question 2):** the
  inner block's height count follows its height: `Head` takes
  `ceil(n_arc / 2)` cells at the hemisphere's 0.424 R and scales that
  by the block's height, at least 2 (`n_height` still overrides; the
  floor was 1 until task 0270's sweep: one cell drops the torispherical
  fit's two-layer `minSICN` to 0.164, two give 0.339).  The
  count stays inside the head and touches no interface.  Decision 0017's
  tiers stay on the corner scaled Jacobian; `minSICN` is reported
  beside it.
- **Note (2026-12-26, design review of task 0273):** accepted as built.
  The 2:1 profile is named `"ellipsoidal_2_1"`, as `Drum`'s heads are
  (`equipment.HEADS`), not point 1's `"ellipsoidal"`: one name per
  shape across the library.  The schema marks `Head` `"x-promised":
  false` and the API inventory leaves such definitions out, which is
  how point 5 keeps `docs/api-1.0.json` unchanged.  `mesh(order=2)`
  takes a hemispherical head only: the 2:1 ellipsoidal and
  torispherical heads invert second-order cells (8 to 128 a head), so
  they are rejected before meshing with `second_order_unsupported`, as
  the wye is.  Curvature-aware high-order nodes for them are a 1.x
  task, with the wye's.

## Consequences

- Task 0273, after 0270; 0236 part B waits for it.
- **DESIGN.md**, when task 0273 lands (the design session edits it):
  §6 gains a sentence that a head is a fitting with one port, closing
  an outlet or the inlet, and that a network may have no open port.  §8's
  sentence on joining outlets head-on stays true and gets a pointer to
  the sphere.
- Decision 0086's task, 0270, gets one refinement: its layers are
  constant-thickness offsets (point 4), so its measurements are of the
  shipped shape.
- The 1.0 posts (task 0241) may show the vessels.  Their text must say
  `Head` is new and not promised.
- **Future expansions:**
  - Decision 0018 (vascular): an aneurysm dome or a blind end is a
    head; a public one helps.
  - Decision 0019 (agent SDK): the manifest lists `Head` (point 5).
  - Decision 0021 (flow restrictions): none.
  - Decision 0030 (simulation suite): a closed, insulated tank is a
    natural-convection and cool-down case.  No adapter change.
  - Decision 0035 (pipe-in-pipe): a layered head closes a layered pipe;
    a second fluid layer in a head stays out of scope, as in 0086.

## Verified vs. assumed

- **Checked in the code (2026-12-24):** `Assembly.add` and
  `Assembly.prepend` (`hexmesh/assembly/assembler.py`; `prepend` takes
  only a `Straight` today); `Drum`'s head profiles (`equipment.py`);
  DESIGN A7 and §8.
- **Assumed:** that the assembly accepts a network with no open port
  once a head can be prepended.  Task 0273 checks it and asks under
  *Questions for design* if the change is larger than allowing it.
  Also assumed: that at least the hemisphere passes 0017's limits,
  which RESEARCH §14.2's straight-edged numbers (0.577) suggest.
