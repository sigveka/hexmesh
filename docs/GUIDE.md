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
| 3 | [Your first network](guide/first-network.md) | mesh an elbow in one script, and see how it works |
| 4 | [Your first simulation](guide/first-simulation.md) | run the elbow in OpenFOAM to a converged result and look at it in ParaView |

**Then, as you need them:**

| Chapter | For |
|---|---|
| [Building networks](guide/networks.md) | every fitting, branching, inlet runs, nozzles, saving |
| [Cross-sections and resolution](guide/sections.md) | walls and insulation, ducts, the cell count (8× per doubling) |
| [Into a solver](guide/solvers.md) | patch names, OpenFOAM, other solvers |
| [Reading plant data](guide/plant-data.md) | PCF and bathymetry files, the snap tolerance, cutting and merging |
| [From an isometric, without code](guide/pcf-without-code.md) | a PCF file to a mesh and a case, with commands only |
| [Parameter studies](guide/studies.md) | many variants: `hexmesh study` |
| [The `hexmesh` command](guide/cli.md) | every command, Markdown or `--json` |

**To look up:** [what to watch](guide/what-to-watch.md) before a
validation-grade run · [examples](guide/examples.md) by family ·
[current limitations](guide/limitations.md) · the
[glossary](guide/glossary.md).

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

<a id="why-structured-hex"></a> <a id="installation"></a> <a id="quick-start"></a> <a id="the-hexmesh-command"></a> <a id="how-it-works"></a> <a id="fittings"></a> <a id="cross-section-specification"></a> <a id="resolution-and-cell-count"></a> <a id="one-density-per-network"></a> <a id="from-our-validation-what-to-watch"></a> <a id="physical-groups"></a> <a id="other-solvers-experimental"></a> <a id="inlet-and-outlet-runs"></a> <a id="starting-at-a-drum-nozzle"></a> <a id="saving-a-network"></a> <a id="running-studies"></a> <a id="reading-plant-data"></a> <a id="how-ends-are-connected-the-snap-tolerance"></a> <a id="examples"></a> <a id="current-limitations"></a>

*Old links to this page's sections land here: each is now a chapter, in
the tables above.*
