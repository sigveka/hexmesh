"""The heated pipe's mesh stage (task 0213, on 0198's stages).

A fluid core in a steel shell and an insulation shell, 30 D long, built
from three straights so the planes at 20 D and 25 D are fitting
interfaces with equal cells either side (one axial spacing, 0.625 D).
Three levels by ``Assembly.refined(k)``, k = 1 / 2 / 3.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from hexmesh import Assembly, PipeSpec, Session, Straight      # noqa: E402

R1, R2, R3 = 0.010, 0.012, 0.020             # fluid, steel, insulation outer radii [m]
D = 2 * R1
LENGTH = 30 * D
X_A, X_B = 20 * D, 25 * D                    # measurement planes; Nu at the middle
BASE = dict(n_arc=6, fluid=3, steel=2, insulation=3, n_layers=(32, 8, 8))   # 20, 5, 5 D
MSH = "mesh/pipe.msh"


def assembly(k: int = 1) -> Assembly:
    spec = (PipeSpec(n_arc=BASE["n_arc"]).core("fluid", radius=R1, n_radial=BASE["fluid"])
            .shell("steel", dR=R2 - R1, n_radial=BASE["steel"])
            .shell("insulation", dR=R3 - R2, n_radial=BASE["insulation"]))
    asm = Assembly(spec, position=[0, 0, 0], direction=[1, 0, 0], up=[0, 0, 1])
    lengths = (X_A, X_B - X_A, LENGTH - X_B)
    for i, (L, n) in enumerate(zip(lengths, BASE["n_layers"])):
        asm.add(Straight(L, n_layers=n), **({"names": ["outlet"]} if i == 2 else {}))
    return asm if k == 1 else asm.refined(k)


def meshes():
    """(label, caption, build) per mesh shown in README.md
    (``docs/gallery/build.py --validation``)."""
    return [(f"k{k}", f"k = {k}: n_arc {BASE['n_arc'] * k}, n_radial {BASE['fluid'] * k} / "
                      f"{BASE['steel'] * k} / {BASE['insulation'] * k}, "
                      f"{sum(BASE['n_layers']) * k} axial layers",
             lambda k=k: assembly(k)) for k in (1, 2, 3)]


def mesh(d: Path, k: int) -> dict:
    """Write level *k* into *d* (``MSH``, with its roles) and ``mesh.json``."""
    msh = Path(d) / MSH
    msh.parent.mkdir(parents=True, exist_ok=True)
    with Session(f"heated-pipe-{k}"):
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
