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
Wye — symmetric Y-junction as a block layout (DESIGN.md §6.1 "Blocks",
§7; decision 0017; geometry notes in docs/RESEARCH.md §4).

Geometry
--------
The inlet axis runs to the bifurcation point O; the daughters leave O along
d = cos(angle/2)·n ∓ sin(angle/2)·right, in the inlet's (normal, right)
plane.  That plane contains two arc midpoints of the O-H section, not two
corners (task 0030, Q1).  The intended wall is the canal surface of radius
R about this skeleton, {p : dist(p, skeleton) = R}: exact on the three
cylinders, a sphere about O at the outer knees, a crease at the crotch.
Wall curves are base curves pushed onto it.  The faces between them are
Stretch fillings, up to 16 % of R off; ``Assembly.mesh()`` projects their
mesh nodes onto the wall (``Wye.wall``, decision 0029, task 0051).

Topology (symmetric hub; task 0030, Q2)
---------------------------------------
Marcinnó's butterfly folds each branch's core along its midline, which
transfinite blocks with 5-patch ports cannot follow (gmsh meshes 5- and
6-face volumes only).  Instead:

* hub H continues the inlet core from station Sa; its front face F0..F3
  sits at the daughters' crotch-side core corners;
* D_R, D_L: each daughter's core leaves a side face of H and turns into
  its station S_R, S_L;
* the ring layer is an offset of the wall: one ring block over every face
  of H ∪ D_R ∪ D_L that is not a station core patch (H's top, bottom and
  front, four per daughter);
* straight runs: port → Sa, S_R → port, S_L → port.

The radial edges at H's back corners have five blocks around them: the
wye's extraordinary vertices.

Scope of this prototype: single-layer circular specs, ``rot = 0``,
``n_outer = 4``, both daughters with the inlet's spec, angle 30°–120°.
"""

from __future__ import annotations
import copy
import math
import threading
from collections import OrderedDict
from dataclasses import dataclass, replace

import numpy as np

from .errors import AssemblyError
from ..core.params import param
from ..core.spec import PipeSpec
from ..core.cross_section import LayeredCrossSection
from ..types import Vec3Like
from .sweep import FillResult
from ..sections import oh
from . import limits
from .blocks import (
    ArcAbout, BlockLayout, LayoutError, Polyline, Spline, bind_face,
    corner_shift, face_patches, face_vertices,
)
from typing import NamedTuple

from .interface import (Frame, Interface, check_port_frames, junction_roll, junction_toward,
                        rolled)
from .junction_quality import WYE_BLOCKS, WYE_HINT, _layout_key, nonorth_tiers, predicted_angle
from .projection import Tube, TubeUnion
from .signature import check_port_pairs
from .tee import thicknesses
from ..errors import InternalError, required
from ..sections import circle_radius

_SAMPLES = 9            # interior points per spline edge
ANGLE_RANGE = (limits.WYE_ANGLE_MIN, limits.WYE_ANGLE_MAX)   # registered, task 0095

# Closed-form placement, in units of R; h = angle / 2.
_IN_MARGIN = 0.1        # Sa behind O by R (tan h + margin): Sa is clear of the daughters
_OUT_MARGIN = 1.0       # S_* ahead of O by R (cot h + margin): clear of the other daughter
_W_OFFSET = 0.3         # wall crotch corners: this far from the mirror plane
_BULGE = 0.3            # crotch side edges: this far past the apex (or the corners)
_F_FRACTION = 0.65      # hub front corners at fraction · R cot h along d
_KINK = 45.0            # crotch top/bottom edges cross the crease this high (degrees)


def inlet_clearance(half: float) -> float:
    """How far behind the junction O a wye's inlet station sits, in units
    of the inlet radius, for daughters *half* radians each side of the
    axis: tan(half) + margin, so the station is clear of the daughters."""
    return math.tan(half) + _IN_MARGIN


def _hermite(p, q, tp, tq, n=_SAMPLES):
    """Interior points of the cubic Hermite curve p → q with unit end
    tangents *tp*, *tq* scaled by |q − p| (Marcinnó et al.)."""
    L = np.linalg.norm(q - p)
    t = np.linspace(0.0, 1.0, n + 2)[1:-1, None]
    return ((2 * t**3 - 3 * t**2 + 1) * p + (t**3 - 2 * t**2 + t) * L * tp
            + (-2 * t**3 + 3 * t**2) * q + (t**3 - t**2) * L * tq)


class Skeleton:
    """Inlet axis up to O and the daughter rays from O; the intended wall
    is the level set dist = R, and shell boundary l the level set
    dist = R + T_l (task 0053)."""

    def __init__(self, origin, inlet, daughters, radius):
        """The skeleton at *origin*: the inlet ray (against *inlet*), one ray per
        daughter direction, and the wall radius *radius*."""
        self.o = np.asarray(origin, dtype=float)
        self.rays = [(-np.asarray(inlet, dtype=float))] + [np.asarray(d, dtype=float)
                                                           for d in daughters]
        self.R = radius

    def nearest(self, p) -> tuple[float, np.ndarray]:
        """(distance, nearest skeleton point) of the point *p*."""
        best = (math.inf, self.o)
        for d in self.rays:
            q = self.o + max(0.0, float(np.dot(p - self.o, d))) * d
            dist = float(np.linalg.norm(p - q))
            if dist < best[0]:
                best = (dist, q)
        return best

    def distance(self, points) -> np.ndarray:
        """Distance of every row of *points* to the skeleton."""
        p = np.atleast_2d(points) - self.o
        out = np.full(len(p), np.inf)
        for d in self.rays:
            t = np.clip(p @ d, 0.0, None)
            out = np.minimum(out, np.linalg.norm(p - t[:, None] * d, axis=1))
        return out

    def to_wall(self, p, radius: float | None = None) -> np.ndarray:
        """Push *p* onto the level set dist = *radius* (default R) along the
        ray from its nearest skeleton point."""
        rho = self.R if radius is None else radius
        _, c = self.nearest(p)
        v = p - c
        v = v / np.linalg.norm(v)
        # march to the first exit (another branch may lie further along
        # the ray), then bisect
        step = rho / 16
        lo = 0.0
        while self.nearest(c + (lo + step) * v)[0] < rho:
            lo += step
            if lo > 20 * rho:
                raise InternalError("wall projection: ray does not leave the wye")
        hi = lo + step
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            if self.nearest(c + mid * v)[0] < rho:
                lo = mid
            else:
                hi = mid
        return c + 0.5 * (lo + hi) * v

    def curve(self, points, radius: float | None = None) -> Spline:
        """A spline through *points*, each moved onto the wall (or the level set
        at *radius*)."""
        return Spline(tuple(tuple(self.to_wall(p, radius)) for p in points))


#: layouts kept by :meth:`Wye.layout`, least recently used dropped first
LAYOUT_CACHE_SIZE = 32
_LAYOUTS: OrderedDict = OrderedDict()
_LAYOUTS_LOCK = threading.Lock()


# Axial counts, and the sentinels that identify their edges in resolve()
_COUNTS = ("n_run", "n_branch", "n_split")
_SENTINELS = {"n_run": 10007, "n_branch": 10009, "n_split": 10037}


class WyeOutlets(NamedTuple):
    """What ``Assembly.add`` returns for a :class:`Wye` (decision 0053):
    unpacks as ``left, right = asm.add(Wye(…))``, or reads by name."""
    left: Interface
    right: Interface


@dataclass(frozen=True, kw_only=True)
class Wye:
    """Symmetric Y-junction: one inlet, two daughters with the inlet's spec.

    Parameters
    ----------
    angle : float
        Angle between the daughters, degrees, split equally about the
        inlet direction in the inlet's (normal, right) plane.
    run_length : float
        Distance from the inlet port to the bifurcation point O.
    branch_length : float
        Distance from O to each outlet port, along the daughter axes.
    n_run, n_branch : int, optional
        Axial layers of the inlet run and of each daughter run.
    n_split : int, optional
        Layers of each daughter's turning block (hub → daughter station).
        A count left ``None`` (the default) is resolved when the wye is
        added: the fewest layers that keep every edge it divides, the hub
        cap's arcs included, no longer than the angular cell at the wall,
        (π/2)·R / ``n_arc``, or ``axial_cell`` if the assembly sets a
        shorter one (task 0056).  A resolved ``n_split`` is capped at
        ``limits.WYE_N_SPLIT_MAX`` (6): the turning blocks' cells degrade
        as it grows, and fold at 120° from about 20 layers, so the knee
        arcs stay coarser, about 2–3× the angular cell.  An explicit
        count above the cap is allowed; a fold is caught by
        ``Assembly.mesh()``'s inversion check.

    roll : float
        Rotation of the daughters' plane about the inlet axis in degrees,
        from the inlet's (normal, right) plane.  A multiple of the
        section's period (90° for a circle), so the junction's corners land
        on the inlet face's (decision 0024).
    toward : 3-vector, optional
        Absolute direction the ``right`` daughter turns toward, instead of
        *roll*: resolved to the nearest allowed roll when the wye is added;
        more than ``limits.JUNCTION_TOWARD_TOL`` off it is an error.

    Ports are ``left`` and ``right``; ``right`` turns toward the (rolled)
    inlet's ``right``.  Outlet frames keep the (rolled) inlet's ``up``.
    ``add(…, names={"left": …, "right": …})``; ``add`` returns them as a
    :class:`WyeOutlets`.
    """

    strategies = frozenset({0})   # both port pairs: inlet → each daughter
    port_names = ("left", "right")
    Outlets = WyeOutlets
    toward_offset = 90.0    # the roll of toward's direction from the junction's up
    #: why ``Assembly.mesh(order=2)`` rejects it (task 0076): measured on
    #: the example, the high-order hexes at the creases invert, more with
    #: refinement, and the wall error there doesn't fall
    #: what to try when ``checkMesh``'s skewness passes 4 (task 0275;
    #: private, so outside the 1.0 promise): measured in RESEARCH §7.21,
    #: the crotch's boundary faces grow skew with refinement and as the
    #: angle narrows
    _checkmesh_skewness_hint = ("a wider angle, or a lower n_arc: shelled, 45° passes at "
                                "n_arc 8 and fails at 12; 90° passes at 16 (RESEARCH §7.21)")
    second_order_limitation = (
        "its second-order hexes near the creases invert (6, 94 and 684 at k = 1, 2 and 4, "
        "with crease-aware projection; task 0076)")

    angle:         float = param(
        "deg", "angle between the daughters, split equally about the inlet direction",
        limit={"minimum": "WYE_ANGLE_MIN", "maximum": "WYE_ANGLE_MAX"})
    run_length:    float = param(
        "length", "inlet port to the bifurcation point", exclusiveMinimum=0)
    branch_length: float = param(
        "length", "bifurcation point to each outlet port", exclusiveMinimum=0)
    n_run:    int | None = param(
        "cells", "axial layers of the inlet run; None resolves when added", default=None,
        minimum=1)
    n_branch: int | None = param(
        "cells", "axial layers of each daughter run; None resolves when added", default=None,
        minimum=1)
    n_split:  int | None = param(
        "cells", "layers of each daughter's turning block; None resolves when added",
        default=None, minimum=1, limit="WYE_N_SPLIT_MAX")
    roll:     float = param(
        "deg",
        "rotation of the daughters' plane about the inlet axis; a multiple of the section's "
        "period",
        default=0.0)
    toward:   Vec3Like | None = param(
        "direction", "absolute direction, instead of roll: resolved to the nearest allowed roll",
        input=True, limit="JUNCTION_TOWARD_TOL")

    def resolve(self, inlet: Frame, spec: PipeSpec, axial_cell: float | None = None,
                outlet: Frame | None = None) -> "Wye":
        # toward names the right daughter's side: the rolled frame's right,
        # 90° from its up.
        """The wye with what the spec decides filled in (DESIGN §6): ``toward``
        as the roll (the right daughter's side), and each unset axial count
        from one probe layout whose edges carry a sentinel per count, sized to
        the arc cell (or *axial_cell*); ``n_split`` capped at
        ``limits.WYE_N_SPLIT_MAX``."""
        wye = junction_toward(self, inlet, spec, offset=self.toward_offset)
        unset = [n for n in _COUNTS if getattr(wye, n) is None]
        if not unset:
            return wye
        # One layout with a distinct sentinel per unset count: each edge's
        # class count then names the parameter that divides it.
        probe = replace(wye, **{n: _SENTINELS[n] if getattr(wye, n) is None else getattr(wye, n)
                                for n in _COUNTS})
        probe.check(spec)
        frames = [inlet] + [f for f, _ in probe.ports(inlet, spec)]
        lengths = probe.layout(frames, spec).edge_lengths().values()
        h = 0.5 * math.pi * spec.core_shape.max_extent / required(spec.n_arc, "a wye's n_arc")
        if axial_cell is not None:
            h = min(h, axial_cell)
        counts = {n: max(1, math.ceil(max(L for L, d in lengths if d == _SENTINELS[n]) / h - 1e-9))
                  for n in unset}
        if "n_split" in counts:
            counts["n_split"] = min(counts["n_split"], limits.WYE_N_SPLIT_MAX)
        return replace(wye, **counts)

    # -- geometry (pure) ----------------------------------------------

    def _axes(self, inlet: Frame):
        """The hub origin, ``run_length`` downstream of the rolled inlet, and the
        axes: inlet ``n``, up ``u``, and the daughters at ±angle/2 in the
        plane of ``n`` and the inlet's right."""
        inlet = rolled(inlet, self.roll)
        n, u, r = inlet.normal, inlet.up, inlet.right
        h = math.radians(self.angle) / 2
        o = inlet.position + self.run_length * n
        d_left = math.cos(h) * n - math.sin(h) * r
        d_right = math.cos(h) * n + math.sin(h) * r
        return o, n, u, d_left, d_right

    def placement(self, radius: float) -> dict[str, float]:
        """Station and crotch distances from O (closed form)."""
        h = math.radians(self.angle) / 2
        c, s = math.cos(h), math.sin(h)
        t_apex = radius * c / s                      # the crotch generators meet here
        t_crotch = radius * (_W_OFFSET + c / math.sqrt(2)) / s
        return {"s_in": radius * inlet_clearance(h),
                "s_out": t_apex + radius * _OUT_MARGIN,
                "t_crotch": t_crotch,
                "t_bulge": max(t_crotch, t_apex) + radius * _BULGE,
                "t_hub": _F_FRACTION * t_apex,
                "t_apex": t_apex}

    def wall(self, inlet: Frame, spec: PipeSpec, radius: float | None = None) -> TubeUnion:
        """The wall (or, with *radius*, an offset of it) as a projector: the
        union of the inlet and daughter tubes (decision 0029)."""
        o, n, _, dl, dr = self._axes(inlet)
        rho = spec.core_shape.max_extent if radius is None else radius
        return TubeUnion([Tube(tuple(o), tuple(d), rho) for d in (-n, dl, dr)])

    def skeleton(self, inlet: Frame, spec: PipeSpec) -> Skeleton:
        """The wall's skeleton at *inlet*: the inlet axis and the daughter rays,
        at the core's radius."""
        o, n, _, dl, dr = self._axes(inlet)
        return Skeleton(o, n, (dl, dr), spec.core_shape.max_extent)

    # -- ports --------------------------------------------------------

    def ports(self, inlet: Frame, spec: PipeSpec) -> list[tuple[Frame, PipeSpec]]:
        """The outlets ``[(frame, spec)]``: left then right daughter, each with
        the inlet's spec."""
        o, _, u, dl, dr = self._axes(inlet)
        return [(Frame(o + self.branch_length * d, d, u), spec) for d in (dl, dr)]

    # -- topology -----------------------------------------------------

    def check(self, spec: PipeSpec) -> None:
        """Raise for what this spec can't build: a circular main and circular
        shells, the shells' limits, rot 0 and ``n_outer`` 4, ``toward``
        resolved, the roll, and the counts."""
        if not spec.core_shape.is_round:
            raise AssemblyError("Wye prototype supports circular cores only",
                                code="wye_needs_circle",
                                hint="a Wye needs a circular main; a rectangular duct branches with a duct tap (Tee(branch=, face=))")
        for sh, outline in zip(spec.shells, spec.outlines[1:]):
            if not outline.is_round:
                raise AssemblyError(f"Wye: shell `{sh.name}` is not circular; junction "
                                    f"shells are circular only (decisions 0026, 0028)",
                                    code="junction_shells_not_circular", where={"label": sh.name},
                                    hint=f"give shell `{sh.name}` dR= (a circle) instead of outer=")
        if spec.shells:
            self._check_shells(spec)
        if spec.rot != 0 or spec.n_outer != 4:
            raise AssemblyError("Wye prototype requires rot = 0 and n_outer = 4",
                                code="junction_needs_rot_0_n_outer_4", where={"field": "rot"},
                                hint="use PipeSpec(rot=0, n_outer=4)")
        if self.toward is not None:
            raise AssemblyError("Wye: toward is resolved by Assembly.add(); add the "
                                "fitting to an assembly",
                                code="fitting_not_resolved", where={"field": "toward"},
                                hint="add the fitting to an assembly")
        junction_roll(self, spec)
        lo, hi = ANGLE_RANGE
        if not lo <= self.angle <= hi:
            raise AssemblyError(
                f"Wye angle {self.angle:g}° is outside the prototype range "
                f"{lo:g}°–{hi:g}°",
                code="angle_out_of_range", where={"field": "angle"}, value=self.angle,
                limit={"min": "WYE_ANGLE_MIN", "max": "WYE_ANGLE_MAX"},
                hint=f"an angle in [{lo:g}, {hi:g}]°")
        g = self.placement(spec.core_shape.max_extent)
        if self.run_length <= g["s_in"]:
            raise AssemblyError(
                f"run_length must exceed {g['s_in']:.4g} at {self.angle:g}° "
                f"(R·(tan(angle/2) + {_IN_MARGIN:g}): the inlet station clears "
                f"the daughters)",
                code="run_length_too_short", where={"field": "run_length"}, value=self.run_length,
                limit={"min_exclusive": float(g["s_in"])},
                hint=f"run_length > {g['s_in']:.4g}")
        if self.branch_length <= g["s_out"]:
            raise AssemblyError(
                f"branch_length must exceed {g['s_out']:.4g} at {self.angle:g}° "
                f"(R·(cot(angle/2) + {_OUT_MARGIN:g}): the daughter stations "
                f"clear each other)",
                code="branch_length_too_short", where={"field": "branch_length"},
                value=self.branch_length, limit={"min_exclusive": float(g["s_out"])},
                hint=f"branch_length > {g['s_out']:.4g}")
        for name in _COUNTS:
            n = getattr(self, name)
            if n is None:
                raise AssemblyError(f"Wye: {name}=None is resolved by Assembly.add(); "
                                    f"add the fitting to an assembly",
                                    code="fitting_not_resolved", where={"field": name},
                                    hint="add the fitting to an assembly")
            if n < 1:
                raise AssemblyError("layer counts must be >= 1",
                                    code="count_below_minimum", where={"field": name}, value=n,
                                    limit={"min": 1})

    def _check_shells(self, spec: PipeSpec) -> None:
        """Shelled wyes: the narrowest angle and the total thickness
        (``limits.WYE_SHELL_*``, task 0053)."""
        if self.angle < limits.WYE_SHELL_MIN_ANGLE:
            raise AssemblyError(
                f"Wye angle {self.angle:g}° with shells is below "
                f"WYE_SHELL_MIN_ANGLE {limits.WYE_SHELL_MIN_ANGLE:g}°: the shell "
                f"cells' quality collapses (single-layer wyes go down to "
                f"{ANGLE_RANGE[0]:g}°)",
                code="wye_shell_angle_below_minimum", where={"field": "angle"}, value=self.angle,
                limit="WYE_SHELL_MIN_ANGLE",
                hint=f"angle >= {limits.WYE_SHELL_MIN_ANGLE:g}°, or no shells")
        R = spec.core_shape.max_extent
        T = circle_radius(spec.outlines[-1]) - R
        h = math.radians(self.angle) / 2
        allowed = R * min(limits.WYE_SHELL_TAN_FACTOR * math.tan(h), limits.WYE_SHELL_MAX)
        if T > allowed:
            wider = math.degrees(2 * math.atan(T / (R * limits.WYE_SHELL_TAN_FACTOR)))
            hint = f"total shell thickness <= {allowed:.4g}"
            if T <= R * limits.WYE_SHELL_MAX and wider <= ANGLE_RANGE[1]:
                hint += f", or angle >= {math.ceil(wider * 10) / 10:g}°"
            raise AssemblyError(
                f"Wye at {self.angle:g}°: total shell thickness {T:.4g} "
                f"({T / R:.3g} R) exceeds the limit {allowed:.4g} ({allowed / R:.3g} R "
                f"= R · min({limits.WYE_SHELL_TAN_FACTOR:g} tan(angle/2), "
                f"{limits.WYE_SHELL_MAX:g})): the daughters' shells fold where they "
                f"meet",
                code="wye_shells_too_thick", value=float(T), limit={"max": float(allowed)},
                hint=hint)

    def layout(self, frames: list[Frame], spec: PipeSpec) -> BlockLayout:
        """The wye's block layout at *frames* (inlet, left, right) for
        *spec*, from a bounded cache keyed on their values (task 0112): the
        wall curves cost about 0.45 s a layout, and ``cell_count``,
        ``validate``, ``resolve`` and ``fill`` each ask for one.  Each call
        gets its own deep copy, because ``fill`` binds faces into it."""
        key = _layout_key(self, frames, spec)
        with _LAYOUTS_LOCK:
            hit = _LAYOUTS.get(key)
            if hit is not None:
                _LAYOUTS.move_to_end(key)
        if hit is None:
            hit = self._layout(frames, spec)
            with _LAYOUTS_LOCK:
                _LAYOUTS[key] = hit
                while len(_LAYOUTS) > LAYOUT_CACHE_SIZE:
                    _LAYOUTS.popitem(last=False)
        return copy.deepcopy(hit)

    def _layout(self, frames: list[Frame], spec: PipeSpec) -> BlockLayout:
        """The wye's blocks (RESEARCH §4.4, the hub-and-crotch redesign),
        in declaration order: the port faces and stations
        (:func:`_lay_wye_stations`), the straight runs
        (:func:`_lay_wye_runs`), the crotch corners
        (:func:`_lay_crotch_corners`), the daughters' and hub's edges
        (:func:`_lay_daughter_edges`), the crotch patch
        (:func:`_lay_crotch_patch`), and the blocks
        (:func:`_lay_wye_blocks`).  Declared in the rolled inlet frame;
        fill() binds the inlet face (built unrolled) with the corner
        shift.  Outlets are rolled already."""
        A, L, Rp = rolled(frames[0], self.roll), frames[1], frames[2]
        g = _WyeGeometry.of(self, frames[0], spec)
        lay = BlockLayout()
        _lay_wye_stations(lay, g, (A, L, Rp), spec)
        _lay_wye_runs(lay, g, self.n_run, self.n_branch)
        _lay_crotch_corners(lay, g)
        _lay_daughter_edges(lay, g, self.n_split)
        _lay_crotch_patch(lay, g, self.angle)
        _lay_wye_blocks(lay, g, spec)
        # Plate fillings of these long curved faces sag up to 0.66 R and
        # are not mirror-symmetric; pinned to points on the wall they are
        # fragile (OCC rebuilds shared edges).  Stretch B-spline fillings
        # are valid at every angle and symmetric (task 0030 notes).
        lay.filling = "Stretch"
        # the wall's and shell boundaries' nodes are put on them by
        # projection (decision 0029); no OCC surface through wall points
        # stays conformal (task 0051)
        lay.walls = {l: self.wall(frames[0], spec, radius=g.Rl[l]) for l in g.levels}
        lay.pin_walls = False
        return lay

    # -- contract -----------------------------------------------------

    def validate(self, frames: list[Frame], spec: PipeSpec) -> list[str]:
        """Raise ValueError if invalid; return warnings (a layout whose
        predicted min corner SJ is below ``PREDICTED_SJ_MIN``: the narrow
        single-layer wyes, task 0053).  The reject tier is off for the
        wye until its layout redesign."""
        self.check(spec)
        check_port_pairs(self, [spec] + [s for _, s in self.ports(frames[0], spec)])
        check_port_frames(self, [f for f, _ in self.ports(frames[0], spec)], frames[1:],
                          self.run_length)
        try:
            sj = self.layout(frames, spec).validate()["min_corner_sj"]
        except LayoutError as e:
            raise AssemblyError.wrap(e, f"block layout invalid: {e}",
                                     code="block_layout_invalid") from None
        found = nonorth_tiers(self, frames, spec, lambda: self.layout(frames, spec), WYE_BLOCKS,
                              WYE_HINT, reject=False)
        if sj < limits.PREDICTED_SJ_MIN:
            return found + [f"Wye at {self.angle:g}°: predicted min corner scaled Jacobian "
                    f"{sj:.3g} is below PREDICTED_SJ_MIN {limits.PREDICTED_SJ_MIN:g} "
                    f"(narrow wyes; the layout redesign is planned)"]
        return found

    #: its meshed cells get the reject tier alone (decision 0090, task
    #: 0281): the predicted SJ misses the meshed one by up to 7×, and the
    #: 0.1–0.3 band is the template's ceiling until its redesign.  Private,
    #: so outside the 1.0 promise
    _meshed_sj_reject_only = True

    def _meshed_sj_hint(self, spec: PipeSpec) -> str:
        """What to try when the meshed wye falls below ``PREDICTED_SJ_MIN``,
        from the measured cases (RESEARCH §4.5, §7.21b)."""
        head = f"the wye at {self.angle:g}° with n_arc {spec.n_arc}"
        if self.angle < 45:
            return (f"{head}: a wider angle (45° meshes at 0.133 at n_arc 8, bare; a 30° "
                    f"wye stays near 0.065 at any density)")
        if self.angle >= 90:
            return (f"{head}: fewer radial cells against n_arc (at 120°, single layer, "
                    f"n_radial above 0.1 was at most 10 at n_arc 8, 6 at 16 and 4 at 32), "
                    f"or a smaller n_arc (RESEARCH §7.21b)")
        return (f"{head}: fewer radial cells against n_arc, or a smaller n_arc "
                f"(RESEARCH §7.21b)")

    def meshed_nonorth_check(self, spec: PipeSpec) -> bool:
        """Every wye (task 0104), on the outline tiers, warning only above
        the maximum until its layout redesign (``meshed_nonorth_reject``)."""
        return True

    meshed_nonorth_reject = False

    def meshed_nonorth_hint(self, spec: PipeSpec) -> str:
        """What to try when the meshed wye's non-orthogonality is high."""
        return WYE_HINT

    def predicted_nonorth(self, frames: list[Frame], spec: PipeSpec) -> float:
        """``validate()``'s predicted worst non-orthogonality (cached)."""
        return predicted_angle(self, frames, spec, lambda: self.layout(frames, spec))

    def cell_count(self, frames: list[Frame], spec: PipeSpec) -> int:
        """Exact hex count of the block layout (pure; DESIGN P4)."""
        return self.layout(frames, spec).cell_count()

    def fill(self, faces: list[LayeredCrossSection], frames: list[Frame],
             spec: PipeSpec) -> FillResult:
        """The wye's blocks between its ports' *faces*: the layout, with the
        inlet's face bound across the roll's corner shift."""
        lay = self.layout(frames, spec)
        shift = corner_shift(rolled(frames[0], self.roll), frames[0], spec)
        for prefix, face in zip("ALR", faces):
            bind_face(lay, prefix, face, shift if prefix == "A" else 0)
        return lay.realise(spec.layer_names)


# -- the wye's layout, in steps (Wye._layout) -----------------------------

@dataclass(frozen=True)
class _WyeGeometry:
    """What the wye's layout steps share: the hub origin *o*, inlet axis
    *n*, up *u*, the daughters' axes *dl*, *dr* and their crotch-side
    normals (*right_l* the crotch side of d_L, *right_r* the outer side
    of d_R), the main radius *R* and per level *Rl* (wall and shell
    boundaries), the placement *pl* (``Wye.placement``), the wall
    skeleton *sk*, and the three stations' frames."""

    o: np.ndarray
    n: np.ndarray
    u: np.ndarray
    dl: np.ndarray
    dr: np.ndarray
    right_l: np.ndarray
    right_r: np.ndarray
    R: float
    levels: range
    Rl: dict
    pl: dict
    sk: Skeleton
    sa: Frame
    sl: Frame
    sr: Frame

    @classmethod
    def of(cls, wye: "Wye", inlet: Frame, spec: PipeSpec) -> "_WyeGeometry":
        """The geometry of *wye* at *inlet* for *spec*."""
        R = spec.core_shape.max_extent
        levels = range(1, len(spec.layer_names) + 1)            # wall and shell boundaries
        o, n, u, dl, dr = wye._axes(inlet)
        pl = wye.placement(R)
        sk = wye.skeleton(inlet, spec)
        return cls(o=o, n=n, u=u, dl=dl, dr=dr,
                   right_l=np.cross(dl, u), right_r=np.cross(dr, u),
                   R=R, levels=levels, Rl={l: R + t for l, t in zip(levels, thicknesses(spec))},
                   pl=pl, sk=sk,
                   sa=Frame(o - pl["s_in"] * n, n, u),
                   sl=Frame(o + pl["s_out"] * dl, dl, u),
                   sr=Frame(o + pl["s_out"] * dr, dr, u))


def _at(name: str):
    """Vertex keys of station *name*: ``(level, corner) -> key``."""
    return lambda l, k: (name, l, k)


def _F(k: int):
    """Crotch corner *k* on the core square."""
    return ("F", 0, k)


def _W(k: int, l: int = 1):
    """Crotch corner *k* at level *l* (the wall, or a shell boundary)."""
    return ("W", l, k)


def _lay_wye_stations(lay: BlockLayout, g: _WyeGeometry, ports, spec: PipeSpec) -> None:
    """The port faces A, L, R, and the internal stations Sa, SL, SR with
    their arcs at every level."""
    for name, fr in zip(("A", "L", "R"), ports):
        face_vertices(lay, name, fr, spec)
    for name, fr in (("Sa", g.sa), ("SL", g.sl), ("SR", g.sr)):
        face_vertices(lay, name, fr, spec, port=False)
        for l in g.levels:
            for k in range(4):
                lay.edge((name, l, k), (name, l, (k + 1) % 4),
                         ArcAbout(tuple(fr.position)))


def _lay_wye_runs(lay: BlockLayout, g: _WyeGeometry, n_run: int | None,
                  n_branch: int | None) -> None:
    """Straight runs, port to station: generators of the cylinder are
    straight lines."""
    for lvl in (0, *g.levels):
        for k in range(4):
            lay.edge(("A", lvl, k), ("Sa", lvl, k), divisions=n_run)
            lay.edge(("SL", lvl, k), ("L", lvl, k), divisions=n_branch)
            lay.edge(("SR", lvl, k), ("R", lvl, k), divisions=n_branch)


def _wye_crotch(g: _WyeGeometry) -> dict:
    """Crotch corner *k*: ``(daughter axis, side, ±1 above or below the
    plane)``; k follows the hub's back face."""
    return {0: (g.dr, -g.right_r, +1), 3: (g.dr, -g.right_r, -1),
            1: (g.dl, +g.right_l, +1), 2: (g.dl, +g.right_l, -1)}


def _lay_crotch_corners(lay: BlockLayout, g: _WyeGeometry) -> None:
    """Crotch corners: F on the core square at ``t_hub`` along each
    daughter; W on the wall at ``t_crotch``, ``_W_OFFSET``·R from the
    mirror plane, both 45° above or below the plane.  Shell levels: the
    same corner, further out along the same ray from the daughter axis
    (task 0053; growing t with the level as the tee does folds more
    wyes)."""
    t, tf = g.pl["t_crotch"], g.pl["t_hub"]
    for k, (d, side, z) in _wye_crotch(g).items():
        radial = (side + z * g.u) / math.sqrt(2)
        lay.vertex(("F", 0, k), g.o + tf * d + oh.inner_radius(g.R) * radial)
        for l in g.levels:
            lay.vertex(("W", l, k), g.o + t * d + g.Rl[l] * radial)
            lay.edge(("F", 0, k) if l == 1 else ("W", l - 1, k), ("W", l, k))


def _lay_daughter_edges(lay: BlockLayout, g: _WyeGeometry, n_split: int | None) -> None:
    """The daughter cores' edges and the hub's top and bottom.  Outer
    edges bend from n to d (Hermite, *n_split* divisions on the core);
    crotch edges run along d from the crotch corners (a cylinder
    generator: exact).  The hub's top and bottom run from the Sa corners
    to the crotch corners on a chord pushed onto the wall (a Hermite
    arriving along d overshoots across the mirror plane and crosses its
    mirror image)."""
    def P(v):
        """Vertex *v*'s coordinates."""
        return lay.coords[v]
    a, l_, r_ = _at("Sa"), _at("SL"), _at("SR")
    for (d, st, outer, crotch_k) in ((g.dr, r_, ((0, 0), (3, 3)), ((0, 1), (3, 2))),
                                     (g.dl, l_, ((1, 1), (2, 2)), ((1, 0), (2, 3)))):
        for ka, ks in outer:
            lay.edge(a(0, ka), st(0, ks), Spline(tuple(map(tuple, _hermite(
                P(a(0, ka)), P(st(0, ks)), g.n, d)))), divisions=n_split)
            for l in g.levels:
                lay.edge(a(l, ka), st(l, ks), g.sk.curve(_hermite(
                    P(a(l, ka)), P(st(l, ks)), g.n, d), g.Rl[l]))
        for kf, ks in crotch_k:
            lay.edge(_F(kf), st(0, ks))
            for l in g.levels:
                lay.edge(_W(kf, l), st(l, ks))      # a cylinder generator: exact
    for l in g.levels:
        for k in range(4):
            lay.edge(a(l, k), _W(k, l), g.sk.curve(
                np.linspace(P(a(l, k)), P(_W(k, l)), _SAMPLES + 2)[1:-1], g.Rl[l]))


def _lay_crotch_patch(lay: BlockLayout, g: _WyeGeometry, angle: float) -> None:
    """The crotch patch's edges at every level.  Top and bottom: from
    each W along its daughter's cylinder to the crease at ``_KINK``
    elevation, where the two halves meet (C0, so a polyline; RESEARCH
    §4.3b).  Sides: around each daughter's crotch side, bulging
    ``_BULGE``·R past the apex."""
    def on_daughter(d, side, t_, phi, rho):
        """The point *t_* along daughter axis *d*, at radius *rho* and angle
        *phi* from its *side*, towards ``u``."""
        return g.o + t_ * d + rho * (math.cos(phi) * side + math.sin(phi) * g.u)
    t = g.pl["t_crotch"]
    m = _SAMPLES // 2
    h = math.radians(angle) / 2
    for l in g.levels:
        rho = g.Rl[l]
        t_apex = rho * math.cos(h) / math.sin(h)   # the offset crease's apex
        for k0, k1, z in ((0, 1, +1), (3, 2, -1)):
            # straight in (t, φ) on each daughter's cylinder, W → crease
            phi_k = z * math.radians(_KINK)
            t_k = t_apex * math.cos(phi_k)
            frac = np.linspace(0.0, 1.0, m + 2)[1:]
            ts = t + (t_k - t) * frac
            ps = z * math.pi / 4 + (phi_k - z * math.pi / 4) * frac
            half_r = [on_daughter(g.dr, -g.right_r, a_, b_, rho) for a_, b_ in zip(ts, ps)]
            half_l = [on_daughter(g.dl, g.right_l, a_, b_, rho)
                      for a_, b_ in zip(ts, ps)][:-1]
            lay.edge(_W(k0, l), _W(k1, l),
                     Polyline(tuple(map(tuple, half_r + half_l[::-1]))))
        t_mid = max(t, t_apex) + g.R * _BULGE
        for k0, k1, d, side in ((0, 3, g.dr, -g.right_r), (1, 2, g.dl, g.right_l)):
            phi = np.linspace(-np.pi / 4, np.pi / 4, _SAMPLES + 2)[1:-1]
            tt = t + (t_mid - t) * np.cos(2 * phi)
            pts = [on_daughter(d, side, ti, f, rho) for ti, f in zip(tt, phi)]
            lay.edge(_W(k0, l), _W(k1, l), g.sk.curve(pts[::-1], rho))    # top → bottom


def _lay_wye_blocks(lay: BlockLayout, g: _WyeGeometry, spec: PipeSpec) -> None:
    """The wye's blocks: the runs (port patch to station patch), the hub
    and daughter cores, then per ring face of the core (hub top and
    bottom, crotch, each daughter's outer, top, crotch and bottom) its
    block to the wall and one per shell, between levels l − 1 and l."""
    names = spec.layer_names
    fluid = names[0]
    a, l_, r_ = _at("Sa"), _at("SL"), _at("SR")
    for mat, cyc in face_patches("A", spec):
        lay.block(list(cyc) + [a(lv, k) for (_, lv, k) in cyc], mat)
    for st, port in ((l_, "L"), (r_, "R")):
        for mat, cyc in face_patches(port, spec):
            lay.block([st(lv, k) for (_, lv, k) in cyc] + list(cyc), mat)
    F = _F
    lay.block([a(0, 0), a(0, 1), a(0, 2), a(0, 3), F(0), F(1), F(2), F(3)], fluid)
    lay.block([a(0, 0), a(0, 3), F(3), F(0), r_(0, 0), r_(0, 3), r_(0, 2), r_(0, 1)], fluid)
    lay.block([a(0, 1), a(0, 2), F(2), F(1), l_(0, 1), l_(0, 2), l_(0, 3), l_(0, 0)], fluid)

    def lift(v, l):
        """Ring vertex *v* lifted to level *l*: a station's own corner, or the
        crotch corner W at that level."""
        return (v[0], l, v[2]) if v[0] in ("Sa", "SL", "SR") else _W(v[2], l)
    rings = [
        (a(0, 0), a(0, 1), F(1), F(0)),             # hub top
        (a(0, 3), a(0, 2), F(2), F(3)),             # hub bottom
        (F(0), F(1), F(2), F(3)),                   # crotch
        (a(0, 0), a(0, 3), r_(0, 3), r_(0, 0)),     # D_R outer
        (a(0, 0), F(0), r_(0, 1), r_(0, 0)),        # D_R top
        (F(0), F(3), r_(0, 2), r_(0, 1)),           # D_R crotch
        (a(0, 3), F(3), r_(0, 2), r_(0, 3)),        # D_R bottom
        (a(0, 1), a(0, 2), l_(0, 2), l_(0, 1)),     # D_L outer
        (a(0, 1), F(1), l_(0, 0), l_(0, 1)),        # D_L top
        (F(1), F(2), l_(0, 3), l_(0, 0)),           # D_L crotch
        (a(0, 2), F(2), l_(0, 3), l_(0, 2)),        # D_L bottom
    ]
    for quad in rings:
        lay.block(list(quad) + [lift(v, 1) for v in quad], fluid)
        for l, material in zip(g.levels[1:], names[1:]):
            lay.block([lift(v, l - 1) for v in quad] + [lift(v, l) for v in quad],
                      material)
