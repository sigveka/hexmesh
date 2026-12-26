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
``Head`` measured (task 0273; the prototype's numbers, task 0270, are in
RESEARCH §14.4).  Not part of the test suite.

    python3 benchmarks/head.py                  # every case
    python3 benchmarks/head.py --n_arc 8        # one density
    python3 benchmarks/head.py --json out.json

Each case is a pipe of radius 1 closed by a ``Head``: a straight of
length 2, then the head; or a drum (a head prepended at the start too),
or a sphere (two heads on the start interface).  Meshed in memory.  Over
the heads' own cells: the corner scaled Jacobian (``quality_hex``)
minimum, mean and P10, and gmsh's ``minSICN`` minimum.  Over the mesh:

- ``conformal``: gmsh's ``removeDuplicateNodes`` removes no node;
- ``closed``: every boundary face of the hexes is in a wall group or an
  open-end group;
- ``cells_match``: ``Assembly.cell_count()`` before meshing equals the
  mesh's hexes;
- ``wall_before`` and ``wall_after``: the largest distance of a head
  wall or interface node from its layer's exact surface, as gmsh placed
  it (the projection's largest move) and after ``Assembly.mesh()``'s
  projection (decision 0015), both over R.

Profiles: hemispherical, 2:1 ellipsoidal, torispherical (ASME flanged
and dished: crown radius D, knuckle radius 6 % of D).  Layers: 1; 2
(fluid, wall 0.1 R); 3 (and insulation 0.2 R).

Writes ``benchmarks/head.json``, keeping the cases a partial run
(``--n_arc``, ``--layers``, ``--shapes``) leaves out.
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
sys.path[:0] = [str(ROOT)]

from hexmesh import Assembly, PipeSpec, Session, Straight  # noqa: E402
from hexmesh._gmsh import gmsh  # noqa: E402
from hexmesh.assembly import Head  # noqa: E402
from hexmesh.quality_hex import min_scaled_jacobians  # noqa: E402

OUT = ROOT / "benchmarks" / "head.json"
PROFILES = ("hemispherical", "ellipsoidal_2_1", "torispherical")
def spec(n_arc: int, layers: int) -> PipeSpec:
    s = PipeSpec(n_arc=n_arc).core("fluid", radius=1.0, n_radial=max(2, n_arc // 2))
    if layers >= 2:
        s = s.shell("wall", dR=0.1, n_radial=2)
    if layers >= 3:
        s = s.shell("insulation", dR=0.2, n_radial=2)
    return s


FACES = np.array([(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6),
                  (3, 0, 4, 7)])


def head(profile: str, R: float = 1.0) -> Head:
    if profile == "torispherical":
        return Head(profile, crown_radius=2.0 * R, knuckle_radius=0.12 * R)
    return Head(profile)


def build(profile: str, n_arc: int, layers: int, shape: str = "pipe") -> Assembly:
    """*shape*: ``pipe`` (a straight closed by a head), ``drum`` (head,
    straight, head: the second head prepended) or ``sphere`` (two heads on
    the start interface, one added, one prepended)."""
    asm = Assembly(spec(n_arc, layers))
    end = asm.inlet if shape == "sphere" else asm.add(Straight(2.0, n_layers=n_arc))
    asm.add(end, head(profile))
    if shape != "pipe":
        asm.prepend(head(profile))
    return asm


def _nodes():
    ntag, nx, _ = gmsh.model.mesh.getNodes()
    pos = np.full(int(ntag.max()) + 1, -1)
    pos[ntag.astype(int)] = np.arange(len(ntag))
    return pos, nx.reshape(-1, 3)


def _hexes(pos, vols):
    return pos[np.vstack([n.reshape(-1, 8) for v in vols
                          for t, _, n in zip(*gmsh.model.mesh.getElements(3, v)) if t == 5])
               .astype(np.int64)]


def measure(asm: Assembly) -> dict:
    """The checks and measures above, over every ``Head`` of *asm*, in the
    current ``Session``.  Meshes *asm*."""
    asm.validate()
    predicted = asm.cell_count()
    heads = [e for e in asm.edges if isinstance(e.fitting, Head)]
    asm.mesh()
    pos, nx = _nodes()
    every = _hexes(pos, [v for _, v in gmsh.model.getEntities(3)])
    vols = [v for e in heads for v in asm.fitting_volumes()[e.index]]
    conn = _hexes(pos, vols)
    sj = min_scaled_jacobians(nx[conn])
    tags = [int(t) for v in vols for t in gmsh.model.mesh.getElements(3, v)[1][0]]
    sicn = np.asarray(gmsh.model.mesh.getElementQualities(tags, "minSICN"))
    after = 0.0                                     # HeadWall.distance: closed form
    for e in heads:
        for project, surfs in asm._fitting_projections[e.index]:
            for s in surfs:
                _, x, _ = gmsh.model.mesh.getNodes(2, s, includeBoundary=True)
                if len(x):
                    after = max(after, float(project.distance(x.reshape(-1, 3)).max()))
    before = max(asm.projection_report.get(e.name, {}).get("move", 0.0) for e in heads)
    quads = np.sort(every[:, FACES].reshape(-1, 4), axis=1)
    keys, counts = np.unique(quads, axis=0, return_counts=True)
    boundary = {tuple(q) for q in keys[counts == 1].tolist()}
    roles = asm.group_roles()
    grouped, open_faces = set(), 0
    for dim, tag in gmsh.model.getPhysicalGroups(2):
        role = roles.get(gmsh.model.getPhysicalName(dim, tag))
        for ent in gmsh.model.getEntitiesForPhysicalGroup(dim, tag):
            for t, _, n in zip(*gmsh.model.mesh.getElements(2, ent)):
                if t != 3:
                    continue
                q = {tuple(sorted(r)) for r in pos[n.reshape(-1, 4).astype(np.int64)].tolist()}
                if role in ("wall", "open_end"):
                    grouped |= q
                    open_faces += len(q) if role == "open_end" else 0
    n_before = len(gmsh.model.mesh.getNodes()[0])
    gmsh.model.mesh.removeDuplicateNodes()
    n_after = len(gmsh.model.mesh.getNodes()[0])
    return {"min": round(float(sj.min()), 3), "mean": round(float(sj.mean()), 3),
            "p10": round(float(np.percentile(sj, 10)), 3),
            "min_sicn": round(float(sicn.min()), 3), "cells": int(len(conn)),
            "all_hex": bool(len(tags) == len(conn)),
            "conformal": n_before == n_after, "closed": boundary <= grouped,
            "open_end_faces": open_faces, "cells_match": predicted == len(every),
            "wall_before": float(f"{before:.3g}"), "wall_after": float(f"{after:.3g}")}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--n_arc", type=int, nargs="+", default=[8, 16])
    ap.add_argument("--layers", type=int, nargs="+", default=[1, 2, 3])
    ap.add_argument("--shapes", nargs="+", default=["pipe", "drum", "sphere"])
    ap.add_argument("--json", type=Path, default=OUT)
    args = ap.parse_args(argv)
    warnings.simplefilter("ignore")
    rows = {}
    cases = [(shape, p, n, lay) for shape in args.shapes for p in PROFILES
             for n in (args.n_arc if shape == "pipe" else args.n_arc[:1])
             for lay in (args.layers if shape == "pipe" else [x for x in args.layers if x <= 2])]
    for shape, profile, n_arc, layers in cases:
        key = f"{shape} {profile} n_arc{n_arc} {layers}layer"
        t0 = time.perf_counter()
        with Session("head"):
            row = measure(build(profile, n_arc, layers, shape))
        rows[key] = {"shape": shape, "profile": profile, "n_arc": n_arc,
                     "layers": layers, "seconds": round(time.perf_counter() - t0, 1), **row}
        print(key, json.dumps(row), flush=True)
    old = (json.loads(args.json.read_text(encoding="utf-8"))["cases"]
           if args.json.exists() else {})
    doc = {"task": "0273", "radius": 1.0,
           "torispherical": {"crown": 2.0, "knuckle": 0.12, "unit": "R"},
           "cases": {**old, **rows}}                  # a partial run keeps the other cases
    args.json.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
