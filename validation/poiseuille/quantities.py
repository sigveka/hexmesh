"""Poiseuille's solver-neutral stages: evaluate and plot (task 0198).

``evaluate`` reads the samples (``samples/<set>.csv``, the layout
``problem.json`` names), ``mesh.json`` and, if a solver wrote one,
``solver.json``, and writes the level's values to ``level.json``.  It
never reads a solver's files: a user of another solver who writes the
samples gets the same values, and the same verdict from :func:`recheck`.

Signed errors against three references:

- ``*_q`` (gated, decision 0063): Poiseuille on the specified radius R at
  the flow the run realised (``q_out``), so a solver is judged on the
  problem it solved, not on how its inlet carries the stated velocity;
- the exact solution at the intended velocity (reported);
- Poiseuille for the circle of the meshed inlet's area, carrying the
  measured flow (decision 0015; a diagnostic).

The gates are in ``case.json``; ``run.recheck`` applies them to all three
levels.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROBLEM = json.loads((HERE / "problem.json").read_text(encoding="utf-8"))

D = PROBLEM["geometry"]["diameter"]
R = D / 2
NU = PROBLEM["fluid"]["kinematic_viscosity"]
U_MEAN = PROBLEM["flow"]["bulk_velocity"]
Q_INTENDED = PROBLEM["flow"]["rate"]
X_A = PROBLEM["samples"]["planeA"]["point"][0]
X_B = PROBLEM["samples"]["planeB"]["point"][0]
DP_EXACT = 32 * NU * U_MEAN * (X_B - X_A) / D**2   # kinematic, p/ρ
U_MAX_EXACT = 2 * U_MEAN


def _samples(d: Path, name: str, read_samples) -> dict:
    import numpy as np
    cols = PROBLEM["samples"][name]["columns"]
    return {k: np.asarray(v) for k, v in read_samples(Path(d) / "samples" / f"{name}.csv",
                                                      cols).items()}


def flow(d: Path, read_samples) -> dict:
    """The flow's values from the samples in *d* (``problem.json``'s
    quantities and the errors against both references)."""
    import numpy as np
    s = {n: _samples(d, n, read_samples) for n in PROBLEM["samples"]}

    def area_mean(name, col):
        return float(np.sum(s[name]["area"] * s[name][col]) / s[name]["area"].sum())
    dp = area_mean("planeA", "p") - area_mean("planeB", "p")
    m = s["planeM"]
    u, a = m["Ux"], m["area"]
    r = np.hypot(m["y"], m["z"])
    exact = 2 * U_MEAN * (1 - (r / R) ** 2)
    # u_max is the centreline value.  No face centre lies on the axis (the
    # nearest four are ~0.12 R off it at the coarse level, a 1.5 % offset in
    # the exact profile), so fit u = c0 - c2 r² to the faces within R/3 and
    # take c0.  The four-face mean, and the exact profile sampled at the
    # same faces, are reported too.
    fit = r < R / 3
    c0, _ = np.linalg.lstsq(np.column_stack([np.ones(fit.sum()), r[fit] ** 2]),
                            u[fit], rcond=None)[0]
    u_max = float(c0)
    near = np.argsort(r)[:4]
    q_in = float(s["inlet"]["flux"].sum())
    q_out = float(s["outlet"]["flux"].sum())
    q_exact = Q_INTENDED
    u_q = q_out / (math.pi * R**2)              # the realised bulk velocity, radius R
    dp_q, u_max_q = DP_EXACT * u_q / U_MEAN, 2 * u_q
    dp_eq, u_eq = (dp - dp_q) / dp_q, (u_max - u_max_q) / u_max_q
    area = float(s["inlet"]["area"].sum())
    dp_mesh = 8 * math.pi * NU * (X_B - X_A) * q_out / area**2
    u_max_mesh = 2 * q_out / area
    dp_e, u_e = (dp - DP_EXACT) / DP_EXACT, (u_max - U_MAX_EXACT) / U_MAX_EXACT
    return {
        "dp": dp, "dp_ref_q": dp_q, "dp_n": dp / dp_q,
        "dp_err_q": abs(dp_eq), "dp_err_q_signed": dp_eq,
        "u_max_ref_q": u_max_q, "u_max_n": u_max / u_max_q,
        "u_max_err_q": abs(u_eq), "u_max_err_q_signed": u_eq,
        "q_err_signed": (q_out - q_exact) / q_exact, "re": u_q * D / NU,
        "dp_err": abs(dp_e), "dp_err_signed": dp_e,
        "u_max": u_max, "u_max_err": abs(u_e), "u_max_err_signed": u_e,
        "area": area, "area_err_signed": (area - math.pi * R**2) / (math.pi * R**2),
        "dp_ref_mesh": dp_mesh, "dp_err_mesh": (dp - dp_mesh) / dp_mesh,
        "u_max_ref_mesh": u_max_mesh, "u_max_err_mesh": (u_max - u_max_mesh) / u_max_mesh,
        "u_max_fit_faces": int(fit.sum()),
        "u_near_axis": float(u[near].mean()),
        "u_max_axis_offset": float(r[near].mean()),
        "u_max_sampling_err": abs(float(exact[near].mean()) - U_MAX_EXACT) / U_MAX_EXACT,
        "q_in": q_in, "q_out": q_out,
        "mass_err": abs(q_out - q_in) / q_in,
        "q_err": abs(q_in - q_exact) / q_exact,
        "q_plane_err": abs(float(np.sum(a * u)) - q_exact) / q_exact,
        "profile_err": float(np.max(np.abs(u - exact)) / U_MAX_EXACT),
        "profile": sorted(zip(r.tolist(), u.tolist())),
    }


def reference() -> tuple[list[str], list[list]]:
    """The exact solution as a table (the bundle's ``reference.csv``)."""
    refs = PROBLEM["references"]
    return (["quantity", "value", "unit", "how"],
            [["dp_exact", DP_EXACT, refs["dp_exact"]["unit"], refs["dp_exact"]["formula"]],
             ["u_max_exact", U_MAX_EXACT, refs["u_max_exact"]["unit"],
              refs["u_max_exact"]["formula"]]])


def evaluate(d: Path, level: str, factor: int, read_samples) -> dict:
    """Level *level*'s values from *d*'s samples, ``mesh.json`` and
    ``solver.json`` (if there), written to ``d/level.json``."""
    d = Path(d)
    mesh = json.loads((d / "mesh.json").read_text(encoding="utf-8"))
    solver = d / "solver.json"
    values = {"level": level, "factor": factor, "cells": mesh["cells"], **mesh["counts"],
              "min_scaled_jacobian": mesh["quality"]["min_scaled_jacobian"],
              **(json.loads(solver.read_text(encoding="utf-8")) if solver.exists() else {}),
              **flow(d, read_samples)}
    (d / "level.json").write_text(json.dumps(values, indent=1), encoding="utf-8",
                                  newline="\n")
    return values


def plot(d: Path, read_samples) -> None:
    """``plots/profile.png``: the velocity at the mid plane against r,
    with the exact profile."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    m = _samples(d, "planeM", read_samples)
    r = np.hypot(m["y"], m["z"])
    fig, ax = plt.subplots(figsize=(5, 3.5))
    rr = np.linspace(0, R, 100)
    ax.plot(rr / R, 2 * (1 - (rr / R) ** 2), color="0.3", lw=1, label="exact")
    ax.plot(r / R, m["Ux"] / U_MEAN, ".", ms=3, label="samples, x = 20 D")
    ax.set_xlabel("r / R")
    ax.set_ylabel("u / Ū")
    ax.legend(frameon=False)
    fig.tight_layout()
    out = Path(d) / "plots" / "profile.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=120, metadata={"Software": None})
    plt.close(fig)
