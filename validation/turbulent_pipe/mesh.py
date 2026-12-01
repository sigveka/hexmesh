"""The turbulent pipe's mesh stage (task 0213, on 0198's stages), and the
cases: each level's Re_b, its DNS, its wall cell height and treatment.

A periodic pipe one radius long, its wall cell sized from McKeon's
friction factor: 1 viscous unit (wall-resolved, ``lowre``) or 100 (wall
functions, ``wf``, ``wfu``, ``wfs``).  ``refined(k)`` scales n_arc,
n_radial and the axial layers, the radial growth by its k-th root.
"""
from __future__ import annotations

import importlib.util
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from hexmesh import Assembly, PipeSpec, Session, Straight      # noqa: E402

_spec = importlib.util.spec_from_file_location("stored", ROOT / "validation/tools/results.py")
stored = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(stored)                # counts()

R = 0.05                  # pipe radius [m]
D = 2 * R
U_B = 1.0                 # bulk velocity [m/s]
LENGTH = R                # the periodic pipe; the flow doesn't vary along it
N_ARC, N_LAYERS = 12, 2    # at k = 1
GROWTH_MAX = 1.15         # radial growth ratio of the wall-resolved ring
YPLUS_SAMPLES = (1, 10, 30, 100)

#: name → Re_b, the DNS case it matches (None: f only), wall cell height
#: [viscous units at the design u_τ], wall treatment, levels
CASES = {
    "lowre_550": dict(re_b=19000, dns=550, wall_yplus=1, wall="lowre", levels=(1, 2, 4)),
    "lowre_1000": dict(re_b=37700, dns=1000, wall_yplus=1, wall="lowre", levels=(2,)),
    "lowre_1e5": dict(re_b=1e5, dns=None, wall_yplus=1, wall="lowre", levels=(2,)),
    "wf_550": dict(re_b=19000, dns=550, wall_yplus=100, wall="wf", levels=(1,)),
    "wf_1000": dict(re_b=37700, dns=1000, wall_yplus=100, wall="wf", levels=(1,)),
    "wf_1e5": dict(re_b=1e5, dns=None, wall_yplus=100, wall="wf", levels=(1,)),
}
# the same meshes with the velocity-based nutU and Spalding's continuous
# law (nutUSpalding, the gated variant) in place of nutk
for _re in ("550", "1000", "1e5"):
    for _w in ("wfu", "wfs"):
        CASES[f"{_w}_{_re}"] = dict(CASES[f"wf_{_re}"], wall=_w)


def mckeon(re_b: float) -> float:
    """f from McKeon, Zagarola & Smits (2005) eq. 3.5 (fixed point):
    1/√f = 1.920 log10(Re √f) − 0.475 − 7.04 / (Re √f)^0.55."""
    f = 0.02
    for _ in range(200):
        s = re_b * math.sqrt(f)
        f = (1.920 * math.log10(s) - 0.475 - 7.04 / s ** 0.55) ** -2
    return f


def design_u_tau(re_b: float) -> float:
    """u_τ from McKeon's f, for sizing the wall cell."""
    return U_B * math.sqrt(mckeon(re_b) / 8)


# --- the mesh -----------------------------------------------------------------

def wall_ring(first: float, n_arc: int = N_ARC) -> int:
    """The smallest n_radial whose ring growth toward the centre is at most
    GROWTH_MAX with a wall cell of *first*."""
    for n in range(2, 200):
        try:
            spec = PipeSpec(n_arc=n_arc).core("fluid", radius=R, n_radial=n, first_cell=first)
        except Exception:                          # first cell too large for n cells
            continue
        if 1 / spec.to_dict()["core"]["radial_grading"] <= GROWTH_MAX:
            return n
    raise ValueError(f"no ring for a first cell of {first}")


def assembly(name: str, k: int = 1) -> Assembly:
    c = CASES[name]
    nu = U_B * D / c["re_b"]
    first = c["wall_yplus"] * nu / design_u_tau(c["re_b"])
    n_arc = c.get("n_arc", N_ARC)
    spec = PipeSpec(n_arc=n_arc).core("fluid", radius=R, n_radial=wall_ring(first, n_arc),
                                    first_cell=first)
    asm = Assembly(spec, position=[0, 0, 0], direction=[1, 0, 0], up=[0, 0, 1])
    asm.add(Straight(LENGTH, n_layers=N_LAYERS))
    return asm if k == 1 else asm.refined(k)


def meshes():
    """(label, caption, build) per mesh shown in README.md."""
    return [(name, f"{name}, k = {CASES[name]['levels'][0]}",
             lambda n=name: assembly(n, CASES[n]["levels"][0])) for name in CASES]


MSH = "mesh/mesh.msh"


def nu(name: str) -> float:
    """The case's kinematic viscosity: U_b D / Re_b."""
    return U_B * D / CASES[name]["re_b"]


def mesh(d: Path, name: str, k: int) -> dict:
    """Write case *name* at level *k* into *d* (``MSH``, with its roles) and
    ``mesh.json``."""
    msh = Path(d) / MSH
    msh.parent.mkdir(parents=True, exist_ok=True)
    asm = assembly(name, k)
    with Session(f"turbulent-pipe-{name}-{k}"):
        asm.write_openfoam(str(msh))
        record = {"format": "hexmesh.validation.mesh", "version": 1,
                  "cells": asm.cell_count(),
                  "quality": {"min_scaled_jacobian": asm.check_quality("scaled_jacobian").worst},
                  "counts": stored.counts(asm),
                  "files": {"gmsh2": MSH, "roles": MSH.replace(".msh", ".roles.json")}}
    roles = json.loads((Path(d) / record["files"]["roles"]).read_text(encoding="utf-8"))
    record["groups"] = sorted(roles["groups"])
    (Path(d) / "mesh.json").write_text(json.dumps(record, indent=1), encoding="utf-8",
                                       newline="\n")
    return record
