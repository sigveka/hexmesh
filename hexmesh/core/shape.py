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
Shape variants for cross-section geometry.

A Shape carries the *geometric* parameters of a cross-section boundary and
the *mesh* parameters that must be consistent across the entire layer stack.

CircleShape
    Circular boundary.  One angular division count (n_arc) shared by all
    quadrant arcs.

RectShape
    Rectangular boundary with independent width (n_width) and height (n_height)
    division counts.  The special case half_w == half_h,
    n_width == n_height reduces to a square.

The union type Shape is used wherever a cross-section builder accepts either.

Outline protocol (decision 0026)
--------------------------------
Every layer of a stack has an outline, and every outline answers the same
questions, so the ring builder and the checks never ask which shape it is
(a contour shape would be one more class):

``corner(k)``            corner *k* (NE, NW, SW, SE) of the shape's own
                         O-H face, in-plane ``(u, v)`` before ``rot``;
``ring_corner(d)``       the corner a ring's corner line ends on, coming
                         from an inner corner in direction *d* (radians):
                         a circle meets it radially, a rectangle at its
                         corner in that quadrant;
``corners_from(ds)``     ``ring_corner`` for each direction: a ring's
                         outer corners (a ``BlendShape`` station has its
                         own, blended);
``side(p0, p1, s)``      point(s) at fraction *s* along the side between
                         two of its corners (an arc about the centre, or a
                         line);
``side_curve``           ``"arc"``, ``"line"`` or ``"spline"`` (a
                         ``BlendShape`` station, through ``side_samples``):
                         what the face builders draw between two corners;
``side_count(k, n)``     divisions of side *k* when there are *n* corners;
``extent(a)``            support function: distance from the centre to the
                         supporting line in direction *a* (a float, or an
                         array for an array of angles);
``max_extent``           the largest distance from the centre;
``distance(u, v)``       distance-like deviation of points from the
                         outline (0 on it);
``grown(dR)``            the outline offset outward by *dR* (a rectangle
                         keeps sharp corners);
``scaled(f)``            all lengths times *f*;
``lerp(other, u)``       the outline *u* of the way to *other* (same
                         class);
``counts``               divisions per side ``(width, height)``;
``period(n)``            smallest roll (radians) mapping it onto itself
                         with *n* corners;
``to_dict()``            JSON form, read back by ``shape_from_dict``.

The shape protocol (task 0083)
------------------------------
``Shape`` is what callers outside the outline and section code ask of any
shape, so they never ask which class it is.  All three shapes implement it.
Circles and rectangles also have the ring and offset methods above
(``ring_corner``, ``side``, ``distance``, ``grown``, ``scaled``, ``lerp``,
``to_dict``); a ``BlendShape`` station is built from them and has none.

``is_round``             a circle: what a fitting checks when its rule is
                         "round pipes only" (the rule stays the fitting's);
``is_station``           a ``Transition``'s blended station, not an
                         outline a spec can be given;
``hydraulic_diameter``   4A / P of the area inside it;
``angular_counts``       the ``PipeSpec`` density parameters it sets, by
                         name (``{"n_arc": …}`` or ``{"n_width": …,
                         "n_height": …}``);
``label``                a short description for messages (``"circle"``,
                         ``"2:1 rectangle"``);
plus ``side_curve``, ``max_extent``, ``counts``, ``corner``,
``corners_from``, ``side_count``, ``extent`` and ``period`` above.  A
round shape's radius is its ``max_extent``.
"""

from __future__ import annotations
import inspect
import functools
import math
from collections.abc import Sequence
from dataclasses import KW_ONLY, dataclass
from typing import Protocol, runtime_checkable

import numpy as np

from ..errors import InternalError, SpecError, required
from .params import param
from ..types import JSONObject


@runtime_checkable
class Shape(Protocol):
    """What every cross-section outline provides: ``CircleShape``,
    ``RectShape`` and ``BlendShape``.  See the module docstring, "The
    shape protocol"."""

    side_curve: str

    @property
    def max_extent(self) -> float: ...
    @property
    def counts(self) -> tuple[int, int]: ...
    @property
    def is_round(self) -> bool: ...
    @property
    def is_station(self) -> bool: ...
    @property
    def hydraulic_diameter(self) -> float: ...
    @property
    def angular_counts(self) -> dict[str, int]: ...
    @property
    def label(self) -> str: ...

    def corner(self, k: int) -> np.ndarray: ...
    def corners_from(self, directions) -> list[np.ndarray]: ...
    def side_count(self, k: int, n_corners: int) -> int: ...
    def extent(self, angle): ...
    def period(self, n_corners: int) -> float: ...


@dataclass(frozen=True)
class CircleShape:
    """Circular cross-section specification.

    Parameters
    ----------
    radius : float
        Outer radius of the circle.
    n_arc : int
        Number of mesh divisions per quadrant arc.  Must be identical for
        every layer in the same pipe stack (conformality requirement).
    arcs : sequence of 4 int, optional
        Divisions of each quadrant arc, corner *k* → *k* + 1 (NE→NW
        first), instead of *n_arc* (decision 0041, task 0147).  Saved as a
        list.  Four equal counts are the same circle as ``n_arc``.  The
        O-H and H layouts mesh opposite arcs equal only, ``(a, b, a, b)``,
        which is what meets a rectangle with ``n_width = a``,
        ``n_height = b``; ``PipeSpec`` rejects other patterns.
    """

    radius: float = param("length", "radius of the circle", exclusiveMinimum=0)
    _: KW_ONLY
    n_arc:   int | None = param("cells", "divisions per quadrant arc, shared by every layer; "
                               "leave out when arcs is given", default=None, minimum=1)
    arcs:   tuple[int, ...] | None = param(
        "cells", "divisions of each quadrant arc, NE→NW first, instead of n_arc", default=None)

    def __post_init__(self) -> None:
        if self.radius <= 0:
            raise SpecError(f"radius must be positive, got {self.radius}",
                            code="size_not_positive", where={"field": "radius"}, value=self.radius,
                            limit={"min_exclusive": 0})
        if self.arcs is not None:
            self._set_arcs()
            return
        if self.n_arc is None:
            raise SpecError("a CircleShape needs n_arc (one count per quadrant arc) or arcs",
                            code="n_arc_missing", where={"field": "n_arc"},
                            hint="give n_arc=, e.g. CircleShape(0.05, n_arc=8)")
        if self.n_arc < 1:
            raise SpecError(f"n_arc must be >= 1, got {self.n_arc}",
                            code="count_below_minimum", where={"field": "n_arc"}, value=self.n_arc,
                            limit={"min": 1})

    def __repr__(self) -> str:          # as before task 0147 when there are no arcs
        if self.arcs is None:
            return f"CircleShape(radius={self.radius!r}, n_arc={self.n_arc!r})"
        return f"CircleShape(radius={self.radius!r}, arcs={self.arcs!r})"

    def _set_arcs(self) -> None:
        if self.n_arc is not None:
            raise SpecError("give a CircleShape n_arc or arcs, not both",
                            code="arcs_with_n_arc", where={"field": "arcs"}, value=self.n_arc,
                            hint="leave out n_arc: arcs carries every arc's count")
        arcs = tuple(required(self.arcs, "CircleShape.arcs (_set_arcs runs when given)"))
        if len(arcs) != 4 or not all(isinstance(n, int) and not isinstance(n, bool)
                                     for n in arcs):
            raise SpecError(f"arcs must be four whole counts, one per quadrant arc, got "
                            f"{list(arcs)}", code="arcs_invalid", where={"field": "arcs"},
                            value=list(arcs), limit={"length": 4})
        if min(arcs) < 1:
            raise SpecError(f"every arc count must be >= 1, got {list(arcs)}",
                            code="count_below_minimum", where={"field": "arcs"},
                            value=list(arcs), limit={"min": 1})
        if len(set(arcs)) == 1:         # uniform: the same circle as n_arc
            object.__setattr__(self, "n_arc", arcs[0])
            object.__setattr__(self, "arcs", None)
        else:
            object.__setattr__(self, "arcs", arcs)

    @property
    def side_counts(self) -> tuple[int, int, int, int]:
        """Divisions of each quadrant arc, corner *k* → *k* + 1."""
        if self.arcs is not None:
            a = self.arcs
            return a[0], a[1], a[2], a[3]
        n = required(self.n_arc, "CircleShape.n_arc (arcs or n_arc, after __post_init__)")
        return n, n, n, n

    @property
    def max_extent(self) -> float:
        """Maximum radial extent from centre (radius)."""
        return self.radius

    # -- shape protocol (task 0083) ---------------------------------------

    is_round = True
    is_station = False
    label = "circle"

    @property
    def hydraulic_diameter(self) -> float:
        return 2.0 * self.radius

    @property
    def angular_counts(self) -> dict[str, int]:
        if self.arcs is not None:       # opposite arcs equal, or PipeSpec rejects it
            return {"n_width": self.arcs[0], "n_height": self.arcs[1]}
        return {"n_arc": required(self.n_arc, "CircleShape.n_arc (arcs or n_arc)")}

    # -- outline protocol (decision 0026) ---------------------------------

    side_curve = "arc"

    @property
    def counts(self) -> tuple[int, int]:
        c = self.side_counts
        return (c[0], c[1])

    def corner(self, k: int) -> np.ndarray:
        a = math.pi / 4 + math.pi / 2 * k
        return self.radius * np.array([math.cos(a), math.sin(a)])

    def ring_corner(self, d: float) -> np.ndarray:
        return self.radius * np.array([math.cos(d), math.sin(d)])

    def corners_from(self, directions) -> list[np.ndarray]:
        return [self.ring_corner(d) for d in directions]

    def side(self, p0, p1, s) -> np.ndarray:
        s = np.asarray(s, dtype=float)
        a0 = math.atan2(p0[1], p0[0])
        a1 = a0 + (math.atan2(p1[1], p1[0]) - a0) % (2 * math.pi)   # counter-clockwise
        a = a0 + (a1 - a0) * s
        return self.radius * np.stack([np.cos(a), np.sin(a)], axis=-1)

    def side_count(self, k: int, n_corners: int) -> int:
        m = n_corners // 4
        return self.side_counts[k // m] // m

    def extent(self, angle):
        return self.radius if np.ndim(angle) == 0 else np.full(np.shape(angle), self.radius)

    def period(self, n_corners: int) -> float:
        # π/2 for every n_outer: a partition doesn't change the mesh
        # (decision 0010 as amended by decision 0005); π with unequal arcs
        return math.pi / 2 if self.arcs is None else math.pi

    def distance(self, u, v):
        return np.abs(np.hypot(u, v) - self.radius)

    def resized(self, radius: float) -> "CircleShape":
        """This circle's counts at *radius*."""
        return CircleShape(radius=radius, n_arc=self.n_arc, arcs=self.arcs)

    def grown(self, dR: float) -> "CircleShape":
        return self.resized(self.radius + dR)

    def scaled(self, f: float) -> "CircleShape":
        return self.resized(self.radius * f)

    def lerp(self, other: "CircleShape", u: float) -> "CircleShape":
        return self.resized(self.radius + (other.radius - self.radius) * u)

    def to_dict(self) -> JSONObject:
        if self.arcs is not None:
            return {"type": "circle", "radius": self.radius, "arcs": list(self.arcs)}
        return {"type": "circle", "radius": self.radius, "n_arc": self.n_arc}


@dataclass(frozen=True)
class RectShape:
    """Rectangular cross-section specification.

    Parameters
    ----------
    half_w : float
        Half-width  (first  in-plane axis: X for XY/XZ planes, Y for YZ).
    half_h : float
        Half-height (second in-plane axis: Y for XY, Z for XZ/YZ planes).
    n_width : int
        Mesh divisions along each width  edge.  Shared across all layers.
    n_height : int
        Mesh divisions along each height edge.  Shared across all layers.
    """

    half_w: float = param("length", "half-width, along the first in-plane axis",
                          exclusiveMinimum=0)
    half_h: float = param("length", "half-height, along the second in-plane axis",
                          exclusiveMinimum=0)
    _: KW_ONLY
    n_width: int = param("cells", "divisions along each width edge, shared by every layer",
                        minimum=1)
    n_height: int = param("cells", "divisions along each height edge, shared by every layer",
                        minimum=1)

    def __post_init__(self) -> None:
        if self.half_w <= 0:
            raise SpecError(f"half_w must be positive, got {self.half_w}",
                            code="size_not_positive", where={"field": "half_w"}, value=self.half_w,
                            limit={"min_exclusive": 0})
        if self.half_h <= 0:
            raise SpecError(f"half_h must be positive, got {self.half_h}",
                            code="size_not_positive", where={"field": "half_h"}, value=self.half_h,
                            limit={"min_exclusive": 0})
        if self.n_width < 1:
            raise SpecError(f"n_width must be >= 1, got {self.n_width}",
                            code="count_below_minimum", where={"field": "n_width"},
                            value=self.n_width, limit={"min": 1})
        if self.n_height < 1:
            raise SpecError(f"n_height must be >= 1, got {self.n_height}",
                            code="count_below_minimum", where={"field": "n_height"},
                            value=self.n_height, limit={"min": 1})

    @property
    def max_extent(self) -> float:
        """Maximum radial extent from centre (corner diagonal)."""
        return math.sqrt(self.half_w**2 + self.half_h**2)

    @property
    def is_square(self) -> bool:
        """True when half_w == half_h and n_width == n_height."""
        return self.half_w == self.half_h and self.n_width == self.n_height

    # -- shape protocol (task 0083) ---------------------------------------

    is_round = False
    is_station = False

    @property
    def hydraulic_diameter(self) -> float:
        return 4 * self.half_w * self.half_h / (self.half_w + self.half_h)

    @property
    def angular_counts(self) -> dict[str, int]:
        return {"n_width": self.n_width, "n_height": self.n_height}

    @property
    def label(self) -> str:
        w, h = self.half_w, self.half_h
        return f"{max(w, h) / min(w, h):.3g}:1 rectangle"

    # -- outline protocol (decision 0026) ---------------------------------

    side_curve = "line"

    @property
    def counts(self) -> tuple[int, int]:
        return (self.n_width, self.n_height)

    def corner(self, k: int) -> np.ndarray:
        su, sv = ((1, 1), (-1, 1), (-1, -1), (1, -1))[k % 4]
        return np.array([su * self.half_w, sv * self.half_h])

    def ring_corner(self, d: float) -> np.ndarray:
        return np.array([math.copysign(self.half_w, math.cos(d)),
                         math.copysign(self.half_h, math.sin(d))])

    def corners_from(self, directions) -> list[np.ndarray]:
        return [self.ring_corner(d) for d in directions]

    def side(self, p0, p1, s) -> np.ndarray:
        s = np.asarray(s, dtype=float)[..., None]
        return np.asarray(p0) + (np.asarray(p1) - np.asarray(p0)) * s

    def side_count(self, k: int, n_corners: int) -> int:
        m = n_corners // 4          # curve k is a piece of side k // m (task 0088)
        return (self.n_width if (k // m) % 2 == 0 else self.n_height) // m

    def extent(self, angle):
        return self.half_w * np.abs(np.cos(angle)) + self.half_h * np.abs(np.sin(angle))

    def period(self, n_corners: int) -> float:
        return math.pi / 2 if self.is_square else math.pi

    def distance(self, u, v):
        return np.abs(np.maximum(np.abs(u) - self.half_w, np.abs(v) - self.half_h))

    def grown(self, dR: float) -> "RectShape":
        return RectShape(self.half_w + dR, self.half_h + dR, n_width=self.n_width, n_height=self.n_height)

    def scaled(self, f: float) -> "RectShape":
        return RectShape(self.half_w * f, self.half_h * f, n_width=self.n_width, n_height=self.n_height)

    def lerp(self, other: "RectShape", u: float) -> "RectShape":
        return RectShape(self.half_w + (other.half_w - self.half_w) * u,
                         self.half_h + (other.half_h - self.half_h) * u,
                         n_width=self.n_width, n_height=self.n_height)

    def to_dict(self) -> JSONObject:
        return {"type": "rect", "half_w": self.half_w, "half_h": self.half_h,
                "n_width": self.n_width, "n_height": self.n_height}


#: ``to_dict()`` type tag → outline class.
SHAPES = {"circle": CircleShape, "rect": RectShape}


def ring_corners(inner_corners, outline) -> list[np.ndarray]:
    """Corners of a ring's outer boundary *outline*: where the corner lines
    from *inner_corners* (``(u, v)``, before ``rot``) end, each leaving its
    inner corner along the direction from the centre (decision 0026)."""
    return [outline.ring_corner(math.atan2(p[1], p[0])) for p in inner_corners]


def longest_radial(inner, inner_corners, outer, outer_corners, samples: int = 65) -> float:
    """Longest line between corresponding points of a ring's two
    boundaries, at equal fractions along each side: where the ring is
    thickest, so where a ``first_cell`` grading is solved (decision 0026,
    item 7)."""
    n = len(inner_corners)
    s = np.linspace(0.0, 1.0, samples)
    return max(float(np.linalg.norm(
        outer.side(outer_corners[k], outer_corners[(k + 1) % n], s)
        - inner.side(inner_corners[k], inner_corners[(k + 1) % n], s), axis=-1).max())
        for k in range(n))


def check_keys(d: object, where: str, *, allowed: list[str], required: Sequence[str] = (),
               strict: bool = True) -> None:
    """Raise ``SpecError`` (``spec_key_invalid``) for a key of the
    description *d* (at *where*) not in *allowed* (unless not *strict*), or
    a *required* one missing; the error names the key and the allowed ones."""
    if not isinstance(d, dict):
        raise SpecError(f"{where}: a JSON object expected, got {type(d).__name__}",
                        code="spec_key_invalid", where={"field": where}, value=d,
                        limit=list(allowed))
    for key in required:
        if key not in d:
            raise SpecError(f"{where}: {key!r} is missing (keys here: {', '.join(allowed)})",
                            code="spec_key_invalid", where={"field": f"{where}.{key}"},
                            value=key, limit=list(allowed), hint=f"add {key!r} to {where}")
    unknown = [k for k in d if k not in allowed] if strict else []
    if unknown:
        raise SpecError(f"{where}: unknown key {unknown[0]!r} (keys here: {', '.join(allowed)})",
                        code="spec_key_invalid", where={"field": f"{where}.{unknown[0]}"},
                        value=unknown[0], limit=list(allowed),
                        hint=f"remove {unknown[0]!r}, or correct its spelling")


def shape_from_dict(d: dict) -> Shape:
    """Read back ``Shape.to_dict()``."""
    check_keys(d, "shape", allowed=["type"], required=["type"], strict=False)
    d = dict(d)
    kind = d.pop("type")
    if kind not in SHAPES:
        raise SpecError(f"unknown shape type {kind!r}; known: {', '.join(SHAPES)}",
                        code="shape_type_unknown", value=kind, limit=sorted(SHAPES))
    params = [n for n in inspect.signature(SHAPES[kind]).parameters if n != "self"]
    check_keys(d, f"shape ({kind})", allowed=params)
    return SHAPES[kind](**d)

# ---------------------------------------------------------------------------
# Section layouts: what core needs to know of each (tasks 0083, 0084)
# ---------------------------------------------------------------------------
# A layout's geometry is ``hexmesh.sections``'.  ``core`` keeps only the
# numbers it needs when a spec is built, to size the core's wall cells
# (``PipeSpec.core(first_cell=)``); ``sections`` reads them from here, and
# tests check its geometry against them (design answer to task 0083's
# Question 1).

#: Per layout (``PipeSpec.core(layout=)``), the scalars of its wall span:
#: ``"oh"``, the inner-square ratio (the core ring runs from ``ratio·R``
#: to the circle); ``"h"``, none (its wall cells are each side's end cells).
LAYOUTS: dict[str, dict[str, float]] = {"oh": {"ratio": 0.6}, "h": {}}


def core_wall_span(radius: float, layout: str = "oh") -> float:
    """Largest radial span of a circular core's ring, inner arc to circle,
    for *layout* (``"oh"``: its 4-corner face).

    The inner arcs are centred on the opposite inner-square point
    ``(-ρ, 0)``, ``ρ = ratio·radius``, through the corner
    ``(ρ/√2, ρ/√2)``, so they bulge toward the centre and the ring is
    thickest at mid-arc: ``radius - (|(-ρ, 0) - corner| - ρ)``, 0.491 R
    for ``ratio = 0.6`` against 0.4 R at the corners.  The closed form
    stays here, not as a stored fraction, so resolved gradings keep their
    last bit (task 0084, Agent notes).
    """
    if layout != "oh":
        raise InternalError(f"layout {layout!r} has no core ring")
    rho = LAYOUTS["oh"]["ratio"] * radius
    return radius - (math.hypot(rho + rho / math.sqrt(2), rho / math.sqrt(2)) - rho)


# ---------------------------------------------------------------------------
# Outlines: each shape's outer curves as pure 2-D curves (task 0029)
# ---------------------------------------------------------------------------
# In-plane (u, v) coordinates, u along ``frame.right``, v along ``up``,
# before ``rot``.  Curve k runs from corner k to k + 1 (NE, NW, SW, SE), and
# *s* in [0, 1] is the fraction of its arc length.  The face builders
# (``sections.oh_gmsh``) use the same formulas: a transition's stations
# blend these, and its end stations are those builders' faces.  The inner
# curves are the layout's (``sections.oh.outline``).

def _circle_outline(shape: CircleShape, k: int, s):
    s = np.asarray(s, dtype=float)
    r = shape.radius
    a = math.pi / 4 + math.pi / 2 * (k + s)
    return np.stack([r * np.cos(a), r * np.sin(a)], axis=-1)


def _rect_outline(shape: RectShape, k: int, s):
    s = np.asarray(s, dtype=float)[..., None]
    hw, hh = shape.half_w, shape.half_h
    corners = np.array([[hw, hh], [-hw, hh], [-hw, -hh], [hw, -hh]])
    return corners[k % 4] + (corners[(k + 1) % 4] - corners[k % 4]) * s


def outline(shape, k: int, s) -> np.ndarray:
    """Point(s) at arc-length fraction *s* along outer curve *k* of
    *shape*, in unrotated in-plane coordinates."""
    if isinstance(shape, CircleShape):
        return _circle_outline(shape, k, s)
    if isinstance(shape, RectShape):
        return _rect_outline(shape, k, s)
    raise InternalError(f"no outline for {type(shape).__name__}")


def as_outline(shape: Shape, what: str) -> CircleShape | RectShape:
    """*shape* as a layer outline, a :class:`CircleShape` or
    :class:`RectShape`, as the caller's invariant says (a ``BlendShape`` is
    only ever a station's): an :class:`InternalError` naming *what* if it
    isn't.  What only outlines have (``grown``, ``to_dict``) is read through
    it (task 0211)."""
    if not isinstance(shape, (CircleShape, RectShape)):
        raise InternalError(f"{what}: expected a CircleShape or RectShape, "
                            f"got {type(shape).__name__}")
    return shape


def as_circle(shape: Shape, what: str) -> CircleShape:
    """*shape* as the :class:`CircleShape` the caller's invariant says it
    is (a pipe tee's main, after ``circle_radius`` checked it): an
    :class:`InternalError` naming *what* if it isn't (task 0211)."""
    if not isinstance(shape, CircleShape):
        raise InternalError(f"{what}: expected a CircleShape, got {type(shape).__name__}")
    return shape


def as_rect(shape: Shape, what: str) -> RectShape:
    """*shape* as the :class:`RectShape` the caller's invariant says it is
    (an H core, decision 0036; a duct's main): an :class:`InternalError`
    naming *what* if it isn't.  The typed form of that invariant (task
    0211)."""
    if not isinstance(shape, RectShape):
        raise InternalError(f"{what}: expected a RectShape, got {type(shape).__name__}")
    return shape


@dataclass(frozen=True)
class BlendShape:
    """Station shape of a ``Transition`` (task 0029): the fraction *u* of
    the way from *inlet* to *outlet* (circle or rectangle, equal counts per
    side).  Every point is the linear blend of the two outlines' points at
    the same arc-length fraction (a "node blend").  A superellipse
    |x/a|^p + |y/b|^p = 1 with interpolated a, b, p was measured against it
    and gave the same min SICN and lower scaled Jacobians (task 0029).

    A shell's station (task 0046) also carries the corners its ring has at
    each end (*corners_in*, *corners_out*, ``PipeSpec.corners()``): its
    sides blend the end rings' sides between those corners, so the corner
    lines of every station blend too and the layers stay nested.  A core
    station has none and blends the outer curves (``outline``; its inner
    ones are the layout's, ``sections.oh.outline``).
    """

    inlet:  CircleShape | RectShape
    outlet: CircleShape | RectShape
    u:      float
    corners_in:  tuple | None = None
    corners_out: tuple | None = None

    side_curve = "spline"

    @property
    def n_width(self) -> int:
        return self.inlet.counts[0]

    @property
    def n_height(self) -> int:
        return self.inlet.counts[1]

    @property
    def max_extent(self) -> float:
        return max(self.inlet.max_extent, self.outlet.max_extent)

    @property
    def is_square(self) -> bool:
        def sq(s):
            return isinstance(s, CircleShape) or s.half_w == s.half_h
        return sq(self.inlet) and sq(self.outlet) and self.n_width == self.n_height

    # -- shape protocol (task 0083) ---------------------------------------

    is_round = False
    is_station = True
    label = "blended station"

    @property
    def hydraulic_diameter(self) -> float:
        """4A / P of the sampled outline (``boundary``)."""
        p = self.boundary
        q = np.roll(p, -1, axis=0)
        area = 0.5 * abs(float(np.sum(p[:, 0] * q[:, 1] - q[:, 0] * p[:, 1])))
        return 4 * area / float(np.sum(np.linalg.norm(q - p, axis=1)))

    @property
    def angular_counts(self) -> dict[str, int]:
        return {"n_width": self.n_width, "n_height": self.n_height}

    # -- outline protocol, as far as a station needs it -------------------

    @property
    def counts(self) -> tuple[int, int]:
        return (self.n_width, self.n_height)

    def period(self, n_corners: int) -> float:
        return math.pi / 2 if self.is_square else math.pi

    def outline(self, k: int, s) -> np.ndarray:
        a = outline(self.inlet, k, s)
        b = outline(self.outlet, k, s)
        return (1.0 - self.u) * a + self.u * b

    def side_samples(self, k: int, s) -> np.ndarray:
        """Point(s) at fraction *s* along outer side *k* (corner k → k+1)."""
        if self.corners_in is None:
            return self.outline(k, s)
        ci = self.corners_in
        co = required(self.corners_out, "BlendShape.corners_out (given with corners_in)")
        j = (k + 1) % len(ci)
        a = self.inlet.side(np.asarray(ci[k]), np.asarray(ci[j]), s)
        b = self.outlet.side(np.asarray(co[k]), np.asarray(co[j]), s)
        return (1.0 - self.u) * a + self.u * b

    def corner(self, k: int) -> np.ndarray:
        return self.side_samples(k, 0.0)

    def side_count(self, k: int, n_corners: int) -> int:
        m = n_corners // 4          # curve k is a piece of side k // m (task 0088)
        return (self.n_width if (k // m) % 2 == 0 else self.n_height) // m

    def corners_from(self, directions) -> list[np.ndarray]:
        """The blended corners; a station's corner lines join the blended
        corners of its two boundaries, whatever the directions."""
        return [self.corner(k) for k in range(len(directions))]

    @functools.cached_property
    def boundary(self) -> np.ndarray:
        """Points along the whole outline, side 0 first (256 per side: an
        arc of 150° and radius R is then under-read by about 1e-5·R)."""
        s = np.linspace(0.0, 1.0, 256, endpoint=False)
        return np.vstack([self.side_samples(k, s) for k in range(4)])

    def extent(self, angle):
        """Support function of the sampled outline (exact at the samples)."""
        d = np.stack([np.cos(angle), np.sin(angle)])
        return (self.boundary @ d).max(axis=0)
