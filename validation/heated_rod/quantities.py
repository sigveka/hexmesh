"""The heated rod's solver-neutral stage: evaluate (task 0213).

From ``samples/cells.csv`` (each cell's centre, volume and temperature)
and ``samples/wall.csv`` (each wall face's heat flow), with
``mesh.json`` and, if a solver wrote one, ``solver.json``, it writes the
level's values to ``level.json``.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from hexmesh.sections.oh import OH_RATIO                       # noqa: E402

PROBLEM = json.loads((HERE / "problem.json").read_text(encoding="utf-8"))
R = PROBLEM["geometry"]["radius"]
LENGTH = PROBLEM["geometry"]["length"]
DT = PROBLEM["solid"]["diffusivity"]
SU = PROBLEM["solid"]["source"]
T_W = PROBLEM["boundaries"]["rod_wall"]["value"]
DT0_EXACT = SU * R**2 / (4 * DT)     # centre excess q'''R²/(4k) = 1 K


def t_exact(r):
    return T_W + SU * (R**2 - np.asarray(r) ** 2) / (4 * DT)


def results(d: Path, read_samples) -> dict:
    """The level's temperature values from *d*'s samples."""
    c = {k: np.asarray(v) for k, v in read_samples(
        Path(d) / "samples/cells.csv", PROBLEM["samples"]["cells"]["columns"]).items()}
    w = read_samples(Path(d) / "samples/wall.csv", PROBLEM["samples"]["wall"]["columns"])
    T, vol = c["T"], c["volume"]
    cy, cz = c["y"], c["z"]
    r = np.hypot(cy, cz)
    err = T - t_exact(r)
    V = float(vol.sum())
    q_wall = float(np.sum(w["heat_flow"]))
    q_gen = SU * V
    # centre excess: T = c0 − c2 r² fitted to the cells within R/3
    fit = r < R / 3
    c0, _ = np.linalg.lstsq(np.column_stack([np.ones(fit.sum()), r[fit] ** 2]),
                            T[fit], rcond=None)[0]
    worst = int(np.argmax(np.abs(err)))
    # Error by region: the O-H core square (half-side OH_RATIO·R/√2), the
    # ring within 10° of a diagonal (the core corners' sector), and the
    # rest of the ring; L2 over the region, normalised by the whole volume.
    half = OH_RATIO * R / math.sqrt(2)
    core = (np.abs(cy) < half) & (np.abs(cz) < half)
    diag = np.abs(np.degrees(np.arctan2(np.abs(cz), np.abs(cy))) - 45) < 10
    regions = {"core": core, "ring_diagonal": ~core & diag, "ring_other": ~core & ~diag}
    region_l2 = {k: float(math.sqrt(np.sum(vol[m] * err[m] ** 2) / V)) / DT0_EXACT
                 for k, m in regions.items()}
    return {
        "volume": V, "volume_err_signed": (V - math.pi * R**2 * LENGTH) / (math.pi * R**2 * LENGTH),
        "q_gen": q_gen, "q_wall": q_wall, "energy_err": abs(q_wall - q_gen) / q_gen,
        "dt0": float(c0) - T_W, "dt0_err_signed": (float(c0) - T_W - DT0_EXACT) / DT0_EXACT,
        "dt0_fit_cells": int(fit.sum()),
        "l2_err": float(math.sqrt(np.sum(vol * err**2) / V)) / DT0_EXACT,
        "max_err": float(np.abs(err).max()) / DT0_EXACT,
        "mean_err_signed": float(np.sum(vol * err) / V) / DT0_EXACT,
        "max_err_r": float(r[worst] / R),
        "max_err_angle": float(math.degrees(math.atan2(cz[worst], cy[worst])) % 90),
        "region_l2": region_l2,
    }


def evaluate(d: Path, series: str, k: int, read_samples) -> dict:
    """Level *k* of *series*: its values, written to ``d/level.json``."""
    d = Path(d)
    mesh = json.loads((d / "mesh.json").read_text(encoding="utf-8"))
    solver = d / "solver.json"
    values = {"series": series, "k": k, **mesh["counts"], "cells": mesh["cells"],
              "min_scaled_jacobian": mesh["quality"]["min_scaled_jacobian"],
              **(json.loads(solver.read_text(encoding="utf-8")) if solver.exists() else {}),
              **results(d, read_samples)}
    (d / "level.json").write_text(json.dumps(values, indent=1), encoding="utf-8",
                                  newline="\n")
    return values


def plot(d: Path, read_samples) -> None:
    """``plots/profile.png``: each cell's temperature against r, with the
    exact profile."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    c = read_samples(Path(d) / "samples/cells.csv", ["y", "z", "T"])
    r = np.hypot(c["y"], c["z"])
    fig, ax = plt.subplots(figsize=(5, 3.5))
    rr = np.linspace(0, R, 100)
    ax.plot(rr / R, t_exact(rr), color="0.3", lw=1, label="exact")
    ax.plot(r / R, c["T"], ".", ms=3, label="cells")
    ax.set_xlabel("r / R")
    ax.set_ylabel("T (K)")
    ax.legend(frameon=False)
    fig.tight_layout()
    out = Path(d) / "plots" / "profile.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=120, metadata={"Software": None})
    plt.close(fig)
