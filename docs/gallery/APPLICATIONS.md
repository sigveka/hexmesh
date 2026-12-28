# Applications

Networks closer to a real model, built from the [features](FEATURES.md).  Each lists the fittings it uses, linked to their family.  [The gallery](../GALLERY.md) explains the numbers.

The examples closest to a real model.  They are networks starting at
equipment nozzles, ventilation ducting, cooling channels, an idealised
aorta, a rocket engine's oxidiser manifold, a lipid-nanoparticle
micromixer, a subsea pipeline read from a seabed survey, a buried
district-heating pipe, a race engine's exhaust header and intake
plenum, an idealised bronchial tree, a whisky pot still's neck, lyne
arm and worm, and two closed, insulated storage vessels: a sphere and a
tank with heads.

| Example | Shows | Cells | min SICN | min SJ | Build |
|---|---|---|---|---|---|
| [drum_nozzle](#drum_nozzle) | Line from a drum nozzle: a horizontal drum with a top nozzle, a riser, an elbow, a tee and CFD extensions on the open ends. | 10 272 | 0.150 | 0.331 | 6.4 s |
| [hvac_supply](#hvac_supply) | Ventilation supply run: a fan's round outlet, a flat duct through the building, and a square terminal. | 6 912 | 0.246 | 0.577 | 3.2 s |
| [hvac_branched](#hvac_branched) | Branched ventilation supply: a fan's round outlet, a flat main duct with three taps, and a bend at the end of the run. | 24 704 | 0.157 | 0.421 | 12.1 s |
| [cooling_channels](#cooling_channels) | Cooling channels: a supply pipe split by a wye into two flat rectangular channels, each returning to a round outlet. | 8 280 | 0.152 | 0.204 | 9.0 s |
| [pcf_line](#pcf_line) | A plant line from a PCF isometric: the network comes from the file, not from Python. | 35 712 | 0.062 | 0.258 | 17.1 s |
| [idealised_aorta](#idealised_aorta) | Idealised aorta: the arch with its three branches, the tapering descending and abdominal aorta, and the iliac bifurcation. | 40 448 | 0.089 | 0.133 | 29.5 s |
| [rocket_injector_manifold](#rocket_injector_manifold) | Rocket injector manifold: a liquid-oxygen ring feeding eight injector legs, supplied by an insulated feed line through a cavitating venturi. | 80 768 | 0.064 | 0.258 | 123.8 s |
| [micromixer](#micromixer) | Micromixer: a T-mixer for lipid nanoparticles, with a twisted mixing channel, at its real size in micrometres. | 10 112 | 0.146 | 0.577 | 29.9 s |
| [subsea_pipeline](#subsea_pipeline) | Subsea pipeline: an insulated flowline laid over a field of sand waves, read from a seabed survey, rising at its end into a riser. | 183 744 | 0.003 | 0.771 | 301.6 s |
| [district_heating](#district_heating) | District heating: a buried pre-insulated pipe, its soil meshed with it, turning a street corner. | 23 040 | 0.023 | 0.599 | 10.1 s |
| [exhaust_header](#exhaust_header) | Exhaust header: a race engine's 4-2-1 header, four equal-length primaries merging in pairs, then into one collector and a megaphone, in fluid, steel and heat-wrap regions. | 130 944 | 0.073 | 0.133 | 34.9 s |
| [intake_plenum](#intake_plenum) | Intake plenum: a race engine's rectangular plenum, fed by a round throttle body, with four round runners to the cylinder head. | 47 296 | 0.228 | 0.322 | 10.2 s |
| [bronchial_tree](#bronchial_tree) | Bronchial tree: the idealised symmetric airways of Weibel's model A, from the trachea through five generations of splits to 32 outlets. | 98 928 | 0.183 | 0.165 | 80.9 s |
| [pot_still](#pot_still) | Pot still: a whisky spirit still's pot, swan neck, lyne arm and copper worm, from the pot's dished bottom to the spirit outlet. | 99 328 | 0.018 | 0.339 | 92.8 s |
| [storage_sphere](#storage_sphere) | Storage sphere: a pressurised sphere of liquid, its steel shell and its insulation, closed all round. | 89 856 | 0.197 | 0.577 | 3.5 s |
| [storage_tank](#storage_tank) | Insulated storage tank: a horizontal cylinder with 2:1 ellipsoidal heads, its steel wall and its insulation, closed all round. | 130 176 | 0.260 | 0.577 | 5.1 s |

## drum_nozzle

**Line from a drum nozzle: a horizontal drum with a top nozzle, a riser, an elbow, a tee and CFD extensions on the open ends.**

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/drum_nozzle-dark.png"><img src="img/drum_nozzle.png" width="68%" alt="drum_nozzle"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/drum_nozzle_section-dark.png"><img src="img/drum_nozzle_section.png" width="29%" alt="drum_nozzle, inlet section"></picture></p>

`Drum` builds no geometry; it gives the nozzle face's pose (decision
0002).  `Assembly.from_nozzle` starts the network there, and the inlet
patch is named after the drum and nozzle (`water_D101_N1`).
`extend_open_ends` adds straight runs after every open outlet, sized in
diameters of each end; the nozzle end is never extended.

```bash
python3 -m hexmesh.examples.applications.drum_nozzle
```

Source: [hexmesh/examples/applications/drum_nozzle.py](https://github.com/sigveka/hexmesh/blob/main/hexmesh/examples/applications/drum_nozzle.py).

| Fittings | Volumes | Cells | min SICN | mean SICN | min SJ (where) | max aspect | Build |
|---|---|---|---|---|---|---|---|
| 7: Straight ×4, Elbow ×2, Tee | 134 | 10 272 | 0.150 | 0.381 | 0.331 (#2 Tee) | 12.5 | 6.4 s |

- **Open ends:** `water_D101_N1`, `water_outlet`, `water_vent`
- **Walls:** `water_wall`
- **Colours:** water blue; walls grey.
- **Parameters:** [`Straight`](../../docs/api/fittings.md#straight), [`Elbow`](../../docs/api/fittings.md#elbow), [`Tee`](../../docs/api/fittings.md#tee)
- **Fittings used:** Straight ×4 ([building networks](FEATURES.md#building-networks)), Elbow ×2 ([bends](FEATURES.md#bends)), Tee ([junctions](FEATURES.md#junctions))

## hvac_supply

**Ventilation supply run: a fan's round outlet, a flat duct through the building, and a square terminal.**

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/hvac_supply-dark.png"><img src="img/hvac_supply.png" width="68%" alt="hvac_supply"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/hvac_supply_section-dark.png"><img src="img/hvac_supply_section.png" width="29%" alt="hvac_supply, inlet section"></picture></p>

- A `Transition` takes the round fan outlet (Ø 0.3) to a 0.5 × 0.25
  duct.  Counts per side match (`n_arc` = `n_width` = `n_height`), so the
  two faces have the same mesh connectivity.
- The duct rises with an easy-way bend (`roll=0`: across the height).
  It turns along the ceiling with a two-cut mitred hard-way bend
  (`roll=90`: across the width, so its radius is checked against the
  half-width), and jogs sideways with a spline offset.
- A `Reducer` (rectangle → rectangle: half_w and half_h change on the
  H face) ends at a 0.3 × 0.3 square terminal, named `terminal`.
- The rectangles are H faces (the default since 0.4.0), their walls
  graded by `radial_grading` (the second cell from each wall over the first).

Patches: `air_inlet`, `air_terminal`, `air_wall`.

```bash
python3 -m hexmesh.examples.applications.hvac_supply
```

Source: [hexmesh/examples/applications/hvac_supply.py](https://github.com/sigveka/hexmesh/blob/main/hexmesh/examples/applications/hvac_supply.py).

| Fittings | Volumes | Cells | min SICN | mean SICN | min SJ (where) | max aspect | Build |
|---|---|---|---|---|---|---|---|
| 10: Straight ×5, Transition, Bend, MiterBend, SplinePipe, Reducer | 76 | 6 912 | 0.246 | 0.562 | 0.577 (#1 Transition) | 9.1 | 3.2 s |

- **Open ends:** `air_inlet`, `air_terminal`
- **Walls:** `air_wall`
- **Colours:** air blue; walls grey.
- **Parameters:** [`Straight`](../../docs/api/fittings.md#straight), [`Transition`](../../docs/api/fittings.md#transition), [`Bend`](../../docs/api/fittings.md#bend), [`MiterBend`](../../docs/api/fittings.md#miterbend), [`SplinePipe`](../../docs/api/fittings.md#splinepipe), [`Reducer`](../../docs/api/fittings.md#reducer)
- **Fittings used:** Straight ×5 ([building networks](FEATURES.md#building-networks)), Transition ([sections and transitions](FEATURES.md#sections-and-transitions)), Bend ([bends](FEATURES.md#bends)), MiterBend ([bends](FEATURES.md#bends)), SplinePipe ([bends](FEATURES.md#bends)), Reducer ([reducers and profiles](FEATURES.md#reducers-and-profiles))

## hvac_branched

**Branched ventilation supply: a fan's round outlet, a flat main duct with three taps, and a bend at the end of the run.**

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/hvac_branched-dark.png"><img src="img/hvac_branched.png" width="68%" alt="hvac_branched"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/hvac_branched_section-dark.png"><img src="img/hvac_branched_section.png" width="29%" alt="hvac_branched, inlet section"></picture></p>

- A `Transition` takes the round fan outlet (Ø 0.3) to a 0.5 × 0.25
  duct.  Every section has `N` cells per side, which the duct taps need
  too: a tap keeps the main's counts, so its port is class 0.
- Three duct taps.  A rectangular tap on the top (wide) face and a round
  tap on the bottom are each pillowed into their face (`add()`
  resolves the layout's tunables and the run length).  A full-width tap
  on the side (narrow) face is as tall as the duct, and its walls are
  all planes.  A pillowed tap on the narrow face of a 2:1 duct
  predicts a corner scaled Jacobian below 0.3 at any size and warns.
- The main turns sideways, away from the side tap, with a hard-way bend
  (its radius is checked against the half-width), and ends at `main_end`.
  Axial cells come from `axial_cell`; the taps' branches are named
  `supply_up`, `supply_down` and `supply_side`.

Limits: single-layer ducts only (no lagging through a tap); taps are
perpendicular.

Patches: `air_inlet`, `air_main_end`, `air_supply_up`,
`air_supply_down`, `air_supply_side`, `air_wall`.

```bash
python3 -m hexmesh.examples.applications.hvac_branched
```

Source: [hexmesh/examples/applications/hvac_branched.py](https://github.com/sigveka/hexmesh/blob/main/hexmesh/examples/applications/hvac_branched.py).

| Fittings | Volumes | Cells | min SICN | mean SICN | min SJ (where) | max aspect | Build |
|---|---|---|---|---|---|---|---|
| 14: Straight ×9, Transition, Tee ×3, Bend | 216 | 24 704 | 0.157 | 0.551 | 0.421 (#6 Tee) | 10.7 | 12.1 s |

- **Open ends:** `air_inlet`, `air_main_end`, `air_supply_down`, `air_supply_side`, `air_supply_up`
- **Walls:** `air_wall`
- **Colours:** air blue; walls grey.
- **Parameters:** [`Straight`](../../docs/api/fittings.md#straight), [`Transition`](../../docs/api/fittings.md#transition), [`Tee`](../../docs/api/fittings.md#tee), [`Bend`](../../docs/api/fittings.md#bend)
- **Fittings used:** Straight ×9 ([building networks](FEATURES.md#building-networks)), Transition ([sections and transitions](FEATURES.md#sections-and-transitions)), Tee ×3 ([junctions](FEATURES.md#junctions)), Bend ([bends](FEATURES.md#bends))

## cooling_channels

**Cooling channels: a supply pipe split by a wye into two flat rectangular channels, each returning to a round outlet.**

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/cooling_channels-dark.png"><img src="img/cooling_channels.png" width="68%" alt="cooling_channels"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/cooling_channels_section-dark.png"><img src="img/cooling_channels_section.png" width="29%" alt="cooling_channels, inlet section"></picture></p>

Each daughter of the 60° wye bends back parallel to the supply, then a
`Transition` flattens it into a 3:1 channel (0.12 × 0.04), the kind of
passage that cools a plate or a mould.  After the channel a second
`Transition` rounds it off again.  The circle's `n_arc` equals the
channel's `n_width` and `n_height`, so every transition is a plain sweep.
Outlets: `fluid_left_out`, `fluid_right_out`.

```bash
python3 -m hexmesh.examples.applications.cooling_channels
```

Source: [hexmesh/examples/applications/cooling_channels.py](https://github.com/sigveka/hexmesh/blob/main/hexmesh/examples/applications/cooling_channels.py).

| Fittings | Volumes | Cells | min SICN | mean SICN | min SJ (where) | max aspect | Build |
|---|---|---|---|---|---|---|---|
| 14: Straight ×7, Wye, Bend ×2, Transition ×4 | 180 | 8 280 | 0.152 | 0.435 | 0.204 (#1 Wye) | 8.3 | 9.0 s |

- **Open ends:** `fluid_inlet`, `fluid_left_out`, `fluid_right_out`
- **Walls:** `fluid_wall`
- **Colours:** fluid blue; walls grey.
- **Parameters:** [`Straight`](../../docs/api/fittings.md#straight), [`Wye`](../../docs/api/fittings.md#wye), [`Bend`](../../docs/api/fittings.md#bend), [`Transition`](../../docs/api/fittings.md#transition)
- **Fittings used:** Straight ×7 ([building networks](FEATURES.md#building-networks)), Wye ([junctions](FEATURES.md#junctions)), Bend ×2 ([bends](FEATURES.md#bends)), Transition ×4 ([sections and transitions](FEATURES.md#sections-and-transitions))

## pcf_line

**A plant line from a PCF isometric: the network comes from the file, not from Python.**

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/pcf_line-dark.png"><img src="img/pcf_line.png" width="68%" alt="pcf_line"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/pcf_line_section-dark.png"><img src="img/pcf_line_section.png" width="29%" alt="pcf_line, inlet section"></picture></p>

`SAMPLE` (`pcf_line.pcf`, shipped with the package, written for
hexmesh) is one insulated 100 mm line, A-100.  It leaves vessel V-101's
nozzle N1, passes a reducing tee to a 50 mm branch, then an elbow and a
concentric reducer to 80 mm.  Last come a bare flanged valve and a pipe.
`read_pcf` turns each component into a fitting, and `pipe` gives
each nominal bore its section.  With `insulation=True` the file's 50 mm
insulation is a third layer.  The valve is bare, so the insulation
stops one cell inside it from each side (`insulation_end`).
Patches: `*_V_101_N1` at the nozzle; the tee's branch and the line's
end are open ends named by the file.

```bash
python3 -m hexmesh.examples.applications.pcf_line
```

Source: [hexmesh/examples/applications/pcf_line.py](https://github.com/sigveka/hexmesh/blob/main/hexmesh/examples/applications/pcf_line.py).

| Fittings | Volumes | Cells | min SICN | mean SICN | min SJ (where) | max aspect | Build |
|---|---|---|---|---|---|---|---|
| 9: Straight ×6, Tee, Bend, Reducer | 357 | 35 712 | 0.062 | 0.273 | 0.258 (#1 Tee) | 30.9 | 17.1 s |

- **Open ends:** `fluid_A_100_end2`, `fluid_A_100_end3`, `fluid_V_101_N1`, `insulation_A_100_end2`, `insulation_A_100_end3`, `insulation_V_101_N1`, `steel_A_100_end2`, `steel_A_100_end3`, `steel_V_101_N1`
- **Walls:** `insulation_end`, `insulation_wall`, `steel_wall`
- **Interfaces:** `interface_fluid_steel`, `interface_steel_insulation`
- **Colours:** fluid blue, steel orange, insulation green; walls grey.
- **Parameters:** [`Straight`](../../docs/api/fittings.md#straight), [`Tee`](../../docs/api/fittings.md#tee), [`Bend`](../../docs/api/fittings.md#bend), [`Reducer`](../../docs/api/fittings.md#reducer)
- **Fittings used:** Straight ×6 ([building networks](FEATURES.md#building-networks)), Tee ([junctions](FEATURES.md#junctions)), Bend ([bends](FEATURES.md#bends)), Reducer ([reducers and profiles](FEATURES.md#reducers-and-profiles))

## idealised_aorta

**Idealised aorta: the arch with its three branches, the tapering descending and abdominal aorta, and the iliac bifurcation.**

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/idealised_aorta-dark.png"><img src="img/idealised_aorta.png" width="68%" alt="idealised_aorta"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/idealised_aorta_section-dark.png"><img src="img/idealised_aorta_section.png" width="29%" alt="idealised_aorta, inlet section"></picture></p>

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/idealised_aorta_cutaway-dark.png"><img src="img/idealised_aorta_cutaway.png" width="60%" alt="idealised_aorta, cut away"></picture></p>

A lumen-only model built from hexmesh's ordinary fittings.  A
`Reducer` makes the ascending aorta, `SplinePipe` pieces a slightly
non-planar arch, three `Tee`s the arch branches, `Reducer`s the
taper, and a `Wye` the iliac fork.  No patient data.

**Where each number comes from** (metres in the code; the sources'
centimetres here):

- **Thoracic aorta**, Mansouri et al. 2024 (`mansouri_and_kemerli_etal_2024`),
  Table 10, the Normal (Type I) idealised model, weighted averages of
  published cohorts:
  ascending diameter D1 3.17, arch D2 2.65, mid-descending D3 2.5;
  arch width W 7.95 and height H 4.06; transverse curvature R 12.2;
  sinotubular junction (STJ) to the arch's start L 2.6; STJ to the
  brachiocephalic artery a 7.62; brachiocephalic to left common carotid
  d1 1.68; left common carotid to left subclavian d2 3.44; branch
  diameters 1.47 (brachiocephalic), 0.97 (left common carotid), 1.14
  (left subclavian).
- **Abdominal aorta and iliacs**, Minichil et al. 2022
  (`minichil_and_tesfaye_etal_2022`), Table 1, all 136 adults (outer
  diameters on CT, so the lumen is slightly smaller): aortic hiatus 2.13,
  suprarenal 1.91, infrarenal 1.63, common iliac 1.11 (right) and 1.10
  (left), taken here as 1.10 for both.
- **Bifurcation angle**, Góes Junior et al. 2020
  (`goes_and_albuquerque_etal_2020`): about 44° in women at every age and
  45.5° in men aged 20–30; taken as 45°.

**Not from a source** (modelling choices, stated as such):
- the arch's centreline shape: a half-ellipse above the arch's start,
  bowed out of plane by the sagitta of R over the arch's width;
- **the arch is 1.2 × the cited W and H** (9.54 × 4.87).  At the cited
  size it can't carry three branches from straight tees.  Each needs
  about two branch diameters of straight run, and the spline joining two
  tees then turns tighter than the aorta's own radius, which
  `SplinePipe` rejects.  1.2 is the smallest scale tried (in steps of
  0.1) that builds;
- **the left common carotid and left subclavian move downstream** to
  10.96 and 14.14 from the STJ (cited 9.30 and 12.74).  A branch's tee
  starts at least half an arch diameter of curved arch after the
  previous one (`GAP`), so the spline between them can turn.  The
  brachiocephalic stays at its cited 7.62.  `PLACED` holds the
  positions;
- the descending thoracic (20 cm) and abdominal (13 cm) lengths and the
  common iliac length (5 cm): no normative centreline lengths were found
  with the sources above;
- the branches' outlet extensions (four branch diameters), which let a
  flow case's outlets sit away from the junctions.

**Idealised in hexmesh's terms:**
- the branches leave square to the arch, along its outward normal
  (Mansouri's angles to the arch are 84.8°, 73.3° and 69.8°; a `Tee`
  leans only downstream, and the arch branches lean toward the head);
- each tee's run is straight, along the arch's tangent at the branch,
  and the pieces between are splines on a smooth (Hermite) curve
  between the tees, not on the ellipse itself;
- the visceral and renal branches are left out;
- the iliacs leave the wye at the infrarenal diameter (a `Wye`'s
  daughters keep the inlet's section) and narrow to the common iliac
  diameter in a `Reducer` each: a stand-in for a fork with unequal
  daughters.

**Quality** (`n_arc` 8): the three arch tees warn, predicting min SJ
0.20, 0.14 and 0.15 (small branch ratios, r/R 0.37–0.56).  The left
common carotid's turn block also warns on non-orthogonality (70.6°), and
the wye on its crotch's (79°), as every wye does.  No cell
is inverted.

Inlet `aortic_root`; outlets `brachiocephalic`,
`left_common_carotid`, `left_subclavian`, `right_common_iliac` and
`left_common_iliac`, so a flow case can be set up from the patch names.

```bash
python3 -m hexmesh.examples.applications.idealised_aorta
```

Source: [hexmesh/examples/applications/idealised_aorta.py](https://github.com/sigveka/hexmesh/blob/main/hexmesh/examples/applications/idealised_aorta.py).

| Fittings | Volumes | Cells | min SICN | mean SICN | min SJ (where) | max aspect | Build |
|---|---|---|---|---|---|---|---|
| 24: Reducer ×7, SplinePipe ×4, Straight ×9, Tee ×3, Wye | 651 | 40 448 | 0.089 | 0.577 | 0.133 (#19 Wye) | 20.3 | 29.5 s |

- **Open ends:** `fluid_aortic_root`, `fluid_brachiocephalic`, `fluid_left_common_carotid`, `fluid_left_common_iliac`, `fluid_left_subclavian`, `fluid_right_common_iliac`
- **Walls:** `fluid_wall`
- **Colours:** fluid blue; walls grey.
- **Parameters:** [`Reducer`](../../docs/api/fittings.md#reducer), [`SplinePipe`](../../docs/api/fittings.md#splinepipe), [`Straight`](../../docs/api/fittings.md#straight), [`Tee`](../../docs/api/fittings.md#tee), [`Wye`](../../docs/api/fittings.md#wye)
- **Fittings used:** Reducer ×7 ([reducers and profiles](FEATURES.md#reducers-and-profiles)), SplinePipe ×4 ([bends](FEATURES.md#bends)), Straight ×9 ([building networks](FEATURES.md#building-networks)), Tee ×3 ([junctions](FEATURES.md#junctions)), Wye ([junctions](FEATURES.md#junctions))

## rocket_injector_manifold

**Rocket injector manifold: a liquid-oxygen ring feeding eight injector legs, supplied by an insulated feed line through a cavitating venturi.**

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/rocket_injector_manifold-dark.png"><img src="img/rocket_injector_manifold.png" width="68%" alt="rocket_injector_manifold"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/rocket_injector_manifold_section-dark.png"><img src="img/rocket_injector_manifold_section.png" width="29%" alt="rocket_injector_manifold, inlet section"></picture></p>

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/rocket_injector_manifold_cutaway-dark.png"><img src="img/rocket_injector_manifold_cutaway.png" width="60%" alt="rocket_injector_manifold, cut away"></picture></p>

A liquid-rocket engine's oxidiser reaches the injector through a
manifold: a ring around the injector that spreads the flow evenly to its
feeds.  Test stands and pressure-fed engines put a **cavitating venturi**
in the feed line.  Once its throat cavitates, the flow depends only on
the upstream pressure, so it fixes the mass flow and isolates the line
from chamber-pressure oscillations.

**The ring is a closed loop** (`Assembly.close`): nine tees, one for
the feed line and eight for the injector legs, joined by 40° bends, the
last bend closing back onto the ring's start.  The feed line is the
feed tee's branch, built outward to the tank end, `lox_inlet`.

**Where each number comes from:**
- **The line velocity** is the worked example's in Huzel and Huang,
  NASA SP-125 (`huzel_and_huang_1971`, p. 286): liquid oxygen at 79.4
  ft/s (24.2 m/s) in an 8 in. duct.
- **The venturi's divergent**, 8°, from the 6°–8° of a cavitating
  venturi patent for propellants (`us5647201`), within ISO 5167-4's
  7°–15° that hexmesh's venturi profile takes.

**Not from a source** (modelling choices, stated as such):
- **the engine:** 50 kN thrust, liquid oxygen and RP-1 at a mixture
  ratio of 2.35, specific impulse 280 s: 12.8 kg/s of oxygen
  (1141 kg/m³), 11.2 L/s;
- **the feed line** at the line velocity: 24.3 mm bore;
- **the ring and the injector legs at a third of it** (the ring slow, so
  the legs see the same pressure).  A 29.7 mm ring, each half carrying
  half the flow, and 14.9 mm legs, each an eighth;
- the venturi's throat at half the bore (β 0.5), the ring's 60 mm bend
  radius, the tees' 30 mm runs, the lengths of the feed line and legs;
- 1.5 mm steel everywhere, and 20 mm of foam insulation on the feed line
  only, starting two cells out from the ring (a stack change);
- the venturi necks every layer down with the bore, insulation
  included.  A real venturi body is straight outside: a simplification.

**Quality:** each injector tee warns: predicted min scaled Jacobian 0.258
below the 0.3 tier, at a branch ratio r/R of 0.5 ("no run length reaches
it").  Faster legs would be narrower and worse; the warning is the cost
of eight legs off a slow ring.  No cell is inverted.

Inlet `lox_inlet`; outlets `injector_1` … `injector_8`.  The
ring's start, `ring_start`, is closed: it isn't an open end.

```bash
python3 -m hexmesh.examples.applications.rocket_injector_manifold
```

Source: [hexmesh/examples/applications/rocket_injector_manifold.py](https://github.com/sigveka/hexmesh/blob/main/hexmesh/examples/applications/rocket_injector_manifold.py).

| Fittings | Volumes | Cells | min SICN | mean SICN | min SJ (where) | max aspect | Build |
|---|---|---|---|---|---|---|---|
| 31: Tee ×9, Bend ×10, Straight ×11, Reducer | 1487 | 80 768 | 0.064 | 0.370 | 0.258 (#14 Tee) | 44.4 | 123.8 s |

- **Open ends:** `insulation_lox_inlet`, `lox_injector_1`, `lox_injector_2`, `lox_injector_3`, `lox_injector_4`, `lox_injector_5`, `lox_injector_6`, `lox_injector_7`, `lox_injector_8`, `lox_lox_inlet`, `steel_injector_1`, `steel_injector_2`, `steel_injector_3`, `steel_injector_4`, `steel_injector_5`, `steel_injector_6`, `steel_injector_7`, `steel_injector_8`, `steel_lox_inlet`
- **Walls:** `insulation_end`, `insulation_wall`, `steel_wall`
- **Interfaces:** `interface_lox_steel`, `interface_steel_insulation`
- **Colours:** lox light blue, steel grey, insulation yellow; walls grey.
- **Parameters:** [`Tee`](../../docs/api/fittings.md#tee), [`Bend`](../../docs/api/fittings.md#bend), [`Straight`](../../docs/api/fittings.md#straight), [`Reducer`](../../docs/api/fittings.md#reducer)
- **Fittings used:** Tee ×9 ([junctions](FEATURES.md#junctions)), Bend ×10 ([bends](FEATURES.md#bends)), Straight ×11 ([building networks](FEATURES.md#building-networks)), Reducer ([reducers and profiles](FEATURES.md#reducers-and-profiles))

## micromixer

**Micromixer: a T-mixer for lipid nanoparticles, with a twisted mixing channel, at its real size in micrometres.**

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/micromixer-dark.png"><img src="img/micromixer.png" width="68%" alt="micromixer"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/micromixer_section-dark.png"><img src="img/micromixer_section.png" width="29%" alt="micromixer, inlet section"></picture></p>

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/micromixer_cutaway-dark.png"><img src="img/micromixer_cutaway.png" width="60%" alt="micromixer, cut away"></picture></p>

The lipid nanoparticles in mRNA vaccines form when a lipid-in-ethanol
stream meets an mRNA-in-water stream and the two mix fast.  Lab work
uses microfluidic mixers, T-junctions among them.  Production uses
T-mixers and impinging-jet mixers.  Scaling between the two by Reynolds
number is an open problem.

**The T is the engulfment benchmark's** (Bothe, Stemich and Warnecke 2006,
`bothe_and_stemich_etal_2006`, and their proceedings paper,
`bothe_and_stemich_etal_2006b`; experiments in Hoffmann, Schlüter and
Räbiger 2006, `hoffmann_and_schluter_etal_2006`):
- two inlets 100 µm wide and 100 µm deep, meeting head-on;
- a mixing channel 200 µm wide and 100 µm deep, leaving at right angles;
- their computational domain: inlets 400 µm long, mixing channel 1.5 mm.

Below a critical Reynolds number the two streams run side by side; above
it they engulf each other and mix.  Bothe et al. put the onset at a mean
velocity of about 1.1 m/s in water: Re ≈ 146 on the mixing channel's
hydraulic diameter (133 µm).

**In hexmesh's terms** the inlet line is the main, a 100 µm square duct.
The mixing channel is a **full-width duct tap** on its side: as deep as
the duct across, and 200 µm along the inlets' axis.  The tap keeps the
main's 8 cells per side, so the mixing channel's cells are 25 × 12.5 µm.

**Not from a source** (modelling choices, stated as such):
- **the twisted channel:** after the benchmark's 1.5 mm, the mixing
  channel twists one full turn over 2 mm (`Straight(twist=360)`), then
  runs straight for 1 mm to the outlet.  Twisted microchannels mix
  passively by swirl (e.g. `sivashankar_and_agambayev_etal_2016`, whose
  twist comes from stacked quarter-circle units rather than a twisted
  duct).  This one is inspired by them, not a copy;
- the counts (8 per side), a resolution for the picture rather than a
  converged mixing study (Bothe et al. used about a million cells).

**Quality:** no `validate()` warning.  The T's turn blocks hold the worst
cells (min scaled Jacobian 0.58, the full-width tap's limit).  The
largest aspect ratio, 12, is in the inlet straights.

Inlets `lipid_inlet` and `aqueous_inlet`; outlet `outlet`.

```bash
python3 -m hexmesh.examples.applications.micromixer
```

Source: [hexmesh/examples/applications/micromixer.py](https://github.com/sigveka/hexmesh/blob/main/hexmesh/examples/applications/micromixer.py).

| Fittings | Volumes | Cells | min SICN | mean SICN | min SJ (where) | max aspect | Build |
|---|---|---|---|---|---|---|---|
| 6: Straight ×5, Tee | 94 | 10 112 | 0.146 | 0.556 | 0.577 (#1 Tee) | 12.0 | 29.9 s |

- **Open ends:** `fluid_aqueous_inlet`, `fluid_lipid_inlet`, `fluid_outlet`
- **Walls:** `fluid_wall`
- **Colours:** fluid blue; walls grey.
- **Parameters:** [`Straight`](../../docs/api/fittings.md#straight), [`Tee`](../../docs/api/fittings.md#tee)
- **Fittings used:** Straight ×5 ([building networks](FEATURES.md#building-networks)), Tee ([junctions](FEATURES.md#junctions))

## subsea_pipeline

**Subsea pipeline: an insulated flowline laid over a field of sand waves, read from a seabed survey, rising at its end into a riser.**

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/subsea_pipeline-dark.png"><img src="img/subsea_pipeline.png" width="68%" alt="subsea_pipeline"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/subsea_pipeline_section-dark.png"><img src="img/subsea_pipeline_section.png" width="29%" alt="subsea_pipeline, inlet section"></picture></p>

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/subsea_pipeline_cutaway-dark.png"><img src="img/subsea_pipeline_cutaway.png" width="60%" alt="subsea_pipeline, cut away"></picture></p>

The example shows the **bathymetry reader**.  `read_bathymetry` takes a
seabed surface (here an XYZ point file) and a route of waypoints in plan,
drapes the route on the seabed, and returns a network model.
`to_assembly(spec, kinks="spline")` turns it into one `SplinePipe` that
follows the terrain.  The riser is then added to the imported network
like any other fitting: an imported assembly is an ordinary one.

**The seabed is generated, not downloaded:** the example writes a small
XYZ file to a temporary folder.  For real data, public bathymetry such
as GEBCO's grids reads the same way (`surface_format="geotiff"` or
`"netcdf"`).  The surface is a gentle slope with straight-crested sand
waves crossing the route at an angle.  Sand waves are a real concern for
subsea lines: they migrate, and can leave a pipeline spanning between
their crests.  From Dronkers 2024 (`dronkers_2024`, the Coastal Wiki
review):
- crest spacing "most often between 200 and 700 m": **300 m** here;
- mean height H ≈ 0.07 λ^0.8 (Flemming 2000, as cited there): **6.7 m**
  at λ = 300 m.

**Not from a source** (modelling choices, stated as such):
- the water depth (80 m at the start, 1 m deeper per 100 m), the crests'
  angle to the route (17°) and the route (three waypoints over 700 m,
  turning once);
- **the section, typical values for a wet-insulated flowline:** a
  10-inch line (273.1 mm outer diameter, 15.9 mm steel wall), a 3 mm
  anti-corrosion coating and 50 mm of polypropylene insulation;
- the riser: a bend of 5 m radius at the route's end, then 70 m straight
  up, stopping short of the surface (`riser_top`).  A real riser here
  would often be a flexible pipe with a different wall.  That needs a
  layer that changes material along the line (decision 0021's note of
  2026-11-12), so this riser keeps the flowline's section;
- 1.5 m axial cells: a pipeline-scale mesh.  The coating's cells are
  3 mm thick, so the aspect ratio reaches about 1000 and SICN is small.
  A flow case near the riser base would refine there.

**What the reader did:** the route was split into segments of at most
10 m (`max_segment_length`) so the spline follows the sand waves.  The
build's join tolerance came out relative to the network's size
(`model.report["tol_source"] == "relative"`, task 0138).

Ends `flowline_start` and `riser_top`.

```bash
python3 -m hexmesh.examples.applications.subsea_pipeline
```

Source: [hexmesh/examples/applications/subsea_pipeline.py](https://github.com/sigveka/hexmesh/blob/main/hexmesh/examples/applications/subsea_pipeline.py).

| Fittings | Volumes | Cells | min SICN | mean SICN | min SJ (where) | max aspect | Build |
|---|---|---|---|---|---|---|---|
| 5: Straight ×3, SplinePipe, Bend | 8092 | 183 744 | 0.003 | 0.062 | 0.771 (#3 Bend) | 982.8 | 301.6 s |

- **Open ends:** `coating_inlet`, `coating_riser_top`, `insulation_inlet`, `insulation_riser_top`, `oil_inlet`, `oil_riser_top`, `steel_inlet`, `steel_riser_top`
- **Walls:** `insulation_wall`
- **Interfaces:** `interface_coating_insulation`, `interface_oil_steel`, `interface_steel_coating`
- **Colours:** oil dark brown, steel grey, coating blue, insulation orange; walls grey.
- **Parameters:** [`Straight`](../../docs/api/fittings.md#straight), [`SplinePipe`](../../docs/api/fittings.md#splinepipe), [`Bend`](../../docs/api/fittings.md#bend)
- **Fittings used:** Straight ×3 ([building networks](FEATURES.md#building-networks)), SplinePipe ([bends](FEATURES.md#bends)), Bend ([bends](FEATURES.md#bends))

## district_heating

**District heating: a buried pre-insulated pipe, its soil meshed with it, turning a street corner.**

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/district_heating-dark.png"><img src="img/district_heating.png" width="68%" alt="district_heating"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/district_heating_section-dark.png"><img src="img/district_heating_section.png" width="29%" alt="district_heating, inlet section"></picture></p>

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/district_heating_cutaway-dark.png"><img src="img/district_heating_cutaway.png" width="60%" alt="district_heating, cut away"></picture></p>

A district-heating main is a steel service pipe, insulated with
polyurethane foam (PUR) inside a polyethylene casing, all bonded together
and buried (the single pipes of EN 253).  Heat lost to the ground is what
a model of it is usually for, so the soil is part of the mesh:
- a **square of near soil** around the casing, finely meshed, where the
  temperature changes fastest;
- a **rectangle of far soil** around that, to the domain's boundary, its
  cells growing outward (radial grading, `radial_grading`).

Every layer is a region of its own, with an interface to the next, so a
conjugate heat-transfer case can give each its conductivity.

**Typical values, not checked against the standard's table** (EN 253's
dimension table is not open).  A DN 100 service pipe, 114.3 mm × 3.6 mm
steel, in a 200 mm casing (a manufacturer's insulation series 1) with a
3.2 mm wall.

**Not from a source** (modelling choices, stated as such):
- the near soil 0.6 m square, the far soil 3.0 m wide and 2.4 m deep;
- **the pipe is centred in the soil.**  A buried pipe sits about a metre
  down, nearer the surface than the bottom of a heat-loss domain.  An
  off-centre pipe in a rectangle isn't a hexmesh section today;
- the run: 3 m, a 90° bend of 3 m radius, 3 m.

**The pair waits for a design.**  Real networks lay a supply and a
return pipe side by side, hot and cold.  Two pipes in one block of soil
is a section with two cores (a later stage of the project; this is its
first case).  Each pipe sits in its square of near soil, the two squares
side by side, and the far soil goes around both.  The far
layer then also carries the depth: thinner above the pair than below.

**Colours** mean something here: water red, steel grey, PUR yellow,
casing black, near soil light brown, far soil dark brown.

Ends `supply` and `house_side`.

```bash
python3 -m hexmesh.examples.applications.district_heating
```

Source: [hexmesh/examples/applications/district_heating.py](https://github.com/sigveka/hexmesh/blob/main/hexmesh/examples/applications/district_heating.py).

| Fittings | Volumes | Cells | min SICN | mean SICN | min SJ (where) | max aspect | Build |
|---|---|---|---|---|---|---|---|
| 3: Straight ×2, Bend | 350 | 23 040 | 0.023 | 0.256 | 0.599 (#1 Bend) | 126.9 | 10.1 s |

- **Open ends:** `casing_house_side`, `casing_supply`, `far_soil_house_side`, `far_soil_supply`, `near_soil_house_side`, `near_soil_supply`, `pur_house_side`, `pur_supply`, `steel_house_side`, `steel_supply`, `water_house_side`, `water_supply`
- **Walls:** `far_soil_wall`
- **Interfaces:** `interface_casing_near_soil`, `interface_near_soil_far_soil`, `interface_pur_casing`, `interface_steel_pur`, `interface_water_steel`
- **Colours:** water red, steel grey, pur yellow, casing black, near_soil light brown, far_soil dark brown; walls grey.
- **Parameters:** [`Straight`](../../docs/api/fittings.md#straight), [`Bend`](../../docs/api/fittings.md#bend)
- **Fittings used:** Straight ×2 ([building networks](FEATURES.md#building-networks)), Bend ([bends](FEATURES.md#bends))

## exhaust_header

**Exhaust header: a race engine's 4-2-1 header, four equal-length primaries merging in pairs, then into one collector and a megaphone, in fluid, steel and heat-wrap regions.**

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/exhaust_header-dark.png"><img src="img/exhaust_header.png" width="68%" alt="exhaust_header"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/exhaust_header_section-dark.png"><img src="img/exhaust_header_section.png" width="29%" alt="exhaust_header, inlet section"></picture></p>

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/exhaust_header_cutaway-dark.png"><img src="img/exhaust_header_cutaway.png" width="60%" alt="exhaust_header, cut away"></picture></p>

**The engine is illustrative** (`_engine.py`): an inline four with
90 mm bore spacing and 40 mm primaries, sized as such engines usually
are, not one engine's drawing.  `intake_plenum` is the same engine's
intake side.

**4-2-1:** the primaries of cylinders 1 and 4 merge in one wye, those
of 2 and 3 in another.  Those two cylinders fire 360° apart, so each
pulse finds the other primary quiet.  Each merged pipe widens to the
50 mm secondary, the secondaries merge in a third wye, and a 60 mm
collector leads to a megaphone opening to 90 mm.

**Equal primaries:** each primary is its wye's daughter, a 22.5° bend
back to vertical, a vertical run, a 90° bend toward the head and a
straight into the port.  The 2–3 wye sits nearer the head, so its
daughters are shorter and its verticals longer.  `build` raises the
1–4 wye until all four primaries agree to the micrometre:
`primary_lengths` gives them, about 797 mm from the wye's
bifurcation point to the port.

**Built from the tail:** a network grows from its first port, so the
assembly starts at the tail and splits toward the head.  The wyes are
used backwards: each wye's inlet is the merged outlet.  The open ends
are `tail` and `cyl1`…`cyl4`.

**The merge angle is 45°, blunter than a real collector's** (15–30°).
A wye's shells are at most 0.65 · R · tan(angle / 2) thick, and 40° is
the narrowest wye with shells.  1 mm of steel and 3 mm of heat wrap
(4 mm) pass that rule at 40° on the 20 mm primary (the limit there is
4.7 mm).  But at 40° OpenFOAM's `checkMesh` finds 24 faces in the
crotches skewed past its limit of 4 (4.4), and at 45° none (3.7).

**Quality:** `checkMesh` says "Mesh OK" (converted with
`-keepOrientation`: gmshToFoam's own orientation test would turn 4
valid hexes inside out).  The worst cells are in the wyes' shells.
Every wye warns that the ring at its crotch is predicted at about 81°
non-orthogonality, the wye layout's own figure at any angle (decision
0043 measures alternatives); `checkMesh` measures 79.8°.

```bash
python3 -m hexmesh.examples.applications.exhaust_header
```

Source: [hexmesh/examples/applications/exhaust_header.py](https://github.com/sigveka/hexmesh/blob/main/hexmesh/examples/applications/exhaust_header.py).

| Fittings | Volumes | Cells | min SICN | mean SICN | min SJ (where) | max aspect | Build |
|---|---|---|---|---|---|---|---|
| 29: Straight ×12, Reducer ×4, Wye ×3, Bend ×10 | 1460 | 130 944 | 0.073 | 0.591 | 0.133 (#20 Wye) | 16.1 | 34.9 s |

- **Open ends:** `gas_cyl1`, `gas_cyl2`, `gas_cyl3`, `gas_cyl4`, `gas_tail`, `steel_cyl1`, `steel_cyl2`, `steel_cyl3`, `steel_cyl4`, `steel_tail`, `wrap_cyl1`, `wrap_cyl2`, `wrap_cyl3`, `wrap_cyl4`, `wrap_tail`
- **Walls:** `wrap_wall`
- **Interfaces:** `interface_gas_steel`, `interface_steel_wrap`
- **Colours:** gas blue, steel orange, wrap green; walls grey.
- **Parameters:** [`Straight`](../../docs/api/fittings.md#straight), [`Reducer`](../../docs/api/fittings.md#reducer), [`Wye`](../../docs/api/fittings.md#wye), [`Bend`](../../docs/api/fittings.md#bend)
- **Fittings used:** Straight ×12 ([building networks](FEATURES.md#building-networks)), Reducer ×4 ([reducers and profiles](FEATURES.md#reducers-and-profiles)), Wye ×3 ([junctions](FEATURES.md#junctions)), Bend ×10 ([bends](FEATURES.md#bends))

## intake_plenum

**Intake plenum: a race engine's rectangular plenum, fed by a round throttle body, with four round runners to the cylinder head.**

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/intake_plenum-dark.png"><img src="img/intake_plenum.png" width="68%" alt="intake_plenum"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/intake_plenum_section-dark.png"><img src="img/intake_plenum_section.png" width="29%" alt="intake_plenum, inlet section"></picture></p>

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/intake_plenum_cutaway-dark.png"><img src="img/intake_plenum_cutaway.png" width="60%" alt="intake_plenum, cut away"></picture></p>

**The engine is illustrative** (`_engine.py`): the inline four of
`exhaust_header`, 90 mm bore spacing, 45 mm runners about 250 mm long,
a 60 mm throttle body.  Sized as such engines usually are, not one
engine's drawing.

**The plenum** is a rectangular duct, 120 × 80 mm.  The throttle body's
round section becomes the plenum's rectangle through a `Transition`.
Four round **duct taps** leave the plenum's top face one after another,
one bore spacing apart.  Each runner rises from its tap, bends 90°
toward the head and ends at its port.  The runners are 250 mm from the
plenum's face to the port.

**Not modelled:** a bellmouth inside the plenum (the tap would have to
reach into it), and walls: duct taps are single-layer, so this is the
air alone.  The plenum's far end is a closed wall face, the group
`air_plenum_end`.

**The plenum's section is O-H, not H:** an H rectangle puts a switch
leg at each of a tap's main ports, and four taps 90 mm apart don't fit
with them (each tap then takes 233 mm of the plenum).

Inlet `throttle`; outlets `port1`…`port4`.

```bash
python3 -m hexmesh.examples.applications.intake_plenum
```

Source: [hexmesh/examples/applications/intake_plenum.py](https://github.com/sigveka/hexmesh/blob/main/hexmesh/examples/applications/intake_plenum.py).

| Fittings | Volumes | Cells | min SICN | mean SICN | min SJ (where) | max aspect | Build |
|---|---|---|---|---|---|---|---|
| 19: Straight ×10, Transition, Tee ×4, Bend ×4 | 402 | 47 296 | 0.228 | 0.586 | 0.322 (#2 Tee) | 6.9 | 10.2 s |

- **Open ends:** `air_plenum_end`, `air_port1`, `air_port2`, `air_port3`, `air_port4`, `air_throttle`
- **Walls:** `air_wall`
- **Colours:** air blue; walls grey.
- **Parameters:** [`Straight`](../../docs/api/fittings.md#straight), [`Transition`](../../docs/api/fittings.md#transition), [`Tee`](../../docs/api/fittings.md#tee), [`Bend`](../../docs/api/fittings.md#bend)
- **Fittings used:** Straight ×10 ([building networks](FEATURES.md#building-networks)), Transition ([sections and transitions](FEATURES.md#sections-and-transitions)), Tee ×4 ([junctions](FEATURES.md#junctions)), Bend ×4 ([bends](FEATURES.md#bends))

## bronchial_tree

**Bronchial tree: the idealised symmetric airways of Weibel's model A, from the trachea through five generations of splits to 32 outlets.**

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/bronchial_tree-dark.png"><img src="img/bronchial_tree.png" width="68%" alt="bronchial_tree"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/bronchial_tree_section-dark.png"><img src="img/bronchial_tree_section.png" width="29%" alt="bronchial_tree, inlet section"></picture></p>

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/bronchial_tree_cutaway-dark.png"><img src="img/bronchial_tree_cutaway.png" width="60%" alt="bronchial_tree, cut away"></picture></p>

**Idealised, not a patient's airways.**  Weibel's model A
(`weibel_1963`) is a regular dichotomy: every airway splits into two
equal daughters, and each generation has one diameter and one length.
The sizes here are his, generations 0 (the trachea) to 5, as Makevnina
(`makevnina_2018`, Table 1) reprints them.  Real airways split
unequally and their sizes scatter about these means.

**Each split is a wye, then a reducer:** a `Wye`'s daughters keep its
inlet's section, so a `Reducer` just after each daughter narrows it
to the next generation's diameter.  The daughters diverge by 70°, and
each generation splits in a plane turned 90° from its parent's, as real
airways roughly do.  The whole tree is one loop over generations.

**Lengths:** a generation's length runs from its parent's split to its
own (the last generation's to its outlet): the wye's daughter, the
reducer, a straight and the next wye's run.  Weibel's lengths are kept
where those fit; `LENGTHENED` lists the generations where they don't.
A wye's daughters must be long enough to clear each other, and
generations 2 and 3 are short for their diameter.  So generation 2 is
26.3 mm, not 19.0; generation 3 is 17.8 mm, not 7.6; and generation 4
is 12.9 mm, not 12.7.  None of the tree's pieces touches another more
than two joints away.

**Quality:** OpenFOAM's `checkMesh` says "Mesh OK" (98 928 cells; max
skewness 2.1, non-orthogonality 75.9°).  Every wye warns that the ring
at its crotch is predicted at 75° non-orthogonality, the wye layout's
own figure (decision 0043 measures alternatives).

**Names:** the inlet is `trachea`; each outlet is named by its path,
`g5_` then `L` or `R` for each split from the trachea down, e.g.
`g5_LRRLR`.  The air is the only region (an airway's wall is not a
pipe wall).

See `hexmesh.examples.networks.bifurcation_tree` for the two-level,
one-diameter tree that shows how wyes and bends connect.

```bash
python3 -m hexmesh.examples.applications.bronchial_tree
```

Source: [hexmesh/examples/applications/bronchial_tree.py](https://github.com/sigveka/hexmesh/blob/main/hexmesh/examples/applications/bronchial_tree.py).

| Fittings | Volumes | Cells | min SICN | mean SICN | min SJ (where) | max aspect | Build |
|---|---|---|---|---|---|---|---|
| 128: Straight ×35, Wye ×31, Reducer ×62 | 2004 | 98 928 | 0.183 | 0.639 | 0.165 (#68 Wye) | 8.3 | 80.9 s |

- **Open ends:** `air_g5_LLLLL`, `air_g5_LLLLR`, `air_g5_LLLRL`, `air_g5_LLLRR`, `air_g5_LLRLL`, `air_g5_LLRLR`, `air_g5_LLRRL`, `air_g5_LLRRR`, `air_g5_LRLLL`, `air_g5_LRLLR`, `air_g5_LRLRL`, `air_g5_LRLRR`, `air_g5_LRRLL`, `air_g5_LRRLR`, `air_g5_LRRRL`, `air_g5_LRRRR`, `air_g5_RLLLL`, `air_g5_RLLLR`, `air_g5_RLLRL`, `air_g5_RLLRR`, `air_g5_RLRLL`, `air_g5_RLRLR`, `air_g5_RLRRL`, `air_g5_RLRRR`, `air_g5_RRLLL`, `air_g5_RRLLR`, `air_g5_RRLRL`, `air_g5_RRLRR`, `air_g5_RRRLL`, `air_g5_RRRLR`, `air_g5_RRRRL`, `air_g5_RRRRR`, `air_trachea`
- **Walls:** `air_wall`
- **Colours:** air blue; walls grey.
- **Parameters:** [`Straight`](../../docs/api/fittings.md#straight), [`Wye`](../../docs/api/fittings.md#wye), [`Reducer`](../../docs/api/fittings.md#reducer)
- **Fittings used:** Straight ×35 ([building networks](FEATURES.md#building-networks)), Wye ×31 ([junctions](FEATURES.md#junctions)), Reducer ×62 ([reducers and profiles](FEATURES.md#reducers-and-profiles))

## pot_still

**Pot still: a whisky spirit still's pot, swan neck, lyne arm and copper worm, from the pot's dished bottom to the spirit outlet.**

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/pot_still-dark.png"><img src="img/pot_still.png" width="68%" alt="pot_still"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/pot_still_section-dark.png"><img src="img/pot_still_section.png" width="29%" alt="pot_still, inlet section"></picture></p>

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/pot_still_cutaway-dark.png"><img src="img/pot_still_cutaway.png" width="60%" alt="pot_still, cut away"></picture></p>

**Illustrative dimensions**, of a small distillery's spirit still, not
any distillery's.  **The pot** (`pot`) is 1.6 m across and 0.8 m
tall, closed below by a 2:1 ellipsoidal `Head` (`bottom`).  Its shoulder
(`shoulder_1` to `shoulder_4`) rises into the swan neck's 250 mm
bore: four cone reducers of equal length, the wall turning from
70° off the axis at the pot to 20° at the neck.  A `Reducer` keeps the
copper 3 mm at both ends, which a `Profile` (every radius scaled)
can't.  The outer cone is the flattest the quality limits allow: at 70°
the cells' non-orthogonality is 69.9° (`OUTLINE_NONORTH_WARN` 70°),
and at 80° the worst scaled Jacobian falls to 0.17.  The pot's 1.6 m
section has the network's `n_arc` 8, so its cells are coarse: about
100 mm round the wall.  The copper there is 3 mm thick, so its cells'
SICN is low (0.018 in the outer cone, where SICN weighs their aspect),
while their scaled Jacobian stays at 0.34 or above.

The swan neck (`neck`) is a reducer, narrowing to the lyne arm's
150 mm.  A bend turns it over, and the lyne arm runs 2.5 m sloping down
5°.  A bend takes it down into the worm tub, where a reducer narrows it
to the worm's 100 mm.  A bend
turns it into the worm: a helix of four turns, 1.2 m across with a
250 mm pitch.  Below the worm, a reducer narrows it to 50 mm, and a
straight runs out of the tub (outlet `spirit`).

**Two regions:** the vapour (`vapour`) and a 3 mm copper wall
(`copper`), the same thickness at every bore.  The worm is shown
**without its tub**: the water around it would be a pipe inside a tank,
which hexmesh can't mesh yet.

**The worm is a true helix:** a `SplinePipe` through 32 points per
turn of the exact helix, clamped to the helix's tangent at both ends,
within 2e-4 bore of it.  The worm's geometry is the one checked in the
[helical-pipe validation case](../../validation/helical_pipe/README.md),
which builds its coil this way and checks it for laminar flow.  The worm's helix
starts where the bend into it ends, with the bend's direction, so the
helix is placed from the network rather than the network from it.

```bash
python3 -m hexmesh.examples.applications.pot_still
```

Source: [hexmesh/examples/applications/pot_still.py](https://github.com/sigveka/hexmesh/blob/main/hexmesh/examples/applications/pot_still.py).

| Fittings | Volumes | Cells | min SICN | mean SICN | min SJ (where) | max aspect | Build |
|---|---|---|---|---|---|---|---|
| 16: Straight ×4, Reducer ×7, Bend ×3, SplinePipe, Head | 4079 | 99 328 | 0.018 | 0.332 | 0.339 (#1 Reducer) | 65.9 | 92.8 s |

- **Open ends:** `copper_spirit`, `vapour_spirit`
- **Walls:** `copper_wall`
- **Interfaces:** `interface_vapour_copper`
- **Colours:** vapour blue, copper orange; walls grey.
- **Parameters:** [`Straight`](../../docs/api/fittings.md#straight), [`Reducer`](../../docs/api/fittings.md#reducer), [`Bend`](../../docs/api/fittings.md#bend), [`SplinePipe`](../../docs/api/fittings.md#splinepipe), `Head`
- **Fittings used:** Straight ×4 ([building networks](FEATURES.md#building-networks)), Reducer ×7 ([reducers and profiles](FEATURES.md#reducers-and-profiles)), Bend ×3 ([bends](FEATURES.md#bends)), SplinePipe ([bends](FEATURES.md#bends)), Head

## storage_sphere

**Storage sphere: a pressurised sphere of liquid, its steel shell and its insulation, closed all round.**

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/storage_sphere-dark.png"><img src="img/storage_sphere.png" width="68%" alt="storage_sphere"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/storage_sphere_section-dark.png"><img src="img/storage_sphere_section.png" width="29%" alt="storage_sphere, inlet section"></picture></p>

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/storage_sphere_cutaway-dark.png"><img src="img/storage_sphere_cutaway.png" width="60%" alt="storage_sphere, cut away"></picture></p>

**Illustrative dimensions**, not any plant's: 4 m inside, a 25 mm steel
shell and 100 mm of mineral wool.  Supports, legs and nozzles are left
out.

**Two heads on the equator** (decision 0087): the network starts at the
equator, a circular O-H face through the centre.  One hemispherical
`Head` is added upwards from it and the other is prepended
downwards, so the start is closed from both sides and the network has
no open end.  Each head is half a cubed sphere: an inner block on the
face's core, side blocks on its ring and a cap.  Every layer is a shell
of constant thickness, and the nodes of every wall and material
interface are on their exact spheres.  `Head` is new and not
promised for 1.0.

**Three regions:** the liquid (`liquid`), the shell (`steel`) and
the insulation (`insulation`).  The outer wall is the only boundary
(`insulation_wall`), and the two interfaces are named as everywhere.

**The physics it suits** (not run here): a closed tank cooling through
its insulation, natural convection in the liquid against the cooling
shell, and conduction through steel and wool, a conjugate case.

```bash
python3 -m hexmesh.examples.applications.storage_sphere
```

Source: [hexmesh/examples/applications/storage_sphere.py](https://github.com/sigveka/hexmesh/blob/main/hexmesh/examples/applications/storage_sphere.py).

| Fittings | Volumes | Cells | min SICN | mean SICN | min SJ (where) | max aspect | Build |
|---|---|---|---|---|---|---|---|
| 2: Head ×2 | 32 | 89 856 | 0.197 | 0.667 | 0.577 (#0 Head) | 11.8 | 3.5 s |

- **Open ends:** 
- **Walls:** `insulation_wall`
- **Interfaces:** `interface_liquid_steel`, `interface_steel_insulation`
- **Colours:** liquid blue, steel grey, insulation yellow; walls grey.
- **Parameters:** `Head`
- **Fittings used:** Head ×2

## storage_tank

**Insulated storage tank: a horizontal cylinder with 2:1 ellipsoidal heads, its steel wall and its insulation, closed all round.**

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/storage_tank-dark.png"><img src="img/storage_tank.png" width="68%" alt="storage_tank"></picture> <picture><source media="(prefers-color-scheme: dark)" srcset="img/storage_tank_section-dark.png"><img src="img/storage_tank_section.png" width="29%" alt="storage_tank, inlet section"></picture></p>

<p><picture><source media="(prefers-color-scheme: dark)" srcset="img/storage_tank_cutaway-dark.png"><img src="img/storage_tank_cutaway.png" width="60%" alt="storage_tank, cut away"></picture></p>

**Illustrative dimensions**, not any maker's: 1.5 m inside, 4 m between
the seams, a 10 mm steel wall and 100 mm of insulation.  Saddles and
nozzles are left out.

**A drum of three fittings** (decision 0087): the network starts at the
left seam, a `Straight` runs 4 m to the right seam, a 2:1
ellipsoidal `Head` closes it there, and another is prepended at the
start.  The network has no open end.  Each head is half a cubed sphere
fitted to the ellipse: its inner block is lowered until the corner
cells keep a cube's angles.  Every layer is a shell of constant
thickness: the steel and insulation surfaces are the ellipse's offset
curves, which aren't ellipses, and their nodes are on them exactly.
`Head` is new and not promised for 1.0.

**Three regions:** the water (`water`), the wall (`steel`) and the
insulation (`insulation`).  The outer wall is the only boundary
(`insulation_wall`).

**The physics it suits** (not run here): a hot-water store left to stand,
its stratification and cool-down through the insulation; or a cold
store warming up.  Natural convection in the water and conduction
through the wall, a conjugate case.

```bash
python3 -m hexmesh.examples.applications.storage_tank
```

Source: [hexmesh/examples/applications/storage_tank.py](https://github.com/sigveka/hexmesh/blob/main/hexmesh/examples/applications/storage_tank.py).

| Fittings | Volumes | Cells | min SICN | mean SICN | min SJ (where) | max aspect | Build |
|---|---|---|---|---|---|---|---|
| 3: Straight, Head ×2 | 45 | 130 176 | 0.260 | 0.674 | 0.577 (#1 Head) | 9.6 | 5.1 s |

- **Open ends:** 
- **Walls:** `insulation_wall`
- **Interfaces:** `interface_steel_insulation`, `interface_water_steel`
- **Colours:** water blue, steel grey, insulation yellow; walls grey.
- **Parameters:** [`Straight`](../../docs/api/fittings.md#straight), `Head`
- **Fittings used:** Straight ([building networks](FEATURES.md#building-networks)), Head ×2

---

Generated 2026-12-28 from hexmesh fb4f7ff, gmsh 4.12.1, Python 3.12.3, 8 CPUs, 1 job(s).
