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
Fittings — fills between existing interface faces (DESIGN.md §6, rule A2).

Every fitting implements the contract:

``ports(inlet, spec)``      Topology.  Poses and types of the outlet ports,
                            computed from the inlet frame.  Pure numpy.
``validate(frames, spec)``  Topology.  Raise ``ValueError`` if the fitting
                            cannot be built between these frames.
``fill(faces, frames, spec)``
                            Realisation.  Build *internal* entities only,
                            between the given existing port faces.

The single-path fittings here are sweeps (DESIGN.md §6.1): each describes
its ``Path`` and inherits ``validate`` / ``fill`` from ``Sweep``.
"""

from __future__ import annotations
import math
import warnings
from dataclasses import KW_ONLY, dataclass, replace
from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, Self

import numpy as np

from ..errors import HexmeshWarning, required
from ..types import Vec3Like
from ..core.cross_section import LayeredCrossSection
from .errors import AssemblyError, AssemblyTypeError
from ..core.shape import BlendShape, as_outline, as_rect
from ..core.params import param
from ..core.spec import PipeSpec
from .interface import (Frame, check_outlines, half_extent, outer_radius, roll_mismatch,
                        rolled, rotate, toward_roll)
from . import limits
from .limits import RADIANS_WARNING_BELOW
from .profile import CHORD_TOL, Profile, RadiusProfile, hint_for
from .sweep import MAX_CHORD_TURN, Arc, FillResult, Path, Sweep, _check_n_layers

# No __all__: hexmesh and hexmesh.assembly are the promised paths to the
# fittings (task 0150, row 9).


# Input-only field: resolved by Assembly.add() and never saved (intent.py).
class _Toward:
    """``toward=``: an absolute direction to turn toward, resolved to
    ``roll`` from the inlet frame by :meth:`resolve` (decision 0024).
    :meth:`resolve` also warns on an angle that looks like radians."""

    if TYPE_CHECKING:       # the fields of the fittings it mixes into
        toward: Vec3Like | None
        roll: float
        angle: float

    def resolve(self, inlet: Frame, spec: PipeSpec, axial_cell: float | None = None,
                outlet: Frame | None = None) -> Self:
        fitting = self
        if self.toward is not None:
            name = type(self).__name__
            if self.roll != 0:
                raise AssemblyError(f"{name}: give roll or toward, not both",
                                    code="roll_and_toward_conflict", where={"field": "toward"})
            if self.angle < 0:
                raise AssemblyError(f"{name}: toward needs a positive angle (a negative "
                                    f"angle turns away from it), got {self.angle!r}",
                                    code="toward_needs_positive_angle", where={"field": "angle"},
                                    value=self.angle, limit={"min_exclusive": 0})
            # every class _Toward mixes into is a dataclass, and Sweep follows it in its bases
            fitting = replace(self, roll=toward_roll(inlet, self.toward), toward=None)  # type: ignore[type-var]
        fitting = super(_Toward, fitting).resolve(inlet, spec, axial_cell, outlet)  # type: ignore[misc]
        if 0 < abs(fitting.angle) < RADIANS_WARNING_BELOW:
            # stacklevel: here, _graph._resolved, _graph.add/close, Assembly.add/close,
            # the caller (task 0136)
            warnings.warn(
                HexmeshWarning(f"{type(fitting).__name__} angle {fitting.angle:g}° is below "
                               f"{RADIANS_WARNING_BELOW:.3g}°: angles are in degrees "
                               f"(looks like radians?)",
                               code="angle_looks_like_radians", where={"field": "angle"},
                               value=fitting.angle, limit="RADIANS_WARNING_BELOW"), stacklevel=5)
        return fitting

    def check_resolved(self) -> None:
        if self.toward is not None:
            raise AssemblyError(f"{type(self).__name__}: toward is resolved by "
                                "Assembly.add(); add the fitting to an assembly",
                                code="fitting_not_resolved", where={"field": "toward"},
                                hint="add the fitting to an assembly")


# ---------------------------------------------------------------------------
# Straight
# ---------------------------------------------------------------------------

def _check_length(fitting) -> None:
    """``size_not_positive`` unless *fitting*'s ``length`` is positive."""
    if fitting.length <= 0:
        raise AssemblyError(f"length must be positive, got {fitting.length!r}",
                            code="size_not_positive", where={"field": "length"},
                            value=fitting.length, limit={"min_exclusive": 0})


@dataclass(frozen=True)
class Straight(Sweep):
    """Straight pipe run between two parallel interfaces.

    *axial_grading* is the ratio of consecutive axial cell lengths, inlet →
    outlet (1 = uniform; > 1 refines toward the inlet).

    *stack_changes* ends or starts outer layers inside the run (decision
    0006): each ``(i, spec)`` gives the stack from axial cell *i* on
    (``0 < i < n_layers``).  ``((3, bare), (7, insulated))`` with
    ``n_layers=10`` leaves a bare gap of cells 3–6.  The outlet port carries
    the last stack.

    *twist* (degrees, either sign) rotates the cross-section about the axis,
    linearly in the axial distance from inlet to outlet: the outlet's ``up``
    is the inlet's rolled by *twist* (decision 0031, task 0062).  A twisted
    run has a station at every axial layer, so every node lies on an exact
    station face.
    """

    strategies = frozenset({0, 1})   # switch classes it bridges (DESIGN A4)
    handles_arcs = True              # a circle's unequal arcs (task 0147)

    length:   float = param("length", "axial length", exclusiveMinimum=0)
    _: KW_ONLY
    n_layers: int | None = param(
        "cells", "axial layers; None resolves from the assembly's axial_cell", default=None,
        minimum=1)
    axial_grading: float = param(
        "1", "ratio of consecutive axial cell lengths, inlet → outlet (1 = uniform)", default=1.0,
        exclusiveMinimum=0)
    stack_changes: Sequence[tuple[int, PipeSpec]] = param(
        "-",
        "(i, spec) pairs ending or starting outer layers from axial cell i on (decision 0006)",
        default=())
    twist: float = param(
        "deg", "rotation of the section about the axis, inlet → outlet, linear along it",
        default=0.0)

    def ports(self, inlet: Frame, spec: PipeSpec) -> list[tuple[Frame, PipeSpec]]:
        out = Frame(inlet.position + self.length * inlet.normal,
                    inlet.normal, inlet.up)
        if self.twist:
            out = rolled(out, self.twist)
        return [(out, self.outlet_spec(spec))]

    def check(self, spec: PipeSpec) -> None:
        super().check(spec)
        _check_length(self)
        if self.twist and self.layer_twist() > limits.STRAIGHT_TWIST_MAX + 1e-9:
            raise AssemblyError(
                f"Straight: twist {self.twist:g}° rolls one axial layer by "
                f"{self.layer_twist():.3g}°, above STRAIGHT_TWIST_MAX "
                f"{limits.STRAIGHT_TWIST_MAX:g}°: its side faces warp by about as much",
                code="twist_per_layer_above_maximum", where={"field": "n_layers"},
                value=self.layer_twist(), limit="STRAIGHT_TWIST_MAX",
                hint=f"n_layers >= {self.layers_for(limits.STRAIGHT_TWIST_MAX)}")

    def layer_twist(self, n: int | None = None) -> float:
        """The largest roll of one axial layer, degrees: the longest layer's,
        when graded (the roll is linear in the axial distance)."""
        u = self.fractions(self._n_layers if n is None else n)
        return abs(self.twist) * float(np.diff(u).max())

    def layers_for(self, roll: float) -> int:
        """The fewest axial layers whose largest roll is at most *roll*."""
        n = max(1, math.ceil(abs(self.twist) / roll - 1e-9))
        while self.layer_twist(n) > roll + 1e-9 and n < limits.MAX_RESOLVED_LAYERS:
            n += 1
        return n

    def layers_ok(self, n: int, inlet: Frame, spec: PipeSpec,
                  outlet: Frame | None = None) -> bool:
        return self.layer_twist(n) <= limits.STRAIGHT_TWIST_WARN + 1e-9

    def validate(self, frames: list[Frame], spec: PipeSpec) -> list[str]:
        super().validate(frames, spec)
        return self._twist_quality(spec) if self.twist else []

    def _twist_quality(self, spec: PipeSpec) -> list[str]:
        """The twist's tiers (task 0062): its roll per layer (face warp;
        more layers lower it), and its wall shear, atan(R · twist / length),
        through the predicted-quality tiers where the section alone passes
        them (only a longer run or a smaller twist lowers it).  Raises below
        the error tiers; returns the warnings."""
        from .section_quality import section_quality, twist_quality
        u = np.diff(self.fractions(self._n_layers))
        k = int(np.argmax(u))
        sj, nonorth, _ = twist_quality(spec, self.twist * u[k], self.length * u[k])
        layers = section_quality(spec)
        own_sj = min(q.min_sj for q in layers)
        own_no = max(q.max_non_ortho for q in layers)
        out = []
        roll = self.layer_twist()
        if roll > limits.STRAIGHT_TWIST_WARN + 1e-9:
            out.append(f"twist {self.twist:g}° rolls one axial layer by {roll:.3g}°, above "
                       f"STRAIGHT_TWIST_WARN {limits.STRAIGHT_TWIST_WARN:g}°: its side faces "
                       f"warp by about as much; n_layers "
                       f">= {self.layers_for(limits.STRAIGHT_TWIST_WARN)} reaches it")
        for sj_name, no_name, code in (
                ("PREDICTED_SJ_MIN", "OUTLINE_NONORTH_MAX", "predicted_sj_below_minimum"),
                ("PREDICTED_SJ_WARN", "OUTLINE_NONORTH_WARN", None)):
            sj_tier, no_tier = getattr(limits, sj_name), getattr(limits, no_name)
            # only the tiers the section alone passes: its own warnings are its own
            sj_tier = sj_tier if own_sj >= sj_tier else None
            no_tier = no_tier if own_no <= no_tier else None
            bad = []
            if sj_tier is not None and sj < sj_tier:
                bad.append((f"predicted corner scaled Jacobian {sj:.3f} is below "
                            f"{sj_name} {sj_tier:g}", sj, sj_name, code))
            if no_tier is not None and nonorth > no_tier:
                bad.append((f"predicted non-orthogonality {nonorth:.1f}° is above "
                            f"{no_name} {no_tier:g}°", nonorth, no_name,
                            code and "predicted_nonorth_above_maximum"))
            if not bad:
                continue
            rate = 0.99 * self._twist_rate(spec, sj_tier, no_tier)   # a margin for rounding
            hint = (f"length >= {abs(self.twist) / rate:.4g} or |twist| <= "
                    f"{rate * self.length:.4g}° (n_layers doesn't change it: the shear "
                    f"is the twist per length)")
            msg = "; ".join(m for m, *_ in bad) + f": the twist shears the wall cells; {hint}"
            if code is not None:
                _, value, name, c = bad[0]
                if c == "predicted_sj_below_minimum":
                    raise AssemblyError(msg, code="predicted_sj_below_minimum",
                                        where={"field": "twist"}, value=float(value),
                                        limit=name, hint=hint)
                raise AssemblyError(msg, code="predicted_nonorth_above_maximum",
                                    where={"field": "twist"}, value=float(value),
                                    limit=name, hint=hint)
            out.append(msg)
            break
        return out

    @classmethod
    def _shortest_twisted(cls, spec: PipeSpec, twist: float,
                         at_least: float = 0.0) -> tuple[float, int] | None:
        """The shortest uniform ``Straight(length, n_layers=n)`` on *spec*,
        at least *at_least* long, that takes *twist* (degrees) with no twist
        warning: a roll per layer within ``STRAIGHT_TWIST_WARN``, and a twist
        per length whose wall shear passes the warn tiers the section itself
        passes (as :meth:`_twist_quality`).  ``(length, n)``, the length
        rounded up to three figures; ``None`` if no length passes (task
        0129)."""
        from .section_quality import section_quality
        layers = section_quality(spec)
        sj_tier = limits.PREDICTED_SJ_WARN
        no_tier = limits.OUTLINE_NONORTH_WARN
        sj_tier = sj_tier if min(q.min_sj for q in layers) >= sj_tier else None
        no_tier = no_tier if max(q.max_non_ortho for q in layers) <= no_tier else None
        # _twist_rate searches below the probe's own twist per length: a probe
        # a thousandth of the radius long starts it far above any that passes
        probe = cls(1e-3 * outer_radius(spec), n_layers=1, twist=twist)
        rate = 0.99 * probe._twist_rate(spec, sj_tier, no_tier)     # a margin for rounding
        if rate <= 0:
            return None
        length = max(abs(twist) / rate, at_least)
        e = math.floor(math.log10(length)) - 2
        length = math.ceil(length / 10 ** e - 1e-9) * 10 ** e
        length = float(f"{length:.3g}")
        n = replace(probe, length=length).layers_for(limits.STRAIGHT_TWIST_WARN)
        return length, n

    def _twist_rate(self, spec: PipeSpec, min_sj: float | None = None,
                    max_nonorth: float | None = None) -> float:
        """The largest twist per length, degrees per unit length, whose
        predicted quality passes the tier: the shear depends on it alone."""
        from .section_quality import twist_quality
        hi = abs(self.twist) / self.length
        # a short probe layer, rolled at most 5°: the shear alone
        dz = min(0.25 * outer_radius(spec), 5.0 / hi)

        def ok(rate):
            sj, nonorth, _ = twist_quality(spec, rate * dz, dz)
            return (min_sj is None or sj >= min_sj) and (max_nonorth is None
                                                         or nonorth <= max_nonorth)
        lo = 0.0
        for _ in range(40):
            mid = 0.5 * (lo + hi)
            lo, hi = (mid, hi) if ok(mid) else (lo, mid)
        return lo

    def path(self, a: Frame, b: Frame, spec: PipeSpec) -> Path:
        if self.twist:
            # a station per layer, rolled in proportion to its distance
            u = self.fractions(self._n_layers)
            frames = [a] + [rolled(Frame(a.position + (b.position - a.position) * f,
                                         a.normal, a.up), self.twist * f)
                            for f in u[1:-1]] + [b]
            return self.stacked(Path(frames, [1] * self._n_layers, twisted=True), spec)
        if not self.stack_changes:
            return Path([a, b], [self._n_layers], axial_grading=self.axial_grading)
        # A station at each change; graded sub-slabs continue the same
        # progression, so the nodes are those of the unsplit run.
        cuts = [0] + [i for i, _ in self.stack_changes] + [self._n_layers]
        u = self.fractions(self._n_layers)
        frames = [a] + [Frame(a.position + (b.position - a.position) * u[i],
                              a.normal, a.up) for i in cuts[1:-1]] + [b]
        path = Path(frames, list(np.diff(cuts)), axial_grading=self.axial_grading)
        return self.stacked(path, spec)


# ---------------------------------------------------------------------------
# Bend
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Bend(_Toward, Sweep):
    """Circular-arc bend whose mesh nodes lie exactly on the true geometry.

    A station is placed at every axial layer and stations are joined by
    circular arcs about the bend axis, so every mesh node lies on a station
    face or an axial arc and wall nodes are exactly on the torus.

    (Exact OCC side surfaces via trimmed revolutions were tried and rejected:
    OCC fails to trim revolutions of the off-centre inner-square arcs and,
    at large angles, re-creates boundary curves instead of reusing them.)

    Parameters
    ----------
    radius : float
        Centreline bend radius [m]; must exceed the pipe outer radius.
    angle : float
        Bend angle in degrees.
    n_layers : int
        Total hex layers along the arc.
    roll : float
        Bend-plane rotation about the pipe axis in degrees
        (0 = bend toward ``up``).
    toward : 3-vector, optional
        Absolute direction to turn toward, instead of *roll*: its
        component across the inlet sets ``roll`` when the bend is added
        (only ``roll`` is saved).
    axial_grading : float
        Ratio of consecutive axial cell lengths, inlet → outlet (1 =
        uniform; > 1 refines toward the inlet).  Stations are spaced accordingly.
    stack_changes : tuple
        ``(i, spec)`` pairs ending or starting outer layers from axial cell
        *i* on, as for ``Straight`` (decision 0006).
    """

    strategies = frozenset({0, 1})   # switch classes it bridges (DESIGN A4)
    handles_arcs = True              # a circle's unequal arcs (task 0147)

    radius:   float = param(
        "length", "centreline radius; above the pipe's outer radius", exclusiveMinimum=0)
    angle:    float = param(
        "deg", "turn angle; nonzero (below RADIANS_WARNING_BELOW it is probably radians)",
        exclusiveMinimum=-360, exclusiveMaximum=360, limit="RADIANS_WARNING_BELOW")
    _: KW_ONLY
    n_layers: int | None = param(
        "cells", "axial layers; None resolves from the assembly's axial_cell", default=None,
        minimum=1)
    roll:     float = param(
        "deg", "bend-plane rotation about the inlet axis (0 = toward the inlet's up)",
        default=0.0)
    axial_grading: float = param(
        "1", "ratio of consecutive axial cell lengths, inlet → outlet (1 = uniform)", default=1.0,
        exclusiveMinimum=0)
    stack_changes: Sequence[tuple[int, PipeSpec]] = param(
        "-",
        "(i, spec) pairs ending or starting outer layers from axial cell i on (decision 0006)",
        default=())
    toward:   Vec3Like | None = param(
        "direction", "absolute direction to turn toward, instead of roll (input only: roll is saved)",
        input=True)

    def centreline_length(self, inlet: Frame, spec: PipeSpec,
                          outlet: Frame | None = None) -> float:
        return self.radius * math.radians(abs(self.angle))

    def layers_ok(self, n: int, inlet: Frame, spec: PipeSpec,
                  outlet: Frame | None = None) -> bool:
        # a slab turning 180° has antiparallel faces (corners.frame_offset)
        return abs(self.angle) / n < limits.MAX_SLAB_TURN - 1e-9

    def _axis_centre(self, inlet: Frame) -> tuple[np.ndarray, np.ndarray]:
        phi = math.radians(self.roll)
        axis = math.cos(phi) * inlet.right - math.sin(phi) * inlet.up
        centre = inlet.position + self.radius * (
            math.cos(phi) * inlet.up + math.sin(phi) * inlet.right
        )
        return axis, centre

    def _rotated(self, inlet: Frame, angle_deg: float) -> Frame:
        axis, centre = self._axis_centre(inlet)
        a = math.radians(angle_deg)
        return Frame(
            centre + rotate(inlet.position - centre, axis, a),
            rotate(inlet.normal, axis, a),
            rotate(inlet.up, axis, a),
        )

    def ports(self, inlet: Frame, spec: PipeSpec) -> list[tuple[Frame, PipeSpec]]:
        return [(self._rotated(inlet, self.angle), self.outlet_spec(spec))]

    clearance_note = "in the bend plane"

    def clearance(self, spec: PipeSpec) -> float:
        # The centre of curvature lies toward cos(roll)·up + sin(roll)·right,
        # so a duct is checked on its extent that way: the half-height for
        # roll 0 (the "easy way" for a wide duct), the half-width for 90.
        phi = math.radians(self.roll)
        return half_extent(spec, math.atan2(math.cos(phi), math.sin(phi)))

    def check(self, spec: PipeSpec) -> None:
        super().check(spec)
        self.check_resolved()
        if not 0 < abs(self.angle) < 360:
            raise AssemblyError(f"angle must be in (0, 360) degrees, got {self.angle!r}",
                                code="angle_out_of_range", where={"field": "angle"},
                                value=self.angle, limit={"min_exclusive": 0, "max_exclusive": 360})

    def path(self, a: Frame, b: Frame, spec: PipeSpec) -> Path:
        n = self._n_layers
        u = self.fractions(n)
        inner = [self._rotated(a, self.angle * u[k]) for k in range(1, n)]
        axis, centre = self._axis_centre(a)
        return self.stacked(Path([a, *inner, b], [1] * n, axial=Arc(axis, centre),
                                 min_radius=self.radius), spec)


# ---------------------------------------------------------------------------
# Miter bend
# ---------------------------------------------------------------------------

# Direction change allowed at one miter cut.  Hexes next to a cut are skewed
# by half the cut angle; a single 90° cut keeps minSICN ≈ 0.19, and below
# 1° the legs collapse to sliver cells (measured, docs/tasks/0012).
MAX_MITER_CUT = limits.MAX_MITER_CUT   # degrees (registered in limits, task 0095)
MIN_MITER_CUT = limits.MIN_MITER_CUT   # degrees


@dataclass(frozen=True)
class MiterBend(_Toward, Sweep):
    """Segmented (mitred) bend: straight pipe pieces joined at planar cuts.

    The centreline is the tangent polygon of the smooth bend with the same
    *radius* and *angle*: ``n_cuts`` cuts each turn ``angle / n_cuts``, the
    end legs are half segments, and the ports are exactly those of
    ``Bend(radius, angle, roll=roll)``.  Each cut face lies in the plane
    bisecting its turn; it is the station face stretched into the exact
    ellipse where the two cylinders meet, so wall nodes on a cut lie on
    both pipes.

    Parameters
    ----------
    radius : float
        Centreline radius of the equivalent smooth bend; must exceed the pipe
        outer radius (the end legs are ``radius * tan(cut / 2)`` long).
    angle : float
        Total bend angle in degrees.
    n_cuts : int
        Number of cuts (welds); 1 is a single miter joint.
    n_layers : int
        Axial layers of each end leg; inner segments, twice as long, get
        ``2 * n_layers``.  Every layer is its own station (see ``path``).
    roll : float
        Bend-plane rotation about the pipe axis in degrees, as for ``Bend``.
    toward : 3-vector, optional
        Absolute direction to turn toward, instead of *roll*, as for ``Bend``.
    """

    strategies = frozenset({0})   # switch classes it bridges (DESIGN A4)

    radius:   float = param(
        "length",
        "centreline radius of the equivalent smooth bend; above the pipe's outer radius",
        exclusiveMinimum=0)
    angle:    float = param(
        "deg", "turn angle; nonzero (below RADIANS_WARNING_BELOW it is probably radians)",
        exclusiveMinimum=-360, exclusiveMaximum=360, limit="RADIANS_WARNING_BELOW")
    _: KW_ONLY
    n_cuts:   int = param(
        "1", "number of cuts (welds); each turns angle / n_cuts", default=1, minimum=1,
        limit=("MIN_MITER_CUT", "MAX_MITER_CUT"))
    n_layers: int | None = param(
        "cells", "axial layers of each end leg (inner segments get twice as many)", default=2,
        minimum=1)
    roll:     float = param(
        "deg", "bend-plane rotation about the inlet axis (0 = toward the inlet's up)",
        default=0.0)
    toward:   Vec3Like | None = param(
        "direction", "absolute direction to turn toward, instead of roll (input only: roll is saved)",
        input=True)

    def centreline_length(self, inlet: Frame, spec: PipeSpec,
                          outlet: Frame | None = None) -> float:
        # n_layers counts the cells of one end leg (inner segments get 2×)
        return self.radius * math.tan(math.radians(abs(self.cut_angle)) / 2)

    @property
    def _arc(self) -> Bend:
        return Bend(self.radius, self.angle, n_layers=1, roll=self.roll)

    @property
    def cut_angle(self) -> float:
        return self.angle / self.n_cuts

    def ports(self, inlet: Frame, spec: PipeSpec) -> list[tuple[Frame, PipeSpec]]:
        return self._arc.ports(inlet, spec)

    clearance_note = Bend.clearance_note

    def clearance(self, spec: PipeSpec) -> float:
        return self._arc.clearance(spec)

    def check(self, spec: PipeSpec) -> None:
        super().check(spec)
        self.check_resolved()
        if self.n_cuts < 1:
            raise AssemblyError(f"n_cuts must be >= 1, got {self.n_cuts!r}",
                                code="count_below_minimum", where={"field": "n_cuts"},
                                value=self.n_cuts, limit={"min": 1})
        if not 0 < abs(self.angle) < 360:
            raise AssemblyError(f"angle must be in (0, 360) degrees, got {self.angle!r}",
                                code="angle_out_of_range", where={"field": "angle"},
                                value=self.angle, limit={"min_exclusive": 0, "max_exclusive": 360})
        if abs(self.cut_angle) < MIN_MITER_CUT:
            raise AssemblyError(
                f"each cut turns {abs(self.cut_angle):.4g}°, below "
                f"{MIN_MITER_CUT:.0f}°; use fewer cuts or a Straight",
                code="miter_cut_below_minimum", where={"field": "n_cuts"},
                value=abs(self.cut_angle), limit="MIN_MITER_CUT",
                hint="use fewer cuts or a Straight"
            )
        if abs(self.cut_angle) > MAX_MITER_CUT:
            raise AssemblyError(
                f"each cut turns {abs(self.cut_angle):.4g}° (limit "
                f"{MAX_MITER_CUT:.0f}°); use n_cuts >= "
                f"{math.ceil(abs(self.angle) / MAX_MITER_CUT)}",
                code="miter_cut_above_maximum", where={"field": "n_cuts"},
                value=abs(self.cut_angle), limit="MAX_MITER_CUT",
                hint=f"use n_cuts >= {math.ceil(abs(self.angle) / MAX_MITER_CUT)}"
            )

    def corners(self, inlet: Frame) -> list[np.ndarray]:
        """Centreline polygon from the inlet: inlet position, then each cut."""
        arc = self._arc
        _, centre = arc._axis_centre(inlet)
        half = math.radians(self.cut_angle) / 2
        out = [inlet.position]
        for j in range(self.n_cuts):
            f = arc._rotated(inlet, self.cut_angle * (j + 0.5))
            out.append(centre + (f.position - centre) / math.cos(half))
        return out

    def path(self, a: Frame, b: Frame, spec: PipeSpec) -> Path:
        """Tangent polygon with one station per axial layer.

        Along a segment, station planes tilt about the bend axis from one
        cut plane to the next.  Each is the segment's circular section
        projected along the segment axis onto that plane, i.e. the station
        face stretched by ``1 / cos(tilt)``, so every wall node lies on an
        exact station curve and every axial edge runs parallel to the axis.
        """
        arc, n = self._arc, self.n_cuts
        axis, _ = arc._axis_centre(a)
        beta = math.radians(self.cut_angle)
        corners = self.corners(a) + [b.position]

        frames, stretch = [], []
        for j in range(n + 1):                       # segment j, after j cuts
            seg = arc._rotated(a, self.cut_angle * j)
            t0 = 0.0 if j == 0 else -beta / 2        # tilt at the segment ends
            t1 = 0.0 if j == n else beta / 2
            m = self._n_layers * (1 if j in (0, n) else 2)
            for k in range(m + 1):
                if k == 0 and j > 0:
                    continue                         # shared with the previous segment
                u = k / m
                tilt = t0 + (t1 - t0) * u
                pos = corners[j] + (corners[j + 1] - corners[j]) * u
                normal = rotate(seg.normal, axis, tilt)
                frames.append(Frame(pos, normal, rotate(seg.up, axis, tilt)))
                stretch.append(None if tilt == 0.0 else
                               (np.cross(axis, normal), 1.0 / math.cos(tilt)))
        frames[0], frames[-1] = a, b
        return Path(frames, [1] * (len(frames) - 1), min_radius=self.radius,
                    stretch=stretch, prism=True)


# ---------------------------------------------------------------------------
# Elbow
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Elbow(_Toward, Sweep):
    """Standard butt-weld elbow: a ``Bend`` whose radius follows the pipe.

    ``schedule="long"`` gives a centreline radius of 1.5 D, ``"short"`` 1 D
    (ASME B16.9 long- and short-radius elbows), with D the outer diameter
    of the inlet spec.  The radius therefore needs the spec and is resolved
    in ``ports`` / ``validate``.  *roll* and *toward* are as for ``Bend``.
    """

    strategies = frozenset({0})   # switch classes it bridges (DESIGN A4)

    angle:    float = param(
        "deg", "turn angle; nonzero (below RADIANS_WARNING_BELOW it is probably radians)",
        default=90.0, exclusiveMinimum=-360, exclusiveMaximum=360, limit="RADIANS_WARNING_BELOW")
    schedule: str = param(
        "-", "centreline radius: long 1.5 D, short 1 D (ASME B16.9)", default="long",
        enum=["long", "short"])
    _: KW_ONLY
    n_layers: int | None = param(
        "cells", "axial layers; None resolves from the assembly's axial_cell", default=8,
        minimum=1)
    roll:     float = param(
        "deg", "bend-plane rotation about the inlet axis (0 = toward the inlet's up)",
        default=0.0)
    axial_grading: float = param(
        "1", "ratio of consecutive axial cell lengths, inlet → outlet (1 = uniform)", default=1.0,
        exclusiveMinimum=0)
    toward:   Vec3Like | None = param(
        "direction", "absolute direction to turn toward, instead of roll (input only: roll is saved)",
        input=True)

    FACTORS = {"long": 1.5, "short": 1.0}

    def centreline_length(self, inlet: Frame, spec: PipeSpec,
                          outlet: Frame | None = None) -> float:
        return self.radius(spec) * math.radians(abs(self.angle))

    def layers_ok(self, n: int, inlet: Frame, spec: PipeSpec,
                  outlet: Frame | None = None) -> bool:
        return self.bend(spec).layers_ok(n, inlet, spec)

    def radius(self, spec: PipeSpec) -> float:
        return self.FACTORS[self.schedule] * 2 * outer_radius(spec)

    def bend(self, spec: PipeSpec) -> Bend:
        return Bend(self.radius(spec), self.angle, n_layers=self.n_layers, roll=self.roll,
                    axial_grading=self.axial_grading)

    def ports(self, inlet: Frame, spec: PipeSpec) -> list[tuple[Frame, PipeSpec]]:
        return self.bend(spec).ports(inlet, spec)

    def check(self, spec: PipeSpec) -> None:
        self.check_resolved()
        if any(type(o).side_curve != "arc" for o in spec.outlines):
            raise AssemblyError("Elbow schedules are ASME pipe fittings, for circular "
                                "pipes; use Bend(radius, angle, …) for a section with "
                                "a rectangle",
                                code="elbow_needs_circle", hint="use Bend(radius, angle, …)")
        if self.schedule not in self.FACTORS:
            raise AssemblyError(
                f"schedule must be one of {sorted(self.FACTORS)}, got {self.schedule!r}",
                code="option_invalid", where={"field": "schedule"}, value=self.schedule,
                limit=sorted(self.FACTORS)
            )
        self.bend(spec).check(spec)

    def path(self, a: Frame, b: Frame, spec: PipeSpec) -> Path:
        return self.bend(spec).path(a, b, spec)


# ---------------------------------------------------------------------------
# Reducer
# ---------------------------------------------------------------------------

def _layers(spec: PipeSpec) -> list:
    """Each layer's size as the user gave it: the core shape, then each
    shell's ``dR`` or ``outer`` outline."""
    return [spec.core_shape] + [sh.outer if sh.dR is None else sh.dR for sh in spec.shells]


def _blend_layers(a: PipeSpec, b: PipeSpec, u: float) -> list:
    """Layer sizes *u* of the way from *a* to *b*: shapes ``lerp``, ``dR``
    linearly; a shell given by ``dR`` on one side and ``outer`` on the
    other blends its outlines."""
    # CircleShape or RectShape (a BlendShape is only ever a station's, never
    # an end's): each lerps with its own kind, which Shape doesn't promise
    core: Any = a.core_shape
    out = [core.lerp(b.core_shape, u)]
    oa: list[Any] = a.outlines
    ob = b.outlines
    for i, (x, y) in enumerate(zip(a.shells, b.shells), start=1):
        if x.dR is not None and y.dR is not None:
            out.append(x.dR + (y.dR - x.dR) * u)
        else:
            out.append(oa[i].lerp(ob[i], u))
    return out


def _scale_layers(spec: PipeSpec, f: float) -> list:
    return [x * f if isinstance(x, (int, float)) else x.scaled(f) for x in _layers(spec)]


def _with_layers(spec: PipeSpec, layers: list, radial_gradings: list[float],
                 wall_bump: tuple | None = None) -> PipeSpec:
    """*spec* with every layer's size replaced (``_layers`` form, core
    first) and radial gradings *radial_gradings*: a station of a ``Reducer``.  An H
    core takes *wall_bump* (``None``: uniform)."""
    name, _ = spec._defined_core
    out = PipeSpec(n_arc=spec.n_arc, n_width=spec.n_width, n_height=spec.n_height,
                   n_outer=spec.n_outer, rot=spec.rot, arc_bump=spec.arc_bump)
    if spec.layout == "h":            # its shells as an O-H core's (task 0086)
        out = out.core(name, shape=layers[0], layout="h", wall_bump=wall_bump)
    else:
        out = out.core(name, shape=layers[0], n_radial=spec._core_n_radial, radial_grading=radial_gradings[0], layout="oh")
    for sh, x, m in zip(spec.shells, layers[1:], radial_gradings[1:]):
        if isinstance(x, (int, float)):
            out = out.shell(sh.name, dR=x, n_radial=sh.n_radial, radial_grading=m)
        else:
            out = out.shell(sh.name, n_radial=sh.n_radial, radial_grading=m, outer=x)
    return out


def _sizes(outline) -> np.ndarray:
    """An outline's lengths (radius; half_w, half_h), for comparisons."""
    return np.array([v for k, v in outline.to_dict().items()
                     if k != "type" and not k.startswith("n_arc")], dtype=float)


def _radial_gradings(spec: PipeSpec) -> np.ndarray:
    return np.array([spec._core_radial_grading] + [sh.radial_grading for sh in spec.shells])


class _AxialOutlet(Sweep):
    """A straight two-port fitting with an ``outlet`` spec: the outlet
    frame *length* along the inlet's axis, and the positive-length check
    (``Reducer``, ``Transition``; task 0135)."""

    if TYPE_CHECKING:       # the subclasses' fields
        length: float
        outlet: PipeSpec

    def ports(self, inlet: Frame, spec: PipeSpec) -> list[tuple[Frame, PipeSpec]]:
        out = Frame(inlet.position + self.length * inlet.normal,
                    inlet.normal, inlet.up)
        return [(out, self.outlet)]

    def check(self, spec: PipeSpec) -> None:
        super().check(spec)
        _check_length(self)


@dataclass(frozen=True)
class Reducer(_AxialOutlet):
    """Concentric reducer (or expander): a straight cone between two radii.

    *outlet* is the outlet spec.  It must equal the inlet spec in everything
    except its sizes (every layer's outline: radii, half-widths) and radial
    gradings (``radial_grading`` per layer): the same layers, outline shapes,
    ``n_radial``, counts, ``arc_bump``, ``n_outer`` and ``rot``, so that every axial
    edge joins matching nodes (rule A4; decision 0026).  A larger outlet
    makes it an expander.  A rectangle's sides stay planar (the station
    outlines interpolate linearly), so a duct reducer is exact too.
    ``Reducer`` changes sizes; ``Transition`` changes shapes.

    Every axial layer is a station whose radii interpolate linearly, and
    corresponding corners are joined by straight lines, which are generators
    of the cone; wall nodes therefore lie exactly on the cone.  Radial
    gradings interpolate geometrically at the same fractions
    (``radial_grading_in^(1-u) · radial_grading_out^u``), so a wall-resolved pipe (absolute
    ``first_cell``) can change diameter (decision 0016).
    *axial_grading* spaces the stations as for ``Straight``.

    *profile* replaces the cone by a radius profile (decision 0008), a
    :class:`Profile`: ``Profile.cosine(s0)`` (a constriction for s0 > 0, a
    bulge for s0 < 0), ``Profile.venturi(beta, divergent)`` or
    ``Profile.table([(s, R/R_in), …])``.  Every radius of the
    stack scales by the profile's ratio, so the outlet must be the inlet
    scaled by ``r(1)``.  Stations lie exactly on R(s); between them the wall
    is a straight chord, and ``validate`` rejects a chord more than
    *chord_tol* · R_in from the profile, naming the layers needed.
    """

    # switch classes it bridges (DESIGN A4): 2 for grading-only pairs
    strategies = frozenset({0, 2})
    handles_arcs = True              # a circle's unequal arcs (task 0147)

    outlet:   PipeSpec = param("-", "outlet spec: the inlet's but for sizes and radial gradings")
    _: KW_ONLY
    length:   float = param("length", "axial length", exclusiveMinimum=0)
    n_layers: int | None = param(
        "cells", "axial layers; None resolves from the assembly's axial_cell", default=None,
        minimum=1)
    axial_grading: float = param(
        "1", "ratio of consecutive axial cell lengths, inlet → outlet (1 = uniform)", default=1.0,
        exclusiveMinimum=0)
    profile:  Profile | None = param(
        "-",
        "radius profile instead of a cone: Profile.cosine(s0), Profile.venturi(beta, divergent) "
        "or Profile.table([(s, R/R_in), …])",
        default=None,
        limit=("COSINE_S0_MIN", "COSINE_S0_MAX", "VENTURI_DIVERGENT_MIN", "VENTURI_DIVERGENT_MAX"))
    chord_tol: float = param(
        "1", "largest wall-chord gap from the profile, in inlet radii", default=CHORD_TOL,
        minimum=0)

    def __post_init__(self) -> None:
        if self.profile is not None and not isinstance(self.profile, Profile):
            hint = hint_for(self.profile)
            raise AssemblyTypeError(
                f"Reducer profile must be a Profile, got {self.profile!r}"
                + (f"; write {hint}" if hint else ""),
                code="profile_type_invalid", where={"field": "profile"},
                hint=hint or "Profile.cosine(s0), Profile.venturi(beta, divergent) or "
                             "Profile.table(points)")

    def layers_ok(self, n: int, inlet: Frame, spec: PipeSpec,
                  outlet: Frame | None = None) -> bool:
        if self.profile is None:
            return True
        prof = self._profile(spec)
        return prof.chord_gaps(prof.stations(self.fractions(n))).max() <= self.chord_tol

    def check(self, spec: PipeSpec) -> None:
        super().check(spec)
        # rot is placement, not connectivity (task 0019), so the signature
        # check in Sweep.validate does not see it; the cone needs it equal.
        if spec.rot != self.outlet.rot:
            raise AssemblyError(
                f"outlet spec differs from the inlet in rot ({spec.rot!r} vs "
                f"{self.outlet.rot!r}); a reducer may change radii only",
                code="rot_mismatch", where={"field": "rot"}, value=self.outlet.rot, limit=spec.rot,
                hint=f"give the outlet spec rot={spec.rot!r}")
        for name, a, b in zip(spec.layer_names, spec.outlines, self.outlet.outlines):
            if type(a) is not type(b):
                raise AssemblyError(
                    f"Reducer changes outline sizes, not shapes: layer `{name}` is a "
                    f"{type(a).__name__} at the inlet and a {type(b).__name__} at the "
                    f"outlet; use Transition",
                    code="reducer_shape_change", where={"label": name}, hint="use Transition")
        if spec.layout != self.outlet.layout:
            raise AssemblyError(f"Reducer changes sizes, not layouts: layout {spec.layout!r} "
                                f"at the inlet, {self.outlet.layout!r} at the outlet",
                                code="reducer_layout_change", where={"field": "layout"},
                                value=self.outlet.layout, limit=spec.layout,
                                hint=f"give the outlet spec layout={spec.layout!r}; a Switch changes the layout")
        kinds = {(s.wall_grading or ("uniform",))[0] for s in (spec, self.outlet)}
        if spec.layout == "h" and "bump" in kinds and len(kinds) > 1:
            raise AssemblyError("Reducer: grade both ends of an H duct (first_cell=, radial_grading= "
                                "or wall_bump=), or neither (the stations interpolate it)",
                                code="reducer_grading_one_end", where={"field": "outlet"},
                                hint="pass the same grading (first_cell=, radial_grading= or wall_bump=) to both ends, or to neither")
        if self.profile is not None:
            self._check_profile(spec)

    def _profile(self, spec: PipeSpec) -> RadiusProfile:
        return RadiusProfile(required(self.profile, "Reducer.profile"), self.length,
                             spec.core_shape.max_extent)

    def _check_profile(self, spec: PipeSpec) -> None:
        prof = self._profile(spec)
        r0 = np.concatenate([_sizes(o) for o in spec.outlines])
        for end, s, want in (("inlet", 0.0, r0), ("outlet", 1.0, np.concatenate(
                [_sizes(o) for o in self.outlet.outlines]))):
            got = r0 * float(prof(s))
            if not np.allclose(got, want, rtol=1e-9, atol=0.0):
                raise AssemblyError(
                    f"profile gives the {end} radii {list(np.round(got, 9))} "
                    f"(r({s:g}) = {float(prof(s)):.6g} × the inlet's), but the {end} "
                    f"spec has {list(want)}; every radius scales with the profile",
                    code="profile_radii_mismatch", where={"field": "profile"})
        gaps = prof.chord_gaps(prof.stations(self.fractions(self._n_layers)))
        if gaps.max() > self.chord_tol:
            k = int(np.argmax(gaps))

            def ok(n):
                return prof.chord_gaps(prof.stations(self.fractions(n))).max() <= self.chord_tol
            lo, hi = self._n_layers, 2 * self._n_layers       # fewest layers that pass:
            while not ok(hi) and hi < 100_000:               # double, then bisect
                lo, hi = hi, 2 * hi
            while hi - lo > 1:
                mid = (lo + hi) // 2
                lo, hi = (lo, mid) if ok(mid) else (mid, hi)
            n = hi
            raise AssemblyError(
                f"slab {k} of the profile's wall chords is {gaps[k]:.3g} · R_in "
                f"from the profile (chord_tol {self.chord_tol:g}); use n_layers "
                f">= {n}",
                code="profile_chords_too_coarse", where={"field": "n_layers"},
                value=float(gaps[k]), limit=self.chord_tol, hint=f"use n_layers >= {n}")

    def path(self, a: Frame, b: Frame, spec: PipeSpec) -> Path:
        n = self._n_layers
        u = self.fractions(n)
        m0, m1 = _radial_gradings(spec), _radial_gradings(self.outlet)
        if self.profile is None:
            layers = [_blend_layers(spec, self.outlet, float(uk)) for uk in u]
        else:
            prof = self._profile(spec)
            u = prof.stations(u)
            layers = [_scale_layers(spec, float(rk)) for rk in prof(u)]
        frames = [a] + [Frame(a.position + (b.position - a.position) * u[k],
                              a.normal, a.up) for k in range(1, n)] + [b]
        b0, b1 = spec._core_wall_bump, self.outlet._core_wall_bump
        specs = [spec] + [_with_layers(spec, layers[k],
                                       list(m0 ** (1 - u[k]) * m1 ** u[k]),
                                       None if b0 is None or b1 is None
                                       else tuple(c0 ** (1 - u[k]) * c1 ** u[k]
                                                  for c0, c1 in zip(b0, b1)))
                          for k in range(1, n)] + [self.outlet]
        return Path(frames, [1] * n, specs=specs)


# ---------------------------------------------------------------------------
# Transition
# ---------------------------------------------------------------------------

# both ends rectangles: a change of sizes, which Reducer makes on H faces
_BOTH_H = ("Transition with H at both ends: both are rectangles, so use Reducer, which "
           "changes half_w and half_h on H faces (task 0086)")


@dataclass(frozen=True)
class Transition(_AxialOutlet):
    """Straight transition that changes outline shapes: a circle to a
    rectangle, or a rectangle to another (decision 0009, option B; task
    0029), in every layer of a stack (decision 0026, task 0046).

    *outlet* is the outlet spec.  The two are equal in everything but each
    layer's outline (shape and size): the same layers (names, order,
    ``n_radial``, grading), equal counts per side throughout (a circle's
    ``n_arc`` equals a rectangle's ``n_width`` and ``n_height``), ``arc_bump`` and
    ``rot``.  So the two faces have equal signatures (switch class 0) and
    every axial edge joins matching nodes.  A change of sizes only, every
    outline keeping its shape, is a ``Reducer``; a stack of circles at both
    ends always is.

    Every axial layer is a station whose outlines each blend the two end
    outlines, point by point at equal arc-length fractions
    (``core.shape.BlendShape``); a shell's corner lines blend with them, so
    every layer changes together and the rings stay nested (checked at
    every station and between them).  Wall nodes lie exactly on the
    station curves; the end stations are the exact end outlines.
    *axial_grading* spaces the stations as for ``Straight``.

    **An H rectangular end** (decision 0036 item 5, task 0085): one end may
    be an H face (``layout="h"``) with the other end's counts per side.
    The transition stays a class-0 blend to the O-H face of that rectangle
    (the other end's ``n_radial`` and ``radial_grading``), and a ``Switch`` takes the
    slabs at the H end: the fewest of the ``n_layers`` that give it its
    shortest length (``switch.min_length``) at equal shares of the
    length.  Shells (task 0086): the blend's H-end face carries the H
    end's shells, which the switch keeps.
    """

    # switch classes it bridges (DESIGN A4): 1 only for an H end (a pillow)
    strategies = frozenset({0, 1})
    pillows = True
    handles_arcs = True              # a circle's unequal arcs (task 0147)

    outlet:   PipeSpec = param("-", "outlet spec: the inlet's but for each layer's outline")
    _: KW_ONLY
    length:   float = param("length", "axial length", exclusiveMinimum=0)
    n_layers: int | None = param(
        "cells", "axial layers; None resolves from the assembly's axial_cell", default=None,
        minimum=1)
    axial_grading: float = param(
        "1", "ratio of consecutive axial cell lengths, inlet → outlet (1 = uniform)", default=1.0,
        exclusiveMinimum=0)

    def check(self, spec: PipeSpec) -> None:
        super().check(spec)
        h_end = self._h_end(spec)
        if h_end is not None:
            self._check_h_end(spec, h_end)
            return
        a, b = spec, self.outlet
        if a.layer_names != b.layer_names:    # class 1 is declared for an H end only
            from .signature import BRIDGES, classify, signature
            c = classify(signature(a), signature(b))
            what = "; ".join(str(d) for d in c.differences)
            raise AssemblyError(f"outlet spec differs from the inlet in {what}. That is switch "
                                f"class {c.cls}, which needs {BRIDGES[c.cls]}; Transition keeps "
                                f"the layers",
                                code="switch_class_not_bridged", where={"field": "outlet"},
                                value=int(c.cls))
        for end, s in (("inlet", a), ("outlet", b)):
            for lname, o in zip(s.layer_names, s.outlines):
                if o.is_station:
                    raise AssemblyError(f"Transition joins circles and rectangles; layer "
                                        f"`{lname}` at the {end} is a {type(o).__name__}",
                                        code="transition_shape_unsupported",
                                        where={"label": lname})
        if all(o.is_round for o in a.outlines + b.outlines):
            raise AssemblyError("Transition changes outline shapes; for circles at both "
                                "ends (sizes only) use Reducer",
                                code="transition_needs_shape_change", hint="use Reducer")
        for lname, x, y in zip(a.layer_names, a.outlines, b.outlines):
            if x.counts != y.counts:
                raise AssemblyError(
                    f"Transition needs equal counts per side: layer `{lname}` inlet "
                    f"{_counts(x)} vs outlet {_counts(y)} (a circle's n_arc must "
                    f"equal the rectangle's n_width and n_height)",
                    code="counts_mismatch", where={"label": lname}, value=_counts(y),
                    limit=_counts(x),
                    hint=f"give layer `{lname}` the same counts at both ends ({_counts(x)})")
        # rot is placement, not connectivity (task 0019): check it here
        if a.rot != b.rot:
            raise AssemblyError(f"outlet spec differs from the inlet in rot ({a.rot!r} "
                                f"vs {b.rot!r})",
                                code="rot_mismatch", where={"field": "rot"}, value=b.rot,
                                limit=a.rot,
                                hint=f"give the outlet spec rot={a.rot!r}")
        if spec.shells:
            self._check_nested(spec)

    def _check_nested(self, spec: PipeSpec) -> None:
        """Every station's outlines nested (decision 0026, item 5), and
        between stations: the slabs are ruled, so a crossing between two
        stations shows at a fraction between them."""
        u = np.linspace(0.0, 1.0, _NESTING_SAMPLES)
        stations = []
        if self.n_layers is not None:
            stations = list(self.fractions(self.n_layers))
            u = np.union1d(u, stations)
        for uk in u[1:-1]:                       # the ends are port specs, checked
            try:
                check_outlines(self.station(spec, float(uk)))
            except ValueError as e:
                at = (f"station {stations.index(uk)}" if uk in stations
                      else "between stations")
                raise AssemblyError.wrap(e, f"Transition: the layers cross {at}, "
                                            f"{uk:.3f} of the length along: {e}",
                                         code="transition_layers_cross", field="length") from None

    # -- an H end (task 0085) ------------------------------------------

    def _h_end(self, spec: PipeSpec) -> str | None:
        """"inlet" or "outlet": the end with an H face, if any."""
        if spec.layout == "h":
            return "inlet"
        return "outlet" if self.outlet.layout == "h" else None

    def _check_h_end(self, spec: PipeSpec, end: str) -> None:
        h_spec, o_spec = (spec, self.outlet) if end == "inlet" else (self.outlet, spec)
        if o_spec.layout == "h":
            raise AssemblyError(_BOTH_H, code="transition_both_h", hint="use Reducer")
        if o_spec.core_shape == h_spec.core_shape:
            raise AssemblyError("Transition: the same rectangle at both ends; to change the "
                                "layout only use Switch",
                                code="transition_same_rectangle", hint="use Switch")
        blend = self._blend_spec(spec)
        Transition(blend, length=self.length, n_layers=self.n_layers, axial_grading=self.axial_grading).check(o_spec) \
            if end == "outlet" else Transition(o_spec, length=self.length, n_layers=self.n_layers,
                                               axial_grading=self.axial_grading).check(blend)
        if self.n_layers is not None:
            self._split(spec)                 # raises when the switch has no room

    def _blend_spec(self, spec: PipeSpec) -> PipeSpec:
        """The O-H face of the H end's rectangle: the other end's core
        (name, ``n_radial``, ``radial_grading``), ``arc_bump`` and ``rot``, and the H end's
        shells."""
        end = self._h_end(spec)
        h_spec, o_spec = (spec, self.outlet) if end == "inlet" else (self.outlet, spec)
        if o_spec.layout == "h":
            raise AssemblyError(_BOTH_H, code="transition_both_h", hint="use Reducer")
        sh = as_rect(h_spec.core_shape, "Transition: the H end's core")
        out = PipeSpec(n_width=sh.n_width, n_height=sh.n_height, arc_bump=o_spec.arc_bump,
                       rot=o_spec.rot).core(o_spec.layer_names[0], shape=sh,
                                            n_radial=o_spec._core_n_radial, radial_grading=o_spec._core_radial_grading,
                                            layout="oh")
        for s in h_spec.shells:
            out = out.shell(s.name, dR=s.dR, n_radial=s.n_radial, radial_grading=s.radial_grading, outer=s.outer)
        return out

    def _split(self, spec: PipeSpec) -> tuple[int, float]:
        """(switch layers m, switch length): the fewest of ``n_layers`` at
        equal shares of the length that reach the switch's shortest
        (``switch.min_length``); the blend keeps the rest (at least one)."""
        from .switch import length_rule, min_length
        blend = self._blend_spec(spec)
        h_spec = spec if self._h_end(spec) == "inlet" else self.outlet
        need, _, _ = min_length(blend, h_spec)
        n = self._n_layers
        m = max(1, math.ceil(need * n / self.length - 1e-9))
        if m >= n:
            raise AssemblyError(
                f"Transition to an H rectangle: the switch needs {length_rule(blend, h_spec)}, "
                f"and the blend at least one of the {n} layers; use n_layers >= {m + 1} or a "
                f"longer transition",
                code="switch_too_short", where={"field": "n_layers"}, value=n,
                limit={"min": m + 1},
                hint=f"n_layers >= {m + 1}, or a longer transition")
        return m, self.length * m / n

    def _parts(self, frames: list[Frame], spec: PipeSpec):
        """[(fitting, (frame a, frame b), inlet spec), …] in flow order: the
        blend and the switch, with the station between them."""
        from .switch import Switch
        end = self._h_end(spec)
        m, ls = self._split(spec)
        a, b = frames
        blend = self._blend_spec(spec)
        lb = self.length - ls
        if end == "outlet":
            mid = Frame(a.position + lb * a.normal, a.normal, a.up)
            return [(Transition(blend, length=lb, n_layers=self._n_layers - m, axial_grading=self.axial_grading), (a, mid), spec),
                    (Switch(length=ls, n_layers=m, outlet=self.outlet), (mid, b), blend)]
        mid = Frame(a.position + ls * a.normal, a.normal, a.up)
        return [(Switch(length=ls, n_layers=m, outlet=blend), (a, mid), spec),
                (Transition(self.outlet, length=lb, n_layers=self._n_layers - m, axial_grading=self.axial_grading),
                 (mid, b), blend)]

    def validate(self, frames: list[Frame], spec: PipeSpec) -> list[str] | None:
        if self._h_end(spec) is None:
            return super().validate(frames, spec)
        self.check(spec)
        if self.n_layers is None:
            raise AssemblyError("n_layers unresolved (add the transition to an Assembly)",
                                code="n_layers_unresolved", where={"field": "n_layers"},
                                hint="add the transition to an Assembly")
        from .signature import check_port_pairs
        check_port_pairs(self, [spec, self.outlet])
        (want, _), = self.ports(frames[0], spec)
        if (np.linalg.norm(want.position - frames[1].position) > 1e-9 * self.length
                or np.dot(want.normal, frames[1].normal) < 1 - 1e-9):
            raise AssemblyError("outlet interface does not match Transition geometry",
                                code="outlet_frame_mismatch")
        found: list[str] = []
        for part, fr, s in self._parts(frames, spec):
            found += part.validate(list(fr), s) or []
        return found

    def meshed_sj_check(self, spec: PipeSpec) -> bool:
        """A graded H end: its switch's prediction is an empirical bound,
        so ``Assembly.mesh()`` checks the meshed cells (task 0086)."""
        end = self._h_end(spec)
        return end is not None and (spec if end == "inlet" else self.outlet).wall_grading is not None

    meshed_nonorth_check = meshed_sj_check     # its switch's, task 0086

    meshed_sj_hint = "a longer transition gives its switch more length"

    def cell_count(self, frames: list[Frame], spec: PipeSpec) -> int:
        if self._h_end(spec) is None:
            return super().cell_count(frames, spec)
        return sum(part.cell_count(list(fr), s) for part, fr, s in self._parts(frames, spec))

    def fill(self, faces: list[LayeredCrossSection], frames: list[Frame],
             spec: PipeSpec) -> FillResult:
        if self._h_end(spec) is None:
            return super().fill(faces, frames, spec)
        from .interface import build_face
        (p0, fr0, s0), (p1, fr1, s1) = self._parts(frames, spec)
        mid = build_face(s1, fr0[1])          # the O-H rectangle at the station
        r0 = p0.fill([faces[0], mid], list(fr0), s0)
        r1 = p1.fill([mid, faces[1]], list(fr1), s1)
        switch = r0 if isinstance(p1, Transition) else r1
        checked = [v for vs in switch.volumes.values() for v in vs]
        r0.merge(r1)
        r0.checked_volumes = checked          # the meshed checks: the switch (task 0086)
        return r0

    def path(self, a: Frame, b: Frame, spec: PipeSpec) -> Path:
        if self._h_end(spec) is not None:     # the blend's (the kit's wall check)
            (p, fr, s), = [x for x in self._parts([a, b], spec) if isinstance(x[0], Transition)]
            return p.path(*fr, s)
        return self._blend_path(a, b, spec)

    def station(self, spec: PipeSpec, u: float) -> PipeSpec:
        """The section *u* of the way along: every layer's outline blended
        (``BlendShape``), the shells' with their end corners."""
        b = self.outlet
        ca, cb = spec.corners(), b.corners()
        oa, ob = spec.outlines, b.outlines
        name, shape = spec._defined_core
        out = PipeSpec(rot=spec.rot, arc_bump=spec.arc_bump, n_outer=spec.n_outer).core(
            name, shape=BlendShape(as_outline(shape, "Transition: the inlet's core"),
                                   as_outline(b.core_shape, "Transition: the outlet's core"), u),
            n_radial=spec._core_n_radial, radial_grading=spec._core_radial_grading)
        for i, sh in enumerate(spec.shells, start=1):
            blend = BlendShape(as_outline(oa[i], "Transition: an inlet shell"),
                               as_outline(ob[i], "Transition: an outlet shell"), u,
                               _points(ca[i]), _points(cb[i]))
            out = out.shell(sh.name, outer=blend, n_radial=sh.n_radial, radial_grading=sh.radial_grading)
        return out

    def _blend_path(self, a: Frame, b: Frame, spec: PipeSpec) -> Path:
        n = self._n_layers
        u = self.fractions(n)
        frames = [a] + [Frame(a.position + (b.position - a.position) * u[k],
                              a.normal, a.up) for k in range(1, n)] + [b]
        stations = [self.station(spec, float(u[k])) for k in range(1, n)]
        return Path(frames, [1] * n, specs=[spec, *stations, self.outlet], blend=True)


# Fractions along a Transition at which nesting is checked, besides its
# stations.
_NESTING_SAMPLES = 33


def _points(corners) -> tuple:
    """Corner points as a hashable tuple (``BlendShape`` is frozen)."""
    return tuple(tuple(float(x) for x in p) for p in corners)


def _counts(s) -> str:
    return ", ".join(f"{k} {v}" for k, v in s.angular_counts.items())


# ---------------------------------------------------------------------------
# Curved centrelines (Closure, SplinePipe)
# ---------------------------------------------------------------------------

_SAMPLES = 2000   # dense samples per curve for arc length and curvature


def _min_radius(curve) -> float:
    """Smallest radius of curvature of *curve* (``t -> (pos, d1, d2)``)."""
    _, d1, d2 = curve(np.linspace(0.0, 1.0, _SAMPLES))
    speed = np.linalg.norm(d1, axis=1)
    if speed.min() < 1e-12:
        return 0.0
    kappa = np.linalg.norm(np.cross(d1, d2), axis=1) / speed**3
    return float(1.0 / kappa.max()) if kappa.max() > 0 else math.inf


def _tightest(curve) -> tuple[float, float, float, np.ndarray]:
    """Where *curve* bends tightest, sampled as :func:`_min_radius`:
    ``(u, s, length, point)``, its parameter, its arc length from the
    start, the curve's length and the point (task 0129)."""
    u = np.linspace(0.0, 1.0, _SAMPLES)
    pos, d1, d2 = curve(u)
    kappa = np.linalg.norm(np.cross(d1, d2), axis=1) / np.linalg.norm(d1, axis=1)**3
    s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(pos, axis=0), axis=1))])
    k = int(np.argmax(kappa))
    return float(u[k]), float(s[k]), float(s[-1]), pos[k]


def _arc_length(curve) -> float:
    pos, _, _ = curve(np.linspace(0.0, 1.0, _SAMPLES))
    return float(np.linalg.norm(np.diff(pos, axis=0), axis=1).sum())


def _max_turn(frames: list[Frame]) -> float:
    """Largest normal turn between consecutive station frames, degrees."""
    return max(math.degrees(math.acos(np.clip(np.dot(a.normal, b.normal), -1, 1)))
               for a, b in zip(frames, frames[1:]))


def _transported_stations(curve, n_layers: int, start: Frame,
                          end: Frame | None = None,
                          period: float = math.pi / 2,
                          fractions: np.ndarray | None = None,
                          ) -> tuple[list[Frame], float]:
    """Station frames along *curve* for ``t`` in [0, 1], both ends included.

    Stations equidistribute arc length + turning angle (equal weight), so
    sharp turns get proportionally more stations; *fractions*
    (``station_fractions``) grade that measure instead of splitting it
    evenly.  ``up`` is parallel
    transported from *start* (Bishop frame, no spurious twist).  With *end*
    given, the last frame is *end* and the residual roll mismatch, modulo
    the section period *period* (P, ``PipeSpec.period``), is distributed
    linearly by arc length;
    it is returned as the absorbed twist.  Without *end* the last frame is
    the transported one and the twist is 0.
    """
    t = np.linspace(0.0, 1.0, _SAMPLES)
    pos, d1, _ = curve(t)
    seg = np.linalg.norm(np.diff(pos, axis=0), axis=1)
    s = np.concatenate([[0.0], np.cumsum(seg)])
    td = d1 / np.linalg.norm(d1, axis=1)[:, None]
    dtheta = np.arccos(np.clip(np.sum(td[:-1] * td[1:], axis=1), -1, 1))
    theta = np.concatenate([[0.0], np.cumsum(dtheta)])
    m = s / s[-1] + (theta / theta[-1] if theta[-1] > 1e-12 else 0.0)
    if fractions is None:
        fractions = np.linspace(0.0, 1.0, n_layers + 1)
    ts = np.interp(np.asarray(fractions) * m[-1], m, t)
    targets = np.interp(ts, t, s)          # arc length at each station
    P, D, _ = curve(ts)
    T = D / np.linalg.norm(D, axis=1)[:, None]
    T[0] = start.normal
    if end is not None:
        T[-1] = end.normal

    ups = [start.up]
    for k in range(1, len(T)):
        axis = np.cross(T[k - 1], T[k])
        n = np.linalg.norm(axis)
        u = ups[-1]
        if n > 1e-14:
            u = rotate(u, axis / n, math.atan2(n, np.dot(T[k - 1], T[k])))
        u = u - np.dot(u, T[k]) * T[k]
        ups.append(u / np.linalg.norm(u))

    twist = 0.0 if end is None else roll_mismatch(ups[-1], end.up, end.normal, period)
    frames = [Frame(P[k], T[k], rotate(ups[k], T[k], twist * targets[k] / targets[-1]))
              for k in range(len(T))]
    frames[0] = start
    if end is not None:
        frames[-1] = end
    return frames, twist


def _cubic_spline(points: np.ndarray, d0: np.ndarray, d1: np.ndarray | None = None):
    """Cubic spline through *points*, chord-length parametrised, as
    ``t -> (pos, first, second derivative)`` for ``t`` in [0, 1].

    The start derivative (per unit chord length) is clamped to *d0*; the end
    to *d1*, or natural (zero curvature) when *d1* is ``None``.
    """
    P = np.asarray(points, dtype=float)
    h = np.linalg.norm(np.diff(P, axis=0), axis=1)
    knots = np.concatenate([[0.0], np.cumsum(h)])
    n, L = len(h), knots[-1]
    A = np.zeros((n + 1, n + 1))
    rhs = np.zeros((n + 1, 3))
    slope = np.diff(P, axis=0) / h[:, None]
    A[0, 0], A[0, 1] = 2 * h[0], h[0]
    rhs[0] = 6 * (slope[0] - d0)
    for i in range(1, n):
        A[i, i - 1], A[i, i], A[i, i + 1] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]
        rhs[i] = 6 * (slope[i] - slope[i - 1])
    if d1 is None:
        A[n, n] = 1.0
    else:
        A[n, n - 1], A[n, n] = h[n - 1], 2 * h[n - 1]
        rhs[n] = 6 * (d1 - slope[n - 1])
    M = np.linalg.solve(A, rhs)

    def curve(u: np.ndarray):
        x = np.clip(np.asarray(u, dtype=float) * L, 0.0, L)
        i = np.clip(np.searchsorted(knots, x, side="right") - 1, 0, n - 1)
        hi, a, b = h[i][:, None], (knots[i + 1] - x)[:, None], (x - knots[i])[:, None]
        Mi, Mj, Pi, Pj = M[i], M[i + 1], P[i], P[i + 1]
        pos = (Mi * a**3 + Mj * b**3) / (6 * hi) \
            + (Pi / hi - Mi * hi / 6) * a + (Pj / hi - Mj * hi / 6) * b
        der = (-Mi * a**2 + Mj * b**2) / (2 * hi) - (Pi / hi - Mi * hi / 6) \
            + (Pj / hi - Mj * hi / 6)
        sec = (Mi * a + Mj * b) / hi
        return pos, der * L, sec * L * L

    return curve


# ---------------------------------------------------------------------------
# Spline pipe
# ---------------------------------------------------------------------------

@dataclass(frozen=True, kw_only=True)
class SplinePipe(Sweep):
    """Pipe along a cubic spline through *points* (first point = inlet).

    The spline leaves the inlet along its normal; it ends along
    *end_tangent* if given, otherwise with zero curvature.  Stations are
    placed as for ``Closure`` (arc length + turning angle), one axial layer
    each, with parallel-transported (Bishop) frames, so the outlet roll
    follows from the curve and every wall node lies on a station circle.

    Parameters
    ----------
    points : sequence of 3-vectors
        At least two distinct consecutive points; ``points[0]`` must be
        the inlet position.
    n_layers : int
        Hex layers (= stations) along the curve.
    end_tangent : 3-vector, optional
        Outlet direction (normalised).
    axial_grading : float
        Ratio of consecutive station spacings (in arc length + turning
        angle), inlet → outlet; 1 = uniform.
    """

    strategies = frozenset({0})   # switch classes it bridges (DESIGN A4)

    points:      Sequence[Vec3Like] = param(      # any sequence; stored as a tuple of float triples
        "length", "curve points, at least two; the first is the inlet position")
    n_layers:    int | None = param(
        "cells", "axial layers (stations) along the curve; None resolves from axial_cell",
        default=None, minimum=1, limit="MAX_CHORD_TURN")
    end_tangent: Vec3Like | None = param(
        "direction", "outlet direction; None leaves the curve free", default=None)
    axial_grading: float = param(
        "1", "ratio of consecutive axial cell lengths, inlet → outlet (1 = uniform)", default=1.0,
        exclusiveMinimum=0)

    def __post_init__(self) -> None:
        object.__setattr__(self, "points", tuple(tuple(map(float, p)) for p in self.points))
        if self.end_tangent is not None:
            object.__setattr__(self, "end_tangent", tuple(map(float, self.end_tangent)))

    def _curve(self, inlet: Frame):
        P = np.asarray(self.points)
        d1 = None
        if self.end_tangent is not None:
            d1 = np.asarray(self.end_tangent) / np.linalg.norm(self.end_tangent)
        return _cubic_spline(P, inlet.normal, d1)

    def centreline_length(self, inlet: Frame, spec: PipeSpec,
                          outlet: Frame | None = None) -> float:
        self._check_points(inlet, layers=False)
        return _arc_length(self._curve(inlet))

    def layers_ok(self, n: int, inlet: Frame, spec: PipeSpec,
                  outlet: Frame | None = None) -> bool:
        frames, _ = _transported_stations(self._curve(inlet), n, inlet,
                                          fractions=self.fractions(n))
        return _max_turn(frames) <= MAX_CHORD_TURN

    def _check_points(self, inlet: Frame, layers: bool = True) -> None:
        if layers:
            _check_n_layers(self.n_layers)
        if not self.axial_grading > 0:
            raise AssemblyError(f"axial_grading must be positive, got {self.axial_grading!r}",
                                code="value_not_positive", where={"field": "axial_grading"},
                                value=self.axial_grading, limit={"min_exclusive": 0})
        P = np.asarray(self.points)
        if P.ndim != 2 or P.shape[1] != 3 or len(P) < 2:
            raise AssemblyError("points must be at least two 3-vectors",
                                code="spline_points_invalid", where={"field": "points"})
        scale = max(1.0, float(np.abs(P).max()))
        if np.linalg.norm(P[0] - inlet.position) > 1e-9 * scale:
            raise AssemblyError(
                f"points[0] {P[0]} is not the inlet position {inlet.position}",
                code="spline_start_mismatch", where={"field": "points"}
            )
        if np.min(np.linalg.norm(np.diff(P, axis=0), axis=1)) < 1e-12 * scale:
            raise AssemblyError("consecutive points coincide",
                                code="spline_points_coincide", where={"field": "points"})
        if self.end_tangent is not None and np.linalg.norm(self.end_tangent) < 1e-12:
            raise AssemblyError("end_tangent must be non-zero",
                                code="spline_tangent_zero", where={"field": "end_tangent"})

    def ports(self, inlet: Frame, spec: PipeSpec) -> list[tuple[Frame, PipeSpec]]:
        self._check_points(inlet)
        frames, _ = _transported_stations(self._curve(inlet), self._n_layers, inlet,
                                          fractions=self.fractions(self._n_layers))
        return [(frames[-1], spec)]

    def tight_spot(self, a: Frame, b: Frame, spec: PipeSpec,
                   R: float) -> tuple[dict[str, str | int], str, str] | None:
        """The tightest place: its arc length, point and segment
        ``points[i]``–``points[i+1]``; the hint names the segment's end
        nearer to it (never ``points[0]``, the inlet).  In the last segment with an
        *end_tangent*, the end tangent is named when the same points
        without it (a free end) bend wider than *R* there (task 0129)."""
        u, s, length, x = _tightest(self._curve(a))
        P = np.asarray(self.points)
        knots = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        i = int(np.clip(np.searchsorted(knots / knots[-1], u, side="right") - 1, 0, len(P) - 2))
        at = (f" at {s:.4g} along it ({s / length:.0%} of {length:.4g}), point "
              f"({x[0]:.4g}, {x[1]:.4g}, {x[2]:.4g}), between points[{i}] and points[{i + 1}]")
        if self.end_tangent is not None and i == len(P) - 2:
            free = _cubic_spline(P, a.normal, None)
            t = np.linspace(knots[i] / knots[-1], 1.0, _SAMPLES)
            _, d1, d2 = free(t)
            kappa = np.linalg.norm(np.cross(d1, d2), axis=1) / np.linalg.norm(d1, axis=1)**3
            if kappa.max() < 1 / R:
                return ({"field": "end_tangent"},
                        f"turn end_tangent toward the last segment's direction "
                        f"(points[{i + 1}] − points[{i}]), or leave it out, so the path turns "
                        f"over a longer distance; the radius must exceed {R:.4g}", at)
        j = i if i > 0 and u - knots[i] / knots[-1] < knots[i + 1] / knots[-1] - u else i + 1
        return ({"field": "points", "index": i},
                f"move points[{j}] (or add a point between points[{i}] and "
                f"points[{i + 1}]) so the path turns over a longer distance; the radius must "
                f"exceed {R:.4g}", at)

    def path(self, a: Frame, b: Frame, spec: PipeSpec) -> Path:
        self._check_points(a)
        curve = self._curve(a)
        frames, _ = _transported_stations(curve, self._n_layers, a,
                                          fractions=self.fractions(self._n_layers))
        frames[-1] = b
        return Path(frames, [1] * self._n_layers, min_radius=_min_radius(curve))


# ---------------------------------------------------------------------------
# Closure
# ---------------------------------------------------------------------------

@dataclass(frozen=True, kw_only=True)
class Closure(Sweep):
    """Smooth run between two *existing* interfaces — closes loops.

    Only usable through ``Assembly.close()``: both ports are given, so
    ``ports()`` is undefined.  The centreline is a cubic Hermite curve that
    leaves the source along its normal and arrives at the target along its
    normal.  Stations equidistribute arc length plus turning angle, so
    sharp turns get more stations.  Cross-section frames are
    parallel-transported (no spurious twist) and the residual roll mismatch
    — modulo the symmetry period P of the cross-section (90° for a circle
    or a square, 180° for a rectangle) — is distributed linearly by arc
    length.  A mismatch of exactly P/2 could be absorbed either way and is
    rejected as ambiguous (DESIGN §8).

    Parameters
    ----------
    n_layers : int
        Hex layers along the run.
    tension : float
        End-tangent magnitude as a multiple of the chord length.  Larger
        values keep the run straighter near its ends.
    axial_grading : float
        Ratio of consecutive station spacings, source → target, as for
        ``SplinePipe``; 1 = uniform.
    """

    strategies = frozenset({0})   # switch classes it bridges (DESIGN A4)

    n_layers: int | None = param(
        "cells", "axial layers along the run; None resolves from axial_cell", default=None,
        minimum=1, limit="MAX_CHORD_TURN")
    tension:  float = param(
        "1", "end-tangent magnitude over the chord length", default=1.0, exclusiveMinimum=0)
    axial_grading: float = param(
        "1", "ratio of consecutive axial cell lengths, inlet → outlet (1 = uniform)", default=1.0,
        exclusiveMinimum=0)

    places_outlet = False

    def centreline_length(self, inlet: Frame, spec: PipeSpec,
                          outlet: Frame | None = None) -> float:
        return _arc_length(self._curve(inlet, required(outlet, "Closure's outlet frame")))

    def layers_ok(self, n: int, inlet: Frame, spec: PipeSpec,
                  outlet: Frame | None = None) -> bool:
        curve = self._curve(inlet, required(outlet, "Closure's outlet frame"))
        frames, _ = _transported_stations(curve, n, inlet,
                                          end=outlet, period=math.radians(spec.period_deg),
                                          fractions=self.fractions(n))
        return _max_turn(frames) <= MAX_CHORD_TURN

    def ports(self, inlet: Frame, spec: PipeSpec) -> list[tuple[Frame, PipeSpec]]:
        raise AssemblyTypeError("Closure joins two existing interfaces; use Assembly.close()",
                                code="closure_needs_close", hint="use Assembly.close()")

    def check(self, spec: PipeSpec) -> None:
        super().check(spec)
        if self.tension <= 0:
            raise AssemblyError(f"tension must be positive, got {self.tension!r}",
                                code="value_not_positive", where={"field": "tension"},
                                value=self.tension, limit={"min_exclusive": 0})

    # -- centreline -----------------------------------------------------

    def _hermite(self, a: Frame, b: Frame, t: np.ndarray):
        """Position, first and second derivative at parameters *t*."""
        p0, p1 = a.position, b.position
        L = np.linalg.norm(p1 - p0)
        m0 = self.tension * L * a.normal
        m1 = self.tension * L * b.normal
        t = t[:, None]
        t2, t3 = t * t, t * t * t
        pos = ((2*t3 - 3*t2 + 1) * p0 + (t3 - 2*t2 + t) * m0
               + (-2*t3 + 3*t2) * p1 + (t3 - t2) * m1)
        d1 = ((6*t2 - 6*t) * p0 + (3*t2 - 4*t + 1) * m0
              + (-6*t2 + 6*t) * p1 + (3*t2 - 2*t) * m1)
        d2 = ((12*t - 6) * p0 + (6*t - 4) * m0
              + (-12*t + 6) * p1 + (6*t - 2) * m1)
        return pos, d1, d2

    def _curve(self, a: Frame, b: Frame):
        return lambda t: self._hermite(a, b, t)

    def _min_bend_radius(self, a: Frame, b: Frame) -> float:
        return _min_radius(self._curve(a, b))

    def stations(self, a: Frame, b: Frame, period: float) -> tuple[list[Frame], float]:
        """Station frames (inclusive of both ends) and the absorbed twist,
        for a section of symmetry period *period* (radians)."""
        return _transported_stations(self._curve(a, b), self._n_layers, a,
                                     end=b, period=period,
                                     fractions=self.fractions(self._n_layers))

    def path(self, a: Frame, b: Frame, spec: PipeSpec) -> Path:
        if np.linalg.norm(b.position - a.position) < 1e-12:
            raise AssemblyError("source and target interfaces coincide",
                                code="closure_ends_coincide")
        period = math.radians(spec.period_deg)
        frames, twist = self.stations(a, b, period)
        if abs(abs(twist) - period / 2) < 1e-9:
            raise AssemblyError(
                f"roll mismatch of {math.degrees(twist):.4g}° is half the section's "
                f"symmetry period ({spec.period_deg:.4g}°), so it is "
                f"ambiguous which way to twist; roll one end",
                code="roll_mismatch_ambiguous", value=math.degrees(twist), hint="roll one end")
        return Path(frames, [1] * self._n_layers,
                    min_radius=self._min_bend_radius(a, b))
