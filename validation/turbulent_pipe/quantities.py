"""The turbulent pipe's solver-neutral stages: evaluate and plot (task
0213).

From every cell (centre, volume, axial velocity), the wall's faces (area,
unit normal, the wall cell's distance) and the driving pressure gradient
at each iteration, with ``mesh.json`` and, if a solver wrote one,
``solver.json``, it writes the level's values to ``level.json``.  The
wall shear stress follows exactly from the periodic pipe's momentum
balance, τ_w = (dp/dx) V / A_wall; f = 8 τ_w / U_b².  U_c / U_b and
u⁺(y⁺) are interpolated from the cell centres of one cross-section along
the 45° radius.  References: McKeon et al. (2005) eq. 3.5 for f, the DNS
(``data/``, CC-BY-4.0) for U_c / U_b and u⁺.
"""
from __future__ import annotations

import importlib.util
import json
import math
import re
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PROBLEM = json.loads((HERE / "problem.json").read_text(encoding="utf-8"))
R = PROBLEM["geometry"]["radius"]
LENGTH = PROBLEM["geometry"]["length"]
YPLUS_SAMPLES = (1, 10, 30, 100)
#: DNS mean profiles [el_khoury_and_schlatter_etal_2013], Zenodo 10.5281/zenodo.7352880
DNS = {550: HERE / "data/550_Re_1.dat", 1000: HERE / "data/1000_Re_1.dat"}

_spec = importlib.util.spec_from_file_location("turbulent_pipe_cases", HERE / "mesh.py")
cases = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cases)                 # CASES, mckeon(), nu()
CASES, mckeon = cases.CASES, cases.mckeon


def blasius(re_b: float) -> float:
    return 0.3164 * re_b ** -0.25


def read_dns(path: Path) -> dict:
    """Re_τ, u_τ/U_b and the profile columns (y⁺ ascending)."""
    text = path.read_text(encoding="utf-8")
    re_tau = float(re.search(r"Re_tau\s*=\s*([\d.E+-]+)", text).group(1))
    ratio = float(re.search(r"u_tau/U_b\s*=\s*([\d.E+-]+)", text).group(1))
    rows = np.array([line.split() for line in text.splitlines()
                     if re.match(r"\s*[\d.]+E[+-]\d+\s", line)], float)
    rows = rows[np.argsort(rows[:, 1])]
    return {"re_tau": re_tau, "u_tau_over_ub": ratio, "y_plus": rows[:, 1],
            "u_plus": rows[:, 2], "uc_over_ub": float(rows[-1, 3]),
            "f": 8 * ratio ** 2}


def _read(d: Path, name: str, read_samples) -> dict:
    return {k: np.asarray(v, float) for k, v in read_samples(
        Path(d) / "samples" / f"{name}.csv", PROBLEM["samples"][name]["columns"]).items()}


def wall_distance(cc: np.ndarray, fc: np.ndarray, n: np.ndarray) -> np.ndarray:
    """Each cell centre's distance to the nearest of the wall faces (centres
    *fc*, unit normals *n*), along that face's normal.  The meshed wall is
    faceted: between nodes it lies inside R, by about a viscous unit at
    k = 1, so R − r is not the wall distance near the wall."""
    from scipy.spatial import cKDTree
    _, near = cKDTree(fc).query(cc, k=4)
    d = np.abs(np.einsum("ijk,ijk->ij", cc[:, None, :] - fc[near], n[near]))
    return d.min(axis=1)


def _along_radius(cc: np.ndarray, yw: np.ndarray, u: np.ndarray, y: np.ndarray) -> np.ndarray:
    """u at wall distances *y* along the 45° radius of the first
    cross-section's cell centres, linear in (wall distance *yw*, angle).
    The centre (y = R) and the core (y ≥ R/2) are interpolated in
    Cartesian coordinates; NaN outside the cell centres (below the first)."""
    from scipy.interpolate import LinearNDInterpolator
    layers = np.unique(np.round(cc[:, 0] / LENGTH, 6)).size
    first = cc[:, 0] < cc[:, 0].min() + 0.5 * LENGTH / layers
    yz, v, w = cc[first][:, 1:], u[first], yw[first]
    y = np.asarray(y, float)
    out = np.full(len(y), np.nan)
    th = np.arctan2(yz[:, 1], yz[:, 0])
    ring = (w < 0.6 * R) & (np.abs(th - math.pi / 4) < math.pi / 4)
    rest = y < 0.5 * R
    polar = LinearNDInterpolator(np.c_[w[ring] / R, th[ring]], v[ring])
    out[rest] = polar(np.c_[y[rest] / R, np.full(int(rest.sum()), math.pi / 4)])
    s = (R - y[~rest]) / math.sqrt(2)
    out[~rest] = LinearNDInterpolator(yz, v)(np.c_[s, s])
    return out


def results(d: Path, nu: float, c: dict, read_samples) -> dict:
    """The level's values from *d*'s samples."""
    cells = _read(d, "cells", read_samples)
    w = _read(d, "wall", read_samples)
    grads = list(_read(d, "drive", read_samples)["dpdx"])
    cc, vol, ux = np.column_stack([cells["x"], cells["y"], cells["z"]]), cells["volume"], cells["Ux"]
    fc, n = np.column_stack([w["x"], w["y"], w["z"]]), np.column_stack([w["nx"], w["ny"], w["nz"]])
    a_wall = float(w["area"].sum())
    dpdx = float(grads[-1])
    tau = dpdx * vol.sum() / a_wall
    u_tau = math.sqrt(tau)
    ub = float(np.sum(vol * ux) / vol.sum())
    d = w["wall_cell_distance"]
    yplus = u_tau * d / nu
    f = 8 * tau / ub ** 2
    ys = np.array(YPLUS_SAMPLES, float) * nu / u_tau
    line_y = R * (1 - np.r_[np.geomspace(1e-4, 0.5, 40), np.linspace(0.55, 1.0, 10)])
    # the last 50 steps' pressure-gradient drift: a convergence measure
    drift = float(abs(grads[-1] - grads[-51]) / abs(grads[-1])) if len(grads) > 51 else None
    yw = wall_distance(cc, fc, n)
    up = _along_radius(cc, yw, ux, np.r_[ys, R, R - line_y]) / u_tau
    out = {
        "dpdx": dpdx, "dpdx_drift_50": drift, "tau_w": tau, "u_tau": u_tau, "u_b": ub,
        "re_tau": u_tau * R / nu, "f": f,
        "f_mckeon": mckeon(c["re_b"]), "f_blasius": blasius(c["re_b"]),
        "f_err_mckeon": f / mckeon(c["re_b"]) - 1,
        "yplus_first_max": float(yplus.max()), "yplus_first_mean": float(yplus.mean()),
        "uc_over_ub": float(up[len(ys)] * u_tau / ub),
        "u_plus_at": dict(zip(map(str, YPLUS_SAMPLES), map(_num, up[:len(ys)]))),
        "u_plus_centre": _num(up[len(ys)]),
        "profile": {"y_plus": (u_tau * (R - line_y) / nu).tolist(),
                    "u_plus": [_num(v) for v in up[len(ys) + 1:]]},
    }
    if c["dns"]:
        ref = read_dns(DNS[c["dns"]])
        out.update(
            dns_re_tau=ref["re_tau"], dns_f=ref["f"], f_err_dns=f / ref["f"] - 1,
            dns_uc_over_ub=ref["uc_over_ub"],
            uc_err=out["uc_over_ub"] / ref["uc_over_ub"] - 1,
            dns_u_plus_at={str(y): float(np.interp(y, ref["y_plus"], ref["u_plus"]))
                           for y in YPLUS_SAMPLES},
            dns_u_plus_centre=float(ref["u_plus"][-1]))
    return out


def _num(v) -> float | None:
    return None if v is None or not np.isfinite(v) else float(v)


def evaluate(d: Path, name: str, k: int, read_samples) -> dict:
    """Case *name* at level *k*: its values, written to ``d/level.json``."""
    d = Path(d)
    c = CASES[name]
    nu = cases.nu(name)
    mesh = json.loads((d / "mesh.json").read_text(encoding="utf-8"))
    solver = d / "solver.json"
    values = {"case": name, "k": k, "cells": mesh["cells"], "re_b": c["re_b"], "nu": nu,
              "wall": c["wall"], "design_wall_yplus": c["wall_yplus"], **mesh["counts"],
              **(json.loads(solver.read_text(encoding="utf-8")) if solver.exists() else {}),
              **results(d, nu, c, read_samples)}
    (d / "level.json").write_text(json.dumps(values, indent=1), encoding="utf-8",
                                  newline="\n")
    return values


def plot(d: Path, name: str) -> None:
    """``plots/u_plus.png``: u⁺(y⁺) along the 45° radius, with the DNS."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    v = json.loads((Path(d) / "level.json").read_text(encoding="utf-8"))
    fig, ax = plt.subplots(figsize=(5, 3.5))
    p = v["profile"]
    ax.semilogx(p["y_plus"], [np.nan if u is None else u for u in p["u_plus"]], label=name)
    if CASES[name]["dns"]:
        ref = read_dns(DNS[CASES[name]["dns"]])
        ax.semilogx(ref["y_plus"], ref["u_plus"], color="0.3", lw=1, label="DNS")
    ax.set_xlabel("y⁺")
    ax.set_ylabel("u⁺")
    ax.legend(frameon=False)
    fig.tight_layout()
    out = Path(d) / "plots" / "u_plus.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=120, metadata={"Software": None})
    plt.close(fig)
