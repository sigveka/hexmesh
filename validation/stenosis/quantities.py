"""The stenosis's solver-neutral stages: evaluate and plot (task 0213).

From the cells' axial velocity, the wall faces (normal, wall cell
distance, the cell's velocity) and the inlet and outlet fluxes at the
last state, with ``mesh.json`` and ``solver.json`` (the march), it writes
the level's values to ``level.json``: the centreline, the wall shear and
both reattachment measures, and, when the DNS file is in the work
directory (``../reference/re500_vel.dat``), their comparison with it.
The run stage calls :func:`state` on each chunk's samples, and
:func:`change` between them, to judge steadiness.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PROBLEM = json.loads((HERE / "problem.json").read_text(encoding="utf-8"))

REFERENCE_URL = ("https://engineering.purdue.edu/CFDLAB/DNS_stenoticflow_database/"
                 "Axi_stdy/Re500/vel.dat")
#: the DNS file, in the work directory: a sibling of the level directories
REFERENCE = "../reference/re500_vel.dat"

D = PROBLEM["geometry"]["diameter"]
R = D / 2
U_MEAN = PROBLEM["boundaries"]["fluid_inlet"]["value"]   # the DNS uses 0.5 (its note)
RE = 500
NU = PROBLEM["fluid"]["kinematic_viscosity"]             # U_MEAN D / RE
S0 = PROBLEM["geometry"]["constriction"]["s0"]           # 75 % area reduction
L_STEN = PROBLEM["geometry"]["constriction"]["length"]   # eq. 2.1 of the paper: L = 2D
DNS_U = 0.5               # the database's normalising velocity
SLAB_GAP = 1e-3 * D       # below the finest axial cell (0.014 D)
R_PROBE = 0.48 * D        # the database's last point before the wall
# Centreline fit window, a fraction of R(x).  Past the throat the jet has
# a flat core and a shear layer, so a parabola over a wide window biases
# the axis value high: 0.35 R gave +0.06 U at x = 2 D on k = 3; 0.2 R and
# 0.12 R agree to 0.004 U (task 0032).
CENTRE_WINDOW = 0.2
CHUNK = PROBLEM["time"]["stop"]["chunk"]               # time units between checks
STEADY_TOL = PROBLEM["time"]["stop"]["steady_change"]  # 0.1 % change over CHUNK


def radius(x):
    """R(x) of the constriction (RESEARCH §7.3)."""
    x = np.asarray(x, float)
    r = R * (1 - S0 * (1 + np.cos(2 * np.pi * x / L_STEN)))
    return np.where(np.abs(x) <= L_STEN / 2, r, R)


def _read(d: Path, name: str, read_samples) -> dict:
    return {k: np.asarray(v, float) for k, v in read_samples(
        Path(d) / "samples" / f"{name}.csv", PROBLEM["samples"][name]["columns"]).items()}


def geometry(d: Path, read_samples) -> dict:
    """The slabs and wall groups the quantities take, from *d*'s samples."""
    c = _read(d, "cells", read_samples)
    x, r = c["x"], np.hypot(c["y"], c["z"])

    # centreline slabs: the cells within CENTRE_WINDOW · R(x) of the axis, clustered
    # by x and split at gaps above SLAB_GAP (in a tapering slab a cell's
    # centroid x shifts with its radius, so exact x values don't group it)
    near = np.nonzero(r < CENTRE_WINDOW * radius(x))[0]
    near = near[np.argsort(x[near], kind="stable")]
    centre = np.split(near, np.nonzero(np.diff(x[near]) > SLAB_GAP)[0] + 1)

    # near-wall probe slabs, in the straight pipe past the constriction
    # (planar slabs there): the cells in the outer quarter of the radius
    outer = np.nonzero((x > L_STEN / 2) & (r > 0.75 * R))[0]
    outer = outer[np.argsort(x[outer], kind="stable")]
    probe = np.split(outer, np.nonzero(np.diff(x[outer]) > SLAB_GAP)[0] + 1)

    # wall shear stress: per wall face, the axial tangent and the distance
    # from the wall cell's centre; faces grouped by x
    w = _read(d, "wall", read_samples)
    n = np.column_stack([w["nx"], w["ny"], w["nz"]])
    tang = np.array([1.0, 0.0, 0.0]) - n[:, 0:1] * n
    tang /= np.linalg.norm(tang, axis=1)[:, None]
    wx = np.round(w["x"] / 1e-6).astype(np.int64)
    order = np.argsort(wx, kind="stable")
    _, starts = np.unique(wx[order], return_index=True)
    groups = np.split(order, starts[1:])
    return {"x": x, "r": r, "ux": c["Ux"], "centre": centre, "probe": probe,
            "wall_u": np.column_stack([w["Ux"], w["Uy"], w["Uz"]]), "wall_tang": tang,
            "wall_d": w["wall_cell_distance"], "wall_groups": groups,
            "wall_x": np.array([w["x"][g].mean() for g in groups])}


def state(d: Path, time: float, read_samples) -> dict:
    """The flow quantities from *d*'s samples, at *time*."""
    geo = geometry(d, read_samples)
    ux, x, r = geo["ux"], geo["x"], geo["r"]

    # centreline: per slab, u = c0 + c2 r² fitted near the axis (no cell
    # centre lies on it); c0 is the centreline value
    xs, uc = [], []
    for cells in geo["centre"]:
        rr, uu = r[cells], ux[cells]
        if np.ptp(rr) > 1e-9 * R:
            c0 = np.linalg.lstsq(np.column_stack([np.ones(len(rr)), rr ** 2]), uu,
                                 rcond=None)[0][0]
        else:
            c0 = uu.mean()
        xs.append(float(x[cells].mean()))
        uc.append(float(c0))
    xs, uc = np.array(xs), np.array(uc)

    # axial velocity at R_PROBE: per slab, u = (R − r)(a + b (R − r)) fitted
    # to the outer cells, so it vanishes at the wall
    px, pu = [], []
    for cells in geo["probe"]:
        y = R - r[cells]
        a = np.linalg.lstsq(np.column_stack([y, y ** 2]), ux[cells], rcond=None)[0]
        yp = R - R_PROBE
        px.append(float(x[cells].mean()))
        pu.append(float(yp * a[0] + yp ** 2 * a[1]))
    px, pu = np.array(px), np.array(pu)
    stations = np.arange(1.0, 16.0)
    su = np.interp(stations, px, pu)

    # wall shear stress (kinematic), axial sense: ν · u_t / d from the wall cell
    tau = NU * np.einsum("ij,ij->i", geo["wall_u"], geo["wall_tang"]) / geo["wall_d"]
    tx = geo["wall_x"]
    tw = np.array([tau[g].mean() for g in geo["wall_groups"]])
    sep, att = crossings(tx, tw)

    q_in = -float(_read(d, "inlet", read_samples)["phi"].sum())
    q_out = float(_read(d, "outlet", read_samples)["phi"].sum())
    peak = int(np.argmax(uc))
    return {
        "time": time,
        "centreline": list(zip(xs.tolist(), uc.tolist())),
        "wall_shear": list(zip(tx.tolist(), tw.tolist())),
        "probe": list(zip(px.tolist(), pu.tolist())),
        "u_peak": float(uc[peak]), "x_peak": float(xs[peak]),
        "x_separation": sep, "x_reattachment": att,
        "x_reattachment_probe": last_rise(px, pu),
        "x_reattachment_stations": last_rise(stations, su),
        "q_in": q_in, "q_out": q_out, "mass_err": abs(q_out - q_in) / q_in,
    }


def change(prev: dict, cur: dict) -> dict:
    """Relative change between two states: the centreline (largest, of the
    peak) and each reattachment measure."""
    xp, up = np.array(prev["centreline"]).T
    xc, uc = np.array(cur["centreline"]).T
    out = {"centreline": float(np.abs(np.interp(xp, xc, uc) - up).max() / up.max())}
    for key in ("x_reattachment", "x_reattachment_probe"):
        a, b = prev[key], cur[key]
        out[key] = float("inf") if a is None or b is None else abs(b - a) / abs(a)
    return out


def last_rise(x, f) -> float | None:
    """The last − → + sign change of *f* along *x*, linearly interpolated."""
    for i in range(len(x) - 2, -1, -1):
        if f[i] < 0 <= f[i + 1]:
            return float(x[i] - f[i] * (x[i + 1] - x[i]) / (f[i + 1] - f[i]))
    return None


def crossings(x: np.ndarray, tau: np.ndarray) -> tuple[float | None, float | None]:
    """Separation (first + → − downstream of the throat) and reattachment
    (the last − → + after it), linearly interpolated."""
    def zero(i):
        return float(x[i] - tau[i] * (x[i + 1] - x[i]) / (tau[i + 1] - tau[i]))
    down = np.nonzero(x > 0)[0]
    s = [i for i in down[:-1] if tau[i] > 0 >= tau[i + 1]]
    if not s:
        return None, None
    a = [i for i in range(s[0], len(x) - 1) if tau[i] < 0 <= tau[i + 1]]
    return zero(s[0]), (zero(a[-1]) if a else None)


# --- reference ---------------------------------------------------------------

def read_reference(path: Path) -> dict:
    """The database's Tecplot file: per station x/D, rows (r, u, v, w) on
    D = 1, axial velocity w normalised by 0.5."""
    zones: dict[float, list] = {}
    cur = None
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.search(r"Z =\s*([-+\d.Ee]+)", line)
        if m:
            cur = float(m.group(1))
            zones[cur] = []
        elif cur is not None and line.strip() and "VARIABLES" not in line:
            zones[cur].append([float(v) for v in line.split()])
    out = {}
    for z, rows in zones.items():
        a = np.array(rows)
        out[z] = {"centre": float(a[np.argmin(np.abs(a[:, 0])), 3]) / DNS_U,
                  "r": a[:, 0].tolist(), "w": (a[:, 3] / DNS_U).tolist()}
    return out


def reference_reattachment(ref: dict, r_probe: float = R_PROBE) -> float:
    """x/D where the axial velocity at *r_probe* (0.02 D from the wall, the
    database's last point before it) turns positive past the throat: the
    stations are 1 D apart, so linear interpolation between them."""
    zs = sorted(z for z in ref if z > 0)
    att = last_rise(zs, [float(np.interp(r_probe, ref[z]["r"], ref[z]["w"])) for z in zs])
    if att is None:
        raise ValueError("no reattachment in the reference")
    return att


def compare(row: dict, ref: dict) -> dict:
    xs, uc = np.array(row["centreline"]).T
    zs = np.array(sorted(ref))
    dns = np.array([ref[z]["centre"] for z in zs])
    ours = np.interp(zs, xs, uc)
    peak = float(dns.max())
    err = (ours - dns) / peak
    i = int(np.argmax(np.abs(err)))
    return {"stations": zs.tolist(), "dns_centre": dns.tolist(), "centre": ours.tolist(),
            "centre_err_peak": err.tolist(), "max_centre_err": float(abs(err[i])),
            "max_centre_err_x": float(zs[i]), "dns_peak": peak}


def download(path: Path) -> Path:
    """The DNS file at *path*, downloaded there once."""
    import urllib.request
    path = Path(path)
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(REFERENCE_URL, timeout=60) as r:
            path.write_bytes(r.read())
    return path


def measured(r: dict, ref: dict) -> dict:
    """*r* with its comparison with the DNS, and both reattachment
    measures' errors against the database's."""
    ref_att = reference_reattachment(ref)
    r["compare"] = compare(r, ref)
    for key in ("x_reattachment", "x_reattachment_probe"):
        r[key + "_err"] = (r[key] - ref_att) / ref_att if r[key] is not None else None
    return r


def evaluate(d: Path, name: str, k: int, read_samples) -> dict:
    """Level *name* (``refined(k)``): its values, written to ``d/level.json``."""
    d = Path(d)
    mesh = json.loads((d / "mesh.json").read_text(encoding="utf-8"))
    solver = json.loads((d / "solver.json").read_text(encoding="utf-8"))
    values = {"level": name, "factor": k, "cells": mesh["cells"],
              "min_scaled_jacobian": mesh["quality"]["min_scaled_jacobian"],
              **{key: v for key, v in solver.items() if key != "time"},
              **state(d, solver["time"], read_samples)}
    ref = d / REFERENCE
    if ref.exists():
        values = measured(values, read_reference(ref))
    (d / "level.json").write_text(json.dumps(values, indent=1), encoding="utf-8",
                                  newline="\n")
    return values


def plot(d: Path, read_samples) -> None:
    """``plots/centreline.png``: the centreline velocity along x, with the
    DNS's where the file is there."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    v = json.loads((Path(d) / "level.json").read_text(encoding="utf-8"))
    xs, uc = np.array(v["centreline"]).T
    fig, ax = plt.subplots(figsize=(6, 3))
    ax.plot(xs, uc, lw=1, label="hexmesh")
    if "compare" in v:
        ax.plot(v["compare"]["stations"], v["compare"]["dns_centre"], "o", ms=3, label="DNS")
    ax.set_xlabel("x / D")
    ax.set_ylabel("u on the axis / U")
    ax.legend(frameon=False)
    fig.tight_layout()
    out = Path(d) / "plots" / "centreline.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=120, metadata={"Software": None})
    plt.close(fig)
