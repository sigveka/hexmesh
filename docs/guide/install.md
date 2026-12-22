# Installation

How to install hexmesh, what each optional extra adds, and how to check the result with `hexmesh doctor`.

To try it without installing: [![Open in Colab](../badges/colab.svg)](https://colab.research.google.com/github/sigveka/hexmesh/blob/main/docs/notebooks/try-hexmesh.ipynb)
meshes an insulated tee in your browser, in about a minute.

## Pick a setup

| You want to | Setup | You need |
|---|---|---|
| mesh networks, write OpenFOAM cases, run studies | **the wheel** (below) | Python ≥ 3.11, `pip` |
| run the validation cases, or volunteer a run | [a clone, to validate](../../validation/README.md#what-you-need) | git, OpenFOAM (Docker is enough) |
| change hexmesh itself | [a clone, to develop](../../CONTRIBUTING.md#working-on-the-code) | git, the test tools |

`pip` brings gmsh, numpy and scipy with hexmesh.  An existing gmsh (from
your system's package manager, say) is used as it is.

## The wheel

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install https://github.com/sigveka/hexmesh/releases/download/v0.9.0/hexmesh-0.9.0-py3-none-any.whl
```

- **Windows (PowerShell):** `python` for `python3`, and
  `.\.venv\Scripts\Activate.ps1` to activate.
- **From git instead:** `pip install "hexmesh @ git+https://github.com/sigveka/hexmesh@v0.9.0"`.

## What you get

The `hexmesh` package:
- the assembly API, the writers (`.msh` for gmsh and OpenFOAM) and the
  importers (PCF, bathymetry);
- `hexmesh.study` for parameter studies;
- the 35 gallery examples as `hexmesh.examples`;
- [the `hexmesh` command](cli.md);
- types (`py.typed`), [below](#type-checking).

**Not in the package:** the validation cases, the volunteer tool, the
tests and the docs.  They live in the repository: for those, use
[a clone](#from-a-clone).

Nor is OpenFOAM.  hexmesh writes OpenFOAM's input without it; to *run*
a case or a study's solves, install OpenFOAM yourself (Docker is enough:
[running the validation cases](../../validation/README.md#what-you-need)).
Other solvers' formats are written too, as experimental
([Other solvers](solvers.md#other-solvers-experimental)).

## Check it: `hexmesh doctor`

```
## hexmesh doctor

| check      | status | detail                                                 |
|------------|--------|--------------------------------------------------------|
| Python     | ok     | 3.12.3                                                 |
| hexmesh    | ok     | 0.9.0                                                  |
| gmsh       | ok     | 4.12.1 (supported: 4.12 to 5.x)                        |
| matplotlib | ok     | found: `preview` draws with it                         |
| psutil     | ok     | found: `study` checks for other runs with it off Linux |
| OpenFOAM   | ok     | `gmshToFoam` at /usr/bin/gmshToFoam                    |
| temp space | ok     | writable (/tmp)                                        |

Ready.
```

| status | means |
|---|---|
| `ok` | found and usable |
| `FAIL` | a required part is missing or too old: its fix is listed under **To fix** |
| `missing` | an optional extra isn't installed: only what it serves is unavailable |

Python, hexmesh, gmsh and temp space are required; the rest are
optional.  **Ready.** means you can mesh.  Then try `hexmesh estimate
example`.

**A first mesh**, from any folder:

```bash
python3 -m hexmesh.examples.fittings.equal_tee
```

It meshes an equal tee in a few seconds, writes `equal_tee.msh` (about
1 MB) in the current folder and prints:

```text
equal_tee.msh: 8000 cells (predicted 8000), min SICN 0.167
  groups: fluid, fluid_branch_end, fluid_inlet, fluid_main_end, fluid_wall
```

## Optional extras

| Extra | Adds | For |
|---|---|---|
| `[preview]` | matplotlib | drawings: `hexmesh preview`, `agent.preview` |
| `[study]` | psutil | `hexmesh study` checking for other runs, off Linux |
| `[bathymetry]` | rasterio, xarray, fiona, shapely | GeoTIFF / NetCDF surfaces, shapefile / GeoPackage routes |
| `[gallery]` | vtk, Pillow, jsonschema | rebuilding the gallery (`docs/gallery/build.py`) |
| `[dev]` | pytest, ruff, mypy | the test suite, lint and type check |
| OpenFOAM | the solver | converting and running cases ([solvers](solvers.md)) |

With the wheel, an extra is
`pip install "hexmesh[bathymetry] @ https://github.com/sigveka/hexmesh/releases/download/v0.9.0/hexmesh-0.9.0-py3-none-any.whl"`.

## From a clone

For validating or developing.  The package is installed from the
checkout, editable:

```bash
git clone https://github.com/sigveka/hexmesh && cd hexmesh
pip install -e .                  # brings gmsh, numpy, scipy
pip install -e ".[dev]"           # + pytest, for the test suite
pip install -e ".[bathymetry]"    # + the GeoTIFF / NetCDF and route readers
pip install -e ".[gallery]"       # + vtk, Pillow, jsonschema: docs/gallery/build.py
```

`hexmesh study` runs studies; in a checkout that isn't installed, use
`python3 -m hexmesh.study`.

## Versions

| | Tested | Notes |
|---|---|---|
| Python | 3.11, 3.12 and the newest | 3.11 or newer; CI runs the oldest and the newest |
| gmsh | 4.12.1, 5.0.0 and the one `pip` gives | 4.12 to 5.x (`gmsh>=4.12,<6`); CI runs 4.12.1 and the newest |
| OpenCASCADE | 7.6.3 (gmsh 4.12.1), 7.8.1 | tee, lateral and wye meshes agree to about 1e-4 of the network's size; duct taps to 0.8 % |

`hexmesh.__version__` gives the version.  The quality checks hold with
both gmsh versions.

## Type checking

hexmesh ships type information (`py.typed`).  Your editor shows each
parameter's type, and `mypy` or Pyright checks a script in a second, not
after minutes of meshing:

```bash
pip install mypy
mypy my_network.py
```

The aliases for your own annotations (`Vec3Like`, `JSONObject`, …) are
in `hexmesh.types`: [the API reference](../api/network.md#types-hexmeshtypes).

---

**Next:** [Concepts](concepts.md) · [Your first network](first-network.md) · [Back to the guide](../GUIDE.md)

Stuck? Ask in [Discussions](https://github.com/sigveka/hexmesh/discussions/categories/q-a); a network that won't mesh: [an issue](https://github.com/sigveka/hexmesh/issues/new/choose).
