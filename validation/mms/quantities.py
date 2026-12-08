"""The MMS cases' solver-neutral stages: evaluate and plot (task 0213).

From ``samples/cells.csv`` (each cell's centre, volume, temperature, and
whether it touches a patch or a wall), ``samples/faces.csv`` (each
interior face's cells) and ``samples/walls.csv`` (each wall face's cell
and non-orthogonality), with the mesh stage's ``mesh/hexes.csv`` and
``mesh/fittings.json``, ``evaluate`` writes the level's errors to
``level.json``.  Each cell is matched to its fitting and block by the
nearest gmsh hex centroid.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PROBLEM = json.loads((HERE / "problem.json").read_text(encoding="utf-8"))
PHASES = tuple(PROBLEM["references"]["exact"]["phases"])
HEX_COLUMNS = ["x", "y", "z", "fitting", "block"]
FITTINGS = "mesh/fittings.json"


def exact(x: np.ndarray, w: np.ndarray) -> np.ndarray:
    return np.prod([np.sin(w[i] * x[:, i] + PHASES[i]) for i in range(3)], axis=0)


def error_norms(err, vol, mask) -> dict | None:
    """The volume-weighted L2 norm, the largest magnitude and the count of
    *err* over the cells in *mask* (*vol* their volumes); None for no cell.
    The MMS case and the code_saturne export both use it (task 0229)."""
    if not mask.any():
        return None
    v = vol[mask]
    return {"l2": float(math.sqrt(np.sum(v * err[mask] ** 2) / v.sum())),
            "max": float(np.abs(err[mask]).max()), "cells": int(mask.sum())}


def _read(path: Path, columns, read_samples) -> dict[str, np.ndarray]:
    return {k: np.asarray(v) for k, v in read_samples(path, columns).items()}


def results(d: Path, w: np.ndarray, focus: list[int], names: dict[int, str],
            read_samples) -> dict:
    """The level's errors: overall, in the focus fittings and the rest, per
    fitting, at boundary cells and inside, at block interfaces and inside,
    and at the focus fittings' walls."""
    from scipy.spatial import cKDTree
    d = Path(d)
    s = PROBLEM["samples"]
    c = _read(d / "samples/cells.csv", s["cells"]["columns"], read_samples)
    f = _read(d / "samples/faces.csv", s["faces"]["columns"], read_samples)
    wl = _read(d / "samples/walls.csv", s["walls"]["columns"], read_samples)
    h = _read(d / "mesh/hexes.csv", HEX_COLUMNS, read_samples)
    cc = np.column_stack([c["x"], c["y"], c["z"]])
    T, vol = c["T"], c["volume"]
    cents = np.column_stack([h["x"], h["y"], h["z"]])
    owners, blocks = h["fitting"].astype(int), h["block"].astype(int)
    err = T - exact(cc, w)
    dist, near = cKDTree(cents).query(cc)
    fit = owners[near]
    in_focus = np.isin(fit, focus)
    boundary = c["boundary"].astype(bool)
    at_wall = c["wall"].astype(bool)
    worst = int(np.argmax(np.abs(err)))
    # the focus fitting's wall faces: non-orthogonality as OpenFOAM sees it
    # at a boundary (task 0109)
    angle = wl["nonorth"][in_focus[wl["cell"].astype(int)]]
    wall = {"focus_wall_nonorth": {"median": float(np.median(angle)),
                                   "p90": float(np.percentile(angle, 90)),
                                   "max": float(angle.max()), "faces": int(len(angle))},
            "focus_wall_cells": error_norms(err, vol, in_focus & at_wall),
            "focus_off_wall_cells": error_norms(err, vol, in_focus & ~at_wall)} if len(angle) else {}
    per = {names[i]: error_norms(err, vol, fit == i) for i in sorted(set(fit.tolist()))}
    # cells with a face on a block interface: a face between two gmsh
    # volumes, where grid lines may kink (task 0074, Q1 check 2)
    blk = blocks[near]
    own, nb = f["owner"].astype(int), f["neighbour"].astype(int)
    cut = blk[own] != blk[nb]
    at = np.zeros(len(T), bool)
    at[own[cut]] = at[nb[cut]] = True
    return {
        "volume": float(vol.sum()),
        "all": error_norms(err, vol, np.ones(len(T), bool)),
        "focus": error_norms(err, vol, in_focus),
        "rest": error_norms(err, vol, ~in_focus) if (~in_focus).any() else None,
        "per_fitting": per,
        "boundary_cells": error_norms(err, vol, boundary),
        "interior_cells": error_norms(err, vol, ~boundary),
        "max_at": {"fitting": names[int(fit[worst])], "boundary_cell": bool(boundary[worst]),
                   "position": cc[worst].tolist()},
        "match_distance_max": float(dist.max()),
        "focus_block_interface": error_norms(err, vol, in_focus & at),
        "focus_block_interior": error_norms(err, vol, in_focus & ~at),
        "max_at_block_interface": bool(at[worst]),
        **wall,
    }


def evaluate(d: Path, args: dict, read_samples) -> dict:
    """Level *args* (``case``, ``k``, ``scheme_edits``, ``wall_flux``): its
    values, written to ``d/level.json``."""
    d = Path(d)
    mesh = json.loads((d / "mesh.json").read_text(encoding="utf-8"))
    fit = json.loads((d / mesh["files"]["fittings"]).read_text(encoding="utf-8"))
    names = {int(i): n for i, n in fit["names"].items()}
    solver = d / "solver.json"
    edits = args["scheme_edits"]
    values = {
        "case": args["case"], "k": args["k"], "cells": mesh["cells"],
        # replaced by results()' focus errors below, as the stored levels have it
        "focus": [names[i] for i in fit["focus"]],
        "laplacian": dict(map(tuple, edits)).get("Gauss linear corrected",
                                                 "Gauss linear corrected"),
        "scheme_edits": [list(e) for e in edits],
        "wall_bc": "exact normal gradient" if args["wall_flux"] else "exact value",
        "max_edge_ratio": fit["max_edge_ratio"], "wave_numbers": fit["wave_numbers"],
        "min_scaled_jacobian": mesh["quality"]["min_scaled_jacobian"],
        "gmshToFoam_would_invert": fit["gmshToFoam_would_invert"],
        **mesh["counts"],
        **(json.loads(solver.read_text(encoding="utf-8")) if solver.exists() else {}),
        **results(d, np.array(fit["wave_numbers"]), fit["focus"], names, read_samples),
    }
    (d / "level.json").write_text(json.dumps(values, indent=1), encoding="utf-8",
                                  newline="\n")
    return values


def plot(d: Path) -> None:
    """``plots/fittings.png``: the L2 and max error per fitting, the
    fittings under test marked."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    d = Path(d)
    lv = json.loads((d / "level.json").read_text(encoding="utf-8"))
    fit = json.loads((d / FITTINGS).read_text(encoding="utf-8"))
    focus = {fit["names"][str(i)] for i in fit["focus"]}
    names = list(lv["per_fitting"])
    x = np.arange(len(names))
    fig, ax = plt.subplots(figsize=(max(4.0, 0.8 * len(names) + 2), 3.5))
    for key, marker in (("l2", "o"), ("max", "^")):
        ax.plot(x, [lv["per_fitting"][n][key] for n in names], marker, label=key)
    ax.set_xticks(x, [n + (" *" if n in focus else "") for n in names], rotation=30,
                  ha="right")
    ax.set_xlim(-0.5, len(names) - 0.5)
    ax.set_yscale("log")
    ax.set_ylabel("|T − T_m|")
    ax.set_title(f"{lv['case']}, k = {lv['k']} (* under test)", fontsize=9)
    ax.legend(frameon=False)
    fig.tight_layout()
    out = Path(d) / "plots" / "fittings.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=120, metadata={"Software": None})
    plt.close(fig)
