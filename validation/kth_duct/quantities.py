"""The KTH duct's solver-neutral stages: evaluate and plot (task 0180).

From every cell (centre, volume, U, the Reynolds stresses R), the wall's
faces and the driving pressure gradient at each iteration, with
``mesh.json`` (and ``solver.json`` if a solver wrote one), it writes the
level's values to ``level.json``:

- the wall shear stress from the periodic duct's momentum balance,
  τ_w = (dp/dx) V / A_wall (the perimeter mean, as the DNS's Re_τ and
  Cf), Cf = 2 τ_w / U_b², Re_τ = u_τ h / ν;
- the first cross-section's cells, folded onto the DNS's quadrant and
  interpolated onto its points: U at the centre, the secondary flow's
  peak |(V, W)| / U_b, U along the wall bisector and the diagonal, and
  the RMS difference from the DNS of U and of (V, W) over the quadrant.

**Axes.**  The mesh's x is streamwise, y spans the width (±AR h), z the
height (±h).  The DNS's y is wall-normal (the height) and z spanwise, so
DNS (y, z) = (z, y) / h here, V ↔ U_z, W ↔ U_y; uv ↔ R_xz, uw ↔ R_xy.
The quadrant compared is the mesh's y < 0, z < 0, the DNS's.
"""
from __future__ import annotations

import importlib.util
import json
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PROBLEM = json.loads((HERE / "problem.json").read_text(encoding="utf-8"))
H = PROBLEM["geometry"]["half_height"]
LENGTH = PROBLEM["geometry"]["length"]


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


cases = _load("kth_duct_cases", HERE / "mesh.py")        # CASES, nu()
dns = _load("kth_duct_fetch", HERE / "fetch.py")         # read()
CASES = cases.CASES


def _read(d: Path, name: str, read_samples) -> dict:
    return {k: np.asarray(v, float) for k, v in read_samples(
        Path(d) / "samples" / f"{name}.csv", PROBLEM["samples"][name]["columns"]).items()}


def quadrant(cells: dict) -> dict:
    """The first cross-section's cells in the quadrant y < 0, z < 0, in the
    DNS's coordinates and components (over h; velocities over U_b = 1),
    with their mirror images across both symmetry planes, so that the
    planes themselves (the wall bisectors, the centre) lie inside the
    points: U and the normal stresses are even there, V is odd in y and
    W in z."""
    x = cells["x"]
    layers = np.unique(np.round(x / LENGTH, 6)).size
    first = x < x.min() + 0.5 * LENGTH / layers
    q = first & (cells["y"] < 0) & (cells["z"] < 0)
    base = {"y": cells["z"][q] / H, "z": cells["y"][q] / H,
            "U": cells["Ux"][q], "V": cells["Uz"][q], "W": cells["Uy"][q],
            "uu": cells["Rxx"][q], "vv": cells["Rzz"][q], "ww": cells["Ryy"][q]}
    out: dict = {k: [] for k in base}
    for sy in (1, -1):
        for sz in (1, -1):
            for k, v in base.items():
                out[k].append(v * {"y": sy, "z": sz, "V": sy, "W": sz}.get(k, 1))
    return {k: np.concatenate(v) for k, v in out.items()}


def on_dns(q: dict, ref: dict, fields=("U", "V", "W", "uu")) -> dict:
    """*q*'s fields interpolated onto the DNS's points (NaN outside the cell
    centres, a strip half a wall cell wide)."""
    from scipy.interpolate import LinearNDInterpolator
    zz, yy = np.meshgrid(ref["z"], ref["y"])
    pts = np.c_[q["y"], q["z"]]
    return {f: LinearNDInterpolator(pts, q[f])(np.c_[yy.ravel(), zz.ravel()]).reshape(yy.shape)
            for f in fields}


def _num(v) -> float | None:
    return None if v is None or not np.isfinite(v) else float(v)


def results(d: Path, nu: float, c: dict, read_samples) -> dict:
    cells = _read(d, "cells", read_samples)
    w = _read(d, "wall", read_samples)
    grads = list(_read(d, "drive", read_samples)["dpdx"])
    vol = cells["volume"]
    dpdx = float(grads[-1])
    tau = dpdx * vol.sum() / float(w["area"].sum())
    u_tau = math.sqrt(tau)
    ub = float(np.sum(vol * cells["Ux"]) / vol.sum())
    yplus = u_tau * w["wall_cell_distance"] / nu
    drift = float(abs(grads[-1] - grads[-51]) / abs(grads[-1])) if len(grads) > 51 else None
    ref = dns.read(c["ar"])
    m = on_dns(quadrant(cells), ref)
    sec, sec_dns = np.hypot(m["V"], m["W"]), np.hypot(ref["V"], ref["W"])
    i, j = np.unravel_index(np.nanargmax(sec), sec.shape)
    i0, j0 = np.unravel_index(np.argmax(sec_dns), sec_dns.shape)
    inside = np.isfinite(m["U"])
    diag = np.linspace(0, 1, 60)
    from scipy.interpolate import RegularGridInterpolator
    on = {f: RegularGridInterpolator((ref["y"], ref["z"]), np.nan_to_num(a, nan=0.0))
          for f, a in (("U", m["U"]), ("U_dns", ref["U"]))}
    pts_diag = np.c_[-1 + diag * 1, -1 + diag * 1] if c["ar"] == 1 else None
    out = {
        "dpdx": dpdx, "dpdx_drift_50": drift, "tau_w": tau, "u_tau": u_tau, "u_b": ub,
        "re_tau": u_tau * H / nu, "cf": 2 * tau / ub ** 2,
        "dns_cf": ref["cf"], "dns_re_tau": ref["re_tau"],
        "cf_err": (2 * tau / ub ** 2) / ref["cf"] - 1,
        "yplus_first_max": float(yplus.max()), "yplus_first_mean": float(yplus.mean()),
        "uc_over_ub": _num(m["U"][-1, -1] / ub), "dns_uc_over_ub": float(ref["U"][-1, -1]),
        "sec_peak": _num(sec[i, j] / ub), "sec_peak_at": [float(ref["y"][i]), float(ref["z"][j])],
        "dns_sec_peak": float(sec_dns[i0, j0]),
        "dns_sec_peak_at": [float(ref["y"][i0]), float(ref["z"][j0])],
        "u_rms_diff": float(np.sqrt(np.nanmean((m["U"] / ub - ref["U"]) ** 2))),
        "sec_rms_diff": float(np.sqrt(np.nanmean((m["V"] - ref["V"]) ** 2
                                                + (m["W"] - ref["W"]) ** 2))),
        "dns_sec_rms": float(np.sqrt(np.mean(ref["V"] ** 2 + ref["W"] ** 2))),
        "compared_points": int(inside.sum()),
        "bisector": {"y": ref["y"].tolist(), "U": [_num(v) for v in m["U"][:, -1]],
                     "U_dns": ref["U"][:, -1].tolist(),
                     "u_rms": [_num(math.sqrt(v)) if v is not None and np.isfinite(v) and v >= 0
                               else None for v in m["uu"][:, -1]],
                     "u_rms_dns": np.sqrt(ref["uu"][:, -1]).tolist()},
    }
    out["sec_peak_err"] = out["sec_peak"] / out["dns_sec_peak"] - 1 if out["sec_peak"] else None
    out["uc_err"] = out["uc_over_ub"] / out["dns_uc_over_ub"] - 1 if out["uc_over_ub"] else None
    if pts_diag is not None:
        out["diagonal"] = {"s": diag.tolist(),
                           "U": [_num(v) for v in on["U"](pts_diag)],
                           "U_dns": on["U_dns"](pts_diag).tolist()}
    return out


def evaluate(d: Path, name: str, k: int, read_samples) -> dict:
    """Case *name* at level *k*: its values, written to ``d/level.json``."""
    d = Path(d)
    c = CASES[name]
    nu = cases.nu(name)
    mesh = json.loads((d / "mesh.json").read_text(encoding="utf-8"))
    solver = d / "solver.json"
    values = {"case": name, "k": k, "cells": mesh["cells"], "ar": c["ar"], "re_b": c["re_b"],
              "nu": nu, "model": c["model"], "layout": c["layout"], **mesh["counts"],
              **(json.loads(solver.read_text(encoding="utf-8")) if solver.exists() else {}),
              **results(d, nu, c, read_samples)}
    (d / "level.json").write_text(json.dumps(values, indent=1), encoding="utf-8",
                                  newline="\n")
    return values


def plot(d: Path, name: str) -> None:
    """``plots/bisector.png``: U and u_rms along the wall bisector, with the DNS."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    v = json.loads((Path(d) / "level.json").read_text(encoding="utf-8"))
    b = v["bisector"]
    y = 1 + np.array(b["y"])
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(8, 3.5))
    nan = [np.nan if u is None else u for u in b["U"]]
    a1.plot(y, nan, label=name)
    a1.plot(y, b["U_dns"], color="0.3", lw=1, label="DNS")
    a1.set_xlabel("distance from the wall, y / h")
    a1.set_ylabel("U / U_b on the wall bisector")
    a2.plot(y, [np.nan if u is None else u for u in b["u_rms"]], label=name)
    a2.plot(y, b["u_rms_dns"], color="0.3", lw=1, label="DNS")
    a2.set_xlabel("distance from the wall, y / h")
    a2.set_ylabel("u_rms / U_b")
    a1.legend(frameon=False)
    fig.tight_layout()
    out = Path(d) / "plots" / "bisector.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=120, metadata={"Software": None})
    plt.close(fig)
