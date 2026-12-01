"""The square bend's solver-neutral stages: evaluate and plot (task 0213),
the points the extract stage samples at, and the sampling itself (linear
from the cell centres).

The comparison (``data/taylor_1981_table1.csv``, Table I transcribed
from the report's page images): U/V_c at every measured point of the 8
stations, and the RMS difference per station; V/V_c where measured; the
gapwise position of the peak U on the symmetry plane.  The inlet level:
the distance from a plug inlet whose developing profile best matches the
measured one at X_H = −0.50, sampled here from its cells: the check
0.25 D further on can only be placed once that distance is known.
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
D = _G["side"]                # side = hydraulic diameter [m]
H = D / 2
R_I, R_O = _G["bend_radii"]["inner"], _G["bend_radii"]["outer"]
R_MEAN = 0.5 * (R_I + R_O)
L_UP = _G["rig_upstream"]
V_C = PROBLEM["boundaries"]["fluid_inlet"]["value"][0]
DATA = HERE / "data/taylor_1981_table1.csv"
MATCH_STATION = "xh=-0.50"
#: the shifts the inlet level scans: 2 D to 35 D from the inlet, in 0.25 D steps
SHIFTS = np.arange(2.0, 35.01, 0.25) * D
#: the symmetry line's gapwise positions
GAPS = np.linspace(0.02, 0.98, 81)


# --- the stations ------------------------------------------------------------------
# The bend entry is at the origin, the duct along +x, turning toward +z
# about the centre C = (0, 0, R_MEAN).  r is the distance from the bend's
# axis; the gapwise coordinate g = (r − r_o)/(r_i − r_o) runs from the outer
# wall (0) to the inner (1); the span z/z½ runs along y from the symmetry
# plane.

def station_frame(station: str):
    """(point(r, s), streamwise unit vector, gapwise unit vector toward the
    inner wall) at *station* ("xh=-0.50", "theta=30", "xh=+0.25")."""
    kind, value = station.split("=")
    v = float(value)
    c = np.array([0.0, 0.0, R_MEAN])
    if kind == "theta":
        th = math.radians(v)
        out = np.array([math.sin(th), 0.0, -math.cos(th)])         # from C to the outer wall
        t = np.array([math.cos(th), 0.0, math.sin(th)])            # streamwise
        return (lambda r, s: c + r * out + s * np.array([0, 1.0, 0])), t, -out
    if v < 0:                                   # upstream: x = X_H · D before the entry
        x = v * D
        return (lambda r, s: np.array([x, s, R_MEAN - r])), np.array([1.0, 0, 0]), \
            np.array([0, 0, 1.0])
    # downstream of the exit (θ = 90°): the duct along +z, the outer wall at +x
    zz = R_MEAN + v * D
    return (lambda r, s: np.array([r, s, zz])), np.array([0, 0, 1.0]), np.array([-1.0, 0, 0])


def read_data(path: Path = DATA) -> dict[str, list[dict]]:
    rows = list(csv.DictReader(line for line in path.open(encoding="utf-8")
                               if not line.startswith("#")))
    out: dict[str, list[dict]] = {}
    for r in rows:
        out.setdefault(r["station"], []).append(
            {"z": float(r["z"]), "gap": float(r["gap"]), "U": float(r["U"]),
             "V": float(r["V"]) if r["V"] else None})
    return out


def station_points(station: str, rows: list[dict]):
    point, t, g = station_frame(station)
    pts = np.array([point(R_O + r["gap"] * (R_I - R_O), r["z"] * H) for r in rows])
    return pts, t, g


def sample(cc: np.ndarray, U: np.ndarray, pts: np.ndarray) -> np.ndarray:
    """U at *pts*, linear in the Delaunay tetrahedra of the 40 cell centres
    nearest each."""
    from scipy.interpolate import LinearNDInterpolator
    from scipy.spatial import cKDTree
    near = np.unique(cKDTree(cc).query(pts, k=40)[1])
    return LinearNDInterpolator(cc[near], U[near])(pts)


def point_sets() -> dict[str, list[tuple[float, np.ndarray]]]:
    """A bend level's points, per sample set: a list of ``(station index,
    points)``, each entry sampled on its own with :func:`sample`."""
    data = read_data()
    out: dict[str, list[tuple[float, np.ndarray]]] = {"stations": [], "symmetry": []}
    for i, (station, rows) in enumerate(data.items()):
        out["stations"].append((float(i), station_points(station, rows)[0]))
        point, _, _ = station_frame(station)
        out["symmetry"].append((float(i), np.array([point(R_O + x * (R_I - R_O), 0.0)
                                                    for x in GAPS])))
    return out


def _read(d: Path, name: str, read_samples, columns) -> dict:
    return {k: np.asarray(v, float) for k, v in read_samples(
        Path(d) / "samples" / f"{name}.csv", columns).items()}


def _u(s: dict, m) -> np.ndarray:
    return np.column_stack([s["Ux"][m], s["Uy"][m], s["Uz"][m]])


def compare(u_at: dict, peak: dict, data: dict) -> dict:
    """Each station's comparison, from U sampled at its measured points
    (*u_at*) and its peak U/V_c on the symmetry plane (*peak*)."""
    out = {}
    for station, rows in data.items():
        pts, t, g = station_points(station, rows)
        u = u_at[station]
        us, vs = u @ t / V_C, u @ g / V_C
        meas = np.array([r["U"] for r in rows])
        ok = np.isfinite(us)
        dv = [(vs[i], r["V"]) for i, r in enumerate(rows) if r["V"] is not None and ok[i]]
        sym = [i for i, r in enumerate(rows) if r["z"] == 0.0]
        # the measured values scaled to carry the computed flux through the
        # same points (a diagnostic: at k = 3 the measured grid carries
        # 0-3 % more than the computed field, task 0072 Agent notes)
        scale = grid_flux(rows, us) / grid_flux(rows, meas) if ok.all() else None
        gaps = np.array([rows[i]["gap"] for i in sym])
        out[station] = {
            "points": int(ok.sum()),
            "u_rms_diff": float(np.sqrt(np.mean((us[ok] - meas[ok]) ** 2))),
            "u_max_abs_diff": float(np.max(np.abs(us[ok] - meas[ok]))),
            "measured_grid_flux": grid_flux(rows, meas),
            "computed_grid_flux": grid_flux(rows, us) if ok.all() else None,
            "u_rms_diff_flux_matched": float(np.sqrt(np.mean((us - scale * meas) ** 2)))
            if scale else None,
            "v_rms_diff": float(np.sqrt(np.mean([(a - b) ** 2 for a, b in dv]))) if dv else None,
            "u": [None if not np.isfinite(v) else float(v) for v in us],
            "v": [None if not np.isfinite(v) else float(v) for v in vs],
            "peak_gap_measured": float(gaps[np.argmax(meas[sym])]),
            "peak_gap_computed": float(gaps[np.nanargmax(us[sym])]),
            "peak_u_symmetry": peak[station],
        }
    return out


def grid_flux(rows: list[dict], u) -> float:
    """∫∫ U/V_c over the half section by the trapezoid rule on the
    measured grid (gap 0.1–0.9, z/z½ 0–0.9), U = 0 at the walls: about
    0.9 for these profiles, whose true value is 1, so compare it between
    measurement and computation, not with 1."""
    gi = {0.1: 1, 0.3: 2, 0.5: 3, 0.7: 4, 0.9: 5}
    G = np.zeros((7, 11))
    for r, v in zip(rows, u):
        G[gi[r["gap"]], int(round(r["z"] * 10))] = v
    g = np.array([0, 0.1, 0.3, 0.5, 0.7, 0.9, 1.0])
    z = np.r_[np.arange(10) / 10, 1.0]
    return float(np.trapz(np.trapz(G, z, axis=1), g))


def peak_on_symmetry(u: np.ndarray, station: str) -> float:
    """The largest U/V_c along the gap on the symmetry plane (fine line)."""
    _, t, _ = station_frame(station)
    return float(np.nanmax(u @ t / V_C))


def match(d: Path, read_samples) -> dict:
    """The inlet level: the distance x* from the inlet whose U profile
    best matches MATCH_STATION (least RMS difference, parabola through
    the best three of 0.25 D steps).  The rig's plug inlet then sits
    x* + 0.5 D upstream of the bend."""
    data = read_data()
    rows = data[MATCH_STATION]
    meas = np.array([r["U"] for r in rows])
    c = _read(d, "cells", read_samples, PROBLEM["samples"]["cells"]["columns"])
    cc, U = np.column_stack([c["x"], c["y"], c["z"]]), _u(c, slice(None))
    rel = np.array([[0.0, r["z"] * H, R_MEAN - (R_O + r["gap"] * (R_I - R_O))] for r in rows])
    xs = SHIFTS
    rms = []
    for x in xs:
        u = sample(cc, U, rel + [x, 0, 0])[:, 0] / V_C
        rms.append(float(np.sqrt(np.mean((u - meas) ** 2))))
    i = int(np.clip(np.argmin(rms), 1, len(xs) - 2))
    a, b, c = np.polyfit(xs[i - 1:i + 2], rms[i - 1:i + 2], 2)
    x_star = float(-b / (2 * a))
    # the check: the same field 0.25 D further on against X_H = -0.25
    r25 = data["xh=-0.25"]
    m25 = np.array([r["U"] for r in r25])
    p25 = np.array([[x_star + 0.25 * D, r["z"] * H, R_MEAN - (R_O + r["gap"] * (R_I - R_O))]
                    for r in r25])
    u25 = sample(cc, U, p25)[:, 0] / V_C
    return {"x_star": x_star, "x_star_over_D": x_star / D, "l_up": x_star + 0.5 * D,
            "rms_at_x_star": float(np.interp(x_star, xs, rms)),
            "rms_at_rig_length": float(np.interp(L_UP - 0.5 * D, xs, rms)),
            "check_xh_m025_rms": float(np.sqrt(np.nanmean((u25 - m25) ** 2))),
            "rms_curve": {"x_over_D": (xs / D).tolist(), "rms": rms}}


def results(d: Path, read_samples) -> dict:
    """A bend level's comparison from *d*'s samples."""
    data = read_data()
    names = list(data)
    st = _read(d, "stations", read_samples, PROBLEM["samples"]["stations"]["columns"])
    sy = _read(d, "symmetry", read_samples, PROBLEM["samples"]["symmetry"]["columns"])
    u = {n: _u(st, st["station"] == i) for i, n in enumerate(names)}
    peak = {n: peak_on_symmetry(_u(sy, sy["station"] == i), n) for i, n in enumerate(names)}
    return {"stations": compare(u, peak, data)}


def evaluate(d: Path, args: dict, read_samples) -> dict:
    """The level (*args*: kind, k, and a bend level's inlet and l_up): its
    values, written to ``d/level.json``."""
    d = Path(d)
    solver = json.loads((d / "solver.json").read_text(encoding="utf-8")) \
        if (d / "solver.json").exists() else {}
    if args["kind"] == "inlet":
        values = {"k": args["k"], "converged": solver.get("converged"), **match(d, read_samples)}
    else:
        mesh = json.loads((d / "mesh.json").read_text(encoding="utf-8"))
        values = {"k": args["k"], "inlet": args["inlet"], "cells": mesh["cells"],
                  "l_up": args["l_up"],
                  "min_scaled_jacobian": mesh["quality"]["min_scaled_jacobian"],
                  **mesh["counts"], **solver, **results(d, read_samples)}
    (d / "level.json").write_text(json.dumps(values, indent=1), encoding="utf-8",
                                  newline="\n")
    return values


def plot(d: Path, args: dict, read_samples) -> None:
    """``plots/stations.png``: U/V_c on the symmetry plane across the gap
    at each station, computed (line) and measured (dots)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    out = Path(d) / "plots" / "stations.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    data = read_data()
    if args["kind"] == "inlet":
        fig, ax = plt.subplots(figsize=(5, 3.5))
        m = json.loads((Path(d) / "level.json").read_text(encoding="utf-8"))
        ax.plot(m["rms_curve"]["x_over_D"], m["rms_curve"]["rms"])
        ax.axvline(m["x_star_over_D"], color="0.5", lw=0.8)
        ax.set_xlabel("x / D from the plug inlet")
        ax.set_ylabel(f"U/V_c RMS difference to {MATCH_STATION}")
    else:
        sy = _read(d, "symmetry", read_samples, PROBLEM["samples"]["symmetry"]["columns"])
        fig, axes = plt.subplots(1, len(data), figsize=(2 * len(data), 3), sharey=True)
        for i, (station, rows) in enumerate(data.items()):
            _, t, _ = station_frame(station)
            ax = axes[i]
            ax.plot(GAPS, _u(sy, sy["station"] == i) @ t / V_C, lw=1)
            sym = [r for r in rows if r["z"] == 0.0]
            ax.plot([r["gap"] for r in sym], [r["U"] for r in sym], "o", ms=3)
            ax.set_title(station, fontsize=8)
            ax.set_xlabel("g")
        axes[0].set_ylabel("U / V_c, symmetry plane")
    fig.tight_layout()
    fig.savefig(out, dpi=110, metadata={"Software": None})
    plt.close(fig)
