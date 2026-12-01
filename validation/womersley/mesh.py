"""Womersley's mesh stage (task 0213, on 0198's stages).

A straight pipe 10 D long with interfaces at the measurement planes, so
p and U are sampled on mesh faces.  Every density parameter doubles per
level (8× the cells): k1, k2, k4.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from hexmesh import Assembly, PipeSpec, Session, Straight      # noqa: E402

D = 1.0
R = D / 2
LENGTH = 10 * D
X_A, X_M, X_B = 4 * D, 5 * D, 6 * D     # pressure planes and the profile plane
# --- refinement: every density parameter doubles per level (8× cells) ------
BASE = dict(n_arc=8, n_radial=4, radial_grading=0.85, n_layers=(16, 4, 4, 16), steps=240)
LEVELS = {"k1": 1, "k2": 2, "k4": 4}
MSH = "mesh/pipe.msh"


def assembly(factor: int) -> Assembly:
    spec = PipeSpec(n_arc=BASE["n_arc"] * factor).core(
        "fluid", radius=R, n_radial=BASE["n_radial"] * factor, radial_grading=BASE["radial_grading"] ** (1 / factor))
    asm = Assembly(spec, position=[0, 0, 0], direction=[1, 0, 0], up=[0, 0, 1])
    # interfaces on the measurement planes, so p and U are sampled on mesh faces
    edges = (X_A, X_M - X_A, X_B - X_M, LENGTH - X_B)
    for length, n in zip(edges, BASE["n_layers"]):
        asm.add(Straight(length, n_layers=n * factor))
    return asm


def meshes():
    """(label, caption, build) per mesh shown in README.md
    (``docs/gallery/build.py --validation``)."""
    return [(name, f"{name}: n_arc {BASE['n_arc'] * f}, n_radial {BASE['n_radial'] * f}, "
                   f"{sum(BASE['n_layers']) * f} axial layers",
             lambda f=f: assembly(f)) for name, f in LEVELS.items()]


def mesh(d: Path, factor: int) -> dict:
    """Write the level into *d* (``MSH``, with its roles) and ``mesh.json``."""
    msh = Path(d) / MSH
    msh.parent.mkdir(parents=True, exist_ok=True)
    with Session(f"womersley-{factor}"):
        asm = assembly(factor)
        asm.write_openfoam(msh)
        record = {"format": "hexmesh.validation.mesh", "version": 1,
                  "cells": asm.cell_count(),
                  "quality": {"min_scaled_jacobian": asm.check_quality("scaled_jacobian").worst},
                  "counts": {"n_arc": BASE["n_arc"] * factor},
                  "files": {"gmsh2": MSH, "roles": MSH.replace(".msh", ".roles.json")}}
    roles = json.loads((Path(d) / record["files"]["roles"]).read_text(encoding="utf-8"))
    record["groups"] = sorted(roles["groups"])
    (Path(d) / "mesh.json").write_text(json.dumps(record, indent=1), encoding="utf-8",
                                       newline="\n")
    return record
