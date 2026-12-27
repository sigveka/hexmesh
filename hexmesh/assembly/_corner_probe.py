"""
Task 0271: do optimised block corners lift the junctions' worst cells?  A
measurement prototype, like ``_wye_probe``: not exported, not in
``__all__``; ``tee.py``, ``wye.py``, ``cube.py`` and ``duct_tap.py`` are
untouched.

A junction's layout places its interior block corners by closed-form
rules.  This moves the corners that are free, one at a time, to raise
the smallest block-corner scaled Jacobian
(``BlockLayout.corner_jacobians``), before gmsh, by a deterministic rule.

- **Free:** on no port face, on no wall or shell surface (no face used
  by one block, no face on a level in ``lay.walls``), bound to no
  existing point, and on no arc edge (an arc needs its ends equidistant
  from its centre).  So conformity and exact walls are untouched.
- **The objective,** per corner, one of two:
  ``corners``: the smallest block-corner scaled Jacobian of the blocks
  round it (the task's measure), the mean of them as the tie-break;
  ``cells``: the same over those blocks' predicted cells
  (``BlockLayout.cells``, transfinite interpolation on the declared
  edges, no wall projection), on a layout at a coarse ``n_arc``.  Moving
  one corner changes only its blocks, so the objective's layout minimum
  never falls.
- **The method,** as ``cube.orient``: today's position first, a fixed
  grid of 26 offsets round it, then Nelder–Mead from the best; corners
  in a fixed order, sweeps until the minimum stops rising.  One input,
  one output.
- **The reach:** a corner stays within *reach* × its shortest block edge
  of where the template put it.  Straight block edges can't see the
  curved wall: unlimited, the 60° wye's hub corners went 0.8 R, nearly
  to the wall, and the wall projection folded 38 cells.
- **Curved interior edges** (splines and polylines through fixed interior
  points) follow their ends: each interior point moves by the blend of
  the two ends' moves, by its place along the edge.
"""

from __future__ import annotations

import copy
import time
from contextlib import contextmanager

import numpy as np

from ..quality_hex import corner_scaled_jacobians, min_scaled_jacobians
from .blocks import ArcAbout, BlockLayout, Polyline, Spline, _level, _show

_GRID = np.array([(i, j, k) for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1)
                  if (i, j, k) != (0, 0, 0)], dtype=float)


def corners(lay: BlockLayout) -> dict:
    """Every vertex's role: ``port``, ``wall`` (a wall or shell surface,
    or the layout's boundary), ``bound`` (an existing point), ``arc``
    (on an arc edge) or ``free``; the first that applies."""
    use = lay.face_use()
    port = {v for k in lay.port_faces for v in k}
    wall = set()
    for k, users in use.items():
        cyc = users[0][1]
        if (len(users) == 1 and k not in lay.port_faces) or _level(cyc) in lay.walls:
            wall |= set(k)
    arc = {v for k, e in lay.edges.items() if isinstance(e.geom, ArcAbout) for v in k}
    roles = {}
    for v in {v for ids, _ in lay.blocks for v in ids}:
        roles[v] = ("port" if v in port else "wall" if v in wall else
                    "bound" if v in lay.points else "arc" if v in arc else "free")
    return roles


def free_corners(lay: BlockLayout) -> list:
    """The free corners, in a fixed order."""
    return sorted((v for v, r in corners(lay).items() if r == "free"), key=_show)


def _blocks_of(lay: BlockLayout) -> dict:
    out: dict = {}
    for bi, (ids, _) in enumerate(lay.blocks):
        for v in ids:
            out.setdefault(v, []).append(bi)
    return out


def _block_sj(lay: BlockLayout, bi: int, coords: dict) -> np.ndarray:
    return corner_scaled_jacobians(np.array([coords[v] for v in lay.blocks[bi][0]]))


def optimise(lay: BlockLayout, free: list | None = None, reach: float | None = None,
             objective: str = "corners", sweeps: int = 40, tol: float = 1e-7) -> dict:
    """New coordinates for *free* (default: every free corner) and a
    report: ``{coords, before, after, mean_before, mean_after, sweeps,
    moved, seconds}``; *before* and *after* the smallest corner scaled
    Jacobian of the whole layout."""
    from scipy.optimize import minimize
    t0 = time.perf_counter()
    free = free_corners(lay) if free is None else free
    coords = {v: np.array(p, dtype=float) for v, p in lay.coords.items()}
    around = _blocks_of(lay)
    n_blocks = len(lay.blocks)

    work = copy.deepcopy(lay)
    work._classes = work._division_classes()
    sub_blocks = {v: [work.blocks[b] for b in around[v]] for v in free}
    curved = {v: [k for k, e in lay.edges.items() if v in k
                  and isinstance(e.geom, (Spline, Polyline))] for v in free}

    def place(v, x):
        """Corner *v* at *x* in *coords* and in *work*, its curved edges along."""
        coords[v] = x
        work.coords[v] = x
        for k in curved[v]:
            e0, e = lay.edges[k], work.edges[k]
            geom = e0.geom
            assert isinstance(geom, (Spline, Polyline))
            da, db = coords[e0.a] - lay.coords[e0.a], coords[e0.b] - lay.coords[e0.b]
            pts = np.array(geom.points, dtype=float)
            s = np.arange(1, len(pts) + 1) / (len(pts) + 1)
            e.geom = type(geom)(tuple(map(tuple, pts + (1 - s)[:, None] * da
                                          + s[:, None] * db)))

    every = list(work.blocks)

    def cell_sj(v=None):
        """The predicted cells' scaled Jacobian: of *v*'s blocks, or all."""
        work.blocks = every if v is None else sub_blocks[v]
        try:
            return min_scaled_jacobians(work.cells()[0])
        finally:
            work.blocks = every

    def all_sj():
        if objective == "cells":
            return cell_sj()
        return np.concatenate([_block_sj(lay, b, coords) for b in range(n_blocks)])
    start = all_sj()

    def scale(v):
        """The shortest block edge at *v*: the step's size."""
        lengths = [np.linalg.norm(coords[a] - coords[b]) for k in lay.edges if v in k
                   for a, b in [tuple(k)]]
        return min(lengths) if lengths else 1.0

    origin = {v: coords[v].copy() for v in free}
    limit = {v: (np.inf if reach is None else reach * scale(v)) for v in free}
    done = 0
    last = start.min()
    for sweep in range(1, sweeps + 1):
        done = sweep
        for v in free:
            blocks = around[v]
            home = coords[v].copy()

            def f(x, v=v, blocks=blocks):
                out = float(np.linalg.norm(x - origin[v])) - limit[v]
                if out > 0:                      # past the reach: worse than any shape
                    return 10.0 + out
                place(v, x)
                if objective == "cells":
                    sj = cell_sj(v)
                else:
                    sj = np.concatenate([_block_sj(lay, b, coords) for b in blocks])
                return -(sj.min() + 1e-3 * sj.mean())
            h = 0.1 * scale(v) if reach is None else min(0.1, reach / 2) * scale(v)
            tried = [home] + [home + h * g for g in _GRID]
            best = min(tried, key=f)
            res = minimize(f, best, method="Nelder-Mead",
                           options={"xatol": 1e-9 * h / 0.1, "fatol": 1e-12, "maxiter": 600 if objective == "corners" else 240,
                                    "initial_simplex": np.vstack([best, best + h * np.eye(3)])})
            x = res.x if f(res.x) < f(home) else home
            coords[v] = x
            f(x)
        now = all_sj().min()
        if now - last < tol:
            break
        last = now
    end = all_sj()
    moved = {v: float(np.linalg.norm(coords[v] - lay.coords[v])) for v in free}
    return {"coords": {v: coords[v] for v in free}, "before": float(start.min()),
            "after": float(end.min()), "mean_before": float(start.mean()),
            "reach": reach, "objective": objective,
            "mean_after": float(end.mean()), "sweeps": done, "moved": moved,
            "seconds": time.perf_counter() - t0}


def moved_layout(lay: BlockLayout, new: dict) -> BlockLayout:
    """A copy of *lay* with the corners *new* moved, and the interior
    points of the curved edges at them blended along."""
    out = copy.deepcopy(lay)
    delta = {v: np.asarray(p, float) - lay.coords[v] for v, p in new.items()}
    for v, p in new.items():
        out.coords[v] = np.asarray(p, dtype=float)
    for k, e in out.edges.items():
        if not isinstance(e.geom, (Spline, Polyline)) or not (set(k) & set(delta)):
            continue
        a, b = e.a, e.b
        da, db = delta.get(a, np.zeros(3)), delta.get(b, np.zeros(3))
        pts = np.array(e.geom.points, dtype=float)
        s = np.arange(1, len(pts) + 1) / (len(pts) + 1)
        shifted = pts + (1 - s)[:, None] * da + s[:, None] * db
        e.geom = type(e.geom)(tuple(tuple(map(float, p)) for p in shifted))
    out._classes = None
    return out


@contextmanager
def using(cls, lay: BlockLayout):
    """``cls.layout`` returns *lay* inside the block: the fill meshes it."""
    old = cls.layout
    cls.layout = lambda self, frames, spec: lay
    try:
        yield
    finally:
        cls.layout = old
