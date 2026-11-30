"""The heated rod's mesh stage (task 0213, on 0198's stages).

Two series of five levels (``n_arc`` 6 → 96, ``n_radial`` = ``n_arc`` / 2):
uniform, and radially graded (``first_cell`` = 0.05 R at the coarsest
level, refined by ``Assembly.refined``, so each coarse cell splits into
cells of the same growth).  The axial count stays at 2: the problem is
axially uniform.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from hexmesh import Assembly, PipeSpec, Session, Straight      # noqa: E402
from hexmesh.assembly import intent                            # noqa: E402

R = 0.01                   # rod radius [m]
LENGTH = 2 * R
BASE = dict(n_arc=6, n_radial=3, n_layers=2)
FIRST_CELL = 0.05 * R      # graded series, coarsest level
LEVELS = (1, 2, 4, 8, 16)
SERIES = ("uniform", "graded")
MSH = "mesh/rod.msh"


def assembly(series: str, k: int) -> Assembly:
    """Level *k* of *series*: the coarse rod refined k× across the section
    (``Assembly.refined``), with the axial count put back to 2."""
    extra = {"first_cell": FIRST_CELL} if series == "graded" else {}
    spec = PipeSpec(n_arc=BASE["n_arc"]).core("rod", radius=R, n_radial=BASE["n_radial"], **extra)
    asm = Assembly(spec, position=[0, 0, 0], direction=[1, 0, 0], up=[0, 0, 1])
    asm.add(Straight(LENGTH, n_layers=BASE["n_layers"]), names=["outlet"])
    d = intent.refined_dict(asm.to_dict(), k)
    for e in d["edges"]:
        e["fitting"]["n_layers"] = BASE["n_layers"]
    return Assembly.from_dict(d)


def meshes():
    """(label, caption, build) per mesh shown in README.md
    (``docs/gallery/build.py --validation``)."""
    return [(f"{series}-{k}", f"{series}, k = {k}: n_arc {BASE['n_arc'] * k}, "
                              f"n_radial {BASE['n_radial'] * k}",
             lambda s=series, k=k: assembly(s, k))
            for series, k in (("uniform", 1), ("graded", 1), ("uniform", 4))]


def mesh(d: Path, series: str, k: int) -> dict:
    """Write level *k* of *series* into *d* (``MSH``) and ``mesh.json``."""
    msh = Path(d) / MSH
    msh.parent.mkdir(parents=True, exist_ok=True)
    with Session(f"heated-rod-{series}-{k}"):
        asm = assembly(series, k)
        asm.write_openfoam(msh)
        spec = asm.inlet.spec
        record = {"format": "hexmesh.validation.mesh", "version": 1,
                  "cells": asm.cell_count(),
                  "quality": {"min_scaled_jacobian": asm.check_quality("scaled_jacobian").worst},
                  "counts": {"n_arc": spec.n_arc, "n_radial": spec._core_n_radial,
                             "radial_grading": spec._core_radial_grading},
                  "files": {"gmsh2": MSH, "roles": MSH.replace(".msh", ".roles.json")}}
    roles = json.loads((Path(d) / record["files"]["roles"]).read_text(encoding="utf-8"))
    record["groups"] = sorted(roles["groups"])
    (Path(d) / "mesh.json").write_text(json.dumps(record, indent=1), encoding="utf-8",
                                       newline="\n")
    return record
