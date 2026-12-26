# hexmesh user guide

**Mesh a pipe network with its junctions, walls and insulation in
hexahedra only, from a short script, in seconds.**

The gallery's [insulated network](gallery/FEATURES.md#insulated_network)
has a tee and a wye in three materials (18 012 cells).  It is 29 lines of
Python, and meshes in about 15 s.  Blocking one junction by hand takes
hours ([Why hexmesh?](WHY.md)).

The project overview is the [home page](../README.md).  Every signature is
in [the API reference](../API.md).

Stuck? Ask in [Discussions](https://github.com/sigveka/hexmesh/discussions/categories/q-a); a network that won't mesh: [an issue](https://github.com/sigveka/hexmesh/issues/new/choose).

## Learning path

**No install:** [![Open in Colab](badges/colab.svg)](https://colab.research.google.com/github/sigveka/hexmesh/blob/main/docs/notebooks/try-hexmesh.ipynb) meshes an
insulated tee in your browser, in about a minute.

| Step | Read | You will | Takes |
|---:|---|---|---|
| 0 | [Why hexmesh?](WHY.md) (optional) | see what it does that other routes don't, and when to use something else | minutes |
| 1 | [Installation](guide/install.md) | install hexmesh and check it with `hexmesh doctor` | under a minute |
| 2 | [Concepts](guide/concepts.md) | see what you describe, what you get, and what you tune, in figures | 5 minutes |
| 3 | [Your first network](guide/first-network.md) | mesh an elbow in one script, and see how it works | a 4 s script |
| 4 | [Your first simulation](guide/first-simulation.md) | run the elbow in OpenFOAM to a converged result and look at it in ParaView | a 10 s run, once the Docker image (1.5 GB) is pulled |

Times measured on one 8-core Linux machine, 2026-12-14.  The install
took 38 s, gmsh included.  The elbow's script took 3.5 s, and its
conversion and solve 10 s.

**Or start where you are:**

| You want to | Start with |
|---|---|
| mesh a pipe network in Python | [Your first network](guide/first-network.md) |
| run a CFD simulation on the mesh | [Your first simulation](guide/first-simulation.md) |
| mesh a PCF isometric, without code | [From an isometric, without code](guide/pcf-without-code.md) |
| let an agent drive it | [With an agent](../README.md#with-an-agent) |
| run a validation case, or volunteer one | [Validation](../validation/README.md) |
| change hexmesh itself | [The contributing guide](../CONTRIBUTING.md) |

A word you don't know: the [glossary](guide/glossary.md).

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
| close a pipe, or mesh a closed vessel | [Closing a pipe: heads](guide/networks.md#closing-a-pipe-heads) |
| save a network and load it again | [Saving a network](guide/networks.md#saving-a-network) |
| know which patch is which | [Physical groups](guide/solvers.md#physical-groups) |
| write an OpenFOAM case | [OpenFOAM](guide/solvers.md#openfoam) |
| run my first simulation | [Your first simulation](guide/first-simulation.md) |
| use another solver | [Other solvers](guide/solvers.md#other-solvers-experimental) |
| read a PCF piping file | [Reading plant data](guide/plant-data.md) |
| mesh a PCF file without writing code | [From an isometric, without code](guide/pcf-without-code.md) |
| mesh a centreline graph (vessels, scanned pipework) | [Reading centreline graphs](guide/centrelines.md) |
| understand why two ends did or didn't join | [The snap tolerance](guide/plant-data.md#how-ends-are-connected-the-snap-tolerance) |
| cut, join or merge networks | [Cutting, joining and merging](guide/plant-data.md#cutting-joining-and-merging-networks) |
| mesh many variants | [Running studies](guide/studies.md) |
| find an example close to my problem | [Examples](guide/examples.md), and the [gallery](GALLERY.md) |

## Chapters

| Chapter | For |
|---|---|
| [Building networks](guide/networks.md) | every fitting, branching, inlet runs, nozzles, saving |
| [Cross-sections and resolution](guide/sections.md) | walls and insulation, ducts, the cell count (8× per doubling) |
| [Into a solver](guide/solvers.md) | patch names, OpenFOAM, other solvers |
| [Reading plant data](guide/plant-data.md) | PCF and bathymetry files, the snap tolerance, cutting and merging |
| [Reading centreline graphs](guide/centrelines.md) | a network as nodes and edges: tees and wyes chosen for you |
| [From an isometric, without code](guide/pcf-without-code.md) | a PCF file to a mesh and a case, with commands only |
| [Parameter studies](guide/studies.md) | many variants: `hexmesh study` |
| [The `hexmesh` command](guide/cli.md) | every command, Markdown or `--json` |

**To look up:** [what to watch](guide/what-to-watch.md) before a
validation-grade run · [examples](guide/examples.md) by family ·
[current limitations](guide/limitations.md) · the
[glossary](guide/glossary.md).

<a id="why-structured-hex"></a> <a id="installation"></a> <a id="quick-start"></a> <a id="the-hexmesh-command"></a> <a id="how-it-works"></a> <a id="fittings"></a> <a id="cross-section-specification"></a> <a id="resolution-and-cell-count"></a> <a id="one-density-per-network"></a> <a id="from-our-validation-what-to-watch"></a> <a id="physical-groups"></a> <a id="other-solvers-experimental"></a> <a id="inlet-and-outlet-runs"></a> <a id="starting-at-a-drum-nozzle"></a> <a id="saving-a-network"></a> <a id="running-studies"></a> <a id="reading-plant-data"></a> <a id="how-ends-are-connected-the-snap-tolerance"></a> <a id="examples"></a> <a id="current-limitations"></a>

