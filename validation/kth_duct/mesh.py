"""The KTH duct's mesh stage (task 0180), and its cases.

A streamwise-periodic rectangular duct, half-height h and half-width
AR h, short (the flow is uniform along it).  The section is the H layout
(one Cartesian patch, the rectangle's default, decision 0036), its cells
graded to a wall cell ``FIRST_YPLUS`` viscous units high at the DNS's
mean u_tau; ``oh`` cases use the O-H layout, as a mesh comparison.
``refined(k)`` keeps the wall bump, so the wall cell falls as 1/k.

Re_b (on U_b and h) is the DNS's (Vinuesa et al. 2018, Table I): 2500 at
AR 1, 2581 at AR 3; ν = U_b h / Re_b.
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
from hexmesh.core.shape import RectShape                       # noqa: E402

_spec = importlib.util.spec_from_file_location("stored", ROOT / "validation/tools/results.py")
stored = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(stored)                # counts()

H = 0.05                  # duct half-height [m]
U_B = 1.0                 # bulk velocity [m/s]
LENGTH = H                # the periodic duct; the flow doesn't vary along it
N_LAYERS = 2
N_HEIGHT = 40             # cells across the height at k = 1
FIRST_YPLUS = 0.8         # the wall cell at k = 1, viscous units at the DNS's u_tau

#: name → aspect ratio, the DNS's Re_b and Re_tau (perimeter mean), layout,
#: turbulence model, levels
CASES = {
    "ebrsm_ar1": dict(ar=1, re_b=2500, re_tau=164.5651, layout="h", model="EBRSM",
                      levels=(1, 2, 4)),
    "ebrsm_ar3": dict(ar=3, re_b=2581, re_tau=164.2606, layout="h", model="EBRSM",
                      levels=(1, 2, 4)),
    "ebrsm_ar1_oh": dict(ar=1, re_b=2500, re_tau=164.5651, layout="oh", model="EBRSM",
                         levels=(2,)),
    "sst_ar1": dict(ar=1, re_b=2500, re_tau=164.5651, layout="h", model="kOmegaSST",
                    levels=(4,)),
    "sst_ar3": dict(ar=3, re_b=2581, re_tau=164.2606, layout="h", model="kOmegaSST",
                    levels=(4,)),
}
#: the O-H ring at k = 1: first_cell= is for circles only, so its grading
#: is chosen to give about the H's wall cell (2.4e-4 m) and a growth near
#: the H's (measured 2026-12-08: 20 cells, 0.87 gave 2.0e-4 and 1.15)
N_RADIAL_OH, OH_GRADING = 20, 0.89


def nu(name: str) -> float:
    """U_b h / Re_b."""
    return U_B * H / CASES[name]["re_b"]


def first_cell(name: str) -> float:
    """The wall cell at k = 1: FIRST_YPLUS viscous units at the DNS's u_tau."""
    c = CASES[name]
    return FIRST_YPLUS * H / c["re_tau"]


def counts(name: str) -> tuple[int, int]:
    """(n_width, n_height) at k = 1: the same spacing in the core both ways."""
    return int(round(N_HEIGHT * CASES[name]["ar"])), N_HEIGHT


def assembly(name: str, k: int = 1) -> Assembly:
    c = CASES[name]
    nw, nh = counts(name)
    shape = RectShape(c["ar"] * H, H, n_width=nw, n_height=nh)
    if c["layout"] == "h":
        spec = PipeSpec(n_width=nw, n_height=nh).core("fluid", shape=shape, layout="h",
                                                      first_cell=first_cell(name))
    else:
        spec = PipeSpec(n_width=nw, n_height=nh).core("fluid", shape=shape, layout="oh",
                                                      n_radial=N_RADIAL_OH,
                                                      radial_grading=OH_GRADING)
    asm = Assembly(spec, position=[0, 0, 0], direction=[1, 0, 0], up=[0, 0, 1])
    asm.add(Straight(LENGTH, n_layers=N_LAYERS))
    return asm if k == 1 else asm.refined(k)


def meshes():
    """(label, caption, build) per mesh shown in README.md."""
    return [(name, f"{name}, k = 1", lambda n=name: assembly(n, 1))
            for name in ("ebrsm_ar1", "ebrsm_ar3", "ebrsm_ar1_oh")]


MSH = "mesh/mesh.msh"


def mesh(d: Path, name: str, k: int) -> dict:
    """Write case *name* at level *k* into *d* (``MSH``, with its roles) and
    ``mesh.json``."""
    msh = Path(d) / MSH
    msh.parent.mkdir(parents=True, exist_ok=True)
    asm = assembly(name, k)
    with Session(f"kth-duct-{name}-{k}"):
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
