"""The Vattenfall T-junction's mesh stage (task 0120).

The rig (``problem.json``): the main pipe, D2 = 140 mm, from the cold
inlet at x = −3 D2 to the outlet 22 D2 downstream; the branch, D1 =
100 mm (r/R = 0.714), on top, from the hot inlet at z = 3.1 D1.  The
inlets are at the LDV planes.  One ``Tee`` with three ``Straight`` legs.

Levels k = 1, 2, 3: n_arc = 12 k on the main pipe, so its wall-arc cell
is 9.2, 4.6 and 3.05 mm (mean cells 5.8, 3.4 and 2.5 mm, ``mean_cell``):
near Kuczaj & Komen's (2008) 6, 4–3 and 3–2 mm meshes by cell count.
- **Wall cell:** fixed at every level, WALL_YPLUS viscous units at the
  outlet's friction velocity (wall functions).
- **Radial ring:** the fewest cells whose growth towards the core is at
  most GROWTH_MAX.
- **Axial spacing:** the wall-arc cell from the tee to the outlet, and
  UPSTREAM times that in the inlet legs (their flow is the measured
  inflow, not yet mixing).

``mesh/tee.msh`` (with its roles) and ``mesh.json``.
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

from hexmesh import Assembly, PipeSpec, Session, Straight, Tee   # noqa: E402

_spec = importlib.util.spec_from_file_location("stored", ROOT / "validation/tools/results.py")
stored = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(stored)                # counts()

PROBLEM = json.loads((HERE / "problem.json").read_text(encoding="utf-8"))
G = PROBLEM["geometry"]
R, R_BRANCH = G["main_D"] / 2, G["branch_D"] / 2
WATER = PROBLEM["water"]
NU = WATER["mu"] / WATER["rho"]
Q_OUT = (PROBLEM["inlets"]["cold"]["flow_l_s"] + PROBLEM["inlets"]["hot"]["flow_l_s"]) * 1e-3
U_OUT = Q_OUT / (math.pi * R * R)

N_ARC = 12                # at k = 1
WALL_YPLUS = 30.0         # the wall cell's height [viscous units, the outlet's u_tau]
GROWTH_MAX = 1.3
UPSTREAM = 1.5            # the inlet legs' axial cells, × the wall-arc cell
RUN = 1.5                 # the tee's run_length, × R
BRANCH_RUN = 1.0          # the tee's branch run above its turning station, × r
LEVELS = (1, 2, 3)
MSH = "mesh/tee.msh"


def friction_factor(re: float) -> float:
    """Colebrook's smooth-pipe Darcy friction factor."""
    f = 0.02
    for _ in range(50):
        f = (-2 * math.log10(2.51 / (re * math.sqrt(f)))) ** -2
    return f


def first_cell(yplus: float = WALL_YPLUS) -> float:
    re = U_OUT * 2 * R / NU
    u_tau = U_OUT * math.sqrt(friction_factor(re) / 8)
    return yplus * NU / u_tau


def h_arc(k: int) -> float:
    """The main pipe's wall-arc cell at level *k*."""
    return math.pi * R / 2 / (N_ARC * k)


def ring(k: int, first: float) -> int:
    """The fewest radial cells whose growth towards the core is at most GROWTH_MAX."""
    for n in range(2, 200):
        try:
            spec = PipeSpec(n_arc=N_ARC * k).core("water", radius=R, n_radial=n, first_cell=first)
        except Exception:                          # first cell too large for n cells
            continue
        if 1 / spec.to_dict()["core"]["radial_grading"] <= GROWTH_MAX:
            return n
    raise ValueError(f"no ring for a first cell of {first}")


def assembly(k: int = 1) -> Assembly:
    first, h = first_cell(), h_arc(k)
    spec = PipeSpec(n_arc=N_ARC * k).core("water", radius=R, n_radial=ring(k, first),
                                            first_cell=first)
    x0 = G["cold_inlet_x"]
    asm = Assembly(spec, position=[x0, 0, 0], direction=[1, 0, 0], up=[0, 0, 1])
    run = RUN * R
    up = -x0 - run
    asm.add(Straight(up, n_layers=round(up / (UPSTREAM * h))))
    turn = R + R_BRANCH / 2             # the turning station's height (Tee's API)
    blen = turn + BRANCH_RUN * R_BRANCH
    main, branch = asm.add(Tee(run_length=run, branch_length=blen, branch_radius=R_BRANCH,
                               n_run=round(run / h), n_branch=round((blen - turn) / h),
                               n_turn=max(2, round(R / 2 / h)), branch_first_cell=first))
    leg = G["hot_inlet_z"] - blen
    asm.add(branch, Straight(leg, n_layers=round(leg / (UPSTREAM * h))), names=["hot"])
    out = G["outlet_x"] - run
    asm.add(main, Straight(out, n_layers=round(out / h)), names=["out"])
    return asm


def mean_cell(k: int) -> float:
    """The mean cell size downstream of the tee, (section area × axial
    cell / cells per section)^(1/3)."""
    first = first_cell()
    spec = PipeSpec(n_arc=N_ARC * k).core("water", radius=R, n_radial=ring(k, first),
                                            first_cell=first)
    one = Assembly(spec, position=[0, 0, 0], direction=[1, 0, 0], up=[0, 0, 1])
    one.add(Straight(1.0, n_layers=1))
    return (math.pi * R * R * h_arc(k) / one.cell_count()) ** (1 / 3)


def meshes():
    """(label, caption, build) per mesh shown in README.md."""
    return [("tee", "the T-junction, k = 1", lambda: assembly(1))]


def mesh(d: Path, args: dict) -> dict:
    """Level *args* (``k``) into *d*: ``MSH`` with its roles, and ``mesh.json``."""
    d = Path(d)
    k = args["k"]
    asm = assembly(k)
    (d / MSH).parent.mkdir(parents=True, exist_ok=True)
    with Session(f"vattenfall-tee-{k}"):
        cells = asm.cell_count()
        asm.write_openfoam(str(d / MSH))
        sj = asm.check_quality("scaled_jacobian").worst
    record = {"format": "hexmesh.validation.mesh", "version": 1, "cells": cells,
              "quality": {"min_scaled_jacobian": sj}, "counts": stored.counts(asm),
              "first_cell": first_cell(), "h_arc": h_arc(k), "mean_cell": mean_cell(k),
              "files": {"gmsh2": MSH, "roles": MSH.replace(".msh", ".roles.json")}}
    roles = json.loads((d / record["files"]["roles"]).read_text(encoding="utf-8"))
    record["groups"] = sorted(roles["groups"])
    (d / "mesh.json").write_text(json.dumps(record, indent=1), encoding="utf-8", newline="\n")
    return record
