"""
What hexmesh knows about the OCC entities it creates (task 0036).

``gmsh.model`` queries (``getBoundary``, ``getValue``, ``getType``) only
see entities after ``occ.synchronize``, and each synchronize rebuilds the
model from the whole OCC model, so calling it per slab makes the build
time grow with the square of the model size (decision 0020).  hexmesh
creates every point and curve it later asks about, so it records the
answers when it creates them:

- a curve's start and end point tags, in its parametric direction;
- a curve's kind, as ``gmsh.model.getType`` names it;
- a point's coordinates come from ``occ.getBoundingBox`` (its centre is
  exact and works before a synchronize; docs/integrations/gmsh.md).

The records are used only during an assembly build (inside
:func:`building`), which resets them when it starts, so every curve it
asks about was recorded in the current model.  Outside a build, and for a
curve that was not recorded, the model is synchronized once, lazily, and
queried as before.
``fallbacks`` counts those, so a benchmark shows when one happens.

Face builders also set their own mesh constraints, which needs a
synchronized model.  ``Assembly`` sets every face constraint again after
its one synchronize, so it builds faces inside :func:`building`, where the
builders skip theirs.
"""

from __future__ import annotations

import math
from contextlib import contextmanager, nullcontext

import numpy as np

from ._gmsh import gmsh
from .errors import InternalError

_ends: dict[int, tuple[int, int]] = {}
_kind: dict[int, str] = {}
_loops: dict[int, list[int]] = {}
_discarded: list[int] = []
fallbacks = 0
in_build = False


def reset() -> None:
    """Forget every record (tags restart in a new GMSH model)."""
    _ends.clear()
    _kind.clear()
    _loops.clear()


@contextmanager
def saved():
    """The records as they were before the block, after it: a whole build
    inside it (Assembly.to_mesh) leaves the caller's build's records
    valid (task 0167).  ``fallbacks`` keeps counting."""
    global in_build
    state = (dict(_ends), dict(_kind), {k: list(v) for k, v in _loops.items()},
             list(_discarded), in_build)
    try:
        yield
    finally:
        ends, kind, loops, discarded, in_build = state
        _ends.clear()
        _ends.update(ends)
        _kind.clear()
        _kind.update(kind)
        _loops.clear()
        _loops.update(loops)
        _discarded[:] = discarded


@contextmanager
def building():
    """Inside an assembly build: records are trusted (the build reset them),
    face builders skip their mesh constraints (and the synchronizes they
    need), and construction points wait for one batch removal."""
    global in_build
    old, in_build = in_build, True
    try:
        yield
    finally:
        in_build = old


def _record(tag: int, start: int, end: int, kind: str) -> int:
    _ends[tag] = (start, end)
    _kind[tag] = kind
    return tag


def line(start: int, end: int) -> int:
    return _record(gmsh.model.occ.addLine(start, end), start, end, "Line")


def circle_arc(start: int, centre: int, end: int) -> int:
    return _record(gmsh.model.occ.addCircleArc(start, centre, end), start, end, "Circle")


def spline(points: list[int]) -> int:
    return _record(gmsh.model.occ.addSpline(points), points[0], points[-1], "BSpline")


def bspline(points: list[int], **kw) -> int:
    return _record(gmsh.model.occ.addBSpline(points, **kw), points[0], points[-1], "BSpline")


def conic_arc(start: int, center: int, end: int, center_xyz,
                  stretch=None) -> int:
    """Circular arc about *center*, or its image under *stretch*.

    *stretch* ``(b, s)`` scales the plane by ``s`` along the unit vector
    ``b`` about the face centre; *center_xyz* is the (stretched) arc
    centre.  The stretched arc is the circle arc's exact rational quadratic
    B-spline with stretched control points (NURBS are affine invariant), so
    it is the exact ellipse arc and reuses the end-point tags.  OCC's
    ``addEllipseArc`` cannot be used: it rejects arcs whose end points are
    symmetric about the major axis.
    """
    if stretch is None or stretch[1] == 1.0:
        return circle_arc(start, center, end)
    b, s = np.asarray(stretch[0], dtype=float), float(stretch[1])

    def unstretch(p):
        return p - (1.0 - 1.0 / s) * b * float((p - c) @ b)

    c = np.asarray(center_xyz, dtype=float)
    def coords(t):   # OCC pads boxes by its tolerance; the centre is exact
        bb = np.asarray(gmsh.model.occ.getBoundingBox(0, t))
        return 0.5 * (bb[:3] + bb[3:])

    p0, p2 = coords(start), coords(end)
    u0, u2 = unstretch(p0) - c, unstretch(p2) - c
    cos_d = float(u0 @ u2) / float(np.linalg.norm(u0) * np.linalg.norm(u2))
    m = c + (u0 + u2) / (1.0 + cos_d)                 # tangent intersection
    m = m + (s - 1.0) * b * float((m - c) @ b)        # stretch it back
    mid = gmsh.model.occ.addPoint(*m)
    tag = bspline([start, mid, end], degree=2,
                         weights=[1.0, math.sqrt((1.0 + cos_d) / 2.0), 1.0],
                         knots=[0.0, 1.0], multiplicities=[3, 3])
    discard(mid)
    return tag


def curve_loop(curves: list[int]) -> int:
    """``occ.addCurveLoop``, its curves recorded for :func:`plate`."""
    tag = gmsh.model.occ.addCurveLoop(curves)
    _loops[tag] = list(curves)
    return tag


# Plate filling (``occ.addSurfaceFilling``): ``tol3d`` as a fraction of the
# face's extent, the largest side of its boundary's bounding box.  gmsh's
# default is an absolute 1e-4 (model units), which made junction meshes
# depend on the network's size (task 0128; task 0139).
#: wall plates, fitted to points on the wall (``BlockLayout._wall_surface``)
WALL_TOL = 1e-6
#: every other plate: the junction's interior faces, the side faces of a
#: slab between two faces
PLATE_TOL = 1e-3
#: a plate OCC refuses at ``PLATE_TOL`` is retried at these: the plate is
#: chaotic at rounding level (task 0141)
PLATE_RETRY_TOLS = (WALL_TOL,)
#: ``tol2d`` of every plate, also × the extent: documented as parametric,
#: it acts as a length (gmsh 4.12.1; docs/integrations/gmsh.md, task 0139)
PLATE_TOL2D = 1e-4


@contextmanager
def quiet():
    """gmsh's own messages off: an attempt hexmesh retries isn't the
    user's error."""
    was = gmsh.option.getNumber("General.Verbosity")
    gmsh.option.setNumber("General.Verbosity", 0)
    try:
        yield
    finally:
        gmsh.option.setNumber("General.Verbosity", was)


def plate(loop: int, points=None) -> int:
    """OCC's plate filling of *loop* at ``tol3d`` = ``PLATE_TOL`` × the
    face's extent, then at ``PLATE_RETRY_TOLS`` if OCC refuses it.  The
    extent is that of *points* (on the boundary), else of the corners of a
    loop made by :func:`curve_loop`."""
    if points is None:
        points = [coords(q) for c in _loops[loop] for q in endpoints(c)]
    scale = float(max(np.ptp(np.asarray(points, dtype=float), axis=0)))
    tols = (PLATE_TOL, *PLATE_RETRY_TOLS)
    for i, tol in enumerate(tols):
        last = i + 1 == len(tols)
        try:
            with nullcontext() if last else quiet():
                return gmsh.model.occ.addSurfaceFilling(loop, tol3d=tol * scale,
                                                        tol2d=PLATE_TOL2D * scale)
        except Exception:
            if last:
                raise
    raise AssertionError("unreachable")


def discard(point: int) -> None:
    """Remove construction *point* (an arc centre, a control point).

    Each ``occ.remove`` costs time in proportion to the model, so inside
    :func:`building` the point stays until ``Assembly.fill`` removes every
    unattached point in one call.  OCC does not reuse a removed tag, so the
    tags of later entities are the same either way.
    """
    if in_build:
        _discarded.append(point)
    else:
        gmsh.model.occ.remove([(0, point)])


def remove_discarded() -> None:
    """Remove the points :func:`discard` kept, in one call."""
    if _discarded:
        gmsh.model.occ.remove([(0, p) for p in _discarded])
        _discarded.clear()


def _synchronized() -> None:
    global fallbacks
    fallbacks += 1
    gmsh.model.occ.synchronize()


def endpoints(curve: int) -> tuple[int, int]:
    """(start, end) point tags of *curve* in its parametric direction."""
    curve = abs(curve)
    if in_build and curve in _ends:
        return _ends[curve]
    _synchronized()
    return _model_endpoints(curve)


def kind(curve: int) -> str:
    curve = abs(curve)
    if in_build and curve in _kind:
        return _kind[curve]
    _synchronized()
    return gmsh.model.getType(1, curve)


def coords(point: int) -> np.ndarray:
    """Exact coordinates of *point*, before or after a synchronize."""
    bb = np.asarray(gmsh.model.occ.getBoundingBox(0, point))
    return 0.5 * (bb[:3] + bb[3:])


def _model_endpoints(curve: int) -> tuple[int, int]:
    """Start and end of *curve* read from the synchronized model.

    With the OCC kernel ``getBoundary`` lists a curve's two end points in
    ascending tag order, not start → end, so the start is the end point at
    the curve's lower parameter bound.
    """
    pts = [t for _, t in gmsh.model.getBoundary([(1, curve)], oriented=False)]
    if len(pts) != 2:
        raise InternalError(f"curve {curve} has {len(pts)} end points")
    lo = gmsh.model.getParametrizationBounds(1, curve)[0][0]
    x0 = np.asarray(gmsh.model.getValue(1, curve, [lo]))
    d = [np.linalg.norm(np.asarray(gmsh.model.getValue(0, p, [])) - x0) for p in pts]
    return (pts[0], pts[1]) if d[0] <= d[1] else (pts[1], pts[0])
