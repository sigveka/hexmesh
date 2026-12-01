"""The square bend's mesh stage (task 0213, on 0198's stages).

hexmesh's H section (``layout="h"``, decision 0036) graded to the walls
(``first_cell``): a plug inlet *l_up* upstream of the bend, the 90° bend
of mean radius 92 mm, and 10 D_h downstream.  Levels k = 1, 2, 3.  The
inlet level is the straight duct the matched inlet's length is found in
(``inlet_assembly``, at k = 2).
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from hexmesh import Assembly, Bend, PipeSpec, Session, Straight      # noqa: E402

_spec = importlib.util.spec_from_file_location("stored", ROOT / "validation/tools/results.py")
stored = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(stored)                # counts()

# --- the rig -------------------------------------------------------------------
D = 0.040                     # side = hydraulic diameter [m]
H = D / 2
R_I, R_O = 0.072, 0.112       # bend radii [m]
R_MEAN = 0.5 * (R_I + R_O)
L_UP = 0.3                    # contraction exit → bend entry [m]
L_DOWN = 10 * D               # bend exit → outlet [m]

# --- the mesh at k = 1 ---------------------------------------------------------
N = 12                        # cells per side
FIRST_CELL = D / 120          # wall cell, every side
AXIAL = {"up": 45, "bend": 24, "down": 60}
LEVELS = (1, 2, 3)
def _spec() -> PipeSpec:
    return PipeSpec(n_width=N, n_height=N).core("fluid", half_w=H, half_h=H, layout="h",
                                             first_cell=FIRST_CELL)


def assembly(k: int = 1, l_up: float = L_UP) -> Assembly:
    """The rig at level *k*, with *l_up* of straight duct from the plug inlet
    to the bend (the axial count scaled with it)."""
    asm = Assembly(_spec(), position=[-l_up, 0, 0], direction=[1, 0, 0], up=[0, 0, 1])
    asm.add(Straight(l_up, n_layers=max(1, round(AXIAL["up"] * l_up / L_UP))))
    asm.add(Bend(R_MEAN, 90, n_layers=AXIAL["bend"]))              # toward +z
    asm.add(Straight(L_DOWN, n_layers=AXIAL["down"]))
    return asm if k == 1 else asm.refined(k)


def meshes():
    """(label, caption, build) per mesh shown in README.md."""
    return [(f"k{k}", f"k = {k}: {N * k} cells per side", lambda k=k: assembly(k))
            for k in (1, 2)]


MATCH_LENGTH = 40 * D           # the straight duct the match is made in
INLET_K = 2                     # its level: one inlet for every level of the study
MSH = "mesh/mesh.msh"


def inlet_assembly(k: int) -> Assembly:
    """The straight duct :func:`match_inlet` solves in, at level *k*."""
    asm = Assembly(_spec(), position=[0, 0, 0], direction=[1, 0, 0], up=[0, 0, 1])
    asm.add(Straight(MATCH_LENGTH, n_layers=round(AXIAL["up"] * MATCH_LENGTH / L_UP)))
    return asm if k == 1 else asm.refined(k)


def mesh(d: Path, kind: str, k: int, l_up: float | None = None) -> dict:
    """Write the level into *d* (``MSH``, with its roles) and ``mesh.json``:
    the rig with *l_up* upstream (*kind* ``"bend"``), or the inlet's
    straight duct (``"inlet"``)."""
    msh = Path(d) / MSH
    msh.parent.mkdir(parents=True, exist_ok=True)
    asm = inlet_assembly(k) if kind == "inlet" else assembly(k, l_up)
    with Session(f"square-bend-{kind}-{k}"):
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
