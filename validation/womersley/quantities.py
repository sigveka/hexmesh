"""Womersley's solver-neutral stages: evaluate and plot (task 0213), and the
exact solution, which the setup and run stages' inlet also takes.

From the planes' faces at every write of the last period (pressure on
planeA and planeB, the axial velocity on planeM), with ``mesh.json`` and
the solver's facts (``solver.json``: the march), it writes the level's
values to ``level.json``.  The run stage calls :func:`phase_values` on
each period's samples to judge periodicity.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from scipy.special import jv

HERE = Path(__file__).resolve().parent
PROBLEM = json.loads((HERE / "problem.json").read_text(encoding="utf-8"))

# --- physics (the stenosis paper's inlet, varghese_and_frankel_etal_2007b eq. 2.1) --
D = PROBLEM["geometry"]["diameter"]
R = D / 2
U_C = PROBLEM["boundaries"]["fluid_inlet"]["value"]           # steady centreline velocity
RE = 600                        # u_c D / ν
NU = PROBLEM["fluid"]["kinematic_viscosity"]                  # u_c D / RE
ALPHA = PROBLEM["boundaries"]["fluid_inlet"]["with"]["womersley_number"]  # (D/2) √(ω/ν)
OMEGA = ALPHA**2 * NU / R**2    # 0.375
PERIOD = 2 * math.pi / OMEGA    # ≈ 16.755
A = PROBLEM["boundaries"]["fluid_inlet"]["with"]["amplitude"]  # oscillation amplitude
LENGTH = PROBLEM["geometry"]["length"]
X_A, X_M, X_B = (PROBLEM["samples"][n]["point"][0] for n in ("planeA", "planeM", "planeB"))
PLANES = {"planeA": X_A, "planeM": X_M, "planeB": X_B}
PHASES = [0.09 + k / 6 for k in range(6)]   # t/T, the stenosis data's phases
T0 = PHASES[0] * PERIOD                     # start time: the first phase
SAMPLES = 48                                # field writes per period (phases on them)

PERIODIC_TOL = PROBLEM["time"]["stop"]["periodic_change"]   # between periods
MAX_PERIODS = PROBLEM["time"]["stop"]["max_periods"]
#: the axial layers at k1, for the Courant estimate (mesh.py's BASE)
BASE = {"n_layers": (16, 4, 4, 16), "steps": 240}
_I32 = 1j ** 1.5


def exact_u(r, t):
    """Axial velocity: u_c [(1 − (r/R)²) + A Im{(1 − J₀(i^{3/2} α r/R)/J₀(i^{3/2} α)) e^{iωt}}]."""
    r = np.asarray(r, dtype=float)
    osc = (1 - jv(0, _I32 * ALPHA * r / R) / jv(0, _I32 * ALPHA)) * np.exp(1j * OMEGA * t)
    return U_C * ((1 - (r / R) ** 2) + A * np.imag(osc))


def exact_dpdx(t):
    """Kinematic axial pressure gradient: the Poiseuille part −4νu_c/R², and
    from ∂u/∂t = −∂p/∂x + ν∇²u with u's oscillatory part
    u_c A Im{F(r) e^{iωt}}, −∂p/∂x = Im{iω u_c A e^{iωt}} = ω u_c A cos ωt."""
    return -(4 * NU * U_C / R**2 + OMEGA * U_C * A * np.cos(OMEGA * t))


DPDX_AMPLITUDE = OMEGA * U_C * A


def _read(d: Path, name: str, read_samples) -> dict:
    return {k: np.asarray(v, float) for k, v in read_samples(
        Path(d) / "samples" / f"{name}.csv", PROBLEM["samples"][name]["columns"]).items()}


def rows(d: Path, read_samples) -> list[dict]:
    """Per write in *d*'s samples: plane-mean pressures, the mid-plane
    profile's errors, centreline and flow rate, and dp/dx."""
    s = {n: _read(d, n, read_samples) for n in PLANES}
    out = []
    for t in dict.fromkeys(s["planeM"]["t"].tolist()):
        row: dict = {"t": t}
        for name in PLANES:
            m = s[name]["t"] == t
            a = s[name]["area"][m]
            if name != "planeM":
                row[f"p_{name}"] = float(np.sum(a * s[name]["p"][m]) / a.sum())
                continue
            u = s[name]["Ux"][m]
            r = np.hypot(s[name]["y"][m], s[name]["z"][m])
            ex = exact_u(r, t)
            err = (u - ex) / U_C
            near = np.argsort(r)[:4]
            row.update(profile_max=float(np.abs(err).max()),
                       profile_rms=float(np.sqrt(np.sum(a * err**2) / a.sum())),
                       u_axis=float(u[near].mean()), u_axis_exact=float(ex[near].mean()),
                       q=float(np.sum(a * u)), q_exact=float(np.sum(a * ex)))
        row["dpdx"] = (row["p_planeB"] - row["p_planeA"]) / (X_B - X_A)
        row["dpdx_exact"] = float(exact_dpdx(t))
        out.append(row)
    return out


def fit_dpdx(rows: list[dict]) -> dict:
    """dpdx(t) ≈ c0 + c1 cos ωt + s1 sin ωt over one period: amplitude and
    phase (degrees, of the cos term) against the exact −ω u_c A cos ωt."""
    t = np.array([r["t"] for r in rows])
    y = np.array([r["dpdx"] for r in rows])
    M = np.column_stack([np.ones_like(t), np.cos(OMEGA * t), np.sin(OMEGA * t)])
    c0, c1, s1 = np.linalg.lstsq(M, y, rcond=None)[0]
    amp = math.hypot(c1, s1)
    # exact: c1 = −ω u_c A, s1 = 0; phase lag of the fitted term relative to it
    phase = math.degrees(math.atan2(-s1, -c1))
    mean = -4 * NU * U_C / R**2
    return {"dpdx_amplitude": amp, "dpdx_amplitude_err": (amp - DPDX_AMPLITUDE) / DPDX_AMPLITUDE,
            "dpdx_phase_deg": phase, "dpdx_mean": c0, "dpdx_mean_err": (c0 - mean) / abs(mean)}


def phase_rows(rows: list[dict], period_start: float) -> list[dict]:
    """The rows at the six phases (PHASES), by nearest time."""
    out = []
    for k, ph in enumerate(PHASES):
        # the period's samples exclude its start (the previous period's
        # end), so the first phase is its last sample
        target = period_start + ((ph - PHASES[0]) * PERIOD if k else PERIOD)
        out.append(min(rows, key=lambda r: abs(r["t"] - target)))
    return out


def phase_values(d: Path, period_start: float, read_samples) -> list[dict]:
    """The period's rows at the six phases: what periodicity is judged on."""
    return phase_rows(rows(d, read_samples), period_start)


def change(prev: list[dict], cur: list[dict]) -> float:
    """The largest change of the phase values between two periods."""
    return max(max(abs(a["u_axis"] - b["u_axis"]) / U_C,
                   abs(a["dpdx"] - b["dpdx"]) / DPDX_AMPLITUDE) for a, b in zip(prev, cur))


def last_period(d: Path, march: dict, read_samples) -> dict:
    """The level's values from the last period's samples (*march*: the run
    stage's record)."""
    rs = rows(d, read_samples)
    ph = phase_rows(rs, march["start"] + (march["periods"] - 1) * PERIOD)
    t = np.array([r["t"] for r in rs])
    ua = np.array([r["u_axis_exact"] for r in rs])
    peak, low = rs[int(ua.argmax())], rs[int(ua.argmin())]
    return {
        "periods": march["periods"],
        "periodic_change": march["changes"][-1][1] if march["changes"] else None,
        "inlet_applied_err": march["inlet_applied_err"],
        "phases": [{"t_over_T": round(((r["t"]) / PERIOD) % 1, 4),
                    **{k: r[k] for k in ("profile_max", "profile_rms", "u_axis", "u_axis_exact",
                                         "dpdx", "dpdx_exact")}} for r in ph],
        "peak": {k: peak[k] for k in ("t", "profile_max", "profile_rms", "u_axis", "u_axis_exact")},
        "minimum": {k: low[k] for k in ("t", "profile_max", "profile_rms", "u_axis", "u_axis_exact")},
        "profile_max_all": max(r["profile_max"] for r in [*ph, peak, low]),
        "u_axis_peak": peak["u_axis"], "u_axis_peak_exact": peak["u_axis_exact"],
        "q_err_max": max(abs(r["q"] - r["q_exact"]) / abs(r["q_exact"]) for r in rs),
        **fit_dpdx(rs),
        "samples_per_period": len(t),
    }


def evaluate(d: Path, args: dict, read_samples) -> dict:
    """The level (*args*: ``level``, ``factor``, ``dt_factor`` and, for a
    level with Δt halved, its ``base``): its values, written to
    ``d/level.json``."""
    d = Path(d)
    solver = json.loads((d / "solver.json").read_text(encoding="utf-8"))
    dt = solver["dt"]
    values = {"level": args.get("base", args["level"]), "factor": args["factor"],
              "dt_factor": args["dt_factor"]}
    if not solver["warm_start"]:
        mesh = json.loads((d / "mesh.json").read_text(encoding="utf-8"))
        values.update({"cells": mesh["cells"], "cells_foam": solver["cells_foam"],
                       "mesh_ok": solver["mesh_ok"], "retyped": solver["retyped"],
                       "min_scaled_jacobian": mesh["quality"]["min_scaled_jacobian"],
                       "max_non_orthogonality": solver["max_non_orthogonality"]})
    values.update({"steps_per_period": solver["steps_per_period"], "dt": dt,
                   "start": solver["start"], "warm_start": solver["warm_start"],
                   "courant_estimate": (1 + A) * U_C * dt
                   / (LENGTH / (sum(BASE["n_layers"]) * args["factor"])),
                   **last_period(d, solver, read_samples)})
    (d / "level.json").write_text(json.dumps(values, indent=1), encoding="utf-8",
                                  newline="\n")
    return values


def plot(d: Path, read_samples) -> None:
    """``plots/centreline.png``: the centreline velocity and dp/dx over the
    last period, with the exact ones."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    rs = rows(d, read_samples)
    t = np.array([r["t"] for r in rs]) / PERIOD
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(5, 5), sharex=True)
    a1.plot(t, [r["u_axis"] for r in rs], ".", ms=4)
    a1.plot(t, [r["u_axis_exact"] for r in rs], color="0.3", lw=1)
    a1.set_ylabel("u on the axis / u_c")
    a2.plot(t, [r["dpdx"] for r in rs], ".", ms=4)
    a2.plot(t, [r["dpdx_exact"] for r in rs], color="0.3", lw=1)
    a2.set_ylabel("dp/dx")
    a2.set_xlabel("t / T")
    fig.tight_layout()
    out = Path(d) / "plots" / "centreline.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=120, metadata={"Software": None})
    plt.close(fig)
