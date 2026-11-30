"""Poiseuille's mesh stage: a straight pipe in hexmesh (task 0198).

Three refinement levels.  Every density parameter doubles per level, so
the cells grow 8× per level.  Interfaces sit at the planes that
``problem.json`` samples, so those samples lie on mesh faces.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from hexmesh import Assembly, PipeSpec, Session, Straight      # noqa: E402

D = 0.02                  # pipe diameter [m]
R = D / 2
LENGTH = 30 * D
X_A, X_B, X_MID = 15 * D, 25 * D, 20 * D       # the sampled planes (problem.json)

#: every density parameter doubles per level (8× cells)
BASE = dict(n_arc=6, n_radial=3, n_layers=(24, 16, 8))     # 15 D, 10 D, 5 D
LEVELS = {"coarse": 1, "medium": 2, "fine": 4}
#: the mesh stage's files, in the level's directory
MSH = "mesh/pipe.msh"


def assembly(factor: int) -> Assembly:
    """The pipe at refinement *factor* (1, 2, 4): three straights, joined
    at x_A and x_B."""
    spec = PipeSpec(n_arc=BASE["n_arc"] * factor).core(
        "fluid", radius=R, n_radial=BASE["n_radial"] * factor)
    asm = Assembly(spec, position=[0, 0, 0], direction=[1, 0, 0], up=[0, 0, 1])
    for length, n in zip((X_A, X_B - X_A, LENGTH - X_B), BASE["n_layers"]):
        asm.add(Straight(length, n_layers=n * factor))
    return asm


def meshes():
    """(label, caption, build) per mesh shown in README.md
    (``docs/gallery/build.py --validation``)."""
    return [(name, f"{name}: n_arc {BASE['n_arc'] * f}, n_radial {BASE['n_radial'] * f}, "
                   f"{sum(BASE['n_layers']) * f} axial layers",
             lambda f=f: assembly(f)) for name, f in LEVELS.items()]


def counts(asm) -> dict:
    """The inlet section's counts, as ``results.json`` stores them."""
    spec = asm.to_dict()["inlet"]["spec"]
    return {"n_arc": spec["n_arc"], "n_radial": spec["core"]["n_radial"],
            "n_width": spec["n_width"], "n_height": spec["n_height"]}


def mesh(d: Path, factor: int) -> dict:
    """Write level *factor*'s mesh into *d* (``MSH``, with its groups'
    roles beside it) and ``mesh.json``; return the record."""
    msh = Path(d) / MSH
    msh.parent.mkdir(parents=True, exist_ok=True)
    with Session(f"poiseuille-{factor}"):
        asm = assembly(factor)
        asm.write_openfoam(msh)
        record = {"format": "hexmesh.validation.mesh", "version": 1,
                  "cells": asm.cell_count(),
                  "quality": {"min_scaled_jacobian": asm.check_quality("scaled_jacobian").worst},
                  "counts": counts(asm),
                  "files": {"gmsh2": MSH, "roles": MSH.replace(".msh", ".roles.json")}}
    roles = json.loads((Path(d) / record["files"]["roles"]).read_text(encoding="utf-8"))
    record["groups"] = sorted(roles["groups"])
    (Path(d) / "mesh.json").write_text(json.dumps(record, indent=1), encoding="utf-8",
                                       newline="\n")
    return record
