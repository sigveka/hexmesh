"""Layered conduction's mesh stage (task 0213, on 0198's stages).

A rod in a steel shell and an insulation shell: three materials in one
``PipeSpec``.  Three levels, ``n_arc`` 6 / 12 / 24 with every
``n_radial`` scaled (``Assembly.refined``); the axial count stays at 2,
as the problem is axially uniform.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from hexmesh import Assembly, PipeSpec, Session, Straight      # noqa: E402
from hexmesh.assembly import intent                            # noqa: E402

R1, R2, R3 = 0.010, 0.012, 0.020             # rod, steel, insulation outer radii [m]
LENGTH = 0.004
BASE = dict(n_arc=6, rod=3, steel=2, insulation=3, n_layers=2)
MSH = "mesh/layers.msh"


def assembly(k: int) -> Assembly:
    """Level *k*: the coarse cylinder refined k× across the section."""
    spec = (PipeSpec(n_arc=BASE["n_arc"]).core("rod", radius=R1, n_radial=BASE["rod"])
            .shell("steel", dR=R2 - R1, n_radial=BASE["steel"])
            .shell("insulation", dR=R3 - R2, n_radial=BASE["insulation"]))
    asm = Assembly(spec, position=[0, 0, 0], direction=[1, 0, 0], up=[0, 0, 1])
    asm.add(Straight(LENGTH, n_layers=BASE["n_layers"]), names=["outlet"])
    d = intent.refined_dict(asm.to_dict(), k)
    for e in d["edges"]:
        e["fitting"]["n_layers"] = BASE["n_layers"]
    return Assembly.from_dict(d)


def meshes():
    """(label, caption, build) per mesh shown in README.md
    (``docs/gallery/build.py --validation``)."""
    return [(f"k{k}", f"k = {k}: n_arc {BASE['n_arc'] * k}, n_radial "
                      f"{BASE['rod'] * k} / {BASE['steel'] * k} / {BASE['insulation'] * k}",
             lambda k=k: assembly(k)) for k in (1, 2, 4)]


def mesh(d: Path, k: int) -> dict:
    """Write level *k* into *d* (``MSH``, with its roles) and ``mesh.json``."""
    msh = Path(d) / MSH
    msh.parent.mkdir(parents=True, exist_ok=True)
    with Session(f"layered-{k}"):
        asm = assembly(k)
        asm.write_openfoam(str(msh))
        record = {"format": "hexmesh.validation.mesh", "version": 1,
                  "cells": asm.cell_count(),
                  "quality": {"min_scaled_jacobian": asm.check_quality("scaled_jacobian").worst},
                  "counts": {"n_arc": BASE["n_arc"] * k},
                  "files": {"gmsh2": MSH, "roles": MSH.replace(".msh", ".roles.json")}}
    roles = json.loads((Path(d) / record["files"]["roles"]).read_text(encoding="utf-8"))
    record["groups"] = sorted(roles["groups"])
    (Path(d) / "mesh.json").write_text(json.dumps(record, indent=1), encoding="utf-8",
                                       newline="\n")
    return record
