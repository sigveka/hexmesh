# hexmesh

```text
       _.-------._
   .-''     |     ''-.
 .'  \      |      /  '.     _                                         _
/     +-----+-----+     \   | |__   ___  __  __  _ __ ___   ___  ___  | |__
|     |     |     |     |   | '_ \ / _ \ \ \/ / | '_ ` _ \ / _ \/ __| | '_ \
|-----+-----+-----+-----|   | | | |  __/  >  <  | | | | | |  __/\__ \ | | | |
|     |     |     |     |   |_| |_|\___| /_/\_\ |_| |_| |_|\___||___/ |_| |_|
\     +-----+-----+     /
 '.  /      |      \  .'    structured all-hex meshes for pipe networks
   '-..     |     ..-'
       '---------'
```

![Python ≥ 3.11](docs/badges/python.svg)
![gmsh 4.12 – 5](docs/badges/gmsh.svg)
![OpenFOAM v1912 · v2406](docs/badges/openfoam.svg)
![version 0.9.0](docs/badges/version.svg)
![BSD 3-Clause](docs/badges/licence.svg)

**Structured all-hex meshes for pipe and duct networks, junctions included.**
No tetrahedra, no pyramids, no hanging nodes: conformal by construction,
with fluid, wall and insulation as separate regions for conjugate heat
transfer.  A network with its junctions, walls and insulation takes a
short script and seconds, where blocking one junction by hand takes
hours ([Why hexmesh?](docs/WHY.md)).

**For** plant piping, ventilation ducts, cooling channels, vascular
models, subsea lines and district heating, all in
[the gallery](docs/gallery/APPLICATIONS.md); meshed for OpenFOAM first,
and for other solvers by export.

<p>
<picture>
<source media="(prefers-color-scheme: dark) and (prefers-reduced-motion: reduce)" srcset="docs/gallery/img/hero-dark.png">
<source media="(prefers-reduced-motion: reduce)" srcset="docs/gallery/img/hero.png">
<source media="(prefers-color-scheme: dark)" srcset="docs/gallery/img/hero-dark.webp" type="image/webp">
<source srcset="docs/gallery/img/hero.webp" type="image/webp">
<img src="docs/gallery/img/hero.png" width="66%" alt="An insulated header with a tee and a wye, a quarter cut away to show the fluid's O-grid core, the steel wall and the insulation, all hexahedra; animated, the mesh fades into the temperature as hot water fills the cold network">
</picture>
<picture><source media="(prefers-color-scheme: dark)" srcset="docs/gallery/img/insulated_tee_section-dark.png"><img src="docs/gallery/img/insulated_tee_section.png" width="30%" alt="Cross-section: O-grid fluid core, steel wall, insulation"></picture>
</p>

<sub>Hot water entering a cold insulated network: fluid, steel and
insulation in one conformal hex mesh.  80 °C water at Re 300 (laminar),
chtMultiRegionFoam, 100 minutes simulated.  An illustration, not a
validation result.</sub>

<!-- readme:features:start -->
- **All-hex everywhere**, including tees, wyes and duct taps.
- **Exact walls:** every wall node on the true surface.
- **Multi-region:** fluid, steel, insulation, with conformal interfaces.
- **Cell count exact before meshing** (`cell_count()`).
- **Writes OpenFOAM cases:** patches, regions, conjugate heat transfer setup.
- **Same connectivity across a parameter sweep**, for studies and surrogates.
<!-- readme:features:end -->

## Get started

```bash
pip install https://github.com/sigveka/hexmesh/releases/download/v0.9.0/hexmesh-0.9.0-py3-none-any.whl
hexmesh estimate example      # the exact cell count of a shipped network, per fitting
```

[![Open in Colab](docs/badges/colab.svg)](https://colab.research.google.com/github/sigveka/hexmesh/blob/main/docs/notebooks/try-hexmesh.ipynb)
**No install:** mesh the insulated tee in your browser, in about a minute.

| You want to | Start with |
|---|---|
| mesh a pipe network in Python | [Your first network](docs/guide/first-network.md) |
| run a CFD simulation on the mesh | [Your first simulation](docs/guide/first-simulation.md) |
| mesh a PCF isometric, without code | [From an isometric, without code](docs/guide/pcf-without-code.md) |
| let an agent drive it | [With an agent](#with-an-agent) |
| run a validation case, or volunteer one | [Validate or volunteer](#validate-or-volunteer) |
| change hexmesh itself | [The contributing guide](CONTRIBUTING.md) |

A venv, Windows, and the other setups: [Install](#install).

**See it first: [the gallery](docs/GALLERY.md).**  Every example with its mesh, its
cell quality and the code that made it:

| [Features](docs/gallery/FEATURES.md) | [Applications](docs/gallery/APPLICATIONS.md) | [Validation](docs/gallery/VALIDATION.md) | [Studies](docs/guide/studies.md) |
|---|---|---|---|
| [<picture><source media="(prefers-color-scheme: dark)" srcset="docs/gallery/img/wye-dark.png"><img src="docs/gallery/img/wye.png" alt="A wye: a pipe splitting into two at 60 degrees, all hexahedra"></picture>](docs/gallery/FEATURES.md) | [<picture><source media="(prefers-color-scheme: dark)" srcset="docs/gallery/img/idealised_aorta-dark.png"><img src="docs/gallery/img/idealised_aorta.png" alt="An idealised aorta: the arch with its three branches"></picture>](docs/gallery/APPLICATIONS.md#idealised_aorta) | [<picture><source media="(prefers-color-scheme: dark)" srcset="validation/stenosis/figure-dark.png"><img src="validation/stenosis/figure.png" alt="The stenosis case: reattachment length against the DNS"></picture>](docs/gallery/VALIDATION.md) | [<picture><source media="(prefers-color-scheme: dark)" srcset="docs/gallery/img/study_bend_sweep-dark.png"><img src="docs/gallery/img/study_bend_sweep.png" alt="Nine bends of a parameter sweep, with the same cells in each"></picture>](docs/guide/studies.md) |
| bends, reducers, junctions, ducts, layers | an aorta, ventilation, a PCF line, cooling channels | each case's mesh, gates and result | one mesh topology, many variants |

---

## A short script, one checked mesh

```python
from hexmesh import Assembly, Bend, PipeSpec, Session, Straight, Tee

pipe = (PipeSpec(n_arc=6)
        .core("fluid", radius=0.1, n_radial=5, first_cell=0.01)
        .shell("steel", dR=0.008, n_radial=2)
        .shell("insulation", dR=0.04, n_radial=3))

with Session("insulated_tee"):
    asm = Assembly(pipe, direction=[1, 0, 0], up=[0, 0, 1])
    asm.add(Straight(0.5, n_layers=8))
    main, branch = asm.add(Tee(branch_length=0.3, branch_radius=0.06))
    asm.add(main, Straight(0.5, n_layers=8), names=["main_end"])
    bend = asm.add(branch, Bend(radius=0.3, angle=90, n_layers=10))
    asm.add(bend, Straight(0.3, n_layers=6), names=["branch_end"])
    print(asm.cell_count())                   # exact, before any geometry
    asm.write_openfoam("insulated_tee.msh")   # then gmshToFoam
```

<!-- readme:metrics:start -->
What it gives (the gallery's `hexmesh.examples.sections.insulated_tee`):

| cells (predicted = meshed) | regions | min scaled Jacobian (where) | min SICN | build |
|---|---|---|---|---|
| 13 164 = 13 164 | fluid · steel · insulation | 0.32 (the tee) | 0.11 | 11.5 s |

<sub>gmsh 4.12.1, one core, 2026-12-26.  Every example's numbers: [the gallery](docs/GALLERY.md).</sub>
<!-- readme:metrics:end -->

Doubling every density parameter doubles the nodes in each direction:
**8× the cells**, as for any structured 3-D mesh.

**One density per network:** `n_arc` and `n_radial` are the same in every pipe of a
connected network ([Current limitations](docs/guide/limitations.md)).

---

## From plant data (PCF)

<picture><source media="(prefers-color-scheme: dark)" srcset="docs/gallery/img/pcf_isometric_and_mesh-dark.png"><img src="docs/gallery/img/pcf_isometric_and_mesh.png" alt="The sample PCF line drawn as an isometric, beside the hexahedral mesh hexmesh builds from it."></picture>

- **Reads PCF isometrics** (the piping component file most plant-design
  tools export) and builds the network: no geometry to redraw.
- **Insulation** where the file says; **patches** named after its
  components (`TEE_1`, `A_100_end3`), so a result traces back.
- **Every error names** the component and its line in the file.

From Python: [Reading plant data](docs/guide/plant-data.md).  With
commands only: [From an isometric, without code](docs/guide/pcf-without-code.md).

---

## With an agent

| An agent reads | What it gets |
|---|---|
| `hexmesh manifest` | the whole tool in one document: commands and how they chain, each fitting's support, the limits, the error codes, what is validated |
| any command with `--json` | one envelope, `{command, ok, result, version}`; every error with a stable code |

It follows a loop: check, estimate, advise, apply, build
([the picture](docs/guide/cli.md#the-loop)).  A whole session, every
number as the commands return it: [An agent session](docs/guide/cli.md#an-agent-session).

---

## Validated, with the numbers

<!-- readme:validation:start -->
**12 accepted, 2 missed, 2 in progress**; 4 export checks pass.

Each case is meshed by hexmesh, solved with OpenFOAM, and judged by grid
convergence against gates set in advance.

| Case | Reference | Result | Status |
|---|---|---|---|
| Laminar Hagen–Poiseuille pipe | exact (V1) | Δp and u_max extrapolated within 0.05 % of Poiseuille (+0.049 %, −0.009 %) | ✅ accepted |
| Solid rod with uniform heat generation | exact (V1) | centre ΔT extrapolated within 0.01 % (uniform and graded cells) | ✅ accepted |
| Conduction through a heated multi-layer cylinder | exact (V1) | temperatures extrapolated within 0.001 %; second order in every region | ✅ accepted |
| Heated multi-layer pipe with laminar flow (full CHT) | exact (V1) | Nu extrapolated +0.08 % from 48/11; shell ΔTs within 0.001 % | ✅ accepted |
| Womersley flow (pulsatile laminar pipe flow) | exact (V1) | profile error at most 0.31 % of u_c at every phase | ✅ accepted |
| Laminar flow in rectangular ducts (aspect ratios 1, 2, 4) | exact (V1) | f·Re extrapolated within 0.011 % at aspect ratios 1, 2 and 4 (H section) | ✅ accepted |
| Manufactured solutions for conduction on every fitting | manufactured (V1) | L2 error falls on all 16 fittings; 5 converge at the straight's order | ✅ accepted |
| Smooth cosine constriction, Re = 500 | DNS (V2), Varghese et al. 2007 | reattachment 10.97 D vs the database's 11.03 D (−0.5 %) | ✅ accepted |
| Fully developed turbulent pipe flow, k-ω SST | simulation (V2), El Khoury et al. 2013 | f within 2.5 % of McKeon at three Re; 3.3 % with wall functions | ✅ accepted |
| Pulsatile flow through the cosine constriction (Varghese et al., Part 2) | DNS (V2), Varghese et al. 2007 | throat peak −1.3 % from the DNS at peak flow; all five flow features reproduced | ✅ accepted |
| Turbulent flow in a 90° bend, k-ω SST, against the PTB LDA | experiment (V3), Straka et al. 2020 | velocity within 0.060–0.096 U_b RMS of the LDA; K 0.262 (Ito 0.263); level 3 open | 🔄 in progress |
| Laminar flow in a 90° square-duct bend, Re 790 | experiment (V3), Taylor et al. 1981 | peak velocity where measured at six stations; U/V_c converging (GCI ≤ 0.05 %) | ✅ accepted |
| Laminar flow in a helical pipe (the SIET coil) | experiment (V3), De Amicis et al. 2014 | f within 0.6 % of Ito, Re 1800–3000; order 1.8–1.9; GCI ≤ 1.4 % | ✅ accepted |
| Taylor bubble rising in stagnant liquid | experiment (V3), Nogueira et al. 2006 | film thickness within 3 %; rise speed 8–10 % slow, missing its 5 % gate | ⚠️ missed |
| Thermal mixing in a T-junction (Vattenfall) | experiment (V3), OECD Nuclear Energy Agency 2009 | 0.29 M-cell level reported; the gates wait for k = 2, open to volunteers | 🔄 in progress |
| Equal-diameter 90° tee: loss coefficients, k-ω SST | experiment (V3), Štigler et al. 2014 | ξ_MGb 0.459 vs 0.437 measured, within gate; ξ_PG 0.605 vs 0.50, missed by 0.105 | ⚠️ missed |
| Turbulent rectangular ducts against the KTH DNS, with a volunteer card | simulation (V2) | | 📋 planned |

**Export checks**: does a mesh arrive intact in another code?  One consumer per format; each passes or fails.

| Check | Format | Consumer | Result | Status |
|---|---|---|---|---|
| code_saturne: the .unv export checked end to end | `.unv` I-DEAS universal: datasets 2411, 2412, 2477 (Hex8) | code_saturne 9.2.0 | reads every cell and group; laminar Poiseuille Δp converges at order 2.05 to +0.18 % | ✅ passes |
| FEniCSx: second-order export checked end to end | `.msh` 4.1 (Hex8, Hex27) | FEniCSx (dolfinx) v0.11.0 | Q2 on Hex27 converges at order 2.78–2.98 (straight, bend, tee); Hex8, exact wall flux: 2.0–2.6 | ✅ passes |
| Nek5000: the second-order export checked end to end | `.msh` gmsh MSH 2.2 ASCII, read by Nek5000's gmsh2nek (Hex27) | Nek5000 v19.0 | reads every Hex27 element and boundary face; Poiseuille: spectral in N, order 4 in h | ✅ passes |
| SU2: the .su2 export checked end to end | `.su2` SU2 native ASCII (NDIME 3, VTK cell types) (Hex8) | SU2 v8.6.0 | reads every hexahedron and marker; Poiseuille Δp, u_max converge at order 2.02 to +0.26 % | ✅ passes |
<!-- readme:validation:end -->

Categories, the coverage matrix (which features are validated and which
aren't yet) and every case's mesh: [the gallery's Validation page](docs/gallery/VALIDATION.md).

---

## Install

```bash
pip install https://github.com/sigveka/hexmesh/releases/download/v0.9.0/hexmesh-0.9.0-py3-none-any.whl
hexmesh doctor        # is this installation ready?
```

Python ≥ 3.11; `pip` brings gmsh, numpy and scipy.  Three setups, by
what you want to do:

| You want to | Setup | Its page |
|---|---|---|
| mesh pipe networks, write OpenFOAM cases, run studies | [Use hexmesh](#use-hexmesh): the wheel | [Installation](docs/guide/install.md) |
| run the validation cases, or volunteer a run | [Validate or volunteer](#validate-or-volunteer): a clone, OpenFOAM (Docker is enough) | [Running the validation cases](validation/README.md#what-you-need) |
| change hexmesh itself | [Develop](#develop): a clone, the test tools | [Contributing](CONTRIBUTING.md#working-on-the-code) |

### Use hexmesh

The wheel above, in a venv.  [Installation](docs/guide/install.md)
has the Windows lines, the optional extras, what the package holds and
how to check it works.

### Validate or volunteer

The validation cases need **a clone, not `pip install`**: they live in
the repository's `validation/` folder, not in the package.  To
volunteer a run, start with
[the step-by-step guide](validation/VOLUNTEERS.md#step-by-step): every
command from the clone to the checked result, for Linux, macOS and
Windows.  To run any case,
[the validation guide](validation/README.md#what-you-need).

### Develop

```bash
git clone https://github.com/sigveka/hexmesh && cd hexmesh
pip install -e ".[dev]"       # in a venv: + pytest, pytest-xdist, jsonschema, matplotlib
python3 -m pytest -q          # the fast suite, in parallel: a few minutes
python3 tools/local_check.py  # OpenFOAM, which CI doesn't run: about 5 minutes with Docker
```

The rest is in [the contributing guide](CONTRIBUTING.md).

### Platforms

| Runs on | Linux | macOS | Windows |
|---|---|---|---|
| meshing | yes | yes | yes |
| studies and validation, OpenFOAM in Docker | yes | yes | yes (Docker Desktop or Rancher Desktop) |
| studies and validation, installed OpenFOAM | yes | — | WSL only |

### Stability

From 1.0, nothing promised breaks until 2.0.  What is promised is
listed in [`docs/api-1.0.json`](docs/api-1.0.json), generated from the
code and checked by a test.  Every breaking change is marked
**Breaking** in the [changelog](CHANGELOG.md), with what to do.  The
whole policy, and what is importable but not promised:
[Stability](docs/STABILITY.md).

---

## Documentation

| Page | What it holds |
|---|---|
| [Website](https://sigveka.github.io/hexmesh/) | all of these pages as a website, with a sidebar and each page's contents, built from `main` |
| [Guide](docs/GUIDE.md) | a learning path and chapters: every fitting, cross-sections, physical groups, OpenFOAM output, studies, plant data |
| [API](API.md) | the reference |
| [Gallery](docs/GALLERY.md) | every example with its mesh, quality numbers and the code, on three pages: features by family, applications, validation cases |
| [Stability](docs/STABILITY.md) | what 1.0 promises, and what isn't promised |
| [Why hexmesh?](docs/WHY.md) | the case for structured all-hex networks, and when not to use hexmesh |
| [Design](DESIGN.md) | the rules every fitting follows: interfaces first, fittings as fills, conformal by construction |
| [Contributing](CONTRIBUTING.md) | reporting a bug, asking for a feature, and how changes are made: decisions first |
| [Ask or report](https://github.com/sigveka/hexmesh/issues/new/choose) | questions in [Discussions](https://github.com/sigveka/hexmesh/discussions/categories/q-a); bugs and networks that won't mesh as issues, from a form |

---

## Licence

hexmesh is released under the [BSD 3-Clause licence](LICENSE).

That licence covers hexmesh's own code.  Its dependencies keep theirs:
- **gmsh** is GPL-2.0-or-later (with an exception for some bundled
  meshers).  hexmesh doesn't ship gmsh; you install it.  If you
  distribute hexmesh together with gmsh, for example inside a product,
  the GPL's terms apply to that combination.  gmsh's authors offer
  commercial licences for other uses.
- **Planned, optional:** IfcOpenShell, for the IFC reader, is LGPL.
- **OpenFOAM**, used to run the cases, is GPL-3.0.
- **Validation reference data** (e.g. the Purdue stenosis DNS) isn't
  redistributed here.  The case scripts download it at run time, under
  its owners' terms.

## Citing

If you use hexmesh in your work, please cite it.  GitHub's **Cite this
repository** button gives APA and BibTeX from [CITATION.cff](CITATION.cff).
