# hexmesh user guide

hexmesh builds structured all-hex meshes for CFD pipe networks on
[GMSH](https://gmsh.info/).  You describe a network as fittings (straight
runs, bends, tees, wyes, reducers, duct transitions …) and hexmesh meshes
it in hexahedra only, conformal by construction, for OpenFOAM or any
other finite-volume solver.  The project overview is the
[README](../README.md); every signature is in [API.md](../API.md).

```mermaid
flowchart LR
  accTitle: Which page to start with
  accDescr: From what you want to do to your setup and your first page. With the wheel: mesh in Python starts at Your first network, simulate at Your first simulation, a PCF file without code at From an isometric, an agent at With an agent. With a clone: validate or volunteer starts at validation/README, changing hexmesh at CONTRIBUTING.
  want([I want to…]) --> wheel[pip install the wheel]
  want --> clone[git clone]
  wheel -->|mesh in Python| p1[Your first network]
  wheel -->|simulate| p2[Your first simulation]
  wheel -->|PCF, no code| p3[From an isometric]
  wheel -->|an agent| p4[With an agent]
  clone -->|validate, volunteer| p5[validation/README]
  clone -->|change hexmesh| p6[CONTRIBUTING]
```

| You want to | Start with |
|---|---|
| mesh a pipe network in Python | [Your first network](guide/first-network.md) |
| run a CFD simulation on the mesh | [Your first simulation](guide/first-simulation.md) |
| mesh a PCF isometric, without code | [From an isometric, without code](guide/pcf-without-code.md) |
| let an agent drive it | [With an agent](../README.md#with-an-agent) |
| run a validation case, or volunteer one | [validation/README](../validation/README.md) |
| change hexmesh itself | [CONTRIBUTING](../CONTRIBUTING.md) |

A word you don't know: the [glossary](guide/glossary.md).

## Learning path

| Step | Read | You will |
|---:|---|---|
| 1 | [Installation](guide/install.md) | install hexmesh and check it with `hexmesh doctor` |
| 2 | [Concepts](guide/concepts.md) | see what you describe, what you get, and what you tune, in figures |
| 3 | [Your first network](guide/first-network.md) | mesh a pipe, a tee and a bend in one script, and see how it works |
| 4 | [Building networks](guide/networks.md) | use every fitting, branch, and save a network |
| 5 | [Cross-sections and resolution](guide/sections.md) | add walls and insulation, ducts, and choose the cell count |
| 6 | [Into a solver](guide/solvers.md) | name the patches and write for OpenFOAM or another solver |
| 7 | [Your first simulation](guide/first-simulation.md) | run the elbow in OpenFOAM to a converged result and look at it in ParaView |

Then, as you need them: [plant data](guide/plant-data.md) (or [from an
isometric, without code](guide/pcf-without-code.md)),
[parameter studies](guide/studies.md), the [`hexmesh` command](guide/cli.md),
and [what to watch](guide/what-to-watch.md) before a validation-grade run.

## I want to…

| … | Where |
|---|---|
| try hexmesh without writing code | [`hexmesh estimate example`](guide/cli.md) |
| mesh my first network | [Quick start](guide/first-network.md#quick-start) |
| mesh without a GMSH session of my own | [`to_mesh()`](guide/first-network.md#without-a-session-to_mesh) |
| see every fitting and its parameters | [Fittings](guide/networks.md#fittings) |
| branch, name outlets, close a loop | [Building a network](guide/networks.md#building-a-network) |
| add a pipe wall or insulation | [Cross-section specification](guide/sections.md#cross-section-specification) |
| mesh a rectangular duct, or join it to a pipe | [Rectangular ducts](guide/sections.md#rectangular-ducts) |
| know the cell count before meshing | [Resolution and cell count](guide/sections.md#resolution-and-cell-count) |
| give a small branch its own wall cell | [One density per network](guide/sections.md#one-density-per-network) |
| run a mesh convergence study | [Resolution and cell count](guide/sections.md#resolution-and-cell-count) (`refined(k)`), then [what to watch](guide/what-to-watch.md) |
| add developed-flow runs at inlets and outlets | [Inlet and outlet runs](guide/networks.md#inlet-and-outlet-runs) |
| start a network at a vessel nozzle | [Starting at a drum nozzle](guide/networks.md#starting-at-a-drum-nozzle) |
| save a network and load it again | [Saving a network](guide/networks.md#saving-a-network) |
| know which patch is which | [Physical groups](guide/solvers.md#physical-groups) |
| write an OpenFOAM case | [OpenFOAM](guide/solvers.md#openfoam) |
| run my first simulation | [Your first simulation](guide/first-simulation.md) |
| use another solver | [Other solvers](guide/solvers.md#other-solvers-experimental) |
| read a PCF piping file | [Reading plant data](guide/plant-data.md) |
| mesh a PCF file without writing code | [From an isometric, without code](guide/pcf-without-code.md) |
| understand why two ends did or didn't join | [The snap tolerance](guide/plant-data.md#how-ends-are-connected-the-snap-tolerance) |
| cut, join or merge networks | [Cutting, joining and merging](guide/plant-data.md#cutting-joining-and-merging-networks) |
| mesh many variants | [Running studies](guide/studies.md) |
| find an example close to my problem | [Examples](guide/examples.md), and the [gallery](GALLERY.md) |

## Chapters

- [Installation](guide/install.md): pip, the optional extras, `hexmesh doctor`.
- [Concepts](guide/concepts.md): hexmesh in one picture: what you describe, what you get, what you tune.
- [Your first network](guide/first-network.md): the quick start, how it works, why structured hex.
- [Building networks](guide/networks.md): every fitting, branching, inlet runs, nozzles, saving.
- [Cross-sections and resolution](guide/sections.md): cores and shells, ducts, cell counts.
- [Into a solver](guide/solvers.md): physical groups, insulation gaps, OpenFOAM, other solvers.
- [Your first simulation](guide/first-simulation.md): the elbow from mesh to a converged OpenFOAM run and ParaView.
- [Reading plant data](guide/plant-data.md): PCF and bathymetry, the snap tolerance, cutting and merging.
- [From an isometric, without code](guide/pcf-without-code.md): a PCF file to a mesh and a case with commands only.
- [Parameter studies](guide/studies.md): `hexmesh study`, preflight, mesh, export.
- [The `hexmesh` command](guide/cli.md): the commands, Markdown or `--json`.
- [What to watch](guide/what-to-watch.md): what the validation cases taught.
- [Examples](guide/examples.md): the shipped examples by family.
- [Current limitations](guide/limitations.md): in full.
- [Glossary](guide/glossary.md): the words for meshes, sections and quality, each in a sentence.

> **Refinement is cubic.**  Doubling every density parameter (`n_arc`,
> each `n_radial`, each `n_layers`) gives **8× the cells** in 3-D, not 2×.

## Current limitations, in short

- One cell density per connected network: only radial grading may change.
- Tees, laterals and wyes have stated geometric ranges; junctions take
  the 4-corner cross-section only.
- Lengths are in metres, and very small parts are best built at a
  reference size and scaled on output.

The full list, with what to do instead: [Current limitations](guide/limitations.md).

## Moved sections

This page used to hold the whole guide.  Its sections are now chapters:

| Section | Now in |
|---|---|
| <a id="why-structured-hex"></a>Why structured hex? | [Your first network](guide/first-network.md#why-structured-hex) |
| <a id="installation"></a>Installation | [Installation](guide/install.md) |
| <a id="quick-start"></a>Quick start | [Your first network](guide/first-network.md#quick-start) |
| <a id="the-hexmesh-command"></a>The `hexmesh` command | [The `hexmesh` command](guide/cli.md) |
| <a id="how-it-works"></a>How it works | [Your first network](guide/first-network.md#how-it-works) |
| <a id="fittings"></a>Fittings | [Building networks](guide/networks.md#fittings) |
| <a id="cross-section-specification"></a>Cross-section specification | [Cross-sections](guide/sections.md#cross-section-specification) |
| <a id="resolution-and-cell-count"></a>Resolution and cell count | [Cross-sections](guide/sections.md#resolution-and-cell-count) |
| <a id="one-density-per-network"></a>One density per network | [Cross-sections](guide/sections.md#one-density-per-network) |
| <a id="from-our-validation-what-to-watch"></a>From our validation: what to watch | [What to watch](guide/what-to-watch.md) |
| <a id="physical-groups"></a>Physical groups | [Into a solver](guide/solvers.md#physical-groups) |
| <a id="other-solvers-experimental"></a>Other solvers (experimental) | [Into a solver](guide/solvers.md#other-solvers-experimental) |
| <a id="inlet-and-outlet-runs"></a>Inlet and outlet runs | [Building networks](guide/networks.md#inlet-and-outlet-runs) |
| <a id="starting-at-a-drum-nozzle"></a>Starting at a drum nozzle | [Building networks](guide/networks.md#starting-at-a-drum-nozzle) |
| <a id="saving-a-network"></a>Saving a network | [Building networks](guide/networks.md#saving-a-network) |
| <a id="running-studies"></a>Running studies | [Parameter studies](guide/studies.md) |
| <a id="reading-plant-data"></a>Reading plant data | [Reading plant data](guide/plant-data.md) |
| <a id="how-ends-are-connected-the-snap-tolerance"></a>How ends are connected | [Reading plant data](guide/plant-data.md#how-ends-are-connected-the-snap-tolerance) |
| <a id="examples"></a>Examples | [Examples](guide/examples.md) |
| <a id="current-limitations"></a>Current limitations | [Current limitations](guide/limitations.md) |
