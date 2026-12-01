"""The helical pipe's solver-neutral stages: evaluate and plot (task 0213),
and the coil's geometry and Ito's correlation.

From every cell's centre, volume, pressure and velocity at the latest
state (``samples/cells.csv``), with ``mesh.json`` and ``solver.json``
(the chunks), it writes the level's values to ``level.json``: the turn
means, f per pair of turns, and f against Ito.  The run stage calls
:func:`friction` on each chunk's samples for ``f_history``.  Writes
``extra.json`` too when the level started from a mapped field: the
source's record, for results.json's ``map_sources``.
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PROBLEM = json.loads((HERE / "problem.json").read_text(encoding="utf-8"))
_G = PROBLEM["geometry"]

# --- the SIET coil (De Amicis et al. 2014, Table 2) ---------------------------
D = _G["diameter"]            # tube inner diameter [m]
A = D / 2
R_C = _G["helix_radius"]      # helix radius [m]
B = _G["pitch"] / (2 * math.pi)       # pitch per radian [m/rad]
TURNS = _G["turns"]
L_TURN = math.hypot(2 * math.pi * R_C, 2 * math.pi * B)   # centreline per turn [m]
L_IN = _G["inlet_length_diameters"] * D                  # the straight before the coil
U_B = PROBLEM["boundaries"]["fluid_inlet"]["value"]       # bulk velocity [m/s]
RES = (1800, 2400, 3000)
GATED_PAIR = 1                # turns 2 → 3 (0-based pair index)
DEV_LIMIT = 1e-3              # spline deviation gate, in d
F_LIMIT = 0.05                # f against Ito

LAYERS_PER_TURN = {8: 130, 12: 195, 16: 260, 24: 390}   # about 2, 1.33, 1, 0.67 d per layer
#: the step limit of every solve
END_TIME = PROBLEM["time"]["stop"]["max_iterations"]


def area_ratio(n_arc: int) -> float:
    """The meshed section's area over πa²: the wall is the 4·n_arc-gon of
    the wall nodes on the circle."""
    n = 4 * n_arc
    return n * math.sin(2 * math.pi / n) / (2 * math.pi)

DATA = HERE / "data" / "deamicis_2014_fig12.csv"


def helix(th):
    th = np.asarray(th, dtype=float)
    return np.stack([R_C * np.cos(th), R_C * np.sin(th), B * th], -1)


def _d1(th):
    th = np.asarray(th, dtype=float)
    return np.stack([-R_C * np.sin(th), R_C * np.cos(th), B * np.ones_like(th)], -1)


def _d2(th):
    th = np.asarray(th, dtype=float)
    return np.stack([-R_C * np.cos(th), -R_C * np.sin(th), np.zeros_like(th)], -1)


def tangent(th: float) -> np.ndarray:
    t = _d1(th)
    return t / np.linalg.norm(t)


def project(p: np.ndarray, th0: np.ndarray | None = None) -> tuple[np.ndarray, np.ndarray]:
    """(θ of the nearest helix point, the distance to it) for points *p*,
    by Newton on |helix(θ) − p|², from *th0* (else atan2, unwrapped by z)."""
    if th0 is None:
        phi = np.arctan2(p[:, 1], p[:, 0])
        th0 = phi + 2 * np.pi * np.round((p[:, 2] / B - phi) / (2 * np.pi))
    th = np.array(th0, dtype=float)
    for _ in range(30):
        r = helix(th) - p
        g = np.sum(r * _d1(th), -1)
        h = np.sum(_d1(th) ** 2, -1) + np.sum(r * _d2(th), -1)
        th -= g / h
    return th, np.linalg.norm(helix(th) - p, axis=-1)


def ito(re_: float) -> float:
    """Ito (1959), as De Amicis et al. (2014) eq. (2): f_c / f_s =
    21.5 De / (1.56 + log10 De)^5.73, De = Re √(r/R), f_s = 64/Re."""
    de = re_ * math.sqrt(A / R_C)
    return 64 / re_ * 21.5 * de / (1.56 + math.log10(de)) ** 5.73


def read_data(path: Path = DATA) -> list[dict]:
    if not path.exists():
        return []
    rows = csv.DictReader(line for line in path.open(encoding="utf-8")
                          if not line.startswith("#"))
    return [{k: float(v) for k, v in r.items()} for r in rows]


def _read(d: Path, read_samples) -> dict:
    return {k: np.asarray(v, float) for k, v in read_samples(
        Path(d) / "samples" / "cells.csv", PROBLEM["samples"]["cells"]["columns"]).items()}


def samples_friction(d: Path, read_samples) -> dict:
    """:func:`friction` from *d*'s ``samples/cells.csv``."""
    c = _read(d, read_samples)
    cc = np.column_stack([c["x"], c["y"], c["z"]])
    U = np.column_stack([c["Ux"], c["Uy"], c["Uz"]])
    return friction(cc, c["volume"], c["p"], U)


def friction(cc, vol, p, U) -> dict:
    """Turn means of p and of the velocity along the helix tangent
    (volume-weighted, cells binned by the θ of their nearest helix point),
    and f_D per pair of consecutive turns.  The tangential mean over a
    turn is the bulk velocity u_b the mesh carries (Q / A for a uniform
    section): the faceted section is smaller than πa², and the inlet
    parabola is set at face centres, so u_b exceeds U_B by about 1 %.
    f_D = Δp d / (L_turn ½ u_b²), with u_b the mean over the pair's two
    turns, and Re = u_b d / ν: the flow the mesh carries."""
    th, _ = project(cc)
    ut = np.einsum("ij,ij->i", U, _d1(th) / np.linalg.norm(_d1(th), axis=1)[:, None])
    means, bulk = [], []
    for k in range(TURNS):
        m = (th >= 2 * np.pi * k) & (th < 2 * np.pi * (k + 1))
        means.append(float(np.sum(p[m] * vol[m]) / np.sum(vol[m])))
        bulk.append(float(np.sum(ut[m] * vol[m]) / np.sum(vol[m])))
    ub = [0.5 * (bulk[k] + bulk[k + 1]) for k in range(TURNS - 1)]
    f = [(means[k] - means[k + 1]) * D / (L_TURN * 0.5 * ub[k] ** 2) for k in range(TURNS - 1)]
    return {"turn_mean_p": means, "u_bulk_per_turn": bulk, "u_bulk_per_pair": ub,
            "f_per_pair": f}


def derived(re_: float, fr: dict) -> dict:
    """f and the numbers derived from it, from :func:`friction`'s turn
    means: what a volunteer's level is rechecked against."""
    f = fr["f_per_pair"][GATED_PAIR]
    re_b = re_ * fr["u_bulk_per_pair"][GATED_PAIR] / U_B         # ν = U_B d / re_
    return {"re_bulk": re_b, "f": f, "f_ito": ito(re_b), "f_err_ito": f / ito(re_b) - 1,
            "fc_over_fs": f / (64 / re_b),
            "turn_agreement": fr["f_per_pair"][-1] / fr["f_per_pair"][GATED_PAIR] - 1}


def evaluate(d: Path, args: dict, read_samples) -> dict:
    """Level (*args*: ``re``, ``n_arc``): its values, written to
    ``d/level.json``; and ``d/extra.json`` for a mapped start."""
    d = Path(d)
    re_, n_arc = args["re"], args["n_arc"]
    mesh = json.loads((d / "mesh.json").read_text(encoding="utf-8"))
    solver = json.loads((d / "solver.json").read_text(encoding="utf-8"))
    fr = samples_friction(d, read_samples)
    values = {"re": re_, "n_arc": n_arc, "cells": mesh["cells"],
              "layers_per_turn": LAYERS_PER_TURN[n_arc], "area_ratio": area_ratio(n_arc),
              "min_scaled_jacobian": mesh["quality"]["min_scaled_jacobian"], **mesh["counts"],
              **{f"check_{k}": v for k, v in solver["check"].items()},
              "steps": solver["steps"], "converged": solver["converged"],
              "finished": solver["converged"] or solver["steps"] >= END_TIME,
              **fr, **derived(re_, fr), "init_from": solver["init_from"],
              "wall_s": solver["wall_s"], "f_history": solver["f_history"]}
    (d / "level.json").write_text(json.dumps(values, indent=1), encoding="utf-8",
                                  newline="\n")
    if solver.get("source"):
        (d / "extra.json").write_text(json.dumps({"map_sources": {args["level"]: solver["source"]}},
                                                 indent=1), encoding="utf-8", newline="\n")
    return values


def plot(d: Path) -> None:
    """``plots/f_history.png``: f (turns 2 → 3) per chunk, with Ito's."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    v = json.loads((Path(d) / "level.json").read_text(encoding="utf-8"))
    fig, ax = plt.subplots(figsize=(5, 3))
    ax.plot([h["step"] for h in v["f_history"]], [h["f"] for h in v["f_history"]], ".-", ms=3)
    ax.axhline(v["f_ito"], color="0.3", lw=1, label="Ito")
    ax.set_xlabel("iteration")
    ax.set_ylabel("f, turns 2 → 3")
    ax.legend(frameon=False)
    fig.tight_layout()
    out = Path(d) / "plots" / "f_history.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=120, metadata={"Software": None})
    plt.close(fig)
