"""Layered conduction's solver-neutral stages: evaluate and plot
(task 0213).

From each region's cells (``samples/<region>.csv``) and the face sets at
r₁, r₂ and r₃ (temperature and heat flow per face), with ``mesh.json``
and, if a solver wrote one, ``solver.json``, it writes the level's
values to ``level.json``.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PROBLEM = json.loads((HERE / "problem.json").read_text(encoding="utf-8"))
_RADII = PROBLEM["geometry"]["radii"]
R1, R2, R3 = _RADII["rod"], _RADII["steel"], _RADII["insulation"]
REGIONS = tuple(PROBLEM["solid"]["regions"])
K = PROBLEM["solid"]["conductivity"]
Q3 = PROBLEM["solid"]["source"]["rod"]
T_OUT = PROBLEM["variants"]["fixed"]["boundaries"]["insulation_wall"]["value"]
H_CONV = PROBLEM["variants"]["convection"]["boundaries"]["insulation_wall"]["with"]["coefficient"]
#: the face sets, in the order the level's values list them
FACES = ("t1", "t1_steel", "t2", "t2_insulation", "t3")


def exact(variant: str) -> dict:
    """Exact radii temperatures and the profile T(r)."""
    qp = Q3 * math.pi * R1**2                                  # W/m
    t3 = T_OUT if variant == "fixed" else T_OUT + qp / (2 * math.pi * R3 * H_CONV)
    t2 = t3 + qp / (2 * math.pi * K["insulation"]) * math.log(R3 / R2)
    t1 = t2 + qp / (2 * math.pi * K["steel"]) * math.log(R2 / R1)
    t0 = t1 + Q3 * R1**2 / (4 * K["rod"])

    def profile(r):
        r = np.asarray(r, float)
        return np.where(
            r <= R1, t1 + Q3 * (R1**2 - r**2) / (4 * K["rod"]),
            np.where(r <= R2, t2 + qp / (2 * math.pi * K["steel"]) * np.log(R2 / np.maximum(r, 1e-30)),
                     t3 + qp / (2 * math.pi * K["insulation"]) * np.log(R3 / np.maximum(r, 1e-30))))
    return {"q_prime": qp, "t0": t0, "t1": t1, "t2": t2, "t3": t3, "rise": t0 - T_OUT,
            "profile": profile}


def _read(d: Path, name: str, read_samples) -> dict:
    return {k: np.asarray(v) for k, v in read_samples(
        Path(d) / "samples" / f"{name}.csv", PROBLEM["samples"][name]["columns"]).items()}


def results(d: Path, variant: str, read_samples) -> dict:
    """The level's temperature values from *d*'s samples."""
    ex = exact(variant)
    rise = ex["rise"]
    cells = {r: _read(d, r, read_samples) for r in REGIONS}
    faces = {n: _read(d, n, read_samples) for n in FACES}
    out: dict = {"exact": {k: v for k, v in ex.items() if k != "profile"}}
    heat_in = Q3 * float(cells["rod"]["volume"].sum())
    for name, f in faces.items():
        out[name] = float((f["T"] * f["area"]).sum() / f["area"].sum())
        out[f"q_{name}"] = float(f["heat_flow"].sum())
    # heat leaving each region outward, against q''' V_rod (energy balance)
    out["heat_in"] = heat_in
    out["balance_rod"] = (out["q_t1"] - heat_in) / heat_in
    out["balance_steel"] = (out["q_t2"] - heat_in) / heat_in
    out["balance_outer"] = (out["q_t3"] - heat_in) / heat_in
    n = {k: len(f["area"]) for k, f in faces.items()}
    out["mapped_pairs_equal"] = n["t1"] == n["t1_steel"] and n["t2"] == n["t2_insulation"]
    # centre: T = c0 + c2 r² fitted to the rod cells within R1/3
    rod = cells["rod"]
    r = np.hypot(rod["y"], rod["z"])
    fit = r < R1 / 3
    c0 = np.linalg.lstsq(np.column_stack([np.ones(fit.sum()), r[fit] ** 2]),
                         rod["T"][fit], rcond=None)[0][0]
    out["t0"], out["t0_fit_cells"] = float(c0), int(fit.sum())
    for key in ("t0", "t1", "t2", "t3"):
        out[f"{key}_err"] = (out[key] - ex[key]) / rise
    out["l2"] = {}
    for reg in REGIONS:
        g = cells[reg]
        e = (g["T"] - ex["profile"](np.hypot(g["y"], g["z"]))) / rise
        out["l2"][reg] = float(np.sqrt((e**2 * g["volume"]).sum() / g["volume"].sum()))
    return out


def evaluate(d: Path, variant: str, k: int, read_samples) -> dict:
    """Level *k* of *variant*: its values, written to ``d/level.json``."""
    d = Path(d)
    mesh = json.loads((d / "mesh.json").read_text(encoding="utf-8"))
    solver = d / "solver.json"
    values = {"variant": variant, "k": k, **mesh["counts"], "cells": mesh["cells"],
              "min_scaled_jacobian": mesh["quality"]["min_scaled_jacobian"],
              **(json.loads(solver.read_text(encoding="utf-8")) if solver.exists() else {}),
              **results(d, variant, read_samples)}
    (d / "level.json").write_text(json.dumps(values, indent=1), encoding="utf-8",
                                  newline="\n")
    return values


def plot(d: Path, variant: str, read_samples) -> None:
    """``plots/profile.png``: every cell's temperature against r, with the
    exact profile."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    prof = exact(variant)["profile"]
    fig, ax = plt.subplots(figsize=(5, 3.5))
    rr = np.linspace(1e-6, R3, 200)
    ax.plot(rr * 1e3, prof(rr), color="0.3", lw=1, label="exact")
    for reg in REGIONS:
        g = _read(d, reg, read_samples)
        ax.plot(np.hypot(g["y"], g["z"]) * 1e3, g["T"], ".", ms=3, label=reg)
    ax.set_xlabel("r (mm)")
    ax.set_ylabel("T (K)")
    ax.legend(frameon=False)
    fig.tight_layout()
    out = Path(d) / "plots" / "profile.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=120, metadata={"Software": None})
    plt.close(fig)
