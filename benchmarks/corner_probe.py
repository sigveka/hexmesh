#!/usr/bin/env python3
"""
Task 0271: do optimised block corners lift the junctions' worst cells?

    python3 benchmarks/corner_probe.py [--n_arc 4 8 16] [--only NAME ...]

For task 0268's junctions (its wyes at 30°, 60°, 90° and 120° and its
equal tee, one layer and two) and three more (reducing tees at r/R 0.5
and 0.8, a 45° wye), at each ``n_arc``: the junction meshed as the
template places its corners, and again with its free corners moved by
``hexmesh.assembly._corner_probe`` (before gmsh; walls and ports fixed),
once per objective in ``VARIANTS``.
Per case: the mesh's corner scaled Jacobian over the junction's hexes
(minimum, mean, P10), where the worst cell is and how many irregular
edges it touches, the optimiser's prediction and time, and how far the
port and wall nodes moved (they must not).

The block corners don't depend on ``n_arc``: each geometry is optimised
once, twice in a row to check that the result is the same to the bit,
and meshed at every ``n_arc``.  Writes ``benchmarks/corner_probe.json``.
``mesh()``'s meshed-SJ refusal of a wye (task 0281) is off here, so the
numbers below 0.1 are measured, not refused.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import warnings
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "benchmarks"))

import junction_moola as jm  # noqa: E402  (task 0268's specs and fittings)

from hexmesh import Assembly, HexmeshError, Session, Straight, Tee, Wye  # noqa: E402
from hexmesh._gmsh import gmsh  # noqa: E402
from hexmesh.assembly import _corner_probe as cp  # noqa: E402
from hexmesh.quality_hex import min_scaled_jacobians  # noqa: E402

OUT = ROOT / "benchmarks" / "corner_probe.json"
#: (objective, reach): what the optimiser raises, and how far a corner may
#: move (× its shortest block edge).  Unlimited, the 60° wye's hub corners
#: went 0.8 R and the wall projection folded 38 cells; at 0.5 it still
#: folded (both on the corners objective, 2026-12-27).
VARIANTS = (("corners", 0.25), ("cells", 0.25))

#: name → (kind, angle, branch r/R or None)
CASES = {**{name: (kind, angle, None) for name, (kind, angle) in jm.CASES.items()},
         "wye-45": ("Wye", 45.0, None),
         "tee-r0.5": ("Tee", 90.0, 0.5),
         "tee-r0.8": ("Tee", 90.0, 0.8)}


def build(kind, angle, ratio, n_arc, layers) -> Assembly:
    asm = Assembly(jm.spec(n_arc, layers, kind, angle), axial_cell=0.25)
    end = asm.add(Straight(1.0))
    if ratio is None:
        fitting = jm.fitting(kind, angle, layers)
    else:
        core = 1.0 if layers == 1 else jm.core_radius(kind, angle)
        fitting = Tee(branch_radius=ratio * core, branch_length=3.0)
    asm.add(end, fitting)
    asm.validate()
    return asm


def junction(asm):
    e = next(x for x in asm._edges if type(x.fitting).__name__ in ("Tee", "Wye"))
    return e, e.fitting.layout(e.frames, e.ports[0].spec)


def layout_class(fitting, spec):
    """The class whose ``layout`` the fill calls."""
    if isinstance(fitting, Tee) and fitting._template(spec) is not None:
        from hexmesh.assembly.duct_tap import TapTemplate
        return TapTemplate
    return type(fitting)


def mesh_stats(asm, e, layout) -> dict:
    """The junction's hexes: corner scaled Jacobian, the worst cell, and
    the nodes on the junction's boundary (ports and walls)."""
    ntag, nx, _ = gmsh.model.mesh.getNodes()
    pos = np.full(int(ntag.max()) + 1, -1)
    pos[ntag.astype(int)] = np.arange(len(ntag))
    nx = nx.reshape(-1, 3)
    every, mine = [], []
    for v in (v for _, v in gmsh.model.getEntities(3)):
        for t, _, n in zip(*gmsh.model.mesh.getElements(3, v)):
            if t == 5:
                c = pos[n.reshape(-1, 8).astype(int)]
                every.append(c)
                if v in asm._fitting_volumes[e.index]:
                    mine.append(c)
    conn = np.vstack(mine)
    sj = min_scaled_jacobians(nx[conn])
    w = int(np.argmin(sj))
    cell = set(conn[w].tolist())
    irregular = jm.irregular_edges(np.vstack(every))
    touches = sum(1 for k in irregular if k[0] in cell and k[1] in cell)
    mid = nx[conn[w]].mean(axis=0)
    block = min(range(len(layout.blocks)), key=lambda i: float(np.linalg.norm(
        np.mean([layout.coords[k] for k in layout.blocks[i][0]], axis=0) - mid)))
    F = np.array([(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6),
                  (3, 0, 4, 7)])
    faces = np.sort(conn[:, F].reshape(-1, 4), axis=1)
    keys, counts = np.unique(faces, axis=0, return_counts=True)
    boundary = np.unique(keys[counts == 1].ravel())
    pts = nx[boundary]
    pts = pts[np.lexsort(pts.T[::-1])]
    return {"min": float(sj.min()), "mean": float(sj.mean()),
            "p10": float(np.percentile(sj, 10)), "cells": int(len(conn)),
            "worst_block": [str(k) for k in layout.blocks[block][0]],
            "worst_irregular_edges": touches, "_boundary": pts}


def run_mesh(asm_maker, lay_cls, layout):
    asm = asm_maker()
    e, base = junction(asm)
    with Session("corner-probe"), warnings.catch_warnings():
        warnings.simplefilter("ignore")
        if layout is None:
            asm.mesh()
            return mesh_stats(asm, e, base)
        with cp.using(lay_cls, layout):
            asm.mesh()
            return mesh_stats(asm, e, layout)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--n_arc", type=int, nargs="+", default=[4, 8, 16])
    ap.add_argument("--only", nargs="+")
    ap.add_argument("--json", type=Path, default=OUT)
    args = ap.parse_args(argv)
    warnings.simplefilter("ignore")
    Wye._meshed_sj_reject_only = False          # measure, don't refuse (task 0281)
    doc = json.loads(args.json.read_text(encoding="utf-8")) if args.json.exists() else {}
    doc.setdefault("cases", {})
    doc.setdefault("geometries", {})
    for name, (kind, angle, ratio) in CASES.items():
        if args.only and name not in args.only:
            continue
        for layers in (1, 2):
            gkey = f"{name} {layers}layer"
            try:
                asm0 = build(kind, angle, ratio, args.n_arc[0], layers)
            except HexmeshError as err:
                doc["geometries"][gkey] = {"rejected": err.code}
                print(gkey, "rejected", err.code, flush=True)
                continue
            e0, lay0 = junction(asm0)
            roles = cp.corners(lay0)
            R = e0.ports[0].spec.core_shape.max_extent
            lay_cls = layout_class(e0.fitting, e0.ports[0].spec)
            geo = {"kind": kind, "angle": angle, "ratio": ratio, "layers": layers,
                   "corners": {r: sum(1 for x in roles.values() if x == r)
                               for r in sorted(set(roles.values()))},
                   "free": [str(v) for v in cp.free_corners(lay0)], "variants": {}}
            if gkey in doc["geometries"] and all(
                    f"{gkey} n_arc{n}" in doc["cases"] for n in args.n_arc):
                print(gkey, "done already", flush=True)
                continue
            found = {}
            for objective, reach in VARIANTS:
                label = f"{objective} {reach}"
                first = cp.optimise(lay0, reach=reach, objective=objective, tol=1e-4)
                again = cp.optimise(lay0, reach=reach, objective=objective, tol=1e-4)
                same = all(np.array_equal(first["coords"][v], again["coords"][v])
                           for v in first["coords"])
                found[label] = first
                geo["variants"][label] = {
                    "predicted_before": first["before"], "predicted_after": first["after"],
                    "predicted_mean_before": first["mean_before"],
                    "predicted_mean_after": first["mean_after"],
                    "sweeps": first["sweeps"], "seconds": round(first["seconds"], 1),
                    "largest_move_R": max(first["moved"].values()) / R,
                    "deterministic": same}
            doc["geometries"][gkey] = geo
            print(gkey, json.dumps(geo["variants"]), flush=True)
            for n_arc in args.n_arc:
                key = f"{gkey} n_arc{n_arc}"
                make = lambda n=n_arc, k=kind, a=angle, r=ratio, ly=layers: \
                    build(k, a, r, n, ly)  # noqa: E731
                e, lay = junction(make())
                if any(not np.array_equal(lay.coords[v], lay0.coords[v]) for v in lay0.coords):
                    doc["cases"][key] = {"error": "the corners depend on n_arc"}
                    continue
                row: dict = {}
                t0 = time.perf_counter()
                runs = [("before", None)] + [(label, cp.moved_layout(lay, f["coords"]))
                                             for label, f in found.items()]
                for label, layout in runs:
                    try:
                        row[label] = run_mesh(make, lay_cls, layout)
                    except HexmeshError as err:
                        row[label] = {"error": err.code, "why": str(err)[:160]}
                b = row["before"]
                for label, _ in runs[1:]:
                    a = row[label]
                    if "_boundary" in b and "_boundary" in a:
                        a["boundary_nodes_moved"] = (
                            float(np.abs(b["_boundary"] - a["_boundary"]).max())
                            if b["_boundary"].shape == a["_boundary"].shape
                            else "different node count")
                for s_ in row.values():
                    s_.pop("_boundary", None)
                row["seconds"] = round(time.perf_counter() - t0, 1)
                doc["cases"][key] = row
                print(key, json.dumps({k: (v.get("min"), v.get("error")) for k, v in row.items()
                                       if isinstance(v, dict)}), flush=True)
                args.json.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n",
                                     encoding="utf-8", newline="\n")
    args.json.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n",
                         encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
