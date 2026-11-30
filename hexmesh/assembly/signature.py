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
Port-face signatures and the topology-switch classifier (DESIGN A4,
decision 0011, docs/tasks/0019).

A face's **signature** is what fixes its mesh connectivity: per layer the
name, the layout kind and the chord-family counts, plus the section-level
counts and symmetry.  Geometry is left out: radii, shape dimensions and
``rot``.  Shape is geometry too (decision 0009): a circular and a
rectangular O-H core share the ``oh_core`` layout, the counts are per side
(``n_width``, ``n_height``; a circle has both equal to ``n_arc``), and the
period is the combinatorial one, from the counts: 90° when they are equal,
180° when not (roll handling uses the geometric ``PipeSpec.period``).  ``rot`` rotates the whole face rigidly, with the same entities
and nodes (task 0019), so it is placement, not connectivity.  Grading
(``radial_grading``, ``arc_bump``) is kept: an interface has one node set (decision
0016).

``classify(a, b)`` sorts a pair of signatures into a switch class:

* **0**: equal;
* **1**: they differ only by whole outermost layers present on one side
  (layer termination: the ring's end face is exposed, so it ends on a
  wall; ``ends="wall"``), or only by the core's layout, O-H vs H on one
  rectangle with equal counts (a rectangular O-H face is a pillowed H
  face, decision 0036; ``ends="pillow"``).  Bridging a pillow needs a
  fitting that declares ``pillows = True`` (``Switch``, task 0085);
* **2**: same layers and layouts, different counts or grading.  When
  the only differences are per-layer radial ``radial_grading`` (all counts and
  ``arc_bump`` equal), it is marked ``grading_only`` (decision 0016);
* **3**: anything else.

A fitting declares the classes it can bridge in ``strategies``: one
frozenset for every port pair (inlet → each outlet), or a tuple with one
frozenset per outlet.  ``check_port_pairs`` raises for any pair whose
class is not declared, naming what differs.  Declaring class 2 bridges
grading-only pairs only: a sweep interpolates grading per station.  A
count change has no fitting: hexmesh meshes a network at one density
(decision 0003, note 2026-11-10; docs/guide/sections.md, "One density per
network").
"""

from __future__ import annotations

from dataclasses import dataclass

from .errors import AssemblyError, AssemblyTypeError
from ..core.spec import LayerSpec, PipeSpec
from ..sections import h, oh
from ..errors import InternalError

# What a class needs, for error messages.  Classes 2 (beyond grading)
# and 3 have no fitting: say so, rather than name one that doesn't exist.
BRIDGES = {
    1: "layer termination (task 0018)",
    2: "a change of cell count, which no fitting makes: a network has one "
       "n_arc and one n_radial per layer",
    3: "a change of section topology, which no fitting makes",
}

#: The hint for a count difference (task 0132).
DENSITY_HINT = ("keep n_arc and each layer's n_radial (and arc_bump) as the inlet's: hexmesh "
                "meshes a network at one density; radial grading (radial_grading, first_cell) may "
                "change along a Reducer (docs/guide/sections.md, 'One density per network')")
#: The hint for a class-3 difference.
TOPOLOGY_HINT = ("keep the inlet's layer stack, n_outer and layout across this fitting; "
                 "end or start outer layers with stack_changes on a Straight, and change "
                 "the layout with a Switch where one applies")


@dataclass(frozen=True)
class LayerSig:
    name:  str
    kind:  str      # sections.oh.CORE_KIND | RING_KIND | sections.h.CORE_KIND
    n_radial:  int
    radial_grading:  object   # radial radial_grading; an H core's wall grading (PipeSpec.wall_grading)


@dataclass(frozen=True)
class Signature:
    n_outer: int
    period:  float  # combinatorial symmetry period, degrees (decisions 0009, 0010)
    n_width:  int    # divisions per side: width (corner 0 → 1) …
    n_height:  int    # … and height (corner 1 → 2); equal on a circle
    arc_bump:    float
    layers:  tuple[LayerSig, ...]


@dataclass(frozen=True)
class Difference:
    field: str
    a:     object
    b:     object
    text:  str = ""

    def __str__(self) -> str:
        return self.text or f"{self.field} ({self.a!r} vs {self.b!r})"


@dataclass(frozen=True)
class SwitchClass:
    cls:         int
    differences: tuple[Difference, ...] = ()
    ends:        str | None = None   # class 1: "wall" (termination) or "pillow" (O-H ↔ H)
    grading_only: bool = False       # class 2: only radial radial_grading differs (decision 0016)

    def __int__(self) -> int:
        return self.cls


def signature(spec: PipeSpec) -> Signature:
    """Connectivity signature of *spec* (pure Python, hashable)."""
    name, _ = spec._defined_core
    if spec.layout == "h":
        layers = [LayerSig(name, h.CORE_KIND, 0, spec.wall_grading)]
    else:
        layers = [LayerSig(name, oh.CORE_KIND, spec._core_n_radial, spec._core_radial_grading)]
    for sh in spec.shells:
        if not isinstance(sh, LayerSpec):
            raise InternalError(f"no signature for a {type(sh).__name__} layer")
        layers.append(LayerSig(sh.name, oh.RING_KIND, sh.n_radial, sh.radial_grading))
    m = spec.n_outer // 4       # the 4-corner face's counts (task 0088)
    c = spec.side_counts
    cw, ch = c[0] * m, c[m] * m
    period = 90.0 if cw == ch else 180.0
    return Signature(spec.n_outer, period, cw, ch, spec.arc_bump, tuple(layers))


def classify(a: Signature, b: Signature) -> SwitchClass:
    """Switch class of the pair *a* → *b*, with what differs."""
    if a == b:
        return SwitchClass(0)
    section = [Difference(f, getattr(a, f), getattr(b, f))
               for f in ("n_outer", "period") if getattr(a, f) != getattr(b, f)]
    if section:
        return SwitchClass(3, tuple(section))

    la, lb = a.layers, b.layers
    common = min(len(la), len(lb))
    # O-H ↔ H on one rectangle with equal counts: a rectangular O-H face is
    # a pillowed H face, so they differ by a closed ring (decision 0036)
    kinds = {la[0].kind, lb[0].kind}
    if (kinds == {oh.CORE_KIND, h.CORE_KIND} and la[0].name == lb[0].name
            and la[1:] == lb[1:] and (a.n_width, a.n_height, a.arc_bump) == (b.n_width, b.n_height, b.arc_bump)):
        return SwitchClass(1, (Difference("core", la[0].kind, lb[0].kind,
                                          f"core layout: {la[0].kind} vs {lb[0].kind}"),),
                           ends="pillow")
    same_frame = all((x.name, x.kind) == (y.name, y.kind) for x, y in zip(la, lb))
    if not same_frame:
        diffs = []
        for i, (x, y) in enumerate(zip(la, lb)):
            if (x.name, x.kind) != (y.name, y.kind):
                diffs.append(Difference(
                    "shells" if i else "core", (x.name, x.kind), (y.name, y.kind),
                    f"{'shells' if i else 'core'}: layer {i} is `{x.name}` ({x.kind}) "
                    f"vs `{y.name}` ({y.kind})"))
        if len(la) != len(lb):
            diffs.append(_extra_layers(la, lb))
        return SwitchClass(3, tuple(diffs))

    counts = _count_differences(a, b, common)
    if len(la) != len(lb):
        extra = _extra_layers(la, lb)
        if counts:
            return SwitchClass(3, tuple(counts) + (extra,))
        return SwitchClass(1, (extra,), ends="wall")
    return SwitchClass(2, tuple(counts),
                       grading_only=all(d.field.endswith(" radial_grading") for d in counts))


def _count_differences(a: Signature, b: Signature, common: int) -> list[Difference]:
    out = []
    if a.n_width == a.n_height and b.n_width == b.n_height:
        fields: tuple[str, ...] = ("arc_bump",)    # one count per side on both: say ``n_arc``
        if a.n_width != b.n_width:
            out.append(Difference("n_arc", a.n_width, b.n_width))
    else:
        fields = ("n_width", "n_height", "arc_bump")
    for f in fields:
        if getattr(a, f) != getattr(b, f):
            out.append(Difference(f, getattr(a, f), getattr(b, f)))
    for i in range(common):
        x, y = a.layers[i], b.layers[i]
        where = "core" if i == 0 else f"shell `{x.name}`"
        for f in ("n_radial", "radial_grading"):
            if getattr(x, f) != getattr(y, f):
                out.append(Difference(f"{where} {f}", getattr(x, f), getattr(y, f)))
    return out


def _extra_layers(la, lb) -> Difference:
    side, extra = ("the inlet", la[len(lb):]) if len(la) > len(lb) else ("the outlet", lb[len(la):])
    names = ", ".join(f"`{l.name}`" for l in extra)
    return Difference("shells", len(la), len(lb),
                      f"shells: layer {names} present only at {side}")


def strategies_for(fitting, k: int) -> frozenset:
    """Classes *fitting* can bridge on its port pair inlet → outlet *k*."""
    s = getattr(fitting, "strategies", None)
    if s is None:
        raise AssemblyTypeError(f"{type(fitting).__name__} declares no strategies (DESIGN A4)",
                                code="fitting_declares_no_strategies",
                                value=type(fitting).__name__,
                                hint="declare the switch classes it bridges, e.g. "
                                     "strategies = frozenset({0}) on the class")
    return s[k] if isinstance(s, tuple) else s


def check_port_pairs(fitting, specs: list[PipeSpec]) -> None:
    """Raise ValueError if a port pair's class is not in the fitting's
    strategies.  *specs* is ``[inlet, outlet 0, outlet 1, …]``."""
    name = type(fitting).__name__
    a = signature(specs[0])
    for k, spec in enumerate(specs[1:]):
        c = classify(a, signature(spec))
        allowed = strategies_for(fitting, k)
        port = "outlet" if len(specs) == 2 else f"outlet {k}"
        what = "; ".join(str(d) for d in c.differences)
        if c.cls == 2 and 2 in allowed and not c.grading_only:
            raise AssemblyError(
                f"{name}: {port} spec differs from the inlet in {what}. That is "
                f"switch class 2 beyond radial grading (counts or arc_bump): "
                f"{BRIDGES[2]}; {name} changes radial grading (radial_grading) only",
                code="switch_class_not_declared", where={"field": port}, value=int(c.cls),
                hint=DENSITY_HINT)
        if c.cls == 1 and c.ends == "pillow" and not getattr(fitting, "pillows", False):
            raise AssemblyError(
                f"{name}: {port} spec differs from the inlet in {what}. That is switch "
                f"class 1, a pillow (a rectangular O-H face is a pillowed H face): put a "
                f"Switch between them (decision 0036, task 0085)"
                + (f"; {name} bridges layer termination only" if 1 in allowed else ""),
                code="switch_needed", where={"field": port}, value=int(c.cls),
                hint="put a Switch between them")
        if c.cls in allowed:
            continue
        raise AssemblyError(
            f"{name}: {port} spec differs from the inlet in {what}. That is "
            f"switch class {c.cls}, which needs {BRIDGES[c.cls]}; {name} "
            f"declares strategies {sorted(allowed)}",
            code="switch_class_not_declared", where={"field": port}, value=int(c.cls),
            hint={2: DENSITY_HINT, 3: TOPOLOGY_HINT}.get(c.cls))
