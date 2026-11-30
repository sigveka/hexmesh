"""The rectangular duct's solver-neutral stages: evaluate and plot
(task 0213), and the exact solution, which the setup stage's inlet also
takes.

From the planes' faces (pressure; the axial velocity on the profile
plane) and the inlet's and outlet's flux, with ``mesh.json`` and, if a
solver wrote one, ``solver.json``, it writes the level's values to
``level.json``.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PROBLEM = json.loads((HERE / "problem.json").read_text(encoding="utf-8"))
DH = PROBLEM["geometry"]["hydraulic_diameter"]
NU = PROBLEM["fluid"]["kinematic_viscosity"]
U_MEAN = PROBLEM["boundaries"]["fluid_inlet"]["value"]
RATIOS = tuple(PROBLEM["geometry"]["aspect_ratios"])
X_A, X_B = PROBLEM["samples"]["planeA"]["point"][0], PROBLEM["samples"]["planeB"]["point"][0]
# Shah & London (1978), Table 46 (RESEARCH §7.8): f·Re on D_h, Darcy f
FRE_TABLE = {1: 56.91, 2: 62.19, 4: 72.93}
SERIES_TERMS = 4001       # odd n up to this; checked against twice as many


def half_sides(ratio: float) -> tuple[float, float]:
    """(a, b): half width and half height for D_h = 4ab/(a + b) = DH."""
    b = DH * (ratio + 1) / (4 * ratio)
    return ratio * b, b


# --- exact solution ----------------------------------------------------------
#
# μ∇²u = dp/dx on |y| ≤ a, |z| ≤ b, u = 0 on the walls.  With s = b the
# half-side along the cosine (the shorter, for fast convergence) and
# G = −(dp/dx)/ρ (kinematic):
#
#   u = (G/2ν)(s² − z²)
#       − (16 s² G/(ν π³)) Σ_{n odd} (−1)^((n−1)/2) / n³
#             · cosh(nπy/2s) / cosh(nπa/2s) · cos(nπz/2s)
#
# (the parallel-plate parabola, whose own cosine series is the "1" of the
# usual form, minus the end-wall correction, which decays like
# exp(−nπ(a − |y|)/2s)), and
#
#   Q = (4 a s³ G / 3ν) [1 − (192 s/(π⁵ a)) Σ_{n odd} tanh(nπa/2s) / n⁵]
#
# [shah_and_london_1978], [white_2006] §3-3.

def _odd(terms: int) -> np.ndarray:
    return np.arange(1, terms + 1, 2, dtype=float)


def flow_per_gradient(a: float, b: float, terms: int = SERIES_TERMS) -> float:
    """Q / G for G = −(dp/dx)/ρ = 1 (ν = NU)."""
    n = _odd(terms)
    s = b
    return 4 * a * s**3 / (3 * NU) * (1 - 192 * s / (math.pi**5 * a)
                                      * float(np.sum(np.tanh(n * math.pi * a / (2 * s)) / n**5)))


def velocity_per_gradient(y, z, a: float, b: float, terms: int = SERIES_TERMS) -> np.ndarray:
    """u / G at (y, z) (arrays), G = 1."""
    y, z = np.abs(np.asarray(y, float)), np.asarray(z, float)
    s = b
    n = _odd(terms)[:, None]
    k = n * math.pi / (2 * s)
    # cosh(k y)/cosh(k a) without overflow
    ratio = np.exp(k * (y - a)) * (1 + np.exp(-2 * k * y)) / (1 + np.exp(-2 * k * a))
    sign = np.where(((n - 1) / 2) % 2 == 0, 1.0, -1.0)
    corr = np.sum(sign / n**3 * ratio * np.cos(k * z), axis=0)
    return (s**2 - z**2) / (2 * NU) - 16 * s**2 / (NU * math.pi**3) * corr


def exact(ratio: float) -> dict:
    """The developed solution at U_MEAN: pressure gradient, f·Re, centre
    velocity."""
    a, b = half_sides(ratio)
    area = 4 * a * b
    g = U_MEAN * area / flow_per_gradient(a, b)
    return {"a": a, "b": b, "area": area, "G": g,
            "fRe": 2 * DH**2 * g / (NU * U_MEAN),
            "u_c": g * float(velocity_per_gradient([0.0], [0.0], a, b)[0])}


def check_series() -> dict:
    """The series against Shah & London's f·Re, the parallel-plate limit
    (96, u_c/Ū = 3/2) and itself at twice the terms."""
    out = {}
    for ratio in list(RATIOS) + [1000]:
        e = exact(ratio)
        a, b = half_sides(ratio)
        y, z = np.meshgrid(np.linspace(-a, a, 41)[1:-1], np.linspace(-b, b, 21)[1:-1])
        u1 = velocity_per_gradient(y.ravel(), z.ravel(), a, b)
        u2 = velocity_per_gradient(y.ravel(), z.ravel(), a, b, 2 * SERIES_TERMS)
        out[ratio] = {"fRe": e["fRe"], "fRe_table": FRE_TABLE.get(ratio, 96.0),
                      "u_c/U": e["u_c"] / U_MEAN,
                      "terms_change": float(np.max(np.abs(u1 - u2)) / np.max(np.abs(u2)))}
    return out


def profile(ratio: float):
    """The exact developed velocity u(y, z) at Ū, for the setup's inlet."""
    e = exact(ratio)
    return lambda y, z: e["G"] * velocity_per_gradient(y, z, e["a"], e["b"])


#: the centre velocity: a fit u = c0 + c1 y² + c2 z² + c3 y²z² to the faces
#: of the profile plane within this fraction of each half-side; c0
CENTRE_WINDOW = 0.4


def centre_fit(y, z, u, a, b) -> tuple[float, int]:
    near = (np.abs(y) < CENTRE_WINDOW * a) & (np.abs(z) < CENTRE_WINDOW * b)
    Y, Z = (y[near] / a) ** 2, (z[near] / b) ** 2
    A = np.column_stack([np.ones(near.sum()), Y, Z, Y * Z])
    return float(np.linalg.lstsq(A, u[near], rcond=None)[0][0]), int(near.sum())


def _read(d: Path, name: str, read_samples) -> dict:
    return {k: np.asarray(v, float) for k, v in read_samples(
        Path(d) / "samples" / f"{name}.csv", PROBLEM["samples"][name]["columns"]).items()}


def results(d: Path, ratio: float, read_samples) -> dict:
    """The level's values from *d*'s samples."""
    e = exact(ratio)
    a, b = e["a"], e["b"]
    s = {n: _read(d, n, read_samples) for n in PROBLEM["samples"]}
    p_avg = {n: float(np.sum(s[n]["area"] * s[n]["p"]) / s[n]["area"].sum())
             for n in ("planeA", "planeB")}
    dp = p_avg["planeA"] - p_avg["planeB"]
    q_in = float(s["inlet"]["flux"].sum())
    q_out = float(s["outlet"]["flux"].sum())
    area = float(s["inlet"]["area"].sum())
    u_bulk = q_out / area
    fre = 2 * DH**2 * (dp / (X_B - X_A)) / (NU * u_bulk)

    m = s["planeM"]
    y, z, u, ar = m["y"], m["z"], m["Ux"], m["area"]
    ue = e["G"] * velocity_per_gradient(y, z, a, b)
    u_c, n_fit = centre_fit(y, z, u, a, b)
    u_c_sampled, _ = centre_fit(y, z, ue, a, b)
    fre_e, uc_e = e["fRe"], e["u_c"]
    return {
        "dp": dp, "u_bulk": u_bulk, "fRe": fre, "fRe_err_signed": (fre - fre_e) / fre_e,
        "u_c": u_c, "u_c_err_signed": (u_c - uc_e) / uc_e, "u_c_fit_faces": n_fit,
        "u_c_sampling_err": (u_c_sampled - uc_e) / uc_e,
        "profile_max_err": float(np.max(np.abs(u - ue)) / uc_e),
        "profile_rms_err": float(np.sqrt(np.sum(ar * (u - ue) ** 2) / ar.sum()) / uc_e),
        "area": area, "area_err_signed": (area - e["area"]) / e["area"],
        "q_in": q_in, "q_out": q_out, "mass_err": abs(q_out - q_in) / q_in,
        "q_err": abs(q_in - U_MEAN * e["area"]) / (U_MEAN * e["area"]),
    }


def evaluate(d: Path, args: dict, read_samples) -> dict:
    """The level (*args*: mesh, ratio, k): its values, written to
    ``d/level.json``."""
    d = Path(d)
    mesh = json.loads((d / "mesh.json").read_text(encoding="utf-8"))
    solver = d / "solver.json"
    values = {"mesh": args["mesh"], "ratio": args["ratio"], "k": args["k"],
              "cells": mesh["cells"], **mesh["counts"],
              **({"section": mesh["section"]} if "section" in mesh else
                 {"min_scaled_jacobian": mesh["quality"]["min_scaled_jacobian"]}),
              **(json.loads(solver.read_text(encoding="utf-8")) if solver.exists() else {}),
              **results(d, args["ratio"], read_samples)}
    (d / "level.json").write_text(json.dumps(values, indent=1), encoding="utf-8",
                                  newline="\n")
    return values


def plot(d: Path, ratio: float, read_samples) -> None:
    """``plots/profile.png``: the profile plane's velocity against the
    exact one, face by face."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    m = _read(d, "planeM", read_samples)
    ue = profile(ratio)(m["y"], m["z"])
    fig, ax = plt.subplots(figsize=(4.5, 4))
    ax.plot(ue / U_MEAN, m["Ux"] / U_MEAN, ".", ms=3)
    top = float(max(ue.max(), m["Ux"].max()) / U_MEAN)
    ax.plot([0, top], [0, top], color="0.3", lw=0.8)
    ax.set_xlabel("exact u / Ū")
    ax.set_ylabel("u / Ū at x = 5 D_h")
    fig.tight_layout()
    out = Path(d) / "plots" / "profile.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=120, metadata={"Software": None})
    plt.close(fig)
