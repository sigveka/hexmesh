"""The Taylor bubble's measures (task 0079).

- **Nose** z_n(t): the highest α = 0.5 crossing on the axis, from the
  axis samples (``postProcessing/axis/<t>/``).
- **U_B:** the slope of z_n(t), fitted over the last ``window`` D of
  travel; **steady** when the speeds over its two halves differ by less
  than ``STEADY`` (0.5 %, the task's criterion over 2 D).
- **Film δ:** per axial layer of cells, the gas area A_g = Σ(1 − α)V/Δz
  gives the bubble's equivalent radius r_b = √(A_g/π), and δ = R − r_b;
  the developed film is the layers where δ is within ``PLATEAU`` (5 %)
  of its least value below the nose, whose median is reported, with
  their extent.  (Not the bubble's middle: the wake narrows the lower
  part of the bubble, δ 6–11 mm at μ = 0.043, k = 1.)
- **Axisymmetry:** in the same layers, the α = 0.5 radius in each angular
  sector of cells (linear between cell centres); the spread is max − min
  over the sectors, its median over the layers, against the radial cell
  size there.
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np

STEADY = 0.005
PLATEAU = 0.05


def crossings(z: np.ndarray, a: np.ndarray) -> np.ndarray:
    """z where α crosses 0.5, linear between samples."""
    s = np.sign(a - 0.5)
    i = np.nonzero(s[:-1] * s[1:] < 0)[0]
    return z[i] + (0.5 - a[i]) * (z[i + 1] - z[i]) / (a[i + 1] - a[i])


def nose_track(post: Path) -> tuple[np.ndarray, np.ndarray]:
    """(t, z_nose) from the axis samples in *post* (``postProcessing/axis``)."""
    out = []
    for d in sorted(Path(post).iterdir(), key=lambda p: float(p.name)):
        f = next(d.glob("*.xy"), None)
        if f is None:
            continue
        z, a = np.loadtxt(f, unpack=True)[:2]
        x = crossings(z, a)
        if len(x):
            out.append((float(d.name), x.max()))
    t, zn = np.array(out).T
    return t, zn


def rise(t: np.ndarray, zn: np.ndarray, d: float, window: float = 2.0) -> dict:
    """U_B over the last *window* D of travel, and whether it is steady."""
    sel = zn >= zn[-1] - window * d
    half = zn >= zn[-1] - window * d / 2
    ub = np.polyfit(t[sel], zn[sel], 1)[0]
    u1 = np.polyfit(t[sel & ~half], zn[sel & ~half], 1)[0]
    u2 = np.polyfit(t[half], zn[half], 1)[0]
    return {"ub": float(ub), "ub_first_half": float(u1), "ub_second_half": float(u2),
            "steady": bool(abs(u2 / u1 - 1) < STEADY), "travel_d": float((zn[-1] - zn[0]) / d),
            "nose_d": float(zn[-1] / d)}


def layer_radii(c: np.ndarray, v: np.ndarray, alpha: np.ndarray, decimals: int = 7):
    """Per axial layer of cells: z and the bubble's equivalent radius
    r_b = √(Σ(1 − α)V/(πΔz)); and the layers' cell index arrays."""
    zs, inv = np.unique(np.round(c[:, 2], decimals), return_inverse=True)
    order = np.argsort(inv, kind="stable")
    groups = np.split(order, np.cumsum(np.bincount(inv))[:-1])
    dz = np.gradient(zs)
    rb = np.array([math.sqrt(max(((1 - alpha[g]) * v[g]).sum() / dz[i], 0) / math.pi)
                   for i, g in enumerate(groups)])
    return zs, rb, groups


def sector_radii(c: np.ndarray, alpha: np.ndarray, groups, n_sectors: int, which) -> list:
    """(layer index, sector, α = 0.5 radius, the radial cell size there) in
    each of *n_sectors* angular sectors of the layers *which* (linear
    between cell centres, the outermost crossing)."""
    r = np.hypot(c[:, 0], c[:, 1])
    th = np.arctan2(c[:, 1], c[:, 0])
    out = []
    for i in which:
        g = groups[i]
        sec = np.floor((th[g] + math.pi) / (2 * math.pi) * n_sectors).astype(int) % n_sectors
        for s in range(n_sectors):
            h = g[sec == s]
            if len(h) < 2:
                continue
            o = h[np.argsort(r[h])]
            x = crossings(r[o], alpha[o])
            if len(x):
                k = min(max(int(np.searchsorted(r[o], x.max())), 1), len(o) - 1)
                out.append((int(i), s, float(x.max()), float(r[o][k] - r[o][k - 1])))
    return out


def film(z: np.ndarray, rb: np.ndarray, r_tube: float, d: float, nose: float) -> dict:
    """δ on the developed film (the module): the layers within
    ``PLATEAU`` of the least δ below the nose, and the bubble's tail."""
    body = (rb > 0.5 * r_tube) & (z < nose)
    least = (r_tube - rb[body]).min()
    mid = body & (r_tube - rb <= least * (1 + PLATEAU))
    delta = r_tube - rb[mid]
    return {"delta": float(np.median(delta)), "delta_min": float(delta.min()),
            "delta_max": float(delta.max()), "film_layers": int(mid.sum()),
            "film_from_d": float(z[mid].min() / d), "film_to_d": float(z[mid].max() / d),
            "tail_d": float(z[body].min() / d), "mask": mid}


def spread(sectors: list, film_layers) -> dict:
    """The α = 0.5 radius's spread over the sectors (max − min), its median
    over the film's layers, and the median radial cell size there."""
    keep = set(int(i) for i in film_layers)
    by: dict[int, list[float]] = {}
    dr = []
    for i, _s, r, cell in sectors:
        if int(i) in keep:
            by.setdefault(int(i), []).append(r)
            dr.append(cell)
    sp = [max(v) - min(v) for v in by.values() if len(v) > 1]
    return {"spread": float(np.median(sp)) if sp else None,
            "cell_dr": float(np.median(dr)) if dr else None}


def dumitrescu(r_plus: np.ndarray) -> np.ndarray:
    """Dumitrescu's (1943) inviscid profile as Nogueira et al. give it
    (their eqs. 3a, 3b): the distance x⁺ below the nose at radius r⁺,
    both over the tube radius."""
    r2 = np.asarray(r_plus, float) ** 2
    nose = 0.75 * (1 - np.sqrt(np.clip(1 - 1.778 * r2, 0, None)))
    film = 0.123 / (1 - np.minimum(r2, 0.999)) ** 2
    return np.where(nose <= 0.5, nose, film)


def _load(name: str, path: Path):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


HERE = Path(__file__).resolve().parent


def evaluate(d: Path, name: str, k: int, read_samples, sigma_factor: float = 1.0) -> dict:
    """``level.json``: U_B, δ, the spread, against Nogueira et al. and Viana."""
    import json
    mesh_ = _load("taylor_mesh_q", HERE / "mesh.py")
    corr = _load("taylor_correlation_q", HERE / "correlation.py")
    problem = json.loads((HERE / "problem.json").read_text(encoding="utf-8"))
    d = Path(d)
    c = mesh_.CASES[name]
    dia = mesh_.D
    n = read_samples(d / "samples/nose.csv", ["t", "z"])
    lay = read_samples(d / "samples/layers.csv", ["z", "r_b"])
    sec = read_samples(d / "samples/sectors.csv", ["layer", "sector", "r", "cell_dr"])
    t, zn = np.array(n["t"]), np.array(n["z"])
    rise_ = rise(t, zn, dia, problem["measure"]["window_d"])
    f = film(np.array(lay["z"]), np.array(lay["r_b"]), dia / 2, dia, zn[-1])
    sp = spread(list(zip(sec["layer"], sec["sector"], sec["r"], sec["cell_dr"])),
                np.nonzero(f.pop("mask"))[0])
    sigma = mesh_.sigma(name) * sigma_factor
    r_num, eo = corr.numbers(dia, c["rho"], mesh_.RHO_AIR, c["mu"], sigma)
    fr_v = corr.froude(r_num, eo)
    g = math.sqrt(mesh_.G * dia)
    mesh = json.loads((d / "mesh.json").read_text(encoding="utf-8"))
    solver = json.loads((d / "solver.json").read_text(encoding="utf-8"))
    out = {"case": name, "factor": k, "cells": mesh["cells"], "film_cells": mesh["film_cells"],
           "min_scaled_jacobian": mesh["quality"]["min_scaled_jacobian"],
           "sigma": sigma, "R": r_num, "Eo": eo, **rise_,
           "ub_measured": c["ub"], "ub_err": rise_["ub"] / c["ub"] - 1,
           "fr": rise_["ub"] / g, "fr_measured": c["ub"] / g, "fr_viana": fr_v,
           "ub_viana_err": fr_v * g / c["ub"] - 1,
           **f, "delta_measured": c["delta"], "delta_err": f["delta"] / c["delta"] - 1,
           **sp, "spread_cells": (sp["spread"] / sp["cell_dr"]) if sp["spread"] else None,
           **{key: solver[key] for key in ("time_steps", "exec_time", "end_time",
                                           "last_delta_t", "liquid_volume_drift")},
           "finished": True}
    (d / "level.json").write_text(json.dumps(out, indent=1), encoding="utf-8", newline="\n")
    return out


def plot(d: Path, read_samples) -> None:
    """``plots/shape.png``: the bubble's equivalent radius against the
    distance below the nose, with Dumitrescu's profile; and the nose's
    rise."""
    import json
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    d = Path(d)
    lv = json.loads((d / "level.json").read_text(encoding="utf-8"))
    mesh_ = _load("taylor_mesh_p", HERE / "mesh.py")
    r_t = mesh_.R
    n = read_samples(d / "samples/nose.csv", ["t", "z"])
    lay = read_samples(d / "samples/layers.csv", ["z", "r_b"])
    z, rb = np.array(lay["z"]), np.array(lay["r_b"])
    nose = n["z"][-1]
    sel = (z < nose) & (z > nose - 3 * mesh_.D) & (rb > 0)
    fig, (a, b) = plt.subplots(1, 2, figsize=(9, 4))
    a.plot(rb[sel] / r_t, (nose - z[sel]) / r_t, "o-", ms=3, label="hexmesh (equivalent radius)")
    rp = np.linspace(0, 0.95, 200)
    a.plot(rp, dumitrescu(rp), "k--", label="Dumitrescu (1943), inviscid")
    a.axvline(1 - lv["delta_measured"] / r_t, color="0.5", lw=0.8, label="measured film")
    a.set(xlabel="r / R", ylabel="distance below the nose / R", xlim=(0, 1), ylim=(4, 0),
          title=f"{lv['case']}, k = {lv['factor']}")
    a.legend(fontsize=8)
    b.plot(n["t"], np.array(n["z"]) / mesh_.D)
    b.set(xlabel="t (s)", ylabel="nose z / D", title=f"U_B = {lv['ub']:.4f} m/s")
    fig.tight_layout()
    (d / "plots").mkdir(exist_ok=True)
    fig.savefig(d / "plots/shape.png", dpi=110)
    plt.close(fig)
