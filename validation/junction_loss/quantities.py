"""The tee's evaluate and plot stages: the loss coefficients from the
samples (task 0213, on 0198's stages).  No OpenFOAM, no mesh.

**Coefficients** (Štigler et al. 2014, eqs. 5, 8, 15, 16).  The static
pressure of each branch is area-averaged per axial cell layer
(``samples/layers*.csv``), at stations STATIONS from the junction
centre.  It is carried back to the centre along the solution's own
friction gradient: a straight line through the stations, as the paper
does for its CFD (§3).  The friction part (ξ_PF, ξ_MFb) is thereby
removed, so ξ_PG and ξ_MGb follow directly; ξ_MGb takes the total
branch's pressure as 0.  The experiment's way, the developed gradient
f(Re_i) v_i² / (2 D) with McKeon's f, is reported beside it
(``xi_PG_mckeon``, ``xi_MGb_mckeon``), never gated.

**A time-accurate level** (task 0186) is read from p's time mean, and
both coefficients at every step from the station layers
(``samples/stations.csv``): their time-weighted mean over the averaged
flow-throughs, batch means for its uncertainty, and the cycle.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PROBLEM = json.loads((HERE / "problem.json").read_text(encoding="utf-8"))
_G = PROBLEM["geometry"]

D = _G["diameter"]
R = D / 2
U_TOTAL = 1.0             # mean velocity of the branch carrying the total flow [m/s]
RE = 1e5                  # its Reynolds number
GAMMA = _G["gamma_deg"]
STATIONS = np.array(_G["stations_D"], dtype=float) * D   # pressure stations from the centre
#: configuration → (the branch with the total flow, the pressure outlet,
#: signed flows (out +) per branch as a function of q, total 1)
CONFIGS = {
    "div_a": ("a", "b", lambda q: {"a": -1.0, "b": 1 - q, "c": q}),
    "com_a": ("a", "a", lambda q: {"a": 1.0, "b": -(1 - q), "c": -q}),
    "div_c": ("c", "b", lambda q: {"a": q, "b": 1 - q, "c": -1.0}),
    "com_c": ("c", "c", lambda q: {"a": -q, "b": -(1 - q), "c": 1.0}),
}
LABEL = {"div_a": "Div a", "com_a": "Com a", "div_c": "Div c", "com_c": "Com c"}
QS = (0.2, 0.4, 0.6, 0.8, 1.0)
PATCH = {"a": "fluid_inlet", "b": "fluid_b", "c": "fluid_c"}
#: a branch's number in the samples
BRANCHES = tuple(PATCH)
F_GATE = 0.05             # the precursor's f against McKeon (task 0049's wall-function gate)

# --- the time-accurate run (task 0186; problem.json's time_accurate variant) ------
TA_CHUNK = 0.5            # flow-throughs per pimpleFoam run
TA_SETTLE = 2             # flow-throughs before the average starts
TA_MEAN_TOL = 1e-3        # the running means' change over the last flow-through
TA_MAX = 8                # flow-throughs (design answer Q1)
TA_CO = 1.0


#: the realised Re's limit on the gated levels (decision 0063)
RE_LIMIT = PROBLEM["flow"]["reynolds_limit"]


def realised(total: str, re: float = RE, flux: dict | None = None) -> dict:
    """The flow the branch *total* (the one carrying the total flow)
    realised, and its Re on radius R (decision 0063).  From the ports'
    *flux* when given; else our runs': each velocity branch's volume flow
    is imposed exactly (flowRateInletVelocity), U π R²."""
    q_set = U_TOTAL * math.pi * R ** 2
    if flux is None:
        q, how = q_set, "the imposed volume flow (flowRateInletVelocity)"
    else:
        q, how = abs(flux[total]), "the ports' samples"
    re_got = q / (math.pi * R ** 2) * D / nu(re)
    return {"q": q, "q_err_signed": q / q_set - 1, "re": re_got,
            "re_err_signed": re_got / re - 1, "from": how}


def nu(re: float = RE) -> float:
    return U_TOTAL * D / re


def mckeon(re_b: float) -> float:
    """Darcy f of a smooth pipe, McKeon et al. (2005) eq. 3.5, by iteration."""
    f = 0.02
    for _ in range(50):
        f = (1.920 * math.log10(re_b * math.sqrt(f)) - 0.475) ** -2
    return f


def flow_through(flows: dict) -> float:
    """Seconds from the slowest inlet branch's end to the slowest outlet's,
    each branch at its mean velocity (Div a, q 0.6: 2.5 + 6.25 s)."""
    branch = _G["branch_D"] * D
    v = {b: abs(f) * U_TOTAL for b, f in flows.items() if f != 0}
    return (max(branch / v[b] for b in v if flows[b] < 0)
            + max(branch / v[b] for b in v if flows[b] > 0))


# --- the coefficients -----------------------------------------------------------

def layer_coefficients(areas: dict, layers: dict, flows: dict, total: str, re: float) -> dict:
    """ξ_PG and ξ_MGb from each branch's (distance, mean p) per axial layer
    and its port *areas*.  The stations read only the two layers either
    side of each, so those alone give the same values."""
    area = float(np.mean([areas[b] for b in PATCH]))
    q_total = U_TOTAL * area
    out = {"area": area}
    centre_p, fit = {}, {}
    for b in PATCH:
        s, pl = layers[b]
        v = abs(flows[b]) * q_total / area
        re_b = re * v / U_TOTAL
        grad = mckeon(re_b) * v ** 2 / (2 * D) if v > 0 else 0.0
        sign = 1.0 if flows[b] > 0 else -1.0      # out: p falls away from the centre
        at = [float(np.interp(x, s, pl)) for x in STATIONS]
        centre_p[b] = float(np.mean([pi + sign * grad * x for pi, x in zip(at, STATIONS)]))
        slope, icept = np.polyfit(STATIONS, at, 1)
        fit[b] = {"intercept": float(icept), "slope": float(slope),
                  "friction_slope": -sign * grad,
                  "residual_rms": float(np.sqrt(np.mean(
                      (np.polyval([slope, icept], STATIONS) - at) ** 2)))}
    ref = centre_p[total]
    pr = {b: centre_p[b] - ref for b in PATCH}
    v = {b: abs(flows[b]) * q_total / area for b in PATCH}
    qv = {b: flows[b] * q_total for b in PATCH}
    vx, qx = v[total], abs(qv[total])
    power = sum((0.5 * v[b] ** 2 + pr[b]) * qv[b] for b in PATCH)
    xi_pg_mckeon = -2 * power / (vx ** 2 * qx)
    cg = math.cos(math.radians(GAMMA))
    xi_mgb_mckeon = ((v["a"] ** 2 + pr["a"]) - (v["b"] ** 2 + pr["b"])
                     - (v["c"] ** 2 + pr["c"]) * cg) / vx ** 2
    # the compared value: the solution's own gradient, the straight-line fits (§3)
    prf = {b: fit[b]["intercept"] - fit[total]["intercept"] for b in PATCH}
    xi_pg = -2 * sum((0.5 * v[b] ** 2 + prf[b]) * qv[b] for b in PATCH) / (vx ** 2 * qx)
    xi_mgb = ((v["a"] ** 2 + prf["a"]) - (v["b"] ** 2 + prf["b"])
              - (v["c"] ** 2 + prf["c"]) * cg) / vx ** 2
    out.update(xi_PG=xi_pg, xi_MGb=xi_mgb, xi_PG_mckeon=xi_pg_mckeon,
               xi_MGb_mckeon=xi_mgb_mckeon, centre_p=prf, centre_p_mckeon=pr, fit=fit)
    return out


PROFILE = np.arange(3, 24, 1.0) * D      # where the local slope is reported


def profile(layers: dict, flows: dict, re: float) -> dict:
    """Each branch's local pressure slope (a line through the layers within
    ±1 D) at PROFILE, over the developed friction slope: 1 where the flow
    is developed, as the extrapolation to the centre assumes."""
    out: dict = {"s_D": [float(x / D) for x in PROFILE]}
    for b in PATCH:
        s, pl = layers[b]
        v = abs(flows[b]) * U_TOTAL
        if v == 0:
            out[b] = None
            continue
        grad = mckeon(re * v / U_TOTAL) * v ** 2 / (2 * D)
        sign = 1.0 if flows[b] > 0 else -1.0      # out: p falls away from the centre
        ratio = []
        for x in PROFILE:
            near = np.abs(s - x) <= D + 1e-9
            ratio.append(float(np.polyfit(s[near], pl[near], 1)[0] / (-sign * grad))
                         if near.sum() >= 2 else None)
        out[b] = ratio
    return out


# --- the time-accurate run's statistics (task 0186) --------------------------------

def ta_stop(h: dict) -> dict:
    """Each running mean's relative change over the last flow-through (the
    pMean read a flow-through apart); ``converged`` once both are under
    TA_MEAN_TOL.  None before a flow-through of averages."""
    ft, means = h["flow_through"], h["means"]
    if not means:
        return {"xi_PG_change": None, "xi_MGb_change": None, "converged": False}
    now = means[-1]
    then = [m for m in means if abs(m["t"] - (now["t"] - ft)) < 1e-6 * ft]
    if not then:
        return {"xi_PG_change": None, "xi_MGb_change": None, "converged": False}
    change = {f"{c}_change": abs(now[c] / then[0][c] - 1) for c in ("xi_PG", "xi_MGb")}
    return {**change, "converged": all(v < TA_MEAN_TOL for v in change.values())}


def _time_weighted(t: np.ndarray, x: np.ndarray) -> float:
    return float(np.sum(0.5 * (x[1:] + x[:-1]) * np.diff(t)) / (t[-1] - t[0]))


def ta_batches(t: np.ndarray, x: np.ndarray, t0: float, length: float) -> dict:
    """Time-weighted means of *x* over each whole batch *length* long from
    *t0*, and the mean's standard uncertainty from them (std / √n).  The
    runs pass half a flow-through: the stop can come after 1.5 averaged,
    one whole flow-through (task 0186).  A batch spans about 1.7 cycles at
    level 1, so their spread carries partial cycles: conservative."""
    n = int((t[-1] - t0) / length + 1e-9)
    means = []
    for i in range(n):
        m = (t >= t0 + i * length - 1e-9) & (t <= t0 + (i + 1) * length + 1e-9)
        means.append(_time_weighted(t[m], x[m]))
    return {"batch_means": means,
            "uncertainty": float(np.std(means, ddof=1) / math.sqrt(n)) if n > 1 else None}


def ta_cycle(t: np.ndarray, x: np.ndarray) -> dict:
    """The cycle over a window of the every-step series: relative band and
    std; the frequency of the spectrum's peak (Hann window, zero-padded
    ×16, on a uniform resampling) and from the mean-crossings; the Strouhal
    number on D and the total branch's U."""
    if len(t) < 32:
        return {}
    dt = float(np.median(np.diff(t)))
    tu = np.arange(t[0], t[-1], dt)
    y = np.interp(tu, t, x)
    y = y - y.mean()
    spec = np.abs(np.fft.rfft(y * np.hanning(len(y)), 16 * len(y))) ** 2
    f = np.fft.rfftfreq(16 * len(y), dt)
    lo = int(np.searchsorted(f, 2 / (tu[-1] - tu[0])))     # at least two cycles in the window
    peak = float(f[lo + int(np.argmax(spec[lo:]))])
    up = np.flatnonzero((y[:-1] < 0) & (y[1:] >= 0))
    cross = (float((len(up) - 1) / (tu[up[-1]] - tu[up[0]])) if len(up) > 2 else None)
    mean = _time_weighted(t, x)
    return {"window_s": float(t[-1] - t[0]), "mean": mean,
            "band": float(np.ptp(x) / abs(mean)), "std": float(np.std(y)),
            "f_peak": peak, "f_crossings": cross, "strouhal": peak * D / U_TOTAL}


def _decimate(t: np.ndarray, *xs: np.ndarray, n: int = 4000) -> dict:
    step = max(len(t) // n, 1)
    return {"t": t[::step].tolist(), **{k: x[::step].tolist() for k, x in
                                        zip(("xi_PG", "xi_MGb"), xs)}}


def series(zones: dict, values: dict, areas: dict, flows: dict, total: str,
           re: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(t, ξ_PG, ξ_MGb) at every time step from the station layers' p:
    *zones* zone → (branch, distance), *values* zone → {t: p}; the times
    every zone has."""
    t = np.array(sorted(set.intersection(*(set(v) for v in values.values()))))
    pg, mgb = np.empty(len(t)), np.empty(len(t))
    for j, tj in enumerate(t):
        layers = {}
        for b in PATCH:
            rows = sorted((x, values[n][tj]) for n, (bb, x) in zones.items() if bb == b)
            layers[b] = (np.array([r[0] for r in rows]), np.array([r[1] for r in rows]))
        c = layer_coefficients(areas, layers, flows, total, re)
        pg[j], mgb[j] = c["xi_PG"], c["xi_MGb"]
    return t, pg, mgb


def time_mean(t: np.ndarray, pg: np.ndarray, mgb: np.ndarray, ft: float) -> dict:
    """The every-step series over the averaged flow-throughs (from
    TA_SETTLE): time-weighted means, batch means and the cycle."""
    t_avg = TA_SETTLE * ft
    on = t >= t_avg - 1e-9
    mean: dict = {"from_s": t_avg, "flow_throughs_averaged": float((t[-1] - t_avg) / ft)}
    for c, x in (("xi_PG", pg), ("xi_MGb", mgb)):
        mean[c] = {"of_steps": _time_weighted(t[on], x[on]),
                   "batch_s": TA_CHUNK * ft, **ta_batches(t, x, t_avg, TA_CHUNK * ft)}
    return {"time_mean": mean,
            "cycle": {c: ta_cycle(t[on], x[on]) for c, x in (("xi_PG", pg), ("xi_MGb", mgb))},
            "history": _decimate(t, pg, mgb)}


# --- the stage ----------------------------------------------------------------------

def _columns(name: str) -> list[str]:
    return PROBLEM["samples"][name]["columns"]


def _layers(rows: dict, mask=None) -> dict:
    """branch → (s, p) arrays from a layers samples file's columns."""
    b = np.asarray(rows["branch"], dtype=float)
    s, p = np.asarray(rows["s"], dtype=float), np.asarray(rows["p"], dtype=float)
    keep = np.ones(len(b), bool) if mask is None else mask
    return {name: (s[keep & (b == i)], p[keep & (b == i)]) for i, name in enumerate(BRANCHES)}


def read(d: Path, read_samples) -> dict:
    """The samples the coefficients come from: ``areas``, ``mean`` (the
    averaged field's layers), ``window`` (each sample's time and layers),
    ``zones`` and ``stations`` (a time-accurate level's), ``f`` (the
    precursor's, or None)."""
    d = Path(d)
    ports = read_samples(d / "samples/ports.csv", _columns("ports"))
    areas = {BRANCHES[int(b)]: a for b, a in zip(ports["branch"], ports["area"])}
    flux = {BRANCHES[int(b)]: f for b, f in zip(ports["branch"], ports["flux"])}
    lay = read_samples(d / "samples/layers.csv", _columns("layers"))
    sample = np.asarray(lay["sample"], dtype=float)
    window = []
    for i in sorted(set(int(x) for x in sample)):
        m = sample == i
        window.append((float(np.asarray(lay["time"])[m][0]), _layers(lay, m)))
    zrows = read_samples(d / "samples/zones.csv", _columns("zones"))
    zones = {int(z): (BRANCHES[int(b)], s) for z, b, s in
             zip(zrows["zone"], zrows["branch"], zrows["s"])}
    st = read_samples(d / "samples/stations.csv", _columns("stations"))
    values: dict = {z: {} for z in zones}
    for t, z, p in zip(st["t"], st["zone"], st["p"]):
        values[int(z)][t] = p
    pre = read_samples(d / "samples/precursor.csv", _columns("precursor"))["f"]
    return {"areas": areas, "flux": flux,
            "mean": _layers(read_samples(d / "samples/layers_mean.csv", _columns("layers_mean"))),
            "window": window, "zones": zones, "stations": values,
            "f": pre[0] if pre else None}


def precursor(f: float, re: float, f_ref: float) -> dict:
    """The precursor's f against McKeon (*f_ref*, task 0049's gate), when
    only its samples are there."""
    return {"f": f, "f_mckeon": f_ref, "f_err_mckeon": f / f_ref - 1,
            "f_ok": bool(abs(f / f_ref - 1) <= F_GATE)}


def evaluate(d: Path, args: dict, read_samples, finite, f_ref=None) -> dict:
    """Level *args*' values from the samples and the mesh stage's record
    (``mesh/meshes.json``), with our solver's facts (``solver.json``:
    checkMesh, the run's record, the wall's y⁺) when there; written to
    ``d/level.json``.  *f_ref(re)*: McKeon's f for the precursor's check
    (``turbulent_pipe``'s, with its low-Re term); *finite* is
    ``results._finite``."""
    d = Path(d)
    a = args
    total, _, flows_of = CONFIGS[a["config"]]
    flows = flows_of(a["q"])
    got = read(d, read_samples)
    tee = json.loads((d / "mesh/meshes.json").read_text(encoding="utf-8"))["tee"]
    path = d / "solver.json"
    solver = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    run = solver.get("run", {})
    accurate = a["accurate"]
    pimple = accurate or a["transient"]
    point = {"config": a["config"], "q": a["q"], "k": a["k"], "re": a["re"], "model": a["model"],
             "solver": "pimpleFoam" if pimple else "simpleFoam",
             "wall": a["wall"] or ("nutk" if a["transient"] else "spalding"),
             "cells": tee["cells"], "worst_sj": tee["worst_sj"],
             **({"family": a["family"], "first_cell": tee["first_cell"]}
                if a["family"] != "refined" else {}),
             **{f"check_{key}": v for key, v in solver.get("check", {}).items()},
             **tee["counts"]}
    pre = run.get("precursor")
    if pre is None and got["f"] is not None:
        pre = precursor(got["f"], a["re"], f_ref(a["re"]) if f_ref else mckeon(a["re"]))
    res = layer_coefficients(got["areas"], got["mean"], flows, total, a["re"])
    if accurate:
        zones = got["zones"]
        t, pg, mgb = series(zones, got["stations"], got["areas"], flows, total, a["re"])
        keep = ("co", "steps", "end_time", "flow_through_s", "flow_throughs", "xi_PG_change",
                "xi_MGb_change", "converged", "stopped", "clock_h", "max_hours",
                "steady_start", "chunks", "means")
        values = {**point, "method": "time_mean", "ddt_corr": "default (on in v2406)",
                  **{k: run[k] for k in keep if k in run},
                  **res, **time_mean(t, pg, mgb, run.get("flow_through_s")
                                     or flow_through(flows)),
                  "yplus": solver.get("yplus"), "profile": profile(got["mean"], flows, a["re"]),
                  "finished": True}
    else:
        coefs = ("xi_PG", "xi_MGb", "xi_PG_mckeon", "xi_MGb_mckeon")
        win = [layer_coefficients(got["areas"], lay, flows, total, a["re"])
               for _, lay in got["window"]]
        spread = {f"{c}_spread": float(np.std([s[c] for s in win], ddof=1))
                  if len(win) > 1 else None for c in coefs}
        drift = {c: win[-1][c] - win[0][c] for c in coefs} if len(win) > 1 else None
        values = {**point, "steps": run.get("steps"),
                  **({"end_time": run.get("end_time")} if pimple else {}),
                  "converged": run.get("converged"), "drift": drift, **res, **spread,
                  "yplus": solver.get("yplus"),
                  "window": {"steps": [t for t, _ in got["window"]],
                             **{c: [s[c] for s in win] for c in coefs}},
                  "profile": profile(got["mean"], flows, a["re"]), "finished": True}
    if pre is not None:
        values["precursor"] = pre
    values["flow"] = realised(total, a["re"], got["flux"])
    values = finite(values)
    (d / "level.json").write_text(json.dumps(values), encoding="utf-8", newline="\n")
    return values


def plot(d: Path, read_samples) -> None:
    """``plots/layers.png``: each branch's layer pressure against the
    distance from the centre, with the straight line through the stations
    carried to the centre."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    d = Path(d)
    lv = json.loads((d / "level.json").read_text(encoding="utf-8"))
    mean = _layers(read_samples(d / "samples/layers_mean.csv", _columns("layers_mean")))
    fig, ax = plt.subplots(figsize=(6, 3.5))
    for b in PATCH:
        s, p = mean[b]
        line = ax.plot(s / D, p, ".", ms=3, label=f"branch {b}")[0]
        fit = lv["fit"][b]
        x = np.array([0.0, STATIONS[-1]])
        ax.plot(x / D, fit["intercept"] + fit["slope"] * x, "-", lw=0.8, color=line.get_color())
    ax.axvspan(STATIONS[0] / D, STATIONS[-1] / D, color="0.92", zorder=0)
    ax.set_xlabel("distance from the junction centre / D")
    ax.set_ylabel("layer mean p (m²/s²)")
    ax.set_title(f"ξ_PG {lv['xi_PG']:.3f}, ξ_MGb {lv['xi_MGb']:.3f}", fontsize=9)
    ax.legend(frameon=False, fontsize=7)
    fig.tight_layout()
    out = d / "plots" / "layers.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=120, metadata={"Software": None})
    plt.close(fig)
