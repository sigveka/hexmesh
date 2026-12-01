"""The heated pipe's solver-neutral stages: evaluate and plot (task 0213).

From the planes' faces (axial velocity and temperature) and the groups'
faces (temperature, conducted heat and, at the fluid's ends, mass flow),
with ``mesh.json`` and, if a solver wrote one, ``solver.json``, it writes
the level's values to ``level.json``.  The run stage also calls
:func:`results` on each chunk's samples, to judge convergence.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PROBLEM = json.loads((HERE / "problem.json").read_text(encoding="utf-8"))
_RADII = PROBLEM["geometry"]["radii"]
R1, R2, R3 = _RADII["fluid"], _RADII["steel"], _RADII["insulation"]
D = 2 * R1
LENGTH = PROBLEM["geometry"]["length"]
K = PROBLEM["solid"]["conductivity"]
RHO, CP = PROBLEM["fluid"]["density"], PROBLEM["fluid"]["specific_heat"]
K_F = PROBLEM["fluid"]["conductivity"]
U_MEAN = PROBLEM["boundaries"]["fluid_inlet"]["value"]
Q_OUT = PROBLEM["boundaries"]["insulation_wall"]["value"]
NU_EXACT = 48 / 11
X_A, X_B = PROBLEM["samples"]["planeA"]["point"][0], PROBLEM["samples"]["planeB"]["point"][0]
#: the wall sets, in the order ``t_wall`` lists them
WALLS = {"fluid": "fluid_wall", "steel_in": "steel_in", "steel_out": "steel_out",
         "insulation_in": "insulation_in", "insulation_out": "insulation_out"}


def exact() -> dict:
    qp = Q_OUT * 2 * math.pi * R3                                  # W/m
    mdot = RHO * U_MEAN * math.pi * R1**2
    return {"q_prime": qp, "mdot": mdot, "dtb_dx": qp / (mdot * CP),
            "nu": NU_EXACT,
            "tw_minus_tb": qp / (2 * math.pi * R1) * D / (K_F * NU_EXACT),
            "dt_steel": qp / (2 * math.pi * K["steel"]) * math.log(R2 / R1),
            "dt_insulation": qp / (2 * math.pi * K["insulation"]) * math.log(R3 / R2)}


def _read(d: Path, name: str, read_samples) -> dict:
    return {k: np.asarray(v, float) for k, v in read_samples(
        Path(d) / "samples" / f"{name}.csv", PROBLEM["samples"][name]["columns"]).items()}


def band(p: dict) -> float:
    """Area average over X_A < x < X_B: T is linear in x there and the
    faces are symmetric about the middle, so this is T at (X_A + X_B)/2."""
    m = (p["x"] > X_A) & (p["x"] < X_B)
    return float((p["T"][m] * p["area"][m]).sum() / p["area"][m].sum())


def results(d: Path, read_samples) -> dict:
    """The level's values from *d*'s samples."""
    ex = exact()
    s = {n: _read(d, n, read_samples) for n in PROBLEM["samples"]}
    # mixing-cup temperature on each plane
    tb = {n: float((s[n]["Ux"] * s[n]["T"] * s[n]["area"]).sum()
                   / (s[n]["Ux"] * s[n]["area"]).sum()) for n in ("planeA", "planeB")}
    phi_in, phi_out = s["inlet"]["mass_flow"], s["outlet"]["mass_flow"]
    mdot = float(phi_out.sum())
    mass_err = abs(mdot + float(phi_in.sum())) / mdot

    # heat into the outer surface (the mesh's own area), and the enthalpy
    # rise plus axial conduction out through the fluid ends
    heat_in = Q_OUT * float(s["insulation_out"]["area"].sum())
    rise = CP * (float((phi_out * s["outlet"]["T"]).sum())
                 + float((phi_in * s["inlet"]["T"]).sum()))
    conduction = float(s["inlet"]["heat_flow"].sum() + s["outlet"]["heat_flow"].sum())
    energy_err = (rise + conduction - heat_in) / heat_in

    # the meshed reference: q′ from the mesh's outer area per length, ṁ
    # measured (decision 0015)
    qp_mesh = heat_in / LENGTH
    dtb_dx = (tb["planeB"] - tb["planeA"]) / (X_B - X_A)
    tb_mid = 0.5 * (tb["planeA"] + tb["planeB"])
    tw = {k: band(s[n]) for k, n in WALLS.items()}
    nu = qp_mesh / (2 * math.pi * R1) * D / (K_F * (tw["fluid"] - tb_mid))
    dt_steel = tw["steel_out"] - tw["steel_in"]
    dt_ins = tw["insulation_out"] - tw["insulation_in"]
    ex_mesh = {"dtb_dx": qp_mesh / (mdot * CP),
               "dt_steel": qp_mesh / (2 * math.pi * K["steel"]) * math.log(R2 / R1),
               "dt_insulation": qp_mesh / (2 * math.pi * K["insulation"]) * math.log(R3 / R2)}
    return {
        "exact": ex, "exact_mesh": ex_mesh, "q_prime_mesh": qp_mesh, "mdot": mdot,
        "mdot_err": (mdot - ex["mdot"]) / ex["mdot"], "mass_err": mass_err,
        "heat_in": heat_in, "enthalpy_rise": rise, "end_conduction": conduction,
        "energy_err": energy_err,
        "tb_planeA": tb["planeA"], "tb_planeB": tb["planeB"], "dtb_dx": dtb_dx,
        "dtb_dx_err": (dtb_dx - ex_mesh["dtb_dx"]) / ex_mesh["dtb_dx"],
        "t_wall": tw, "nu": nu, "nu_err": (nu - NU_EXACT) / NU_EXACT,
        "interface_match": {"steel_fluid": tw["steel_in"] - tw["fluid"],
                            "insulation_steel": tw["insulation_in"] - tw["steel_out"]},
        "dt_steel": dt_steel, "dt_steel_err": (dt_steel - ex_mesh["dt_steel"]) / ex_mesh["dt_steel"],
        "dt_insulation": dt_ins,
        "dt_insulation_err": (dt_ins - ex_mesh["dt_insulation"]) / ex_mesh["dt_insulation"],
    }


def evaluate(d: Path, k: int, read_samples) -> dict:
    """Level *k*: its values, written to ``d/level.json``."""
    d = Path(d)
    mesh = json.loads((d / "mesh.json").read_text(encoding="utf-8"))
    solver = d / "solver.json"
    values = {"k": k, **mesh["counts"], "cells": mesh["cells"],
              "min_scaled_jacobian": mesh["quality"]["min_scaled_jacobian"],
              **(json.loads(solver.read_text(encoding="utf-8")) if solver.exists() else {}),
              **results(d, read_samples)}
    (d / "level.json").write_text(json.dumps(values, indent=1), encoding="utf-8",
                                  newline="\n")
    return values


def plot(d: Path, read_samples) -> None:
    """``plots/walls.png``: each wall set's face temperatures along the pipe."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(5.5, 3.5))
    for label, name in WALLS.items():
        w = _read(d, name, read_samples)
        ax.plot(w["x"] / D, w["T"], ".", ms=2, label=label)
    for x in (X_A, X_B):
        ax.axvline(x / D, color="0.6", lw=0.8)
    ax.set_xlabel("x / D")
    ax.set_ylabel("T (K)")
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    out = Path(d) / "plots" / "walls.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=120, metadata={"Software": None})
    plt.close(fig)
