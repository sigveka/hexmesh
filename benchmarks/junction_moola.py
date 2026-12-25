#        _.-------._
#    .-''     |     ''-.
#  .'  \      |      /  '.     _                                         _
# /     +-----+-----+     \   | |__   ___  __  __  _ __ ___   ___  ___  | |__
# |     |     |     |     |   | '_ \ / _ \ \ \/ / | '_ ` _ \ / _ \/ __| | '_ \
# |-----+-----+-----+-----|   | | | |  __/  >  <  | | | | | |  __/\__ \ | | | |
# |     |     |     |     |   |_| |_|\___| /_/\_\ |_| |_| |_|\___||___/ |_| |_|
# \     +-----+-----+     /
#  '.  /      |      \  .'    structured all-hex meshes for pipe networks
#    '-..     |     ..-'
#        '---------'
#
"""
The wye and the tee against Moola et al.'s junction table (task 0268).
Not part of the test suite.

    python3 benchmarks/junction_moola.py                  # every case
    python3 benchmarks/junction_moola.py --n_arc 4 8      # some densities
    python3 benchmarks/junction_moola.py --json out.json

Moola et al. 2026 (``moola_and_gupta_etal_2026``), Table 1, give the
element scaled Jacobian (Eq. 24: the smallest, over a hex's eight
corners, of det[t1, t2, t3] / (L1 L2 L3)) of bifurcations at six sets of
angles between neighbouring branches: minimum, mean and 10th percentile.
Their branches are hollow, inner radius 0.5 of the outer.

Here, each buildable set is one fitting, meshed alone after a short
straight, at each density, twice:

* ``one layer``: the full O-H section, radius 1;
* ``two layers``: a core and a shell to 1, with the
  shell's cells reported on their own: the closest match to Moola's
  annulus.

The numbers are over the **junction fitting's cells only**, not its legs:
Moola's mean and P10 include their branches' cells, which are near 1, so
ours are the stricter.  Per case: the three numbers on the corner
measure (``quality_hex.min_scaled_jacobians``), the same three over the
inlet straight's cells (the section's own baseline: an O-H section's
corner cells are near 0.7, a hollow one's near 1), gmsh's ``minSJ`` minimum
beside it (task 0263's measure, which ignores shear), the cell count and
where the worst cell is: its layer, its block (the nearest block of
its material, by vertex ids), its distance from the junction centre in radii, and whether
it touches an irregular edge (inside and not 4 cells round it, or on the
boundary and not 2).

Writes ``benchmarks/junction_moola.json``; builds every mesh in memory.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
import warnings
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT)]

from hexmesh import Assembly, HexmeshError, PipeSpec, Session, Straight, Tee, Wye  # noqa: E402
from hexmesh._gmsh import gmsh  # noqa: E402
from hexmesh.assembly import limits  # noqa: E402
from hexmesh.quality_hex import min_scaled_jacobians  # noqa: E402

OUT = ROOT / "benchmarks" / "junction_moola.json"

#: Moola et al. 2026, Table 1, bifurcations: (angles) → (min, mean, P10)
MOOLA = {
    "135-90-135": (0.740, 0.988, 0.979),
    "150-60-150": (0.634, 0.985, 0.979),
    "165-30-165": (0.305, 0.971, 0.937),
    "90-90-180": (0.598, 0.985, 0.974),
    "60-240-60": (0.328, 0.969, 0.948),
    "45-45-270": (0.238, 0.964, 0.925),
}

#: the sets hexmesh can build: name → the fitting, from the inlet radius
CASES = {
    "165-30-165": ("Wye", 30.0),
    "150-60-150": ("Wye", 60.0),
    "135-90-135": ("Wye", 90.0),
    "120-120-120": ("Wye", 120.0),          # not in Moola's table: the trend
    "90-90-180": ("Tee", 90.0),             # an equal tee
}

#: and the two it can't, with the limit that stops each
NOT_BUILDABLE = {
    "60-240-60": "the two daughters fold back 120° past the inlet's axis "
                 "(each 150° from the flow): a Wye's angle is at most "
                 "WYE_ANGLE_MAX 120°, and a Tee's branch leans downstream (angle in (0, 90])",
    "45-45-270": "an asymmetric wye (one daughter 45° from the stem's line, the other "
                 "90°): a Wye is symmetric, and a Tee's run is straight (180°)",
}


def core_radius(kind: str, angle: float) -> float:
    """The two-layer core radius, outer radius 1: Moola's 0.5 where the
    fitting builds it (the tee), else the thickest shell a Wye allows,
    98 % of R · min(WYE_SHELL_TAN_FACTOR · tan(angle/2), WYE_SHELL_MAX)."""
    if kind == "Tee":
        return 0.5
    f = 0.98 * min(limits.WYE_SHELL_TAN_FACTOR * math.tan(math.radians(angle / 2)),
                   limits.WYE_SHELL_MAX)
    return 1.0 / (1.0 + f)


def spec(n_arc: int, layers: int, kind: str, angle: float) -> PipeSpec:
    s = PipeSpec(n_arc=n_arc)
    if layers == 1:
        return s.core("fluid", radius=1.0, n_radial=max(2, n_arc // 2))
    n = max(1, n_arc // 4)
    r = core_radius(kind, angle)
    return s.core("core", radius=r, n_radial=n).shell("annulus", dR=1.0 - r, n_radial=n)


def fitting(kind: str, angle: float, layers: int):
    if kind == "Wye":
        h = math.radians(angle / 2)
        run = 1.2 * (math.tan(h) + 0.1)                  # 1.2 × the Wye's shortest
        branch = 1.2 * (1 / math.tan(h) + 1.0)
        return Wye(angle=angle, run_length=max(run, 1.0), branch_length=max(branch, 1.5))
    return Tee(branch_radius=1.0 if layers == 1 else core_radius(kind, angle),
               branch_length=3.0)


def irregular_edges(conn: np.ndarray) -> set[tuple[int, int]]:
    """Edges of the hexes *conn* (n, 8) that are irregular: inside and not
    shared by 4 hexes, or on the boundary and not by 2."""
    E = np.array([(0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4),
                  (0, 4), (1, 5), (2, 6), (3, 7)])
    F = np.array([(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6),
                  (3, 0, 4, 7)])
    edges = np.sort(conn[:, E].reshape(-1, 2), axis=1)
    keys, counts = np.unique(edges, axis=0, return_counts=True)
    faces = np.sort(conn[:, F].reshape(-1, 4), axis=1)
    fkeys, fcounts = np.unique(faces, axis=0, return_counts=True)
    bound = fkeys[fcounts == 1]
    on_boundary = {tuple(sorted(e)) for f in bound.tolist()
                   for e in ((f[0], f[1]), (f[1], f[2]), (f[2], f[3]), (f[3], f[0]))}
    out = set()
    for k, c in zip(map(tuple, keys.tolist()), counts.tolist()):
        if (k in on_boundary and c != 2) or (k not in on_boundary and c != 4):
            out.add(k)
    return out


def measure(kind: str, angle: float, n_arc: int, layers: int) -> dict:
    asm = Assembly(spec(n_arc, layers, kind, angle), axial_cell=0.25)
    end = asm.add(Straight(1.0))
    asm.add(end, fitting(kind, angle, layers))
    asm.validate()
    e = next(x for x in asm._edges if type(x.fitting).__name__ in ("Tee", "Wye"))
    inlet = e.ports[0].frame
    centre = inlet.position + e.fitting.run_length * inlet.normal
    layout = e.fitting.layout([p.frame for p in e.ports], e.ports[0].spec)
    with Session("junction-moola"):
        asm.mesh()
        ntag, nx, _ = gmsh.model.mesh.getNodes()
        pos = np.full(int(ntag.max()) + 1, -1)
        pos[ntag.astype(int)] = np.arange(len(ntag))
        nx = nx.reshape(-1, 3)
        groups = {gmsh.model.getPhysicalName(3, t): set(gmsh.model.getEntitiesForPhysicalGroup(3, t))
                  for _, t in gmsh.model.getPhysicalGroups(3)}
        every, junction, straight = [], {}, {}
        for v in (v for _, v in gmsh.model.getEntities(3)):
            for t, tags, n in zip(*gmsh.model.mesh.getElements(3, v)):
                if t != 5:
                    continue
                c = pos[n.reshape(-1, 8).astype(int)]
                every.append(c)
                layer = next((g for g, vs in groups.items() if v in vs), "?")
                if v in asm._fitting_volumes[e.index]:
                    q = gmsh.model.mesh.getElementQualities(tags, "minSJ")
                    junction.setdefault(layer, []).append((c, np.asarray(q)))
                else:                                      # the inlet straight
                    straight.setdefault(layer, []).append(c)
    irregular = irregular_edges(np.vstack(every))
    out = {}
    for name, sel in [("all", list(junction))] + ([(layers_name, [layers_name])
                                                   for layers_name in junction]
                                                  if layers == 2 else []):
        conn = np.vstack([c for g in sel for c, _ in junction[g]])
        gq = np.concatenate([q for g in sel for _, q in junction[g]])
        sj = min_scaled_jacobians(nx[conn])
        w = int(np.argmin(sj))
        cell = conn[w]
        mid = nx[cell].mean(axis=0)
        corners = set(cell.tolist())
        touches = [k for k in irregular if k[0] in corners and k[1] in corners]
        layer = next(g for g in sel for c, _ in junction[g] if (c == cell).all(axis=1).any())
        own = [i for i, (_, m) in enumerate(layout.blocks) if m == layer] or \
            list(range(len(layout.blocks)))
        block = min(own, key=lambda i: float(np.linalg.norm(
            np.mean([layout.coords[k] for k in layout.blocks[i][0]], axis=0) - mid)))
        out[name] = {
            "min": round(float(sj.min()), 3), "mean": round(float(sj.mean()), 3),
            "p10": round(float(np.percentile(sj, 10)), 3),
            "gmsh_minSJ": round(float(gq.min()), 3), "cells": int(len(conn)),
            "worst": {"layer": layer,
                      "block": [str(k) for k in layout.blocks[block][0]],
                      "material": layout.blocks[block][1],
                      "from_centre_R": round(float(np.linalg.norm(mid - centre)), 3),
                      "irregular_edges": len(touches)}}
        ref = min_scaled_jacobians(nx[np.vstack([c for g in sel for c in straight[g]])])
        out[name]["straight"] = {"min": round(float(ref.min()), 3),
                                 "mean": round(float(ref.mean()), 3),
                                 "p10": round(float(np.percentile(ref, 10)), 3)}
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--n_arc", type=int, nargs="+", default=[4, 8, 16])
    ap.add_argument("--json", type=Path, default=OUT)
    args = ap.parse_args(argv)
    warnings.simplefilter("ignore")
    rows = {}
    for name, (kind, angle) in CASES.items():
        for n_arc in args.n_arc:
            for layers in (1, 2):
                key = f"{name} n_arc{n_arc} {layers}layer"
                t0 = time.perf_counter()
                try:
                    row = measure(kind, angle, n_arc, layers)
                except HexmeshError as err:
                    row = {"rejected": err.code, "why": str(err)[:200]}
                row_s = {"case": name, "fitting": kind, "angle": angle, "n_arc": n_arc,
                         "around": 4 * n_arc, "layers": layers,
                         "core_radius": 1.0 if layers == 1 else round(core_radius(kind, angle), 4),
                         "seconds": round(time.perf_counter() - t0, 1), **row}
                rows[key] = row_s
                print(key, json.dumps(row)[:300], flush=True)
    doc = {"source": "moola_and_gupta_etal_2026, Table 1 (bifurcations)",
           "measure": "corner scaled Jacobian, Moola's Eq. 24, over the junction fitting's hexes",
           "moola": {k: dict(zip(("min", "mean", "p10"), v)) for k, v in MOOLA.items()},
           "not_buildable": NOT_BUILDABLE, "cases": rows}
    args.json.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
