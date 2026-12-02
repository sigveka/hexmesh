"""The turbulent bend's solver-neutral stages: evaluate and plot (task 0213).

From the samples (``samples/planes.csv``: each LDA plane's slab of cells
with their axial velocity; ``samples/k_slabs.csv``: K's two slabs' cell
volumes and pressures; the ``*_mean.csv`` twins from a time-accurate
level's averaged fields), with the run's record, ``evaluate`` writes the
level's values to ``level.json``: w/U_b at the LDA points, the RMS and
the peak's side at each plane, and K.  The time-accurate run judges its
chunks with the same functions, on samples it takes in memory.
"""
from __future__ import annotations

import importlib.util
import json
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location(
    "turbulent_pipe_mesh", HERE.parent / "turbulent_pipe" / "mesh.py")
_tpm = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_tpm)                  # mckeon(): the precursor's reference f
PROBLEM = json.loads((HERE / "problem.json").read_text(encoding="utf-8"))
_G = PROBLEM["geometry"]
_IN = PROBLEM["boundaries"]["fluid_inlet"]["with"]
_REF = PROBLEM["references"]

D = _G["diameter"]
R = D / 2
U_B = _IN["bulk_velocity"]
RE = _IN["reynolds"]
NU = U_B * D / RE
R_K = _G["bend_radius_D"] * D
UPSTREAM, DOWNSTREAM, TAIL = _G["upstream_D"] * D, _G["downstream_D"] * D, _G["tail_D"] * D
#: the planes, in D after the bend, and the K planes
PLANES = tuple(_REF["lda"]["planes_D"])
K_BEFORE, K_AFTER = _REF["k_taps_D"]["before"], _REF["k_taps_D"]["after"]
RMS_GATE = _REF["gates"]["rms"]          # of w_vol (design answer Q1, 2026-11-15)
F_GATE = _REF["gates"]["precursor_f"]    # the precursor's f against McKeon (task 0049)
REFERENCE = HERE / _REF["lda"]["file"]
#: the axial cell at k = 1 (mesh.py's AXIAL): the slabs' thickness
AXIAL = D / 4
START = "rest"             # the bend's start; the refined(k) levels ran from potentialFoam -writep

# --- where the planes are -----------------------------------------------------------
#: the bend's start, its centre of curvature, and the axis after it
BEND_START = np.array([UPSTREAM, 0.0, 0.0])
CENTRE = BEND_START + [0.0, R_K, 0.0]
AXIS_X = UPSTREAM + R_K               # after the bend the axis runs along +y at x = AXIS_X
BEND_END_Y = R_K
K_LENGTH = K_BEFORE * D + R_K * math.pi / 2 + K_AFTER * D    # the taps' distance along the axis
#: the section's arcs at k = 1 (mesh.py's N_ARC; both families multiply it by k)
N_ARC = 8
RE_LIMIT = PROBLEM["flow"]["reynolds_limit"]


def realised(k: int, q: float | None = None) -> dict:
    """The flow level *k* realised and its Re on radius R (decision 0063).
    *q* from the inlet's samples when given; else our runs': the inlet maps
    the precursor's cells face by face, and the precursor holds the volume
    mean U_b, so the inlet carries U_b times the meshed section, the
    inscribed polygon of 4 n_arc sides."""
    if q is None:
        n = 4 * N_ARC * k
        q, how = U_B * 0.5 * n * R**2 * math.sin(2 * math.pi / n), \
            "the precursor's U_b times the meshed section"
    else:
        how = "the inlet's samples"
    re = q / (math.pi * R**2) * D / NU
    return {"q": q, "q_err_signed": q / (U_B * math.pi * R**2) - 1, "re": re,
            "re_err_signed": re / RE - 1, "from": how}


#: inlet to outlet at the bulk velocity [s]
FLOW_THROUGH = (UPSTREAM + R_K * math.pi / 2 + DOWNSTREAM + TAIL) / U_B


def plane_points(z_over_d: float, x_over_r) -> np.ndarray:
    """The paper's line y = 0 at *z_over_d* after the bend: x/R = −1 is the
    outer wall, away from the bend's centre of curvature (+x here)."""
    x_over_r = np.asarray(x_over_r, float)
    return np.c_[AXIS_X - x_over_r * R, np.full(len(x_over_r), BEND_END_Y + z_over_d * D),
                 np.zeros(len(x_over_r))]


def reference() -> dict:
    return json.loads(REFERENCE.read_text(encoding="utf-8"))


def reference_table() -> tuple[list[str], list[list]]:
    """The LDA profiles as a table (the bundle's ``reference.csv``): each
    plane's points, x/R along y = 0 (−1 the outer wall) and w/w_vol."""
    ref = reference()
    rows = [[f"{z:g}", x, w] for z in PLANES
            for x, w in zip(ref["planes"][f"{z:g}"]["x_over_R"],
                            ref["planes"][f"{z:g}"]["w_over_wvol"])]
    return ["plane_D", "x_over_R", "w_over_wvol"], rows


def ito_k(re: float = RE, r_over_d: float = R_K / D, theta: float = 90.0) -> float:
    """Ito (1960)'s loss coefficient of a smooth 90° bend, for Re (a/R)² > 91,
    as Villegas-León et al. (2021) give it (their eqs. 8 and 10; Ito's
    paper isn't open): ξ = 0.004314 K θ Re^-0.17 (r/D)^0.84, K = 0.95 +
    4.421 (r/D)^-1.96 for 2 r/D < 19.7, θ in degrees.  Ito's range: Re 2e4
    to 4e5, 90° bends of r/D 1 to 3.3.  His ξ is the loss in the bend and
    the excess downstream, the straight pipe's friction taken out: as K
    here."""
    if 0.25 * re / r_over_d ** 2 <= 91 or 2 * r_over_d >= 19.7 or theta != 90:
        raise ValueError("outside the branch of Ito's correlation used here")
    k = 0.95 + 4.421 * r_over_d ** -1.96
    return 0.004314 * k * theta * re ** -0.17 * r_over_d ** 0.84


# --- the samples' cells ---------------------------------------------------------------

def plane_cells(cc: np.ndarray, k: int, z: float) -> np.ndarray:
    """The cells sampled for plane *z* (a mask over the cell centres *cc*):
    past the bend, within 1.5 axial cells of the plane, |z| < 0.6 R."""
    after = cc[:, 0] > CENTRE[0] + 0.5 * R_K          # past the bend: the downstream pipe
    y = BEND_END_Y + z * D
    return after & (np.abs(cc[:, 1] - y) < 1.5 * AXIAL / k) & (np.abs(cc[:, 2]) < 0.6 * R)


def k_slabs(cc: np.ndarray, k: int) -> tuple[np.ndarray, np.ndarray]:
    """K's two slabs, one axial cell thick: 1 D before the bend and 30 D
    after (masks over the cell centres *cc*)."""
    after = cc[:, 0] > CENTRE[0] + 0.5 * R_K
    before = np.abs(cc[:, 0] - (UPSTREAM - K_BEFORE * D)) < 0.5 * AXIAL / k
    later = after & (np.abs(cc[:, 1] - (BEND_END_Y + K_AFTER * D)) < 0.5 * AXIAL / k)
    return before, later


def k_of(p1, p2, f: float):
    """(K_total, K_bend) from the slabs' mean p: the pipe's friction over
    the taps' distance taken out."""
    k_total = (np.asarray(p1) - np.asarray(p2)) / (0.5 * U_B ** 2)
    return k_total, k_total - f * K_LENGTH / D


def _mean_p(vol, p) -> float:
    return float(np.sum(p * vol) / vol.sum())


def results(planes: dict, slabs: tuple, f: float) -> dict:
    """The six planes' w at the LDA points, the RMS and peak side, and K:
    from each plane's cells *planes* (z → (centres, w)), K's two slabs
    *slabs* ((volumes, p) each) and the precursor's f."""
    from scipy.interpolate import LinearNDInterpolator
    ref = reference()
    out = {}
    for z in PLANES:
        lda = ref["planes"][f"{z:g}"]
        xr = np.array(lda["x_over_R"])
        cc, w_cells = planes[f"{z:g}"]
        w = LinearNDInterpolator(cc, w_cells)(plane_points(z, xr)) / U_B
        err = w - np.array(lda["w_over_wvol"])
        peak = float(xr[np.nanargmax(w)])
        out[f"{z:g}"] = {"w_over_ub": [None if not np.isfinite(v) else float(v) for v in w],
                         "rms": float(np.sqrt(np.nanmean(err ** 2))),
                         "peak_x_over_r": peak, "peak_w": float(np.nanmax(w)),
                         "lda_peak_x_over_r": float(xr[int(np.argmax(lda["w_over_wvol"]))])}
    p1, p2 = _mean_p(*slabs[0]), _mean_p(*slabs[1])
    k_total, k_bend = k_of(p1, p2, f)
    return {"planes": out, "p_before": p1, "p_after": p2, "k_total": float(k_total),
            "k_bend": float(k_bend), "k_length_m": K_LENGTH}


def plane_rms(w_mean: np.ndarray, order: list[tuple[str, int]]) -> dict:
    """Each plane's RMS from the LDA, of *w_mean* at the LDA points in
    *order* ((plane, count) …)."""
    ref = reference()
    out, i = {}, 0
    for z, n in order:
        err = w_mean[i:i + n] - np.array(ref["planes"][z]["w_over_wvol"])
        out[z] = float(np.sqrt(np.nanmean(err ** 2)))
        i += n
    return out


# --- from the sample files ----------------------------------------------------------------

def _read(d: Path, tail: str, read_samples) -> tuple[dict, tuple] | None:
    """The plane cells and K slabs from ``samples/planes{tail}.csv`` and
    ``samples/k_slabs{tail}.csv``; None when they are missing or hold no
    rows."""
    s = PROBLEM["samples"]
    if not (d / f"samples/planes{tail}.csv").exists():
        return None
    p = {k: np.asarray(v) for k, v in read_samples(
        d / f"samples/planes{tail}.csv", s["planes"]["columns"]).items()}
    q = {k: np.asarray(v) for k, v in read_samples(
        d / f"samples/k_slabs{tail}.csv", s["k_slabs"]["columns"]).items()}
    if not len(p["plane"]):
        return None
    planes = {}
    for i, z in enumerate(PLANES):
        m = p["plane"] == i
        planes[f"{z:g}"] = (np.column_stack([p["x"][m], p["y"][m], p["z"][m]]), p["w"][m])
    slabs = tuple((q["volume"][q["slab"] == j], q["p"][q["slab"] == j]) for j in (0, 1))
    return planes, slabs


def precursor(f: float) -> dict:
    """The precursor's record from its f alone (another solver's samples):
    f against McKeon et al. (2005) at the bend's Re, as our run records it."""
    return {"f": f, "f_mckeon": _tpm.mckeon(RE), "f_err_mckeon": f / _tpm.mckeon(RE) - 1}


def evaluate(d: Path, args: dict, read_samples, finite) -> dict:
    """Level *args*: its values, written to ``d/level.json`` (and a mapped
    start's source to ``d/extra.json``).  A steady level's from the
    samples (the precursor's f too) and the mesh stage's
    ``mesh/meshes.json``, with our solver's facts (``solver.json``) when
    there; a time-accurate one's from the final and averaged fields'
    samples, with the run's record (``run.json``, task 0190) when there;
    *finite* is ``results._finite``."""
    d = Path(d)
    f = float(read_samples(d / "samples/precursor.csv",
                           PROBLEM["samples"]["precursor"]["columns"])["f"][0])
    inlet = d / "samples/inlet.csv"
    q = (float(np.sum(read_samples(inlet, PROBLEM["samples"]["inlet"]["columns"])["flux"]))
         if inlet.exists() else None)
    if args["accurate"]:
        r = (json.loads((d / "run.json").read_text(encoding="utf-8"))
             if (d / "run.json").exists()                # our run's record; another solver's
             else {"k": args["k"], "family": args["family"], "precursor": precursor(f)})
        final = results(*_read(d, "", read_samples), f)
        mean = _read(d, "_mean", read_samples)
        r = finite({**r, "final": final, "time_mean": None if mean is None else results(*mean, f)})
        values = {**r, "flow": realised(r["k"], q), "k_bend": r["final"]["k_bend"],
                  **({"steps": r["transient_steps"], "converged": r["settled"]}
                     if "settled" in r else {}),
                  **{f"rms_{z}": pl["rms"] for z, pl in r["final"]["planes"].items()},
                  "finished": True}
        src = d / "source.json"
        if src.exists():
            (d / "extra.json").write_text(json.dumps({"map_sources": {args["level"]: json.loads(
                src.read_text(encoding="utf-8"))}}), encoding="utf-8", newline="\n")
    else:
        meshes = json.loads((d / "mesh/meshes.json").read_text(encoding="utf-8"))
        b = meshes["bend"]
        solver = (json.loads((d / "solver.json").read_text(encoding="utf-8"))
                  if (d / "solver.json").exists()
                  else {"check": {}, "run": {"precursor": precursor(f)}})
        values = {"k": b["k"], "family": b["family"], "cells": b["cells"],
                  "precursor_cells": meshes["precursor"]["cells"],
                  **b["counts"], "min_sj": b["min_sj"], "min_sicn": b["min_sicn"],
                  **{f"check_{key}": v for key, v in solver["check"].items()},
                  "re": RE, "u_b": U_B, "nu": NU, "start": START, **solver["run"],
                  "flow": realised(b["k"], q),
                  **results(*_read(d, "", read_samples), f),
                  "finished": True}
    (d / "level.json").write_text(json.dumps(values), encoding="utf-8", newline="\n")
    return values


def plot(d: Path) -> None:
    """``plots/planes.png``: w/U_b along y = 0 at the six planes, with the
    LDA."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    lv = json.loads((Path(d) / "level.json").read_text(encoding="utf-8"))
    planes = lv["final"]["planes"] if "final" in lv else lv["planes"]
    ref = reference()
    fig, axes = plt.subplots(1, len(PLANES), figsize=(12, 3), sharey=True)
    for a, z in zip(axes, PLANES):
        lda = ref["planes"][f"{z:g}"]
        w = [np.nan if v is None else v for v in planes[f"{z:g}"]["w_over_ub"]]
        a.plot(lda["x_over_R"], lda["w_over_wvol"], "o", ms=3, color="0.3", label="LDA")
        a.plot(lda["x_over_R"], w, "-", lw=1.2, label="hexmesh")
        a.set_title(f"{z:g} D, RMS {planes[f'{z:g}']['rms']:.3f}", fontsize=8)
        a.set_xlabel("x / R")
    axes[0].set_ylabel("w / U_b")
    axes[0].legend(frameon=False, fontsize=7)
    fig.tight_layout()
    out = Path(d) / "plots" / "planes.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=120, metadata={"Software": None})
    plt.close(fig)
