# Installation

How to install hexmesh, what each optional extra adds, and how to check the result with `hexmesh doctor`.

```bash
pip install -e .                  # from a checkout; brings gmsh, numpy, scipy
pip install -e ".[dev]"           # + pytest, for the test suite
pip install -e ".[bathymetry]"    # + rasterio, xarray, fiona, shapely: GeoTIFF / NetCDF
                                  #   surfaces and shapefile / GeoPackage routes
pip install -e ".[gallery]"       # + vtk, Pillow, jsonschema: docs/gallery/build.py
pip install hexmesh               # once it is on PyPI (not yet)
```

Python ≥ 3.11.  Tested with gmsh 4.12.1, the reference the gallery and
the validation cases were made with, and with the gmsh a clean install
from PyPI gets (4.15.2 on 2026-11-11); CI runs both (task 0145).  The
two ship different OpenCASCADE versions (7.6.3, 7.8.1).  Tee, lateral
and wye meshes agree between them to about 1e-4 of the network's size;
duct taps differ by up to 0.8 % of it.  The quality checks hold on
both.  An existing gmsh installation (e.g. from
your system's package manager) is used as is.  `hexmesh.__version__`
gives the version; `hexmesh doctor` checks the installation, and
`hexmesh study` runs studies (`python3 -m hexmesh.study` in a checkout
that isn't installed).

**Type checking.**  hexmesh ships type information (`py.typed`), so your
editor shows each parameter's type, and `mypy` or Pyright checks a script
before you run it.  A wrong argument (a string where a number goes, a
point with the wrong shape, `add()`'s result unpacked wrongly) is then
found in a second, not after minutes of meshing:

```bash
pip install mypy
mypy my_network.py
```

The aliases for annotating your own code (`Vec3Like`, `JSONObject`, …)
are in `hexmesh.types`; see [API.md](../../API.md#types-hexmeshtypes).

---

**Next:** [Your first network](first-network.md) · [Back to the guide](../GUIDE.md)
