"""The Vattenfall T-junction's evaluate stage (task 0120).

The level's samples against ``data/``, as differences, not gates (design
fixes the gates, task 0120's *Questions for design*):
- **velocity** (PIV, over the outlet's bulk velocity): per quantity,
  station and line, the mean and largest |ours − measured| over the
  measured points, and the share of points inside the measurement's
  plotted bar;
- **temperature** (thermocouples, T*): per readable station, ours,
  measured, their difference, and whether it is inside the bar (±0.03
  where none was read).
``level.json``.
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PROBLEM = json.loads((HERE / "problem.json").read_text(encoding="utf-8"))
R = PROBLEM["geometry"]["main_D"] / 2
U_BULK = ((PROBLEM["inlets"]["cold"]["flow_l_s"] + PROBLEM["inlets"]["hot"]["flow_l_s"])
          * 1e-3 / (math.pi * R * R))
T_BAR = 0.03               # mean T*'s plotted bar where none was read (0.044 at 180°)
T_BAR_180 = 0.044
RMS_BAR_MAX = 0.0065       # the largest RMS T* bar read: stands in where none was
#: the gates (task 0120, design's answers 2026-12-12; decision 0073 rule 2)
BAND = 2.0                 # × the point's own plotted bar
SHARE = 0.8                # of the points (per line for G1)
RMS_FACTOR = 2.0           # G3: ours / measured within [1/2, 2]
RMS_RESOLVED = 5.0         # G3 takes stations whose RMS is ≥ 5 × its bar
LINE_COLUMNS = ("line", "x_D", "s_R", "U", "V", "W", "urms", "vrms", "wrms", "Tstar", "Tstar_rms")
TC_COLUMNS = ("x_D", "angle_deg", "Tstar", "Tstar_rms")
#: the data's quantity → the samples' column
VELOCITY = {"U": "U", "W": "W", "vrms": "vrms"}
TEMPERATURE = {"Tmean": "Tstar", "Trms": "Tstar_rms"}


def _data(name: str) -> list[dict]:
    lines = [ln for ln in (HERE / "data" / name).read_text(encoding="utf-8").splitlines()
             if not ln.startswith("#")]
    return list(csv.DictReader(lines))


def velocity(samples: dict) -> list[dict]:
    """Per (quantity, x/D, line): our profile at the measured points."""
    line = np.array(samples["line"])
    out = []
    groups: dict[tuple, list[dict]] = {}
    for r in _data("downstream_velocity.csv"):
        groups.setdefault((r["quantity"], float(r["x_D"]), r["line"]), []).append(r)
    for (q, x_d, ln), rows in sorted(groups.items()):
        m = (line == (0.0 if ln == "h" else 1.0)) & np.isclose(samples["x_D"], x_d)
        if not m.any():
            raise ValueError(f"no samples on line {ln} at x = {x_d} D")
        s = np.array(samples["s_R"])[m]
        v = np.array(samples[VELOCITY[q]])[m] / U_BULK
        o = np.argsort(s)
        s_d = np.array([float(r["s_R"]) for r in rows])
        meas = np.array([float(r["value_Ubulk"]) for r in rows])
        bar = np.array([float(r["bar_half"]) if r["bar_half"] else np.nan for r in rows])
        ours = np.interp(s_d, s[o], v[o])
        diff = np.abs(ours - meas)
        read = ~np.isnan(bar)
        inside = diff[read] <= bar[read]
        bar_or_median = np.where(read, bar, float(np.median(bar[read])) if read.any() else np.nan)
        out.append({"quantity": q, "x_D": x_d, "line": ln, "points": len(rows),
                    "bars_read": int(read.sum()),
                    "mean_abs_diff": float(diff.mean()), "max_abs_diff": float(diff.max()),
                    "inside_bar": float(inside.mean()) if inside.size else None,
                    "inside_band": float((diff <= BAND * bar_or_median).mean())})
    return out


def temperature(samples: dict) -> list[dict]:
    """Per readable thermocouple reading: ours and the measured."""
    ours = {(float(x), float(a)): (t, r) for x, a, t, r in zip(
        samples["x_D"], samples["angle_deg"], samples["Tstar"], samples["Tstar_rms"])}
    out = []
    for r in _data("downstream_temperature.csv"):
        if not r["value"]:
            continue
        key = (float(r["x_D"]), float(r["angle_deg"]))
        mine = ours[key][0 if r["quantity"] == "Tmean" else 1]
        meas = float(r["value"])
        read = bool(r["bar_half"])
        if r["quantity"] == "Tmean":
            bar = float(r["bar_half"]) if read else (T_BAR_180 if key[1] == 180 else T_BAR)
            ok = abs(mine - meas) <= BAND * bar
            gated = True
        else:
            bar = float(r["bar_half"]) if read else RMS_BAR_MAX
            gated = meas >= RMS_RESOLVED * bar
            ok = meas > 0 and 1 / RMS_FACTOR <= mine / meas <= RMS_FACTOR
        out.append({"quantity": r["quantity"], "x_D": key[0], "angle_deg": key[1],
                    "ours": mine, "measured": meas, "diff": mine - meas, "bar": bar,
                    "bar_read": read, "gated": gated, "ok": bool(ok),
                    "uncertain": "uncertain" in r["read_from"]})
    return out


def gates(level: dict) -> list[dict]:
    """G1–G3 from a level's values: name, the share inside, the points
    counted, pass."""
    out = []
    for v in level["velocity"]:
        if v["quantity"] == "U" and v["x_D"] == 1.6:
            out.append({"gate": f"G1 mean U, 1.6 D, {'horizontal' if v['line'] == 'h' else 'vertical'}",
                        "share": v["inside_band"], "points": v["points"],
                        "ok": v["inside_band"] >= SHARE})
    for name, q in (("G2 mean T*", "Tmean"), ("G3 RMS T*", "Trms")):
        rows = [t for t in level["temperature"] if t["quantity"] == q and t["gated"]]
        share = sum(t["ok"] for t in rows) / len(rows)
        out.append({"gate": name, "share": share, "points": len(rows), "ok": share >= SHARE})
    return out


def evaluate(d: Path, args: dict, read_samples) -> dict:
    d = Path(d)
    lines = read_samples(d / "samples/lines.csv", LINE_COLUMNS)
    tcs = read_samples(d / "samples/thermocouples.csv", TC_COLUMNS)
    mesh = json.loads((d / "mesh.json").read_text(encoding="utf-8"))
    solver = json.loads((d / "solver.json").read_text(encoding="utf-8"))
    level = {"level": args["level"], "k": args["k"], "cells": mesh["cells"],
             "min_scaled_jacobian": mesh["quality"]["min_scaled_jacobian"],
             "max_non_orthogonality": solver["max_non_orthogonality"],
             "t_end": solver["t_end"], "average_from": solver["average_from"],
             "averaged_s": solver["t_end"] - solver["average_from"],
             "steps": solver["steps"], "exec_s": solver["exec_s"], "n_proc": solver["n_proc"],
             "velocity": velocity(lines), "temperature": temperature(tcs)}
    level["gates"] = gates(level)
    (d / "level.json").write_text(json.dumps(level, indent=1), encoding="utf-8", newline="\n")
    return level
