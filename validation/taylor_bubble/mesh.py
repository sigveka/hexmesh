"""The Taylor bubble's mesh stage and cases (task 0079).

A vertical tube of Nogueira et al.'s diameter (32 mm), 20 D long and
closed at both ends, its axis along +z (gravity along −z).  The section
is the O-H circle with its ring graded to a wall cell ``FIRST_CELL``; the
axial cells are uniform, D/20 at k = 1.  ``refined(k)`` multiplies every
count by k and takes the k-th root of the grading, so the wall cell
falls as 1/k.  Cells across the film (2.40 mm at μ = 0.043, 3.84 mm at
0.200): 5 and 6 at k = 1 (measured 2026-12-09), so 10 and 12 at k = 2,
20 and 24 at k = 4.

**Cases** (Nogueira et al. 2006, Table 1, stagnant liquid): μ, ρ and the
measured U_B and δ; σ from the glycerol fraction (``sigma``).
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from hexmesh import Assembly, PipeSpec, Session, Straight      # noqa: E402

_spec = importlib.util.spec_from_file_location("stored", ROOT / "validation/tools/results.py")
stored = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(stored)                # counts()

D = 0.032                 # tube diameter [m]
R = D / 2
LENGTH = 20 * D
N_ARC, N_RADIAL = 8, 8    # at k = 1
FIRST_CELL = 2e-4         # the wall cell at k = 1 [m]
N_LAYERS = 400            # D/20 axially at k = 1
G = 9.81

#: Nogueira et al. (2006) Table 1, stagnant: μ [Pa s], ρ [kg/m³], T [°C],
#: U_B [m/s], δ [m]; gated or reported (task 0079), levels.  The conference
#: version (2004) has the same values but T = 20.0 °C for μ = 0.200; T is
#: recorded, not used (the properties come from μ and ρ)
CASES = {
    "mu0200": dict(mu=0.200, rho=1232.8, T=20.4, ub=0.188, delta=3.84e-3, gated=True,
                   levels=(1, 2, 3)),
    "mu0043": dict(mu=0.043, rho=1199.9, T=21.3, ub=0.197, delta=2.40e-3, gated=True,
                   levels=(1, 2, 3)),
    "mu1500": dict(mu=1.500, rho=1262.0, T=19.7, ub=0.120, delta=5.14e-3, gated=False,
                   levels=(1,)),
    "mu0109": dict(mu=0.109, rho=1221.8, T=20.4, ub=0.197, delta=3.27e-3, gated=False,
                   levels=(1,)),
}
#: the air in the bubble (20 °C)
RHO_AIR, NU_AIR = 1.2, 1.5e-5

#: pure-component densities [kg/m³] and molar masses [g/mol] for the
#: glycerol fraction, and σ = 72.76 − 9.04 x mN/m (x the glycerol mole
#: fraction, 20 °C): the fit in arXiv:0812.4361 (Fig. 2a)
#: of Morrow's data (U.S. DOE report DE-FC26-03NT15408)
RHO_GLY, RHO_WATER, M_GLY, M_WATER = 1258.02, 997.05, 92.09, 18.01


def glycerol_fraction(rho: float) -> float:
    """The glycerol mass fraction of a mixture of density *rho*, mixing
    the pure volumes ideally (the excess volume, about 1 %, neglected:
    σ hardly depends on it)."""
    w = (1 / rho - 1 / RHO_WATER) / (1 / RHO_GLY - 1 / RHO_WATER)
    return min(max(w, 0.0), 1.0)


def sigma(name: str) -> float:
    """σ [N/m] for case *name*'s glycerol fraction."""
    w = glycerol_fraction(CASES[name]["rho"])
    x = (w / M_GLY) / (w / M_GLY + (1 - w) / M_WATER)
    return (72.76 - 9.04 * x) * 1e-3


def assembly(name: str = "mu0043", k: int = 1) -> Assembly:
    spec = PipeSpec(n_arc=N_ARC).core("fluid", radius=R, n_radial=N_RADIAL,
                                      first_cell=FIRST_CELL)
    asm = Assembly(spec, position=[0, 0, 0], direction=[0, 0, 1], up=[1, 0, 0])
    asm.add(Straight(LENGTH, n_layers=N_LAYERS))
    return asm if k == 1 else asm.refined(k)


def film_cells(k: int, delta: float) -> int:
    """Radial cells within *delta* of the wall at level *k*: on the
    0° grid line of a one-layer slice (its nodes as the tube's)."""
    import numpy as np
    spec = PipeSpec(n_arc=N_ARC).core("fluid", radius=R, n_radial=N_RADIAL,
                                      first_cell=FIRST_CELL)
    asm = Assembly(spec, position=[0, 0, 0], direction=[0, 0, 1], up=[1, 0, 0])
    asm.add(Straight(LENGTH / N_LAYERS, n_layers=1))
    asm = asm if k == 1 else asm.refined(k)
    with asm.to_mesh() as m:
        xyz = np.asarray(m.nodes).reshape(-1, 3)
    on = (np.abs(xyz[:, 1]) < 1e-9) & (xyz[:, 0] > 0)
    gaps = np.unique(np.round(R - np.hypot(xyz[on, 0], xyz[on, 1]), 9))
    return int((gaps < delta).sum() - 1)


def meshes():
    """(label, caption, build) per mesh shown in README.md."""
    return [("k1", "k = 1", lambda: assembly("mu0043", 1))]


MSH = "mesh/mesh.msh"


def mesh(d: Path, name: str, k: int) -> dict:
    """Write case *name* at level *k* into *d* (``MSH``, with its roles) and
    ``mesh.json``."""
    msh = Path(d) / MSH
    msh.parent.mkdir(parents=True, exist_ok=True)
    asm = assembly(name, k)
    with Session(f"taylor-bubble-{name}-{k}"):
        asm.write_openfoam(str(msh))
        record = {"format": "hexmesh.validation.mesh", "version": 1,
                  "cells": asm.cell_count(),
                  "quality": {"min_scaled_jacobian": asm.check_quality("scaled_jacobian").worst},
                  "counts": stored.counts(asm),
                  "files": {"gmsh2": MSH, "roles": MSH.replace(".msh", ".roles.json")}}
    roles = json.loads((Path(d) / record["files"]["roles"]).read_text(encoding="utf-8"))
    record["groups"] = sorted(roles["groups"])
    record["film_cells"] = film_cells(k, CASES[name]["delta"])
    (Path(d) / "mesh.json").write_text(json.dumps(record, indent=1), encoding="utf-8",
                                       newline="\n")
    return record
