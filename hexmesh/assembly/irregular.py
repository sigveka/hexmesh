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
Where the irregular edges are (task 0269; not promised for 1.0).

An edge of a hex mesh is *regular* when as many cells meet round it as
a Cartesian grid would put there: four inside the mesh, two on the
boundary.  Every other edge is *irregular*, except a boundary edge of
one cell: a rim, where a wall meets an open end, which a structured
mesh has wherever its domain has a corner.  The counts are topology:
the same for every geometry of one topology key.  (Judging a boundary
edge by the angle the mesh fills round it isn't: a tee's crease fills
270° at its front and back and nearer 180° on its flanks, as r/R
sets.)  A structured mesh's worst cells sit next to them,
and in hexmesh their place is fixed by each fitting's block template,
not by its geometry (Viville et al. 2023: a skeleton's junctions fix
the mesh's singularities).

Consecutive irregular edges with the same count and the same place
(inside, or on the boundary) join into *lines*, through vertices where
exactly two of them meet.

- :func:`irregular_edges`: pure NumPy on a hex connectivity.
- :func:`irregular_lines`: the lines of a meshed assembly, per fitting,
  with the worst cell touching each line and each fitting's worst cell.
- :func:`format_markdown`: that report for people.

The CLI: ``hexmesh irregular NETWORK [--json]``.
"""

from __future__ import annotations

import time
from collections import defaultdict
from typing import Any

import numpy as np

from ..types import JSONObject

#: gmsh's hex corner order: the 12 edges and the 6 faces
HEX_EDGES = np.array([(0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4),
                      (0, 4), (1, 5), (2, 6), (3, 7)])
HEX_FACES = np.array([(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6),
                      (3, 0, 4, 7)])
def irregular_edges(conn: np.ndarray) -> dict[str, np.ndarray]:
    """Every edge of the hexes *conn* ``(n, 8)`` (node rows, gmsh's
    corner order), with its count of cells, whether
    it lies on the boundary, the regular count there (4 inside, 2 on the
    boundary), and whether it is irregular (a boundary edge of one cell,
    a rim, is not).

    Returns arrays over the unique edges: ``edges`` ``(E, 2)`` (sorted
    node rows), ``cells``, ``boundary``, ``regular``, ``irregular``, and
    ``hex_edge`` ``(n, 12)``: each hex edge's row in ``edges``.
    """
    conn = np.asarray(conn, dtype=np.int64)
    pairs = np.sort(conn[:, HEX_EDGES].reshape(-1, 2), axis=1)
    edges, inverse, cells = np.unique(pairs, axis=0, return_inverse=True, return_counts=True)
    inverse = inverse.reshape(-1)
    # boundary faces: those of one hex; their edges are on the boundary
    quads = conn[:, HEX_FACES].reshape(-1, 4)
    keys, fi, fcount = np.unique(np.sort(quads, axis=1), axis=0, return_index=True,
                                 return_counts=True)
    outer = quads[fi[fcount == 1]]
    rim = np.sort(np.stack([outer, np.roll(outer, -1, axis=1)], axis=2).reshape(-1, 2), axis=1)
    boundary = np.zeros(len(edges), bool)
    if len(rim):
        # rows of rim in edges: edges is sorted lexicographically
        view = lambda x: x.view([("a", x.dtype), ("b", x.dtype)]).reshape(-1)
        boundary[np.searchsorted(view(np.ascontiguousarray(edges)),
                                 view(np.ascontiguousarray(rim)))] = True
    regular = np.where(boundary, 2, 4)
    return {"edges": edges, "cells": cells, "boundary": boundary, "regular": regular,
            "irregular": (cells != regular) & ~(boundary & (cells == 1)),
            "hex_edge": inverse.reshape(-1, 12)}


def _walk(edges: np.ndarray, at: dict, used: set, v: int, e: int) -> list[int]:
    """From vertex *v* along edge *e*, on through vertices of two edges."""
    path = [v]
    while True:
        used.add(e)
        a, b = int(edges[e, 0]), int(edges[e, 1])
        v = b if a == v else a
        path.append(v)
        nxt = [x for x in at[v] if x not in used] if len(at[v]) == 2 else []
        if not nxt:
            return path
        e = nxt[0]


def chain(edges: np.ndarray, keys: list) -> list[tuple[list[int], bool]]:
    """Join *edges* ``(k, 2)`` into lines: consecutive edges with the same
    key, through vertices where exactly two edges of that key meet.  Each
    line: its vertices in order, and whether it closes on itself."""
    lines = []
    groups: dict = defaultdict(list)
    for i, k in enumerate(keys):
        groups[k].append(i)
    for k in sorted(groups, key=str):
        ids = groups[k]
        at: dict[int, list[int]] = defaultdict(list)
        for i in ids:
            at[int(edges[i, 0])].append(i)
            at[int(edges[i, 1])].append(i)
        used: set[int] = set()
        for v in sorted(at):
            if len(at[v]) != 2:
                for e in at[v]:
                    if e not in used:
                        lines.append((_walk(edges, at, used, v, e), False))
        for e in ids:                                  # what's left are closed loops
            if e not in used:
                path = _walk(edges, at, used, int(edges[e, 0]), e)
                lines.append((path, path[0] == path[-1]))
    return lines


def _hexes(asm):
    """Node coordinates, and per fitting its hexes' corner rows."""
    from .._gmsh import gmsh
    from .errors import AssemblyError
    ntag, nx, _ = gmsh.model.mesh.getNodes()
    if not len(ntag):                 # meshed, but in another model or session
        raise AssemblyError("no mesh in the current gmsh model; call mesh() in this Session",
                            code="no_mesh_yet", hint="call mesh() or write() first")
    pos = np.full(int(ntag.max()) + 1, -1)
    pos[ntag.astype(int)] = np.arange(len(ntag))
    per = {}
    for e in asm._edges:
        blocks = []
        for v in asm._fitting_volumes.get(e.index, []):
            for t, _, n in zip(*gmsh.model.mesh.getElements(3, v)):
                name, dim, _, k, *_ = gmsh.model.mesh.getElementProperties(int(t))
                if dim == 3 and name.startswith("Hexahedron"):
                    blocks.append(n.reshape(-1, k)[:, :8])
        if blocks:
            per[e.index] = pos[np.vstack(blocks).astype(np.int64)]
    return nx.reshape(-1, 3), per


def irregular_lines(asm, *, points: bool = False) -> JSONObject:
    """The irregular lines of a meshed assembly, per fitting.

    Call it after ``asm.mesh()`` (or ``write``), in its ``Session``.
    Each fitting's entry: ``index``, ``name``, ``type``, ``cells``,
    ``lines`` and ``worst``.  A line: ``id`` (``"<fitting>.<k>"``),
    ``cells_around`` and ``regular`` (the counts it has and would have),
    ``where`` (``"inside"`` or ``"boundary"``), ``edges``, ``length``,
    ``ends`` (two points; the same point twice for a closed line),
    ``closed``, and ``worst``: the lowest corner scaled Jacobian of a
    cell sharing a vertex with the line, and that cell's centre.  The
    fitting's ``worst``: its lowest corner scaled Jacobian, the cell's
    centre, and ``touches``: the ids of the lines it shares a vertex
    with.  Also ``edges`` and ``irregular_edges`` (counts over the
    mesh) and ``seconds``.  With *points*, each line also has its
    ``points`` in order (for a picture).
    """
    from ._checks import _require_session
    from .errors import AssemblyError
    from ..quality_hex import min_scaled_jacobians
    _require_session()
    if not asm._meshed:
        raise AssemblyError("no mesh yet; call mesh() or write() first",
                            code="no_mesh_yet", hint="call mesh() or write() first")
    t0 = time.perf_counter()
    nodes, per = _hexes(asm)
    order = sorted(per)
    conn = np.vstack([per[i] for i in order])
    owner = np.concatenate([np.full(len(per[i]), i) for i in order])
    found = irregular_edges(conn)
    edges, bad = found["edges"], found["irregular"]
    sj = min_scaled_jacobians(nodes[conn])
    centre = nodes[conn].mean(axis=1)
    fittings = []
    for e in asm._edges:
        if e.index not in per:
            continue
        rows = np.flatnonzero(owner == e.index)
        mine = np.unique(found["hex_edge"][rows])
        mine = mine[bad[mine]]
        keys = [(int(found["cells"][i]), bool(found["boundary"][i])) for i in mine]
        lines: list[dict[str, Any]] = []
        # vertex → the fitting's hexes holding it
        holders: dict[int, list[int]] = defaultdict(list)
        for r in rows:
            for v in conn[r]:
                holders[int(v)].append(int(r))
        for path, closed in chain(edges[mine], keys):
            i = mine[np.flatnonzero((edges[mine] == sorted(path[:2])).all(axis=1))[0]]
            pts = nodes[path]
            near = sorted({h for v in path for h in holders[v]})
            w = near[int(np.argmin(sj[near]))]
            lines.append({"cells_around": int(found["cells"][i]),
                          "regular": int(found["regular"][i]),
                          "where": "boundary" if found["boundary"][i] else "inside",
                          "edges": len(path) - 1,
                          "length": float(np.linalg.norm(np.diff(pts, axis=0), axis=1).sum()),
                          "ends": [pts[0].tolist(), pts[-1].tolist()], "closed": closed,
                          "worst": {"sj": float(sj[w]), "centre": centre[w].tolist()},
                          "_vertices": set(path),
                          **({"points": pts.tolist()} if points else {})})
        lines.sort(key=lambda d: (d["where"], d["cells_around"], -d["edges"],
                                  [round(x, 9) for x in d["ends"][0]]))
        for k, line in enumerate(lines):
            line["id"] = f"{e.index}.{k}"
        w = rows[int(np.argmin(sj[rows]))]
        corners = set(conn[w].tolist())
        fittings.append({
            "index": e.index, "name": e.name, "type": type(e.fitting).__name__,
            "cells": int(len(rows)),
            "lines": [{"id": d["id"], **{k: v for k, v in d.items()
                                         if k not in ("id", "_vertices")}} for d in lines],
            "worst": {"sj": float(sj[w]), "centre": centre[w].tolist(),
                      "touches": [d["id"] for d in lines if d["_vertices"] & corners]}})
    return {"fittings": fittings, "edges": int(len(edges)), "irregular_edges": int(bad.sum()),
            "seconds": round(time.perf_counter() - t0, 3)}


def signature(report: JSONObject) -> dict:
    """Per fitting index: its lines as sorted ``(where, cells_around,
    edges)``, the part of the report that is a topology fact."""
    return {f["index"]: sorted((d["where"], d["cells_around"], d["edges"]) for d in f["lines"])
            for f in report["fittings"]}


def format_markdown(report: JSONObject) -> str:
    """The report for people: per fitting, its lines and worst cells."""
    fmt = lambda p: "(" + ", ".join(f"{x:.4g}" for x in p) + ")"
    out = [f"{report['irregular_edges']} of {report['edges']} edges are irregular "
           f"({report['seconds']:.2f} s).", ""]
    for f in report["fittings"]:
        w = f["worst"]
        touches = ", ".join(w["touches"]) or "no irregular line"
        out += [f"### {f['name']} ({f['type']}, {f['cells']} cells)", "",
                f"Worst cell: scaled Jacobian {w['sj']:.3f} at {fmt(w['centre'])}, "
                f"touching {touches}.", ""]
        if not f["lines"]:
            out += ["No irregular lines.", ""]
            continue
        out += ["| line | cells round (regular) | where | edges | length | from | to "
                "| worst cell next to it |",
                "|---|---|---|---|---|---|---|---|"]
        for d in f["lines"]:
            to = "closed" if d["closed"] else fmt(d["ends"][1])
            out.append(f"| {d['id']} | {d['cells_around']} ({d['regular']}) | {d['where']} "
                       f"| {d['edges']} | {d['length']:.4g} | {fmt(d['ends'][0])} | {to} "
                       f"| {d['worst']['sj']:.3f} |")
        out.append("")
    return "\n".join(out)
