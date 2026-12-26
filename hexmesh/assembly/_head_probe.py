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
Task 0270 (decision 0086): a head on an O-H port, half a cubed sphere.
A measurement prototype: not exported, not in ``__all__``.

``HeadProbe(profile, …)`` closes the pipe at the interface it is added
from (``asm.add(end, HeadProbe(...))``: it has no outlet).  The head
bulges along the port's normal.

**The blocks, per layer** (RESEARCH §14.1), built in a *reference*
space where the head is the hemisphere of the port's radius R, then
mapped onto the profile (below):

- the *inner block* (the core's material): the port's core patch
  extruded along the normal by ``inner_height`` × R.  Its side faces are
  the core's arcs swept straight up, so they contain the port's arcs
  exactly, and its top face is the core patch lifted: the same four
  arcs at that height.  (A cube's flat faces can't hold hexmesh's
  curved core sides; these are the simplest faces that do.)
- four *side blocks* on the port's ring patches, from the inner block's
  side faces out to the wall;
- the *cap block*, from the inner block's top to the wall.

The wall corners are the inner block's top corners projected from the
centre of the port onto the wall: with the default height (0.6 R / √2,
a cube's), they sit at 35.26° elevation, as a cubed sphere's.  Each
shell is a side block per ring patch and a cap block, between one
level's wall and the next.

**Counts** from the port's spec: ``n_arc`` along the inner block's top
edges and the wall's, ``n_radial`` across each layer, and *n_height*
cells up the inner block's sides and the wall from the port to the
corners (default ``n_arc / 2``, rounded up: the half cube's height is
half its side, so the cells stay about square).

**The map onto a profile.**  A reference point at distance *s* from
the port's centre and elevation *e* maps to ``(s / R) · P(e)`` when
``s <= R`` (inside the wall) and to ``P(e) + (s − R) · N(e)`` beyond it
(the shells): *P(e)* is the profile's meridian point on the ray at
``atan((H / R) tan e)`` (*H* the head's depth), *N* its outward
normal.  For the 2:1 ellipsoid that is the hemisphere squashed by
H / R; every shell's outer surface is the profile's offset by the
layer's thickness (decision 0087 point 4).  The port plane (``e = 0``)
maps onto itself, so the head meets the pipe's face exactly.

**The dial** (decision 0086 point 5): ``curved="none"`` keeps the
radial lines straight in the reference space; ``curved="inner"`` lifts
the inner block's top face into a dome, its centre at
``inner_height × (1 + dome)``, so the cap's cells meet the inner block
less obliquely.

**Exact walls** (decision 0015): each layer's wall nodes go onto the
profile's offset surface (``ProfileWall``), as ``Assembly.mesh()``
projects every fitting's wall (decision 0029).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from ..core.spec import PipeSpec
from ..sections import oh
from .blocks import BlockLayout, Line, Spline, bind_face, face_vertices
from .errors import AssemblyError
from .interface import Frame
from .sweep import FillResult

PROFILES = ("hemispherical", "ellipsoidal_2_1", "torispherical")
#: a cube's height over the core corner's distance from the axis: a / (√2 a)
CUBE_HEIGHT = 0.6 / math.sqrt(2.0)
#: the radial line's elevation at the inner block's top corner that a cube
#: has (atan(1/√2), 35.26°): there the corner's three cells all reach 1/√3
RADIAL_ELEVATION = math.atan(1.0 / math.sqrt(2.0))
#: samples along a curved edge (its interior points), and along a meridian
_EDGE_SAMPLES = 9
_MERIDIAN = 4001


# ---------------------------------------------------------------------------
# The profile: its meridian (ρ, z), z along the port's normal
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Profile:
    """A head's meridian for a port of radius *R*: ``hemispherical``,
    ``ellipsoidal_2_1`` (depth R / 2) or ``torispherical`` (a crown sphere
    of radius ``crown`` × R joined tangentially to a knuckle torus of
    radius ``knuckle`` × R)."""

    kind: str
    R: float
    crown: float = 2.0
    knuckle: float = 0.12

    def __post_init__(self) -> None:
        if self.kind not in PROFILES:
            raise AssemblyError(f"HeadProbe: profile must be one of {PROFILES}, got "
                                f"{self.kind!r}", code="option_invalid",
                                where={"field": "profile"}, value=self.kind,
                                limit=list(PROFILES))
        if self.kind == "torispherical" and not 0 < self.knuckle < 1 < self.crown:
            raise AssemblyError("HeadProbe: a torispherical head needs 0 < knuckle < 1 < "
                                f"crown (× R), got {self.knuckle}, {self.crown}",
                                code="option_invalid", where={"field": "knuckle"},
                                value=(self.knuckle, self.crown))

    @property
    def depth(self) -> float:
        return float(self.height(np.zeros(1))[0])

    def height(self, rho: np.ndarray) -> np.ndarray:
        """z of the meridian at radius *rho* (0 ≤ ρ ≤ R)."""
        R = self.R
        rho = np.clip(np.abs(np.asarray(rho, float)), 0.0, R)
        if self.kind == "hemispherical":
            return np.sqrt(np.maximum(R * R - rho * rho, 0.0))
        if self.kind == "ellipsoidal_2_1":
            return 0.5 * np.sqrt(np.maximum(R * R - rho * rho, 0.0))
        L, r = self.crown * R, self.knuckle * R
        limit = (R - r) * L / (L - r)                     # the crown/knuckle tangent
        z0 = -math.sqrt((L - r) ** 2 - (R - r) ** 2)      # the crown's centre
        crown = z0 + np.sqrt(np.maximum(L * L - rho * rho, 0.0))
        knuckle = np.sqrt(np.maximum(r * r - (rho - (R - r)) ** 2, 0.0))
        return np.where(rho <= limit, crown, knuckle)

    def on_ray(self, psi: np.ndarray) -> np.ndarray:
        """(n, 2): the meridian points (ρ, z) on the rays from the port's
        centre at angles *psi* above the port plane (the head is star-shaped
        about it), by bisection."""
        psi = np.asarray(psi, float)
        c, s = np.cos(psi), np.sin(psi)
        lo = np.zeros_like(psi)
        hi = np.full_like(psi, 2.0 * max(self.R, self.depth))
        for _ in range(64):
            t = 0.5 * (lo + hi)
            inside = t * s < self.height(t * c) - 1e-300
            inside &= t * c <= self.R
            lo, hi = np.where(inside, t, lo), np.where(inside, hi, t)
        t = 0.5 * (lo + hi)
        return np.column_stack([t * c, t * s])

    def point(self, e: np.ndarray) -> np.ndarray:
        """P(e): the meridian point for reference elevation *e*."""
        e = np.clip(np.asarray(e, float), 0.0, math.pi / 2)
        psi = np.arctan2(self.depth * np.sin(e), self.R * np.cos(e))
        return self.on_ray(psi)

    def normal(self, e: np.ndarray) -> np.ndarray:
        """N(e): the meridian's outward unit normal at P(e)."""
        e = np.clip(np.asarray(e, float), 0.0, math.pi / 2)
        d = 1e-6
        t = self.point(np.minimum(e + d, math.pi / 2)) - self.point(np.maximum(e - d, 0.0))
        n = np.column_stack([t[:, 1], -t[:, 0]])
        return n / np.linalg.norm(n, axis=1)[:, None]

    def meridian(self, offset: float = 0.0, n: int = _MERIDIAN) -> np.ndarray:
        """(n, 2): the meridian offset outward by *offset*, equator → pole."""
        e = np.linspace(0.0, math.pi / 2, n)
        return self.point(e) + offset * self.normal(e)


class ProfileWall:
    """Projector onto a layer's wall (decision 0029): the surface of
    revolution of the profile's meridian offset by *offset*, about the
    port's axis.  ``__call__`` maps each point to the nearest point of
    the meridian in its own meridian plane."""

    def __init__(self, profile: Profile, centre, normal, offset: float = 0.0) -> None:
        self.profile = profile
        self.c = np.asarray(centre, float)
        self.n = np.asarray(normal, float)
        self.offset = offset
        self.curve = profile.meridian(offset)
        self.radius = profile.R + offset

    def _polar(self, p: np.ndarray):
        v = np.atleast_2d(np.asarray(p, float)) - self.c
        z = v @ self.n
        radial = v - np.outer(z, self.n)
        rho = np.linalg.norm(radial, axis=1)
        d = radial / np.maximum(rho, 1e-300)[:, None]
        return rho, z, d

    def nearest_meridian(self, rho: np.ndarray, z: np.ndarray) -> np.ndarray:
        """(n, 2): the nearest point of the meridian polyline to each (ρ, z)."""
        a, b = self.curve[:-1], self.curve[1:]
        ab = b - a
        L2 = np.maximum((ab * ab).sum(axis=1), 1e-300)
        out = np.empty((len(rho), 2))
        q = np.column_stack([rho, z])
        for i0 in range(0, len(q), 256):
            qq = q[i0:i0 + 256, None, :]
            t = np.clip(((qq - a) * ab).sum(axis=2) / L2, 0.0, 1.0)
            near = a + t[..., None] * ab
            j = np.argmin(((near - qq) ** 2).sum(axis=2), axis=1)
            out[i0:i0 + 256] = near[np.arange(len(j)), j]
        return out

    def distance(self, p) -> np.ndarray:
        """Each point's distance from this wall."""
        rho, z, _ = self._polar(p)
        m = self.nearest_meridian(rho, z)
        return np.hypot(m[:, 0] - rho, m[:, 1] - z)

    def __call__(self, p) -> np.ndarray:
        rho, z, d = self._polar(p)
        m = self.nearest_meridian(rho, z)
        return self.c + m[:, :1] * d + m[:, 1:] * self.n

    def local_radius(self, q) -> np.ndarray:
        return np.full(len(np.atleast_2d(q)), self.radius)


# ---------------------------------------------------------------------------
# The probe
# ---------------------------------------------------------------------------

@dataclass(frozen=True, kw_only=True)
class HeadProbe:
    """A head closing the pipe at the interface it's added from.

    *profile*: ``"hemispherical"``, ``"ellipsoidal_2_1"`` or
    ``"torispherical"`` (*crown*, *knuckle* × R: ASME flanged and dished
    by default, crown = D, knuckle = 6 % of D).  *n_height*: cells up the
    inner block's sides (default ``ceil(n_arc / 2)``).  *top*: the inner
    block's top edges, ``"flat"`` (straight) or ``"arcs"`` (the core's
    arcs, lifted).  *inner*: ``"squash"`` maps the whole reference head
    onto the profile; ``"fit"`` (the dial) keeps its wall corners and
    sets the inner block's height so that each straight radial line
    leaves the inner block at ``RADIAL_ELEVATION`` (a cube's).
    *inner_height* (× R) sets the reference inner block's height
    (default a cube's).
    """

    profile: str = "hemispherical"
    crown: float = 2.0
    knuckle: float = 0.12
    inner_height: float = CUBE_HEIGHT
    n_height: int | None = None
    top: str = "flat"
    inner: str = "squash"

    port_names: tuple = ()
    strategies: frozenset[str] = frozenset()

    def resolve(self, inlet: Frame, spec: PipeSpec, axial_cell: float | None = None,
                outlet: Frame | None = None) -> "HeadProbe":
        return self

    def check_resolved(self) -> None:
        pass

    def ports(self, inlet: Frame, spec: PipeSpec) -> list[tuple[Frame, PipeSpec]]:
        return []

    def check(self, spec: PipeSpec) -> None:
        if spec.n_outer != 4 or not spec.core_shape.is_round or spec.layout != "oh":
            raise AssemblyError("HeadProbe: an O-H circular port with n_outer = 4 only",
                                code="option_invalid", where={"field": "spec"})
        for field_, value, allowed in (("top", self.top, ("flat", "arcs")),
                                       ("inner", self.inner, ("squash", "fit"))):
            if value not in allowed:
                raise AssemblyError(f"HeadProbe: {field_} must be one of {allowed}, got "
                                    f"{value!r}", code="option_invalid",
                                    where={"field": field_}, value=value, limit=list(allowed))

    def validate(self, frames: list[Frame], spec: PipeSpec) -> list[str]:
        self.check(spec)
        return []

    def heights(self, spec: PipeSpec, height: float | None = None) -> int:
        """Cells up the inner block: ``ceil(n_arc / 2)`` at a cube's
        half-height (0.424 R), in proportion to *height* (× R) otherwise,
        at least 1 (decision 0087's note of 2026-12-26); *n_height*
        overrides."""
        h = CUBE_HEIGHT if height is None else height
        return self.n_height or max(1, math.ceil(int(spec.n_arc or 0) / 2 * h / CUBE_HEIGHT
                                                 - 1e-9))

    def walls(self, frame: Frame, spec: PipeSpec) -> dict[int, ProfileWall]:
        """Level → its wall's projector (level 1 the core's wall)."""
        R = spec.core_shape.max_extent
        prof = Profile(self.profile, R, self.crown, self.knuckle)
        return {l: ProfileWall(prof, frame.position, frame.normal, o.max_extent - R)
                for l, o in enumerate(spec.outlines, start=1)}

    # -- the layout --------------------------------------------------------

    def layout(self, frames: list[Frame], spec: PipeSpec,
               port_frame: Frame | None = None) -> BlockLayout:
        """The blocks, growing along ``frames[0].normal``.  *port_frame*: the
        frame the port face was built in, when it faces the other way (a
        head closing the start, ``Edge.closes_start``): seen from the head,
        the face's corners run the other way round, so the port is
        declared in the face's own frame and the blocks mirror it
        (``BlockLayout.block`` fixes left-handed orders)."""
        self.check(spec)
        f = frames[0]
        c, n = np.asarray(f.position, float), np.asarray(f.normal, float)
        R = spec.core_shape.max_extent
        prof = Profile(self.profile, R, self.crown, self.knuckle)
        names = spec.layer_names
        levels = list(range(1, len(names) + 1))
        Rl = {l: o.max_extent for l, o in zip(levels, spec.outlines)}
        h = self.inner_height * R

        def to_profile(x: np.ndarray) -> np.ndarray:
            """The reference hemisphere's points mapped onto the profile."""
            x = np.atleast_2d(x)
            v = x - c
            z = v @ n
            radial = v - np.outer(z, n)
            rho = np.linalg.norm(radial, axis=1)
            d = radial / np.maximum(rho, 1e-300)[:, None]
            s = np.linalg.norm(v, axis=1)
            e = np.arctan2(z, rho)
            P, N = prof.point(e), prof.normal(e)
            inside = (s <= R)[:, None]
            m = np.where(inside, (s / R)[:, None] * P, P + (s - R)[:, None] * N)
            return c + m[:, :1] * d + m[:, 1:] * n

        lay = BlockLayout()
        face_vertices(lay, "A", port_frame or f, spec)
        core = [lay.coords[("A", 0, k)] for k in range(4)]

        def arc_points(k: int, lift: float, m: int) -> np.ndarray:
            """*m* points along core arc k (both ends) lifted by *lift* along
            n.  Arc k (corner k → k + 1) is centred on the inner-square point
            opposite its middle (``oh.inner_arc_centre``)."""
            a, b = core[k], core[(k + 1) % 4]
            mid = 0.5 * (a + b) - c
            centre = c - oh.inner_radius(R) * mid / np.linalg.norm(mid)
            va, vb = a - centre, b - centre
            th = math.acos(float(np.clip(va @ vb / (np.linalg.norm(va) * np.linalg.norm(vb)),
                                         -1, 1)))
            t = np.linspace(0.0, 1.0, m)
            pts = centre + (np.outer(np.sin((1 - t) * th), va)
                            + np.outer(np.sin(t * th), vb)) / math.sin(th)
            return pts + lift * n

        def central(points: np.ndarray, radius: float) -> np.ndarray:
            v = np.atleast_2d(points) - c
            return c + radius * v / np.linalg.norm(v, axis=1)[:, None]

        m = _EDGE_SAMPLES + 2
        ref_T = [core[k] + h * n for k in range(4)]
        ref_up = [np.linspace(core[k], ref_T[k], m) for k in range(4)]
        ref_top = [arc_points(k, h, m) if self.top == "arcs"
                   else np.linspace(ref_T[k], ref_T[(k + 1) % 4], m) for k in range(4)]
        # the wall corners: the reference top corners projected from the centre
        W = {(l, k): to_profile(central(ref_T[k], Rl[l]))[0] for l in levels for k in range(4)}
        if self.inner == "fit":
            rho_c = oh.inner_radius(R)
            w = W[(1, 0)] - c
            wz = float(w @ n)
            wr = float(np.linalg.norm(w - wz * n))
            fit = wz - (wr - rho_c) * math.tan(RADIAL_ELEVATION)
            if fit <= 0:
                raise AssemblyError(f"HeadProbe: no inner block fits under this {self.profile} "
                                    f"head (height {fit:.3g})", code="option_invalid",
                                    where={"field": "inner"}, value=fit)
            T = [core[k] + fit * n for k in range(4)]
            up = [np.linspace(core[k], T[k], m) for k in range(4)]
            top = [arc_points(k, fit, m) if self.top == "arcs"
                   else np.linspace(T[k], T[(k + 1) % 4], m) for k in range(4)]
            interior = lambda pts: pts                # the interior is built where it is
        else:
            T = [to_profile(t)[0] for t in ref_T]
            up, top = ref_up, ref_top
            interior = to_profile
        for k in range(4):
            lay.vertex(("T", 0, k), T[k])
        for (l, k), w in W.items():
            lay.vertex(("W", l, k), w)

        def curve(points: np.ndarray, mapped=to_profile):
            """A Spline through *points*' interior, mapped."""
            return Spline(tuple(map(tuple, mapped(np.atleast_2d(points)[1:-1]))))

        straight = self.profile == "hemispherical" or self.inner == "fit"
        nh = self.heights(spec, float((T[0] - core[0]) @ n) / R)
        for k in range(4):
            j = (k + 1) % 4
            lay.edge(("A", 0, k), ("T", 0, k), Line() if straight else curve(up[k], interior),
                     divisions=nh)
            lay.edge(("T", 0, k), ("T", 0, j),
                     Line() if self.top == "flat" and straight else curve(top[k], interior))
            for l in levels:
                lay.edge(("A", l, k), ("W", l, k), curve(central(ref_up[k], Rl[l])))
                lay.edge(("W", l, k), ("W", l, j), curve(central(ref_top[k], Rl[l])))
                if l == 1 and self.inner == "squash" and self.profile != "hemispherical":
                    lay.edge(("T", 0, k), ("W", 1, k),
                             curve(np.linspace(ref_T[k], central(ref_T[k], R)[0], m)))
                else:
                    lay.edge(("T", 0, k) if l == 1 else ("W", l - 1, k), ("W", l, k))

        fluid = names[0]
        A = lambda lv, k: ("A", lv, k % 4)
        Tv = lambda k: ("T", 0, k % 4)
        Wv = lambda lv, k: ("W", lv, k % 4)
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

    def cell_count(self, frames: list[Frame], spec: PipeSpec) -> int:
        return self.layout(frames, spec).cell_count()

    def fill(self, faces, frames: list[Frame], spec: PipeSpec) -> FillResult:
        cs = faces[0].innermost
        # h_axis × v_axis is -normal for a face built in this frame
        facing = float(np.cross(cs.h_axis, cs.v_axis) @ np.asarray(frames[0].normal, float))
        f = frames[0]
        port = Frame(f.position, -np.asarray(f.normal), f.up) if facing > 0 else None
        lay = self.layout(frames, spec, port)
        bind_face(lay, "A", faces[0])
        return lay.realise(spec.layer_names)


# ---------------------------------------------------------------------------
# Measuring it (benchmarks/head_probe.py, tests/fittings/test_head_probe.py)
# ---------------------------------------------------------------------------

#: the exact wall's reference: the meridian sampled 50 times finer than a projector's
REFERENCE_SAMPLES = 200_001
_FACES = np.array([(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6),
                   (3, 0, 4, 7)])


def _nodes():
    from .._gmsh import gmsh
    ntag, nx, _ = gmsh.model.mesh.getNodes()
    pos = np.full(int(ntag.max()) + 1, -1)
    pos[ntag.astype(int)] = np.arange(len(ntag))
    return pos, nx.reshape(-1, 3)


def _hexes(pos, vols):
    from .._gmsh import gmsh
    return pos[np.vstack([n.reshape(-1, 8) for v in vols
                          for t, _, n in zip(*gmsh.model.mesh.getElements(3, v)) if t == 5])
               .astype(np.int64)]


def measure(asm) -> dict:
    """The task's checks and measures over every ``HeadProbe`` of *asm*
    (``benchmarks/head_probe.py`` lists them), in the current ``Session``.
    Meshes *asm*."""
    from .._gmsh import gmsh
    from ..quality_hex import min_scaled_jacobians
    asm.validate()
    predicted = asm.cell_count()
    heads = [e for e in asm._edges if isinstance(e.fitting, HeadProbe)]
    asm.mesh()
    pos, nx = _nodes()
    every = _hexes(pos, [v for _, v in gmsh.model.getEntities(3)])
    vols = [v for e in heads for v in asm._fitting_volumes[e.index]]
    conn = _hexes(pos, vols)
    sj = min_scaled_jacobians(nx[conn])
    tags = [int(t) for v in vols
            for t in gmsh.model.mesh.getElements(3, v)[1][0]]
    sicn = np.asarray(gmsh.model.mesh.getElementQualities(tags, "minSICN"))
    # the exact walls: each projected surface's nodes against an independent
    # reference, the layer's meridian sampled 50 times finer than the projector's
    after = 0.0
    for project, surfs in (ps for e in heads for ps in asm._fitting_projections[e.index]):
        exact = ProfileWall(project.profile, project.c, project.n, project.offset)
        exact.curve = project.profile.meridian(project.offset, n=REFERENCE_SAMPLES)
        for s in surfs:
            _, x, _ = gmsh.model.mesh.getNodes(2, s, includeBoundary=True)
            if len(x):
                after = max(after, float(exact.distance(x.reshape(-1, 3)).max()))
    before = max(asm.projection_report.get(e.name, {}).get("move", 0.0) for e in heads)
    # closed: the hexes' boundary faces are all in wall or open-end groups
    quads = np.sort(every[:, _FACES].reshape(-1, 4), axis=1)
    keys, counts = np.unique(quads, axis=0, return_counts=True)
    boundary = {tuple(q) for q in keys[counts == 1].tolist()}
    roles = asm.group_roles()
    grouped, open_faces = set(), 0
    for dim, tag in gmsh.model.getPhysicalGroups(2):
        role = roles.get(gmsh.model.getPhysicalName(dim, tag))
        for e in gmsh.model.getEntitiesForPhysicalGroup(dim, tag):
            for t, _, n in zip(*gmsh.model.mesh.getElements(2, e)):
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
            "open_end_faces": open_faces,
            "cells_match": predicted == len(every),
            "wall_before": float(f"{before:.3g}"), "wall_after": float(f"{after:.3g}")}
