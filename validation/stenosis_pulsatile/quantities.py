"""The pulsatile stenosis's solver-neutral stages: evaluate and plot
(task 0213), and the DNS phases.

From the sets (axis, probe, station diameters) at the last period's
phases, with ``mesh.json`` and ``solver.json`` (the march), it writes the
level's values to ``level.json``: per phase the centreline, the probe's
flow features and the station profiles, and, when the six DNS files are
in the work directory (``../reference/vel_p<i>.dat``), the comparison
with them at their flow-rate and nominal phases.  The run stage calls
:func:`rows` on each period's samples, and :func:`change` between
periods, to judge periodicity.
"""
from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PROBLEM = json.loads((HERE / "problem.json").read_text(encoding="utf-8"))


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


wom = _load("womersley_quantities", ROOT / "validation/womersley/quantities.py")  # 0067
sten = _load("stenosis_quantities", ROOT / "validation/stenosis/quantities.py")   # 0032

REFERENCE_URL = ("https://engineering.purdue.edu/CFDLAB/DNS_stenoticflow_database/"
                 "Axi_puls/vel_p{i}.dat")
#: the DNS files, in the work directory: siblings of the level directories
REFERENCES = tuple(f"../reference/vel_p{i}.dat" for i in range(1, 7))

D, R, L_STEN = sten.D, sten.R, sten.L_STEN
U_C, NU, PERIOD = wom.U_C, wom.NU, wom.PERIOD
NOMINAL = [0.09 + k / 6 for k in range(6)]        # the paper's fig. 1, ±0.01
STATIONS = [s["point"][0] for n, s in PROBLEM["samples"].items() if n.startswith("station")]
R_PROBE = sten.R_PROBE                            # 0.48 D: the recirculation probe
MAX_CO = PROBLEM["time"]["stop"]["max_co"]
INLET_SAMPLES = PROBLEM["time"]["stop"]["inlet_samples"]   # boundaryData times per period
PERIODIC_TOL = PROBLEM["time"]["stop"]["periodic_change"]  # task: < 0.5 % between periods
MAX_PERIODS = PROBLEM["time"]["stop"]["max_periods"]


# --- reference ---------------------------------------------------------------

def read_reference(path: Path) -> dict[float, dict]:
    """One database file: per station x/D, the diameter (r from −0.5 to 0.5)
    and the axial velocity w, in u_c units."""
    zones: dict[float, list] = {}
    cur = None
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.search(r"Z =\s*([-+\d.Ee]+)", line)
        if m:
            cur = float(m.group(1))
            zones[cur] = []
        elif cur is not None and line.strip() and "VARIABLES" not in line:
            zones[cur].append([float(v) for v in line.split()])
    return {z: {"r": np.array(a)[:, 0], "w": np.array(a)[:, 4]} for z, a in zones.items()}


def flow_rate(r: np.ndarray, w: np.ndarray) -> float:
    m = r >= 0
    return float(2 * np.pi * np.trapz(w[m] * r[m], r[m]))


def _waveform():
    rr = np.linspace(0, R, 2001)
    ts = np.linspace(0, PERIOD, 4001)
    return ts, np.array([2 * np.pi * np.trapz(wom.exact_u(rr, t) * rr, rr) for t in ts])


def reference_phases(refs: list[dict]) -> list[dict]:
    """Per file: its flow rate (median over the straight-pipe stations; in
    the constriction the database's profiles miss it by up to 6 %) and the
    phase on the inlet waveform with that flow rate nearest the nominal
    one."""
    ts, q = _waveform()
    out = []
    for k, ref in enumerate(refs):
        qs = [flow_rate(z["r"], z["w"]) for x, z in ref.items() if abs(x) > L_STEN / 2]
        qm = float(np.median(qs))
        s = np.nonzero(np.diff(np.sign(q - qm)))[0]
        roots = [float(ts[i] + (qm - q[i]) * (ts[i + 1] - ts[i]) / (q[i + 1] - q[i])) / PERIOD
                 for i in s]
        nom = NOMINAL[k]
        phase = min(roots, key=lambda p: min(abs(p - nom), 1 - abs(p - nom)))
        out.append({"file": f"vel_p{k + 1}.dat", "nominal": nom, "flow_rate": qm,
                    "flow_rate_spread": float(np.ptp(qs) / abs(qm)), "phase": phase,
                    "roots": roots})
    return out


def targets(phases: list[dict]) -> list[float]:
    """The phases (t/T) to write and sample at: the files' flow-rate phases
    and the nominal ones, rounded to 6 digits (problem.json's)."""
    return sorted({round(p["phase"], 6) for p in phases} | {round(p, 6) for p in NOMINAL})


def download(folder: Path) -> list[Path]:
    """The six DNS files in *folder*, downloaded there once."""
    import urllib.request
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    out = []
    for i in range(1, 7):
        f = folder / f"vel_p{i}.dat"
        if not f.exists():
            with urllib.request.urlopen(REFERENCE_URL.format(i=i), timeout=60) as r:
                f.write_bytes(r.read())
        out.append(f)
    return out


# --- the samples -------------------------------------------------------------

def _read(d: Path, name: str, read_samples) -> dict:
    return {k: np.asarray(v, float) for k, v in read_samples(
        Path(d) / "samples" / f"{name}.csv", PROBLEM["samples"][name]["columns"]).items()}


def rows(d: Path, read_samples) -> list[dict]:
    """Per sampled time in *d*: the centreline, the probe's features and the
    station profiles."""
    sets = {n: _read(d, n, read_samples) for n in PROBLEM["samples"]}
    out = []
    for t in dict.fromkeys(sets["axis"]["t"].tolist()):
        def at(name, col, t=t):
            s = sets[name]
            m = s["t"] == t
            return s[col][m], s["Ux"][m]
        ax_x, ax_u = at("axis", "x")
        px, pu = at("probe", "x")
        down = px > L_STEN / 2
        row = {"t": t, "phase": (t / PERIOD) % 1,
               "centreline": np.column_stack([ax_x, ax_u]).tolist(),
               "u_peak": float(ax_u.max()), "x_peak": float(ax_x[np.argmax(ax_u)]),
               "x_reattachment_probe": sten.last_rise(px[down], pu[down]),
               "features": features(px, pu), "stations": {}}
        for i, x in enumerate(STATIONS):
            y, u = at(f"station{i}", "y")
            # axisymmetry: the profile against its mirror image
            asym = float(np.abs(u - np.interp(-y, y, u)).max())
            row["stations"][x] = {"y": y.tolist(), "u": u.tolist(), "asymmetry": asym}
        out.append(row)
    return out


def features(px: np.ndarray, pu: np.ndarray) -> dict:
    """Flow features from the axial velocity at r = 0.48 D along x (the
    paper's §3.1, design answer Q2): reverse flow past the constriction
    (its fraction of the downstream length, and its extent), and upstream
    of it (x in [−2.5 D, −1 D]: the upstream separation)."""
    down = px > L_STEN / 2
    up = (px >= -2.5 * D) & (px <= -L_STEN / 2)
    rev_d = px[down][pu[down] < 0]
    rev_u = px[up][pu[up] < 0]
    return {"reverse_fraction_down": float(np.mean(pu[down] < 0)),
            "reverse_down": [float(rev_d.min()), float(rev_d.max())] if len(rev_d) else None,
            "upstream_min_u": float(pu[up].min()),
            "reverse_up": [float(rev_u.min()), float(rev_u.max())] if len(rev_u) else None}


def dns_features(ref: dict) -> dict:
    """The same features from the DNS at its stations (1 D apart)."""
    zs = np.array(sorted(ref))
    pu = np.array([float(np.interp(R_PROBE, ref[z]["r"], ref[z]["w"])) for z in zs])
    out = features(zs, pu)
    out["probe"] = list(zip(zs.tolist(), pu.tolist()))
    return out


def compare(s: dict, ref: dict) -> dict:
    """Per station: RMS and max difference from the DNS (u_c), on our
    points; the upstream station also against the exact inlet."""
    out = {}
    for x, st in s["stations"].items():
        x = float(x)                    # str after a JSON round trip
        y, u = np.array(st["y"]), np.array(st["u"])
        z = ref[x]
        w = np.interp(y, z["r"], z["w"])
        d = u - w
        row = {"rms": float(np.sqrt(np.mean(d ** 2))), "max": float(np.abs(d).max()),
               "centre": float(np.interp(0.0, y, u)), "dns_centre": float(np.interp(0.0, z["r"], z["w"]))}
        if x == STATIONS[0]:
            e = wom.exact_u(np.abs(y), s["t"])
            row["womersley_max"] = float(np.abs(u - e).max())
            row["dns_womersley_max"] = float(np.abs(w - e).max())
        out[str(x)] = row
    return out


def change(prev: list[dict], cur: list[dict]) -> float:
    """Largest change of the centreline over the phases, of its peak."""
    worst = 0.0
    for a, b in zip(prev, cur):
        ua, ub = np.array(a["centreline"])[:, 1], np.array(b["centreline"])[:, 1]
        worst = max(worst, float(np.abs(ub - ua).max() / ub.max()))
    return worst


def evaluate_comparison(level: dict, refs: list[dict], phases: list[dict]) -> list:
    """The DNS comparison at the flow-rate phases (and the nominal ones)."""
    def row_at(ph):
        return min(level["rows"], key=lambda r: min(abs(r["phase"] - ph), 1 - abs(r["phase"] - ph)))

    out = []
    for ref, ph in zip(refs, phases):
        for kind, target in (("flow_rate", ph["phase"]), ("nominal", ph["nominal"])):
            s = row_at(target)
            c = compare(s, ref)
            out.append({"file": ph["file"], "kind": kind, "phase": s["phase"], "stations": c,
                        "u_peak": s["u_peak"], "x_peak": s["x_peak"],
                        "x_reattachment_probe": s["x_reattachment_probe"],
                        "features": s["features"], "dns_features": dns_features(ref),
                        "max_asymmetry": max(v["asymmetry"] for v in s["stations"].values())})
    return out


def evaluate(d: Path, args: dict, read_samples) -> dict:
    """The level (*args*: ``level``, ``k``, ``max_co`` and, for a level at a
    smaller Courant number, its ``base``): its values, written to
    ``d/level.json``."""
    d = Path(d)
    solver = json.loads((d / "solver.json").read_text(encoding="utf-8"))
    values = {"level": args.get("base", args["level"]), "factor": args["k"],
              "max_co": args["max_co"]}
    if "warm_from" in solver:
        values["warm_from"] = solver["warm_from"]
    if "mapped_from" in solver:                   # task 0197: from a coarser level's state
        values["mapped_from"] = solver["mapped_from"]
    if "cells_foam" in solver:
        mesh = json.loads((d / "mesh.json").read_text(encoding="utf-8"))
        values.update({"cells": mesh["cells"],
                       "min_scaled_jacobian": mesh["quality"]["min_scaled_jacobian"],
                       **{k: solver[k] for k in ("retyped", "cells_foam", "mesh_ok",
                                                 "max_non_orthogonality")}})
    values.update({k: solver[k] for k in ("periods", "periodic", "periodic_change",
                                          "exec_time", "time_steps", "wall_time_per_period",
                                          "changes")})
    values["rows"] = rows(d, read_samples)
    files = [d / f for f in REFERENCES]
    if all(f.exists() for f in files):
        refs = [read_reference(f) for f in files]
        values["comparison"] = evaluate_comparison(values, refs, reference_phases(refs))
    (d / "level.json").write_text(json.dumps(values, indent=1), encoding="utf-8",
                                  newline="\n")
    return values


def plot(d: Path, read_samples) -> None:
    """``plots/centreline.png``: the centreline velocity at each phase of the
    last period."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(6, 3))
    for r in rows(d, read_samples):
        x, u = np.array(r["centreline"]).T
        ax.plot(x, u, lw=0.8, label=f"t/T = {r['phase']:.3f}")
    ax.set_xlabel("x / D")
    ax.set_ylabel("u on the axis / u_c")
    ax.legend(frameon=False, fontsize=6, ncol=2)
    fig.tight_layout()
    out = Path(d) / "plots" / "centreline.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=120, metadata={"Software": None})
    plt.close(fig)
