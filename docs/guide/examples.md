# Examples

The examples shipped in `hexmesh.examples`, by family; the [gallery](../GALLERY.md) shows their meshes.

Every example is a runnable module that writes `<name>.msh` to the
current directory:

```bash
python3 -m hexmesh.examples.fittings.smooth_bend
```

**[The gallery](../GALLERY.md)** shows them with images, cell counts and
quality numbers, on three pages:
- **[features](../gallery/FEATURES.md)**, by family, with the API
  sections for their parameters and the validation cases that cover them;
- **[applications](../gallery/APPLICATIONS.md)**, with the
  [fittings](glossary.md#fitting "One piece of a network: a Straight, Bend, Tee, Wye, Reducer …")
  each uses;
- the **[validation cases](../gallery/VALIDATION.md)**.

Regenerate it with `python3 docs/gallery/build.py` (needs `vtk`).

| Family | Examples (`hexmesh.examples.…`) |
|---|---|
| Bends | `fittings.smooth_bend`, `fittings.miter_bend`, `fittings.spline_pipe` |
| Reducers and profiles | `fittings.reducer_network`, `fittings.stenosis` |
| Junctions | `fittings.tee`, `fittings.equal_tee`, `fittings.wye`, `fittings.junction_walls` |
| Sections and transitions | `sections.rect_duct`, `sections.duct_transition`, `sections.duct_switch` |
| Layers | `sections.insulated_pipe`, `sections.insulated_route`, `sections.layer_outlines`, `sections.lagged_duct`, `sections.insulated_transition`, `sections.insulated_tee`, `sections.insulated_network` |
| Grading and resolution | `sections.graded_bend` |
| Building networks | `fittings.loop`, `networks.pipe_network`, `networks.pipe_rack`, `networks.distribution_tree`, `networks.bifurcation_tree`, `networks.skewed_network` |
| Applications | `applications.drum_nozzle`, `applications.hvac_supply`, `applications.hvac_branched`, `applications.cooling_channels`, `applications.pcf_line`, `applications.idealised_aorta`, `applications.rocket_injector_manifold`, `applications.micromixer`, `applications.subsea_pipeline`, `applications.district_heating`, `applications.exhaust_header`, `applications.intake_plenum`, `applications.bronchial_tree`, `applications.pot_still`, `applications.storage_sphere`, `applications.storage_tank` |

---

**Next:** [Current limitations](limitations.md) · [Back to the guide](../GUIDE.md)
