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
![gmsh 4.12](docs/badges/gmsh.svg)
![OpenFOAM v1912 · v2406](docs/badges/openfoam.svg)
![version 0.9.0](docs/badges/version.svg)
![BSD 3-Clause](docs/badges/licence.svg)

**Structured all-hex meshes for pipe and duct networks, junctions included.**
No tetrahedra, no pyramids, no hanging nodes: conformal by construction,
with fluid, wall and insulation as separate regions for conjugate heat
transfer.  A network with its junctions, walls and insulation takes a
short script and seconds, where blocking one junction by hand takes
hours ([Why hexmesh?](docs/WHY.md)).

<p>
<picture>
<source media="(prefers-color-scheme: dark) and (prefers-reduced-motion: reduce)" srcset="docs/gallery/img/hero-dark.png">
<source media="(prefers-reduced-motion: reduce)" srcset="docs/gallery/img/hero.png">
<source media="(prefers-color-scheme: dark)" srcset="docs/gallery/img/hero-dark.webp" type="image/webp">
<source srcset="docs/gallery/img/hero.webp" type="image/webp">
<img src="docs/gallery/img/hero.png" width="66%" alt="An insulated header with a tee and a wye, a quarter cut away to show the fluid's O-grid core, the steel wall and the insulation, all hexahedra; animated, the mesh fades into the temperature as hot water fills the cold network">
</picture>
<img src="docs/gallery/img/insulated_tee_section.png" width="30%" alt="Cross-section: O-grid fluid core, steel wall, insulation">
</p>

<sub>Hot water entering a cold insulated network: fluid, steel and
insulation in one conformal hex mesh.  80 °C water at Re 300 (laminar),
chtMultiRegionFoam, 100 minutes simulated.  An illustration, not a
validation result; rebuilt by <code>docs/gallery/hero_run.py</code>.</sub>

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
| [![A wye: a pipe splitting into two at 60 degrees, all hexahedra](docs/gallery/img/wye.png)](docs/gallery/FEATURES.md) | [![An idealised aorta: the arch with its three branches](docs/gallery/img/idealised_aorta.png)](docs/gallery/APPLICATIONS.md#idealised_aorta) | [![The stenosis case: reattachment length against the DNS](validation/stenosis/figure.png)](docs/gallery/VALIDATION.md) | [![Nine bends of a parameter sweep, with the same cells in each](docs/gallery/img/study_bend_sweep.png)](docs/guide/studies.md) |
| bends, reducers, junctions, ducts, layers | an aorta, ventilation, a PCF line, cooling channels | each case's mesh, gates and result | one mesh topology, many variants |

---

## Ten lines, one checked mesh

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

<sub>gmsh 4.12.1, one core, 2026-12-14.  Every example's numbers: [the gallery](docs/GALLERY.md).</sub>
<!-- readme:metrics:end -->

Doubling every density parameter doubles the nodes in each direction:
**8× the cells**, as for any structured 3-D mesh.

**One density per network:** `n_arc` and `n_radial` are the same in every pipe of a
connected network ([Current limitations](docs/guide/limitations.md)).

---

## From plant data (PCF)

![The sample PCF line drawn as an isometric, beside the hexahedral mesh hexmesh builds from it.](docs/gallery/img/pcf_isometric_and_mesh.png)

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
Each case is meshed by hexmesh, solved with OpenFOAM, and judged by grid
convergence against gates set in advance.

| Case | Reference | Result | Status |
|---|---|---|---|
| Laminar Hagen–Poiseuille pipe | exact (V1) | Δp and u_max extrapolated within 0.05 % of Poiseuille at the realised flow (+0.049 %, −0.009 %) | ✅ accepted |
| Solid rod with uniform heat generation | exact (V1) | centre ΔT extrapolated within 0.01 % (uniform and graded cells) | ✅ accepted |
| Conduction through a heated multi-layer cylinder | exact (V1) | temperatures extrapolated within 0.001 %; second order in every region | ✅ accepted |
| Heated multi-layer pipe with laminar flow (full CHT) | exact (V1) | Nu extrapolated +0.08 % from 48/11; shell ΔTs within 0.001 % | ✅ accepted |
| Womersley flow (pulsatile laminar pipe flow) | exact (V1) | profile error at most 0.31 % of u_c at every phase | ✅ accepted |
| Laminar flow in rectangular ducts (aspect ratios 1, 2, 4) | exact (V1) | f·Re extrapolated within 0.011 % at aspect ratios 1, 2 and 4 (H section) | ✅ accepted |
| Manufactured solutions for conduction on every fitting | manufactured (V1) | L2 error falls on all 16 fittings; 5 converge at the straight's order, the rest reported | ✅ accepted |
| Smooth cosine constriction, Re = 500 | DNS (V2), Varghese et al. 2007 | reattachment 10.97 D vs the database's 11.03 D (−0.5 %) | ✅ accepted |
| Fully developed turbulent pipe flow, k-ω SST | simulation (V2), El Khoury et al. 2013 | f within 2.5 % of McKeon et al. at three Re; within 3.3 % with wall functions | ✅ accepted |
| Pulsatile flow through the cosine constriction (Varghese et al., Part 2) | DNS (V2), Varghese et al. 2007 | throat peak at peak flow −1.3 % from the DNS; the five flow features of its §3.1 as in the DNS | ✅ accepted |
| Turbulent flow in a 90° bend, k-ω SST, against the PTB LDA | experiment (V3), Straka et al. 2020 | two levels, time-accurate to steady: at 450 k cells within 0.060–0.096 U_b RMS of the LDA at six planes, peaks on the measured side; K 0.262 (Ito 0.263); level 3 left for volunteers | 🔄 in progress |
| Laminar flow in a 90° square-duct bend, Re 790 | experiment (V3), Taylor et al. 1981 | peak velocity at the measured position at six stations; peak U/V_c converging (GCI ≤ 0.05 %) | ✅ accepted |
| Laminar flow in a helical pipe (the SIET coil) | experiment (V3), De Amicis et al. 2014 | f within 0.6 % of Ito at n_arc 24 (Re 1800 to 3000), converging at order 1.8 to 1.9; GCI at most 1.4 % | ✅ accepted |
| Taylor bubble rising in stagnant liquid | experiment (V3), Nogueira et al. 2006 | film thickness within 3 % of the measured at k = 2; rise speed 8–10 % slow, beside Viana's correlation | ⚠️ missed |
| Thermal mixing in a T-junction (Vattenfall) | experiment (V3), OECD Nuclear Energy Agency 2009 | k = 1 (0.29 M cells) run here and reported; the gates are judged at k = 2, a run open to volunteers and not yet done | 🔄 in progress |
| Equal-diameter 90° tee: loss coefficients, k-ω SST | experiment (V3), Štigler et al. 2014 | ξ_MGb 0.459 against 0.437 measured (gate 0.025); ξ_PG 0.605 against 0.50 missed (gate 0.03), at every level; whether the gap is the model and set-up or the mesh is open: y+ fell with each level, and the finer levels with the wall cell held fixed are not yet run | ⚠️ missed |
| Turbulent rectangular ducts against the KTH DNS, with a volunteer card | simulation (V2) | | 📋 planned |

**Export checks**: does a mesh arrive intact in another code?  One consumer per format; each passes or fails.

| Check | Format | Consumer | Result | Status |
|---|---|---|---|---|
| code_saturne: the .unv export checked end to end | `.unv` I-DEAS universal: datasets 2411, 2412, 2477 (Hex8) | code_saturne 9.2.0 | code_saturne 9.2.0 reads every cell and group of the .unv; laminar Poiseuille Δp converges at order 2.05 to +0.18 % | ✅ passes |
| FEniCSx: second-order export checked end to end | `.msh` 4.1 (Hex8, Hex27) | FEniCSx (dolfinx) v0.11.0 | Q2 on Hex27 converges at L2 order 2.78–2.98 on the straight, bend and tee; on Hex8, with the exact wall's flux, 2.0–2.6 | ✅ passes |
| Nek5000: the second-order export checked end to end | `.msh` gmsh MSH 2.2 ASCII, read by Nek5000's gmsh2nek (Hex27) | Nek5000 v19.0 | Nek5000 v19.0 reads every Hex27 element, boundary and periodic face through gmsh2nek; the start-up of Poiseuille converges spectrally in N to the geometry's error, order 4 in h with curved edges (u_c −3.3e-6) | ✅ passes |
| SU2: the .su2 export checked end to end | `.su2` SU2 native ASCII (NDIME 3, VTK cell types) (Hex8) | SU2 v8.6.0 | SU2 v8.6.0 reads every hexahedron and marker of the .su2; laminar Poiseuille Δp and u_max converge at order 2.02 to +0.26 % | ✅ passes |
<!-- readme:validation:end -->

Categories, the coverage matrix (which features are validated and which
aren't yet) and every case's mesh: [the gallery's Validation page](docs/gallery/VALIDATION.md).

---

## Install

Three setups.  Pick by what you want to do: each one says what you get,
and how to check that it works.

| You want to | Setup | What you need |
|---|---|---|
| mesh pipe networks, write OpenFOAM cases, run studies | [Use hexmesh](#use-hexmesh) | Python, `pip` |
| run the validation cases, or volunteer a run | [Validate or volunteer](#validate-or-volunteer) | a **clone of the repository**, OpenFOAM (Docker is enough) |
| change hexmesh itself | [Develop](#develop) | a clone, the test tools |

Python ≥ 3.11 and gmsh ≥ 4.12 for all three.  `pip` brings gmsh, numpy
and scipy.  An existing gmsh installation (e.g. from your system's
package manager) is used as is.  Tested with gmsh 4.12.1 (the reference
the gallery and validation cases use) and with the version `pip install`
gives today; CI runs both.

The commands below are written for Linux and macOS (`python3`).  **On
Windows (PowerShell)**, write `python` (or `py`) for `python3`, and
activate a venv with `.\.venv\Scripts\Activate.ps1` in place of
`source .venv/bin/activate`.

### Use hexmesh

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install https://github.com/sigveka/hexmesh/releases/download/v0.9.0/hexmesh-0.9.0-py3-none-any.whl
                              # this release's wheel: no git needed
pip install "hexmesh @ git+https://github.com/sigveka/hexmesh@v0.9.0"   # or: this release, from git
```

**You get** the `hexmesh` package:
- the assembly API, the writers (`.msh` for gmsh and OpenFOAM) and the
  importers (PCF, bathymetry);
- `hexmesh.study` for parameter studies;
- the 35 gallery examples as `hexmesh.examples`;
- the `hexmesh` command;
- types (`py.typed`): `mypy` or Pyright checks your script's calls
  before a long meshing run ([the API reference](docs/api/network.md#types-hexmeshtypes)).

Run `hexmesh` with no arguments for where to start:

```bash
hexmesh                                    # what it does, and the commands to try
hexmesh estimate example                   # the shipped example: its exact cell count
hexmesh preview example --out view.png     # a drawing of it
hexmesh build example --out mesh.msh       # its mesh
hexmesh doctor                             # is this installation ready?
```

Each command prints Markdown (it pastes into an issue or an email) and
ends with what to do next; `--json` gives JSON for scripts and agents.
`hexmesh study` runs parameter studies (`hexmesh-study`, its old name,
still works).

**You don't get** the validation cases, the volunteer tool, the tests
or the docs: they live in the repository, not in the package (see the
next setup).  Neither do you get OpenFOAM.  hexmesh writes OpenFOAM's input
without it.  To *run* a case or a study's solves, install OpenFOAM
yourself (Docker is enough; [running the validation cases](validation/README.md#what-you-need)).

**Other solvers:** `write("….unv")`, `"….su2"` or `"….cgns"` writes
gmsh's other formats with the group names.  They are **experimental**:
checked in code_saturne and SU2 (the groups, the hex cells, a laminar
solve), not in Fluent or STAR-CCM+; a Fluent `.msh` is not a gmsh
`.msh` ([Other solvers](docs/guide/solvers.md#other-solvers-experimental)).

**Check it works**, from any folder:

```bash
hexmesh --version
python3 -m hexmesh.examples.fittings.equal_tee
```

The second command meshes an equal tee in a few seconds, writes
`equal_tee.msh` (about 1 MB) in the current folder and prints:

```text
equal_tee.msh: 8000 cells (predicted 8000), min SICN 0.167
  groups: fluid, fluid_branch_end, fluid_inlet, fluid_main_end, fluid_wall
```

**Optional extras**, added in brackets (`pip install "hexmesh[study] @ …"`,
or `pip install -e ".[study]"` from a clone):

| Extra | Adds | For |
|---|---|---|
| `[bathymetry]` | rasterio, xarray, fiona, shapely | GeoTIFF and NetCDF seabed surfaces, shapefile routes |
| `[study]` | psutil | studies that see other runs on any system |
| `[preview]` | matplotlib | `hexmesh preview` images |
| `[gallery]` | vtk, Pillow, jsonschema | building the gallery's images (from a clone) |

### Validate or volunteer

> **To volunteer a run, start with the
> [step-by-step guide](validation/VOLUNTEERS.md#step-by-step):**
> every command from the clone to the checked result, for Linux, macOS
> and Windows, with what each prints.  Its try-out takes about a minute.

The validation cases, and the levels
[open to volunteers](validation/VOLUNTEERS.md), are **not in the
package**:
- they are 12 MB of case drivers, reference data and results in the
  repository's `validation/` folder;
- a volunteer's mesh is also checked against the exact code of a tag.

So this setup needs a clone, and every `validation` command runs **from
the clone's top folder**.  After a plain `pip install`, `python3 -m
validation…` fails with `ModuleNotFoundError: No module named 'validation'`.

```bash
git clone https://github.com/sigveka/hexmesh && cd hexmesh
#   to volunteer: git clone --branch volunteer-5 …, the one tag every
#   open level runs from
python3 -m venv .venv && source .venv/bin/activate
pip install -e . jsonschema   # hexmesh from this clone, with gmsh, numpy, scipy;
                              # jsonschema for `check`
```

**You get** everything in [Use hexmesh](#use-hexmesh), from the clone,
plus the cases and their one front door, `python3 -m validation`
(`py -m validation` on Windows).  **You also need
OpenFOAM v2406.**  The easiest way is
[Docker](https://docs.docker.com/get-started/get-docker/): the image
downloads itself on the first run (about 1.5 GB).  Apptainer and an
installed OpenFOAM work too ([running the validation cases](validation/README.md#what-you-need)).

**Check it works**, from the clone's top folder:

```bash
python3 -m validation                    # where to start
python3 -m validation doctor             # Python, NumPy, gmsh, Docker, disk: each problem with its fix
python3 -m validation run poiseuille     # the try-out: about 30 s once the image is downloaded
```

`run` meshes and solves the coarse Poiseuille pipe with OpenFOAM in
Docker on 2 processes, checks the result as the maintainers would, and
ends with the verdict and what to do next.  Rerun the same command to
continue after a stop.  `python3 -m validation list` shows every case,
and `show <case>` its sheet.

**Windows:**
- Write `py -m validation` for `python3 -m validation`.  On a cluster,
  a level's `job.sh` needs bash; on Windows, `run` does the same.
- Set a runner for every case with `$env:HEXMESH_OPENFOAM = "docker:opencfd/openfoam-default:2406"`
  (PowerShell's form of `export HEXMESH_OPENFOAM=…`).
- Start the Docker engine first (Docker Desktop, or Rancher Desktop
  with `dockerd`).  If it isn't running, hexmesh says the runner "could
  not run" and shows Docker's own error.
- Use a `--dir` outside OneDrive: Windows may refuse to delete a folder
  that OneDrive has synced, and `prepare` deletes and remakes its case.
- Keep a laptop from sleeping during a run.  Sleep pauses Docker and
  the solver.

### Develop

```bash
git clone https://github.com/sigveka/hexmesh && cd hexmesh
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"       # + pytest, pytest-xdist, jsonschema, matplotlib
python3 -m pytest -q          # the fast suite, in parallel: a few minutes
python3 tools/local_check.py  # OpenFOAM, which CI doesn't run: about 5 minutes with Docker
```

**You get** the previous setup plus the test tools.  The suite's
opt-in parts (`-m slow`: the wheel built and installed into a fresh
venv; `-m openfoam`: cases with an installed OpenFOAM), the pre-commit
hook, the docs site and the rules for a pull request are in
[the contributing guide](CONTRIBUTING.md).

### Platforms

| | Linux | macOS | Windows |
|---|---|---|---|
| meshing | yes | yes | yes |
| studies and validation, OpenFOAM in Docker | yes | yes | yes (Docker Desktop or Rancher Desktop) |
| studies and validation, installed OpenFOAM | yes | — | WSL only |

### Stability

**From 1.0, nothing promised breaks until 2.0.**  Before 1.0 a change
to what is promised is still possible; every breaking change is marked
**Breaking** in the [changelog](CHANGELOG.md), with what to do.

- **What is promised** is listed in
  [`docs/api-1.0.json`](docs/api-1.0.json), generated from the code and
  checked by a test:
  - the names in the `__all__` of `hexmesh`, `hexmesh.agent`,
    `hexmesh.assembly`, `hexmesh.core`, `hexmesh.errors`,
    `hexmesh.interchange`, `hexmesh.interchange.importers`, `hexmesh.io`,
    `hexmesh.study` and `hexmesh.units`, with every argument and default;
  - the saved description's schema (`hexmesh schema`), the CLI's
    commands and JSON envelope, and the manifest's format;
  - every error, warning and notice code.

  In 1.x a name, argument or code may be added, never removed or
  renamed.  A name may be deprecated (it warns) and is removed in 2.0
  at the earliest.
- **Importable but not promised:** everything else.  These are easy to
  reach, so they are named here:
  - `hexmesh.sections` (the face builders);
  - `hexmesh.io.writers` (use `hexmesh.io`);
  - `hexmesh.assembly.fittings` (use `hexmesh` or `hexmesh.assembly`);
  - the shapes' outline methods (`corner`, `ring_corner`, `extent`,
    `period`, …);
  - the junctions' block-layout methods (`layout`, `skeleton`, `wall`);
  - the constructors of `Interface` and `FillResult`;
  - any module or name starting with `_`.

  The network document isn't in 1.0.
- **Saved descriptions** (`Assembly.save`, `to_dict`) carry a format
  version.  An older one either loads, migrated on load (version 1's
  `rot` in radians is converted to degrees), or fails with
  `description_version_unsupported`, naming its version.  It is never
  misread.
- **Error codes are stable.**  A code may be added; removing or renaming
  one is a breaking change.
- **Limits may move.**  A limit's value (`hexmesh.assembly.limits`) and
  its level (warning or error) may change in 1.x as measurements justify.
  Loosening one isn't noted; tightening one, or turning a warning into an
  error, is noted in the CHANGELOG under *Behaviour*, with the
  measurement.  The limits' codes are only added.
- **Meshes are reproducible.**  The same description, hexmesh version,
  gmsh version and system give the same mesh, byte for byte; every
  gallery example is checked.  A change that moves nodes is noted in
  the CHANGELOG.

*Background:* [decision 0042](docs/decisions/0042-road-to-1-0.md) (the promise) · [decision 0032](docs/decisions/0032-network-interchange.md) (saved descriptions)

---

## Documentation

| Page | What it holds |
|---|---|
| [Website](https://sigveka.github.io/hexmesh/) | all of these pages as a website, with a sidebar and each page's contents, built from `main` |
| [Guide](docs/GUIDE.md) | a learning path and chapters: every fitting, cross-sections, physical groups, OpenFOAM output, studies, plant data |
| [API](API.md) | the reference |
| [Gallery](docs/GALLERY.md) | every example with its mesh, quality numbers and the code, on three pages: features by family, applications, validation cases |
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
