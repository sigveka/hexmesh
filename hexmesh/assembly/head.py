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
Vessel heads: ``Head`` closes a pipe (decision 0087, task 0273; the
template is task 0270's prototype, measured in RESEARCH §14.4).
Importable but not promised for 1.0 (``docs/STABILITY.md``).

A head is a fitting with one port and no outlet.  ``asm.add(outlet,
Head(…))`` closes an outlet; ``asm.prepend(Head(…))`` closes the inlet.
A drum is head, straight, head; a sphere is two hemispherical heads on
the start interface, one added and one prepended.

**The blocks, per layer** (RESEARCH §14.1), half a cubed sphere on the
port's O-H face:

- the *inner block* (the core's material) on the port's core patch: its
  sides are the core's arcs swept straight up the axis, its top flat;
- four *side blocks* on the port's ring patches, out to the wall;
- the *cap block*, from the inner block's top to the wall;
- each shell, one block per ring patch and a cap, between one level's
  wall and the next.

**The wall corners** are a cubed sphere's: the inner block's top corners
of the hemisphere (a cube's half-height, 0.424 R, over the core's
corners), seen from the port's centre, mapped onto the profile by
elevation (``Meridian.point``).  **The inner block's height** is then
fitted to the profile: each straight radial line leaves its top corner
at a cube's angle, atan(1/√2), so the corner's cells keep 1/√3 (task
0270's "fit").  Its height count is ``ceil(n_arc / 2)`` at 0.424 R,
in proportion to its height, at least 2 (decision 0087's notes).

**Layers** (decision 0087 point 4): every layer of the port's stack is
a shell of constant thickness; its outer surface is the profile offset
by the layers' thickness along its normal.  **Exact walls** (decisions
0015, 0029): ``Assembly.mesh()`` projects every wall and interface node
onto its offset surface (``HeadWall``), the nearest point found in
closed form (circle arcs; the ellipse by Newton's method).
"""

from __future__ import annotations

import math
from dataclasses import KW_ONLY, dataclass, replace
from typing import ClassVar

import numpy as np

from ..core.params import param
from ..errors import InternalError
from ..core.spec import PipeSpec
from ..sections import oh
from . import limits
from .blocks import BlockLayout, Line, Spline, bind_face, face_vertices
from .equipment import HEADS
from .errors import AssemblyError
from .interface import Frame
from .sweep import FillResult

#: the inner block's height on a hemisphere, over R: a cube's (0.6 / √2)
CUBE_HEIGHT = oh.OH_RATIO / math.sqrt(2.0)
#: the radial line's elevation at the inner block's top corner in a cube
#: (atan(1/√2), 35.26°): there the corner's three cells all reach 1/√3
RADIAL_ELEVATION = math.atan(1.0 / math.sqrt(2.0))
#: the fewest cells up the inner block (decision 0087's second note)
MIN_HEIGHT_CELLS = 2
#: the lowest fitted inner block, over R: below it the block's cells are
#: flat, which the corner scaled Jacobian doesn't see (task 0273).  The
#: ASME flanged-and-dished head (crown D, knuckle 0.06 D) fits at 0.064;
#: crown D, knuckle 0.03 D at 0.058; crown 1.5 D, knuckle 0.03 D doesn't.
#: Not in ``limits`` while Head is outside the promise (decision 0087)
MIN_INNER_HEIGHT = 0.05
#: interior points along a curved block edge
_EDGE_SAMPLES = 9


# ---------------------------------------------------------------------------
# The profile's meridian (ρ, z): z along the port's normal, ρ from its axis
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Meridian:
    """A head's meridian over a port of radius *R*, as ``Drum``'s heads
    (``equipment.py``): ``hemispherical`` (depth R), ``ellipsoidal_2_1``
    (semi-axes R and R / 2) or ``torispherical`` (a crown sphere of
    radius *crown* joined tangentially to a knuckle torus of radius
    *knuckle*, lengths)."""

    kind: str
    R: float
    crown: float | None = None
    knuckle: float | None = None

    # -- the torispherical head's two arcs --------------------------------

    @property
    def _arcs(self) -> tuple[np.ndarray, float, np.ndarray, float]:
        """(crown centre, crown radius, knuckle centre, knuckle radius)."""
        R, L, r = self.R, float(self.crown or 0.0), float(self.knuckle or 0.0)
        z0 = -math.sqrt((L - r) ** 2 - (R - r) ** 2)
        return np.array([0.0, z0]), L, np.array([R - r, 0.0]), r

    @property
    def depth(self) -> float:
        if self.kind == "hemispherical":
            return self.R
        if self.kind == "ellipsoidal_2_1":
            return 0.5 * self.R
        cc, L, _, _ = self._arcs
        return float(cc[1] + L)

    def nearest(self, rho: np.ndarray, z: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """The meridian's nearest point to each (ρ, z), and its outward unit
        normal there: (n, 2) each, in closed form."""
        q = np.column_stack([np.asarray(rho, float), np.asarray(z, float)])
        if self.kind == "hemispherical":
            N = q / np.maximum(np.linalg.norm(q, axis=1), 1e-300)[:, None]
            return self.R * N, N
        if self.kind == "ellipsoidal_2_1":
            return self._nearest_ellipse(q)
        cc, L, kc, r = self._arcs
        d = kc - cc
        crown = np.arctan2(q[:, 1] - cc[1], q[:, 0] - cc[0]) >= math.atan2(d[1], d[0])
        c = np.where(crown[:, None], cc, kc)
        rad = np.where(crown, L, r)[:, None]
        N = (q - c) / np.maximum(np.linalg.norm(q - c, axis=1), 1e-300)[:, None]
        return c + rad * N, N

    def _nearest_ellipse(self, q: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        a, b = self.R, 0.5 * self.R
        x, y = q[:, 0], q[:, 1]
        t = np.arctan2(a * y, b * x)
        for _ in range(40):
            s, c = np.sin(t), np.cos(t)
            f = (a * a - b * b) * s * c - a * x * s + b * y * c
            df = (a * a - b * b) * (c * c - s * s) - a * x * c - b * y * s
            step = f / np.where(np.abs(df) > 1e-300, df, 1e-300)
            t = t - np.clip(step, -0.5, 0.5)
            if np.all(np.abs(step) < 1e-15):
                break
        P = np.column_stack([a * np.cos(t), b * np.sin(t)])
        N = np.column_stack([b * np.cos(t), a * np.sin(t)])
        return P, N / np.linalg.norm(N, axis=1)[:, None]

    def height(self, rho: np.ndarray) -> np.ndarray:
        """z of the meridian at radius *rho* (0 ≤ ρ ≤ R)."""
        R = self.R
        rho = np.clip(np.abs(np.asarray(rho, float)), 0.0, R)
        if self.kind == "hemispherical":
            return np.sqrt(np.maximum(R * R - rho * rho, 0.0))
        if self.kind == "ellipsoidal_2_1":
            return 0.5 * np.sqrt(np.maximum(R * R - rho * rho, 0.0))
        cc, L, kc, r = self._arcs
        limit = kc[0] * L / (L - r)                       # the arcs' tangent point
        crown = cc[1] + np.sqrt(np.maximum(L * L - rho * rho, 0.0))
        knuckle = np.sqrt(np.maximum(r * r - (rho - kc[0]) ** 2, 0.0))
        return np.where(rho <= limit, crown, knuckle)

    def on_ray(self, psi: np.ndarray) -> np.ndarray:
        """(n, 2): the meridian's points on the rays from the port's centre
        at angles *psi* above the port plane (a head is star-shaped about
        it), by bisection."""
        psi = np.asarray(psi, float)
        c, s = np.cos(psi), np.sin(psi)
        lo = np.zeros_like(psi)
        hi = np.full_like(psi, 2.0 * max(self.R, self.depth))
        for _ in range(64):
            t = 0.5 * (lo + hi)
            inside = (t * s < self.height(t * c)) & (t * c <= self.R)
            lo, hi = np.where(inside, t, lo), np.where(inside, hi, t)
        t = 0.5 * (lo + hi)
        return np.column_stack([t * c, t * s])

    def point(self, e: np.ndarray) -> np.ndarray:
        """The meridian's point for elevation *e* on the hemisphere: on the
        ray at ``atan((depth / R) tan e)`` (the hemisphere squashed
        axially to the head's depth, then onto the profile)."""
        e = np.clip(np.asarray(e, float), 0.0, math.pi / 2)
        return self.on_ray(np.arctan2(self.depth * np.sin(e), self.R * np.cos(e)))


class HeadWall:
    """Projector onto a layer's wall (decision 0029): the surface of
    revolution, about the port's axis, of the meridian offset outward by
    *offset*.  A convex curve's offset is at a constant distance along
    the normal, so a point's nearest offset point is its nearest meridian
    point moved out by *offset*."""

    def __init__(self, meridian: Meridian, centre, normal, offset: float = 0.0) -> None:
        self.meridian = meridian
        self.c = np.asarray(centre, float)
        self.n = np.asarray(normal, float)
        self.offset = float(offset)
        self.radius = meridian.R + self.offset

    def _polar(self, p) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        v = np.atleast_2d(np.asarray(p, float)) - self.c
        z = v @ self.n
        radial = v - np.outer(z, self.n)
        rho = np.linalg.norm(radial, axis=1)
        return rho, z, radial / np.maximum(rho, 1e-300)[:, None]

    def distance(self, p) -> np.ndarray:
        """Each point's distance from this wall."""
        rho, z, _ = self._polar(p)
        P, N = self.meridian.nearest(rho, z)
        return np.abs(((np.column_stack([rho, z]) - P) * N).sum(axis=1) - self.offset)

    def __call__(self, p) -> np.ndarray:
        rho, z, d = self._polar(p)
        P, N = self.meridian.nearest(rho, z)
        m = P + self.offset * N
        return self.c + m[:, :1] * d + m[:, 1:] * self.n

    def local_radius(self, q) -> np.ndarray:
        return np.full(len(np.atleast_2d(q)), self.radius)


# ---------------------------------------------------------------------------
# The fitting
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Head:
    """A vessel head closing the pipe at its port (decision 0087; not
    promised for 1.0).

    *profile*: ``"hemispherical"``, ``"ellipsoidal_2_1"`` (2:1, depth
    D / 4) or ``"torispherical"``, as ``Drum``'s heads.  A torispherical
    head needs *crown_radius* and *knuckle_radius* (lengths, inside, no
    default: they depend on the design code; ASME flanged and dished is
    crown D, knuckle 0.06 D).  *n_height*: cells up the inner block
    (resolved when the head is added, from ``n_arc`` and the block's
    height, at least 2).

    The port must be round, O-H, with ``n_outer`` 4 and round shells.
    ``asm.add(outlet, Head(…))`` closes an outlet, and
    ``asm.prepend(Head(…))`` the inlet; it returns no interface.
    """

    profile: str = param("-", "head profile", enum=list(HEADS))
    _: KW_ONLY
    crown_radius: float | None = param("length", "torispherical heads: crown radius (inside)",
                                       default=None, exclusiveMinimum=0)
    knuckle_radius: float | None = param("length",
                                         "torispherical heads: knuckle radius (inside)",
                                         default=None, exclusiveMinimum=0)
    n_height: int | None = param(
        "cells", "cells up the inner block; None resolves when added: ceil(n_arc / 2) "
        "scaled by its height, at least 2", minimum=1, input=True)

    port_names: ClassVar[tuple[str, ...]] = ()
    strategies: ClassVar[frozenset[int]] = frozenset()

    # -- the fitting contract (DESIGN §6) ----------------------------------

    def resolve(self, inlet: Frame, spec: PipeSpec, axial_cell: float | None = None,
                outlet: Frame | None = None) -> "Head":
        """*n_height* from the port's spec, so the saved form carries it and
        ``Assembly.refined(k)`` multiplies it by k, as a sweep's
        ``n_layers`` (the floor of 2 would otherwise not scale)."""
        if self.n_height is not None:
            return self
        return replace(self, n_height=self.heights(spec, self.inner_height(spec)))

    def check_resolved(self) -> None:
        if self.n_height is None:
            raise InternalError("Head.n_height is unresolved (Assembly.add resolves it)")

    def ports(self, inlet: Frame, spec: PipeSpec) -> list[tuple[Frame, PipeSpec]]:
        return []

    def meridian(self, spec: PipeSpec) -> Meridian:
        """The profile over *spec*'s core, after the checks."""
        self.check(spec)
        return Meridian(self.profile, spec.core_shape.max_extent, self.crown_radius,
                        self.knuckle_radius)

    def depth(self, spec: PipeSpec) -> float:
        """How far the head reaches past its port, inside (its core's)."""
        return self.meridian(spec).depth

    def check(self, spec: PipeSpec) -> None:
        """The port and the profile's arguments (no quality)."""
        where = {"fitting": "Head"}
        if self.profile not in HEADS:
            raise AssemblyError(f"Head: profile must be one of {', '.join(HEADS)}, got "
                                f"{self.profile!r}", code="option_invalid",
                                where={**where, "field": "profile"}, value=self.profile,
                                limit=list(HEADS))
        if (spec.n_outer != 4 or spec.layout != "oh"
                or not all(o.is_round for o in spec.outlines)):
            raise AssemblyError(
                "Head: the port must be round and O-H with n_outer 4, every layer round "
                f"(got n_outer {spec.n_outer}, layout {spec.layout!r})",
                code="section_not_supported", where={**where, "field": "spec"},
                hint="a head on a rectangular or n_outer 8 port isn't supported (decision 0087)")
        R = spec.core_shape.max_extent
        L, r = self.crown_radius, self.knuckle_radius
        if self.profile != "torispherical":
            if L is not None or r is not None:
                raise AssemblyError("Head: crown_radius and knuckle_radius are for "
                                    "torispherical heads only", code="fitting_invalid",
                                    where={**where, "field": "crown_radius"})
            return
        if L is None or r is None:
            raise AssemblyError(
                "Head: a torispherical head needs crown_radius and knuckle_radius (no "
                "default: they depend on the design code)", code="fitting_invalid",
                where={**where, "field": "crown_radius"},
                hint=f"ASME flanged and dished: crown_radius={2 * R:g}, "
                     f"knuckle_radius={0.12 * R:g}")
        if not 0 < r < R < L:
            raise AssemblyError(
                f"Head: a torispherical head needs 0 < knuckle_radius < R < crown_radius "
                f"(R = {R:g}, the port's core radius), got {r:g} and {L:g}",
                code="fitting_invalid", where={**where, "field": "knuckle_radius"},
                value=[r, L], limit=R)

    def walls(self, frame: Frame, spec: PipeSpec) -> dict[int, HeadWall]:
        """Level → its wall's projector (level 1 the core's wall)."""
        m = self.meridian(spec)
        return {l: HeadWall(m, frame.position, frame.normal, o.max_extent - m.R)
                for l, o in enumerate(spec.outlines, start=1)}

    def heights(self, spec: PipeSpec, height: float) -> int:
        """Cells up the inner block, *height* (× R) high: ``ceil(n_arc / 2)``
        at a cube's half-height, in proportion, at least
        ``MIN_HEIGHT_CELLS``; *n_height* overrides."""
        if self.n_height is not None:
            return self.n_height
        n = math.ceil(int(spec.n_arc or 0) / 2 * height / CUBE_HEIGHT - 1e-9)
        return max(MIN_HEIGHT_CELLS, n)

    def inner_height(self, spec: PipeSpec) -> float:
        """The inner block's height over R (task 0270's fit): its top
        corner sees the core's wall corner at ``RADIAL_ELEVATION``."""
        m = self.meridian(spec)
        e = math.atan2(CUBE_HEIGHT, oh.OH_RATIO)
        w = m.point(np.array([e]))[0] / m.R
        fit = float(w[1] - (w[0] - oh.OH_RATIO) * math.tan(RADIAL_ELEVATION))
        if fit < MIN_INNER_HEIGHT:
            raise AssemblyError(
                f"Head: no inner block fits under this {self.profile} head (height "
                f"{fit:.3g} R, at least {MIN_INNER_HEIGHT:g} R); a deeper head fits",
                code="fitting_invalid", where={"fitting": "Head", "field": "profile"},
                value=fit, limit=MIN_INNER_HEIGHT,
                hint="a larger knuckle_radius or a smaller crown_radius")
        return fit

    def layout(self, frames: list[Frame], spec: PipeSpec,
               port_frame: Frame | None = None) -> BlockLayout:
        """The blocks, growing along ``frames[0].normal``.  *port_frame*:
        the frame the port face was built in, when it faces the other way
        (a head closing the start): seen from the head the face's corners
        run the other way round, so the port is declared in the face's
        own frame and ``BlockLayout.block`` mirrors the blocks."""
        m = self.meridian(spec)
        f = frames[0]
        c, n = np.asarray(f.position, float), np.asarray(f.normal, float)
        R = m.R
        names = spec.layer_names
        levels = list(range(1, len(names) + 1))
        Rl = {l: o.max_extent for l, o in zip(levels, spec.outlines)}
        fit = self.inner_height(spec)
        h_ref, h = CUBE_HEIGHT * R, fit * R

        def polar(x: np.ndarray):
            v = np.atleast_2d(x) - c
            z = v @ n
            radial = v - np.outer(z, n)
            rho = np.linalg.norm(radial, axis=1)
            return rho, z, radial / np.maximum(rho, 1e-300)[:, None]

        def to_profile(x: np.ndarray, radius: float) -> np.ndarray:
            """Points on the hemisphere of *radius* onto that level's wall:
            the profile's point at their elevation, out by the offset."""
            rho, z, d = polar(x)
            P = m.point(np.arctan2(z, rho))
            _, N = m.nearest(P[:, 0], P[:, 1])
            q = P + (radius - R) * N
            return c + q[:, :1] * d + q[:, 1:] * n

        lay = BlockLayout()
        face_vertices(lay, "A", port_frame or f, spec)
        core = [lay.coords[("A", 0, k)] for k in range(4)]

        def central(points: np.ndarray, radius: float) -> np.ndarray:
            v = np.atleast_2d(points) - c
            return c + radius * v / np.linalg.norm(v, axis=1)[:, None]

        mm = _EDGE_SAMPLES + 2
        ref_T = [core[k] + h_ref * n for k in range(4)]
        T = [core[k] + h * n for k in range(4)]
        for k in range(4):
            lay.vertex(("T", 0, k), T[k])
            for l in levels:
                lay.vertex(("W", l, k), to_profile(central(ref_T[k], Rl[l]), Rl[l])[0])

        def wall_edge(points: np.ndarray, l: int):
            inner = to_profile(central(points[1:-1], Rl[l]), Rl[l])
            return Spline(tuple(map(tuple, inner)))

        nh = self.heights(spec, fit)
        for k in range(4):
            j = (k + 1) % 4
            up = np.linspace(core[k], ref_T[k], mm)
            top = np.linspace(ref_T[k], ref_T[j], mm)
            lay.edge(("A", 0, k), ("T", 0, k), Line(), divisions=nh)
            lay.edge(("T", 0, k), ("T", 0, j), Line())
            for l in levels:
                lay.edge(("A", l, k), ("W", l, k), wall_edge(up, l))
                lay.edge(("W", l, k), ("W", l, j), wall_edge(top, l))
                lay.edge(("T", 0, k) if l == 1 else ("W", l - 1, k), ("W", l, k), Line())

        A = lambda lv, k: ("A", lv, k % 4)              # noqa: E731
        Tv = lambda k: ("T", 0, k % 4)                  # noqa: E731
        Wv = lambda lv, k: ("W", lv, k % 4)             # noqa: E731
        fluid = names[0]
        lay.block([A(0, k) for k in range(4)] + [Tv(k) for k in range(4)], fluid)
        lay.block([Tv(k) for k in range(4)] + [Wv(1, k) for k in range(4)], fluid)
        for k in range(4):
            lay.block([A(0, k), A(0, k + 1), A(1, k + 1), A(1, k),
                       Tv(k), Tv(k + 1), Wv(1, k + 1), Wv(1, k)], fluid)
        for l, mat in zip(levels[1:], names[1:]):
            lay.block([Wv(l - 1, k) for k in range(4)] + [Wv(l, k) for k in range(4)], mat)
            for k in range(4):
                lay.block([A(l - 1, k), A(l - 1, k + 1), A(l, k + 1), A(l, k),
                           Wv(l - 1, k), Wv(l - 1, k + 1), Wv(l, k + 1), Wv(l, k)], mat)
        lay.filling = "Stretch"
        lay.walls = dict(self.walls(f, spec))
        lay.pin_walls = True
        return lay

    # -- quality, counts, the mesh ----------------------------------------

    def second_order_limitation(self, spec: PipeSpec) -> str | None:
        """Why ``mesh(order=2)`` rejects this head before meshing, or None.
        A hemispherical head meshes at order 2.  Measured on the head
        benchmark's cases (task 0273), in pipes and drums, with 1-3
        layers: a torispherical head inverts at every count tried, and a
        2:1 ellipsoidal head in some."""
        if self.profile == "hemispherical":
            return None
        return ("its second-order hexes invert where the profile's curvature changes "
                "(torispherical: 16-128 per head at n_arc 8-16; 2:1 ellipsoidal: 8 at "
                "n_arc 8 with 2-3 layers, 128 in the storage_tank example; task 0273)")

    def predicted_sj(self, frames: list[Frame], spec: PipeSpec) -> float:
        return float(self.layout(frames, spec).corner_jacobians().min())

    def validate(self, frames: list[Frame], spec: PipeSpec) -> list[str]:
        """The checks, then decision 0017's tiers on the predicted corner
        scaled Jacobian: raise below ``PREDICTED_SJ_MIN``, warn below
        ``PREDICTED_SJ_WARN``."""
        sj = self.predicted_sj(frames, spec)
        for tier, name in ((limits.PREDICTED_SJ_MIN, "PREDICTED_SJ_MIN"),
                           (limits.PREDICTED_SJ_WARN, "PREDICTED_SJ_WARN")):
            if sj >= tier:
                continue
            msg = (f"{self.profile} head: predicted corner scaled Jacobian {sj:.3f} is "
                   f"below {name} {tier:g}")
            if tier == limits.PREDICTED_SJ_MIN:
                raise AssemblyError(msg, code="predicted_sj_below_minimum", value=sj,
                                    limit="PREDICTED_SJ_MIN",
                                    where={"fitting": "Head", "field": "profile"},
                                    hint="a deeper head (a larger knuckle or a smaller crown)")
            return [msg]
        return []

    def cell_count(self, frames: list[Frame], spec: PipeSpec) -> int:
        return self.layout(frames, spec).cell_count()

    def fill(self, faces, frames: list[Frame], spec: PipeSpec) -> FillResult:
        cs = faces[0].innermost
        f = frames[0]
        # h_axis × v_axis is -normal for a face built in this frame; a head
        # closing the start sees its face from the other side
        facing = float(np.cross(cs.h_axis, cs.v_axis) @ np.asarray(f.normal, float))
        port = Frame(f.position, -np.asarray(f.normal, float), f.up) if facing > 0 else None
        lay = self.layout(frames, spec, port)
        bind_face(lay, "A", faces[0])
        return lay.realise(spec.layer_names)
