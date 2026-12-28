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
Centreline graphs (decision 0085, task 0267): a network as nodes with
positions and radii, joined by edges.  Skeleton-based hex methods,
vessel segmentation and scanned pipework all reduce a network to one.

- ``read_centrelines(path or dict, units=…)``: the graph as a
  ``NetworkModel`` (decision 0032), for ``hexmesh.interchange.build``;
- ``write_centrelines(asm)``: an assembly's graph in the same format.

Importable, **not promised for 1.0** (docs/STABILITY.md): neither name
is in ``docs/api-1.0.json``.  The format, the junction rules and what
isn't supported are in docs/guide/centrelines.md.

The format (``SCHEMA``)::

    {"format": "hexmesh-centrelines", "version": 1, "unit": "mm",
     "nodes": [{"id": "a", "position": [0, 0, 0], "radius": 9.0,
                "name": "inlet", "inlet": true}, …],
     "edges": [{"nodes": ["a", "b"],
                "points": [{"position": [0, 0, 50], "radius": 8.8}, …]}, …]}

How a graph becomes parts:

- **an edge's radius** comes from its points and its end nodes: a point
  without a radius takes the one before it.  A junction node's radius
  isn't an edge's; an edge between two junctions with no radius of its
  own takes the smaller junction's.  Consecutive radii within
  ``radius_tolerance`` (relative) of a run's first are one ``Polyline``
  at their mean; the segment between two runs is a ``Reducer`` (a cone).
- **a junction** (degree 3) is entered by its *stem*, the leg toward the
  inlet.  A leg within ``COLLINEAR_TOL`` of the stem's continuation makes
  it a tee (that leg the run), the third leg its branch; otherwise a wye,
  in the plane fitted through its legs by SVD.  Each leg starts at the
  junction's ball: ``BALL_MARGIN`` × the fitting's own length for that
  leg, at least the largest leg radius.
- **ends** (degree 1) are ``Terminal``s, named from the file or ``end1``,
  ``end2``, … in file order.
"""

from __future__ import annotations

import json
import math
import re
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

from ... import units as _u
from ...errors import ReaderError
from ...types import JSONObject
from ..model import (Junction, NetworkModel, Polyline, Port, Provenance, Reducer, Section,
                     Straight, Terminal, IMPORTERS, register_formatter)
from ..operations import import_entry

FORMAT = "hexmesh-centrelines"
VERSION = 1
UNITS = {"m": _u.m, "cm": _u.cm, "mm": _u.mm, "um": _u.um, "inch": _u.inch, "ft": _u.ft}

#: relative radius change within which consecutive radii are one size.
#: Nominal pipe sizes differ by at least 6.7 % (NPS 30 → 32), so 5 % keeps
#: every real size change; segmentation noise above it shows as steps,
#: which the report lists.
RADIUS_TOLERANCE = 0.05
#: degrees: a leg this close to the stem's continuation is a tee's run
COLLINEAR_TOL = 10.0
#: degrees: the most a wye's leg may leave the plane fitted through its legs
PLANE_TOL = 10.0
#: degrees: the most each daughter is turned to make the wye symmetric
SYMMETRY_TOL = 10.0
#: a junction's ball: this × the fitting's own length for the leg
BALL_MARGIN = 1.1
#: degrees: the half-angle of the cone a reducer at a junction's leg makes
REDUCER_HALF_ANGLE = 30.0

_NAME = re.compile(r"^[A-Za-z0-9_]+$")
_TOP_KEYS = {"format", "version", "unit", "nodes", "edges", "description"}
_NODE_KEYS = {"id", "position", "radius", "name", "inlet"}
_EDGE_KEYS = {"nodes", "points"}
_POINT_KEYS = {"position", "radius"}

_vec3 = {"type": "array", "items": {"type": "number"}, "minItems": 3, "maxItems": 3}
_radius = {"type": "number", "exclusiveMinimum": 0}
#: JSON Schema (2020-12) of the format, version 1
SCHEMA: JSONObject = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "$id": "hexmesh-centrelines-1",
    "title": "hexmesh centreline graph, version 1",
    "type": "object",
    "required": ["format", "version", "nodes", "edges"],
    "additionalProperties": False,
    "properties": {
        "format": {"const": FORMAT},
        "version": {"const": VERSION},
        "unit": {"enum": list(UNITS),
                 "description": "the length unit of positions and radii; required unless "
                                "read_centrelines is given units="},
        "description": {"type": "string"},
        "nodes": {"type": "array", "items": {
            "type": "object", "required": ["id", "position", "radius"],
            "additionalProperties": False,
            "properties": {
                "id": {"type": "string", "minLength": 1},
                "position": _vec3, "radius": _radius,
                "name": {"type": "string", "pattern": _NAME.pattern,
                         "description": "an end's patch name"},
                "inlet": {"type": "boolean", "description": "the end flow enters by"}}}},
        "edges": {"type": "array", "items": {
            "type": "object", "required": ["nodes"], "additionalProperties": False,
            "properties": {
                "nodes": {"type": "array", "items": {"type": "string"},
                          "minItems": 2, "maxItems": 2},
                "points": {"type": "array", "items": {
                    "type": "object", "required": ["position"],
                    "additionalProperties": False,
                    "properties": {"position": _vec3, "radius": _radius}}}}}},
    },
}


# --- parsing -----------------------------------------------------------------------

@dataclass
class _Node:
    id: str
    pos: np.ndarray
    radius: float
    name: str | None
    inlet: bool
    index: int
    edges: list[int] = field(default_factory=list)


@dataclass
class _Edge:
    a: str
    b: str
    points: list[tuple[np.ndarray, float | None]]
    index: int


# Errors: a format problem is a ``ReaderError`` (``reader_format_invalid``); a
# graph problem is an ``AssemblyError``, as the builder raises the same codes.

def _said(source: str, msg: str) -> str:
    return f"{source}: {msg}"


def _where(source: str, field_: str | None = None) -> dict[str, Any]:
    where: dict[str, Any] = {"source": {"file": source}}
    if field_ is not None:
        where["field"] = field_
    return where


def _labelled(e) -> dict[str, Any]:
    return {"label": e.name} if e is not None else {}


def _number(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _position(x, scale: float, source: str, what: str) -> np.ndarray:
    if not (isinstance(x, (list, tuple)) and len(x) == 3 and all(_number(v) for v in x)):
        raise ReaderError(_said(source, f"{what}: position must be three numbers, got {x!r}"), code="reader_format_invalid", where=_where(source, what), value=x)
    return np.asarray(x, dtype=float) * scale


def _radius_of(x, scale: float, source: str, what: str) -> float:
    if not (_number(x) and x > 0):
        raise ReaderError(_said(source, f"{what}: radius must be a positive number, got {x!r}"), code="reader_format_invalid", where=_where(source, what), value=x)
    return float(x) * scale


def _keys(obj, allowed: set[str], source: str, what: str) -> None:
    if not isinstance(obj, dict):
        raise ReaderError(_said(source, f"{what} must be an object, got {type(obj).__name__}"), code="reader_format_invalid", where=_where(source, what), value=None)
    extra = sorted(set(obj) - allowed)
    if extra:
        raise ReaderError(_said(source, f"{what}: unknown key(s) {', '.join(extra)} (allowed: "
                    f"{', '.join(sorted(allowed))})"), code="reader_format_invalid", where=_where(source, what), value=extra)


def _parse(doc, source: str, units: str | None):
    from ...assembly import AssemblyError
    _keys(doc, _TOP_KEYS, source, "the file")
    if doc.get("format") != FORMAT:
        raise ReaderError(_said(source, f"format must be {FORMAT!r}, got {doc.get('format')!r}"), code="reader_format_invalid", where=_where(source, "format"), value=doc.get("format"))
    if doc.get("version") != VERSION:
        raise ReaderError(_said(source, f"version {doc.get('version')!r} is not supported (this reader reads "
                    f"version {VERSION})"), code="reader_format_invalid", where=_where(source, "version"), value=doc.get("version"))
    unit = doc.get("unit")
    if unit is None and units is None:
        raise ReaderError(_said(source, f"no length unit: give \"unit\" ({', '.join(UNITS)}) in the file, or "
                    f"read_centrelines(..., units=...)"), code="reader_format_invalid", where=_where(source, "unit"), value=None)
    if unit is not None and units is not None and unit != units:
        raise ReaderError(_said(source, f"the file's unit is {unit!r} but units={units!r} was given"), code="reader_format_invalid", where=_where(source, "unit"), value=[unit, units])
    unit = unit if unit is not None else units
    if unit not in UNITS:
        raise ReaderError(_said(source, f"unit {unit!r} is not one of {', '.join(UNITS)}"), code="reader_format_invalid", where=_where(source, "unit"), value=unit)
    scale = UNITS[unit]
    raw_nodes, raw_edges = doc.get("nodes"), doc.get("edges")
    if not isinstance(raw_nodes, list) or not isinstance(raw_edges, list):
        raise ReaderError(_said(source, "nodes and edges must be lists"), code="reader_format_invalid", where=_where(source, "nodes"), value=None)
    nodes: dict[str, _Node] = {}
    for i, n in enumerate(raw_nodes):
        what = f"nodes[{i}]"
        _keys(n, _NODE_KEYS, source, what)
        nid = n.get("id")
        if not isinstance(nid, str) or not nid:
            raise ReaderError(_said(source, f"{what}: id must be a non-empty string, got {nid!r}"), code="reader_format_invalid", where=_where(source, what), value=nid)
        what = f"node {nid}"
        if nid in nodes:
            raise ReaderError(_said(source, f"two nodes have the id {nid!r}"), code="reader_format_invalid", where=_where(source, "id"), value=nid)
        name = n.get("name")
        if name is not None and not (isinstance(name, str) and _NAME.match(name)):
            raise ReaderError(_said(source, f"{what}: name {name!r} must be letters, digits and _"), code="reader_format_invalid", where=_where(source, what), value=name)
        inlet = n.get("inlet", False)
        if not isinstance(inlet, bool):
            raise ReaderError(_said(source, f"{what}: inlet must be true or false"), code="reader_format_invalid", where=_where(source, what), value=inlet)
        nodes[nid] = _Node(nid, _position(n.get("position"), scale, source, what),
                           _radius_of(n.get("radius"), scale, source, what), name, inlet, i)
    edges: list[_Edge] = []
    for i, e in enumerate(raw_edges):
        what = f"edges[{i}]"
        _keys(e, _EDGE_KEYS, source, what)
        ends = e.get("nodes")
        if not (isinstance(ends, list) and len(ends) == 2 and all(isinstance(x, str) for x in ends)):
            raise ReaderError(_said(source, f"{what}: nodes must be two node ids, got {ends!r}"), code="reader_format_invalid", where=_where(source, what), value=ends)
        a, b = ends
        for x in (a, b):
            if x not in nodes:
                raise ReaderError(_said(source, f"{what}: no node {x!r}"), code="reader_format_invalid", where=_where(source, what), value=x)
        if a == b:
            raise AssemblyError(_said(source, f"{what}: joins node {a} to itself"), code="network_loop", where=_where(source, what), value=a)
        what = f"edge {a}–{b}"
        points = []
        raw_points = e.get("points", [])
        if not isinstance(raw_points, list):
            raise ReaderError(_said(source, f"{what}: points must be a list"), code="reader_format_invalid", where=_where(source, what), value=None)
        for k, p in enumerate(raw_points):
            pw = f"{what}, point {k}"
            _keys(p, _POINT_KEYS, source, pw)
            r = p.get("radius")
            points.append((_position(p.get("position"), scale, source, pw),
                           None if r is None else _radius_of(r, scale, source, pw)))
        edges.append(_Edge(a, b, points, i))
        nodes[a].edges.append(i)
        nodes[b].edges.append(i)
    return nodes, edges, unit


# --- geometry ----------------------------------------------------------------------

def _unit(v: np.ndarray) -> np.ndarray:
    n = float(np.linalg.norm(v))
    return v / n if n > 0 else v


def _angle(a: np.ndarray, b: np.ndarray) -> float:
    return math.degrees(math.acos(float(np.clip(np.dot(_unit(a), _unit(b)), -1.0, 1.0))))


def _length(points: list[np.ndarray]) -> float:
    return float(sum(np.linalg.norm(q - p) for p, q in zip(points, points[1:])))


def _tee_run(R: float, r: float, angle: float) -> float:
    """The ``Tee``'s own run length (``Tee(run_length=None)``, resolved) for a
    bare main of radius *R* and branch *r*: it depends on the radii and the
    angle only, not on the counts (measured, task 0267)."""
    from ...assembly import Tee
    from ...core.spec import PipeSpec
    from ...assembly.interface import Frame
    spec = PipeSpec(n_arc=4).core("fluid", radius=R, n_radial=2)
    frame = Frame.from_vectors([0.0, 0.0, 0.0], [0.0, 0.0, 1.0], [1.0, 0.0, 0.0])
    tee = Tee(branch_radius=min(r, R), branch_length=10 * R, angle=angle)
    run = tee.resolve(frame, spec).run_length
    assert run is not None, "Tee.resolve fills run_length"
    return float(run)


def _tee_branch(R: float, r: float, angle: float) -> float:
    """The ``Tee``'s shortest branch length: its turning station's height."""
    from ...assembly.tee import turning_height
    return float(turning_height(R, r, 0.0, angle))


def _wye_lengths(R: float, half: float) -> tuple[float, float]:
    """(stem, daughter) for a wye of stem radius *R*, daughters *half*
    degrees each side: the stem the builder trims to, ``R·(tan h + 0.6)``
    (``interchange.build``), and the ``Wye``'s shortest daughter,
    ``R·(cot h + 1)``."""
    from ...assembly.wye import inlet_clearance
    h = math.radians(half)
    return R * (inlet_clearance(h) + 0.5), R * (1.0 / math.tan(h) + 1.0)


# --- the reader --------------------------------------------------------------------

@dataclass
class _Leg:
    """A junction's leg: the branch it starts, its direction and radius at
    the junction."""
    branch: int
    direction: np.ndarray
    size: float            # its radius
    far: str               # the key node at its other end


@dataclass
class _Branch:
    """A route between two key nodes (ends, junctions), through degree-2
    nodes: points from the parent node to the child, radii (None: not
    given)."""
    parent: str
    child: str
    points: list[np.ndarray]
    radii: list[float | None]
    nodes: list[str]                    # the file's nodes along it


@dataclass
class _Junction:
    node: str
    form: str                            # "tee" or "wye"
    stem: _Leg
    legs: list[_Leg]                     # children: tee (run, branch); wye (a, b)
    centre: np.ndarray
    axis: np.ndarray = field(default_factory=lambda: np.zeros(3))   # flow in
    starts: dict[int, tuple[np.ndarray, np.ndarray, float, float]] = field(default_factory=dict)
    # branch → (start point, direction, ball, port radius)
    stem_ball: float = 0.0
    angle: float = 0.0
    out_of_plane: float = 0.0              # a wye's: degrees, its worst leg
    asymmetry: float = 0.0                 # a wye's: degrees each daughter turns


def read_centrelines(source: str | Path | JSONObject, *, units: str | None = None,
                     split_junctions: bool = False,
                     radius_tolerance: float = RADIUS_TOLERANCE) -> NetworkModel:
    """A centreline graph (a file path or the parsed JSON) as a
    ``NetworkModel``.  Build it with ``hexmesh.interchange.build(model,
    spec, axial_cell=…, kinks="spline")``: edges that turn are splines.

    *units*: the length unit, when the file has none (``"mm"``, …); a file's
    own unit must agree.  There is no default (decision 0047).
    *split_junctions*: a node of four or more legs becomes wyes and tees
    joined by short segments (Livesu et al.), each in the report; without
    it such a node is an error naming it.  *radius_tolerance*: relative;
    radii closer than this are one size (``RADIUS_TOLERANCE``).

    ``model.report["centrelines"]`` lists the inlet and how it was chosen,
    each junction's form and angle, the splits, the radius steps and the
    runs built at a mean radius.  Not promised for 1.0.
    """
    if isinstance(source, dict):
        doc, name = source, "<graph>"
    else:
        path = Path(source)
        name = str(path)
        if not path.exists():
            from ...errors import ReaderFileNotFound
            raise ReaderFileNotFound(f"{name}: no such file", code="cli_input_unreadable",
                                     where={"source": {"file": name}})
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            raise ReaderError(_said(name, f"not JSON: {e}"), code="reader_format_invalid", where=_where(name, None), value=None) from None
    nodes, edges, unit = _parse(doc, name, units)
    reader = _Reader(nodes, edges, name, split_junctions, radius_tolerance)
    model = reader.model()
    import_entry(model, FORMAT, source if isinstance(source, dict) else name,
                 {"units": units, "split_junctions": split_junctions,
                  "radius_tolerance": radius_tolerance})
    model.report["centrelines"]["unit"] = unit
    return model


class _Reader:
    def __init__(self, nodes: dict[str, _Node], edges: list[_Edge], source: str,
                 split: bool, rtol: float):
        self.nodes, self.edges, self.source = nodes, edges, source
        self.split, self.rtol = split, rtol
        self.report: dict[str, Any] = {"junctions": {}, "splits": [], "steps": [],
                                       "means": [], "ignored_names": []}

    # -- errors: the nodes in ``where["nodes"]`` --
    def said(self, msg: str) -> str:
        return f"{self.source}: {msg}"

    def where(self, nodes=()) -> dict[str, Any]:
        return {"source": {"file": self.source}, "nodes": list(nodes)}

    # -- the tree --
    def _tree(self) -> str:
        from ...assembly import AssemblyError
        nodes, edges = self.nodes, self.edges
        if not edges:
            raise AssemblyError(self.said("the graph has no edges"), code="network_empty", where=self.where(()))
        seen = {e.a for e in edges[:1]}
        queue = deque(seen)
        while queue:
            n = queue.popleft()
            for i in nodes[n].edges:
                e = edges[i]
                m = e.b if e.a == n else e.a
                if m not in seen:
                    seen.add(m)
                    queue.append(m)
        missing = [n for n in nodes if n not in seen]
        if missing:
            raise AssemblyError(self.said(f"the graph is not one piece: node {missing[0]} is not connected "
                            f"to node {edges[0].a}"), code="network_disconnected", where=self.where(missing[:1]))
        if len(edges) != len(nodes) - 1:
            raise AssemblyError(self.said(f"the graph has a loop ({len(edges)} edges for {len(nodes)} "
                            f"nodes); a network must be a tree"), code="network_loop", where=self.where(()))
        marked = [n for n in nodes.values() if n.inlet]
        if len(marked) > 1:
            raise AssemblyError(self.said(f"{len(marked)} nodes are marked inlet ({', '.join(n.id for n in marked)}); "
                            f"mark one"), code="inlet_not_open_end", where=self.where([n.id for n in marked]))
        ends = [n for n in nodes.values() if len(n.edges) == 1]
        if marked:
            if len(marked[0].edges) != 1:
                raise AssemblyError(self.said(f"node {marked[0].id} is marked inlet but has "
                                f"{len(marked[0].edges)} edges; the inlet is an end"), code="inlet_not_open_end", where=self.where([marked[0].id]))
            self.report["inlet"], self.report["inlet_chosen"] = marked[0].id, "marked"
            return marked[0].id
        best = max(ends, key=lambda n: (n.radius, -n.index))
        self.report["inlet"], self.report["inlet_chosen"] = best.id, "the end of largest radius"
        return best.id

    def _branches(self, inlet: str) -> None:
        """Walk from the inlet: each route between key nodes, oriented."""
        nodes, edges = self.nodes, self.edges
        self.key = {n for n, v in nodes.items() if len(v.edges) != 2}
        self.branches: list[_Branch] = []
        self.children: dict[str, list[int]] = {n: [] for n in self.key}
        self.parent_branch: dict[str, int] = {}
        stack: list[tuple[str, int | None]] = [(inlet, None)]
        while stack:
            start, via = stack.pop(0)
            for i in nodes[start].edges:
                if i == via:
                    continue
                pts, radii, along = [nodes[start].pos], [self._end_radius(start)], [start]
                prev, edge = start, edges[i]
                while True:
                    inner = edge.points if edge.a == prev else edge.points[::-1]
                    for p, r in inner:
                        pts.append(p)
                        radii.append(r)
                    nxt = edge.b if edge.a == prev else edge.a
                    along.append(nxt)
                    pts.append(nodes[nxt].pos)
                    if nxt in self.key:
                        radii.append(self._end_radius(nxt))
                        break
                    radii.append(nodes[nxt].radius)
                    if nodes[nxt].name:
                        self.report["ignored_names"].append(nxt)
                    j = next(k for k in nodes[nxt].edges if k != edge.index)
                    prev, edge = nxt, edges[j]
                b = _Branch(start, nxt, pts, radii, along)
                self.branches.append(b)
                self.children[start].append(len(self.branches) - 1)
                self.parent_branch[nxt] = len(self.branches) - 1
                stack.append((nxt, edge.index))

    def _end_radius(self, n: str) -> float | None:
        """A key node's radius as its edges see it: an end's; a junction's
        isn't an edge's (None)."""
        return self.nodes[n].radius if len(self.nodes[n].edges) == 1 else None

    def _radii(self, b: _Branch) -> list[float]:
        """The branch's radius at each point: a point without one takes the
        one before (the first known, at the start); none at all: the smaller
        junction's."""
        known = [r for r in b.radii if r is not None]
        if not known:
            known = [min(self.nodes[b.parent].radius, self.nodes[b.child].radius)]
        out, last = [], known[0]
        for r in b.radii:
            last = r if r is not None else last
            out.append(last)
        return out

    def _leg(self, i: int, at_parent: bool) -> _Leg:
        b = self.branches[i]
        pts = b.points if at_parent else b.points[::-1]
        radii = self._radii(b)
        radii = radii if at_parent else radii[::-1]
        c = pts[0]
        k = next((k for k in range(1, len(pts)) if np.linalg.norm(pts[k] - c) > 1e-12), None)
        if k is None:
            raise ReaderError(self.said(f"edge {b.parent}–{b.child} has no length"), code="reader_format_invalid", where=self.where([b.parent, b.child]))
        return _Leg(i, _unit(pts[k] - c), radii[0], b.child if at_parent else b.parent)

    # -- splitting (Livesu et al.) --
    def _split(self, n: str) -> None:
        """Node *n* of four or more legs: peel one child at a time into a
        junction at *n*, the rest moved to a new node along their bundle."""
        k = 0
        while len(self.children[n]) > 2:
            k += 1
            stem = self._leg(self.parent_branch[n], at_parent=False)
            kids = [self._leg(i, at_parent=True) for i in self.children[n]]
            ahead = -stem.direction
            run = min(kids, key=lambda g: _angle(ahead, g.direction))
            if _angle(ahead, run.direction) <= COLLINEAR_TOL:
                towards = run.direction
                rest = [g for g in kids if g is not run]
            else:
                mean = _unit(np.sum([g.direction for g in kids], axis=0))
                rest = kids
                towards = None
            peel = max((g for g in rest), key=lambda g: (_angle(towards if towards is not None
                                                                 else mean, g.direction)))
            remaining = [g for g in kids if g is not peel]
            if towards is None:
                towards = _unit(np.sum([g.direction for g in remaining], axis=0))
            new = f"{n}_split{k}"
            R = stem.size
            length = 4.0 * R
            for _ in range(4):        # the segment: the two junctions' balls
                pos = self.nodes[n].pos + length * towards
                need = self._split_need(n, stem, peel, towards, R, pos, remaining)
                if abs(need - length) <= 1e-9 * R:
                    break
                length = need
            pos = self.nodes[n].pos + length * towards
            self.nodes[new] = _Node(new, pos, R, None, False, len(self.nodes))
            self.key.add(new)
            seg = _Branch(n, new, [self.nodes[n].pos, pos], [R, R], [n, new])
            self.branches.append(seg)
            si = len(self.branches) - 1
            self.parent_branch[new] = si
            moved = [g.branch for g in remaining]
            self.children[new] = moved
            self.children[n] = [peel.branch, si]
            for i, g in zip(moved, remaining):   # each keeps its direction at n
                b = self.branches[i]
                b.parent = new
                b.points = [pos, pos + 1e-3 * R * g.direction] + b.points[1:]
                b.radii = [b.radii[0], None] + b.radii[1:]
            self.report["splits"].append({"node": n, "new_node": new,
                                          "segment_length": float(length)})

    def _split_need(self, n, stem, peel, towards, R, pos, remaining) -> float:
        a = self._classify_legs(n, stem, [peel, _Leg(-1, towards, R, "")])
        b_legs = [_Leg(g.branch, g.direction, g.size, g.far) for g in remaining]
        b = self._classify_legs(n, _Leg(-1, -towards, R, n), b_legs)
        ball_a = a.starts[-1][2] if -1 in a.starts else 0.0
        return ball_a + b.stem_ball

    # -- junctions --
    def _classify(self, n: str) -> _Junction:
        stem = self._leg(self.parent_branch[n], at_parent=False)
        kids = [self._leg(i, at_parent=True) for i in self.children[n]]
        return self._classify_legs(n, stem, kids)

    def _classify_legs(self, n: str, stem: _Leg, kids: list[_Leg]) -> _Junction:
        from ...assembly import AssemblyError
        c = self.nodes[n].pos
        ahead = -stem.direction
        R = stem.size
        rmax = max([stem.size] + [g.size for g in kids])
        far = {g.branch: g.far for g in kids}
        by_angle = sorted(kids, key=lambda g: _angle(ahead, g.direction))
        if _angle(ahead, by_angle[0].direction) <= COLLINEAR_TOL:
            run, branch = by_angle
            axis = _unit(ahead + run.direction)
            theta = _angle(axis, branch.direction)
            if abs(theta - 90.0) <= 1.0:
                theta = 90.0
            if theta > 90.0:
                raise AssemblyError(self.said(f"node {n}: the branch to {far[branch.branch]} leans {theta - 90:.3g}° "
                    f"upstream of the run; a tee's branch leans downstream"), code="tee_branch_angled", where=self.where([n, far[branch.branch]]), value=theta, limit={"max": 90}, hint="mark the inlet at the network's other end, so the run flows the "
                         "way the branch leans")
            r = branch.size
            if r > R * (1 + self.rtol):
                raise AssemblyError(self.said(f"node {n}: the branch to {far[branch.branch]} (radius {r:.4g} m) is wider "
                    f"than the run ({R:.4g} m); a tee's branch is at most the run's size"), code="branch_radius_out_of_range", where=self.where([n, far[branch.branch]]), value=r, limit={"max": R})
            from ...assembly.limits import TEE_MAX_RATIO
            port_r = R if r >= R * (1 - self.rtol) or r > float(TEE_MAX_RATIO) * R else r
            run_ball = max(BALL_MARGIN * _tee_run(R, port_r, theta), rmax)
            branch_ball = max(BALL_MARGIN * _tee_branch(R, port_r, theta), rmax)
            j = _Junction(n, "tee", stem, [run, branch], c, axis=axis, angle=theta)
            j.stem_ball = run_ball
            j.starts[run.branch] = (c + run_ball * axis, axis, run_ball, R)
            j.starts[branch.branch] = (c + branch_ball * branch.direction, branch.direction,
                                       branch_ball, port_r)
            return j
        a, b = kids
        d = np.array([stem.direction, a.direction, b.direction])
        normal = np.linalg.svd(d)[2][-1]
        worst = 0.0
        for g, name in ((stem, stem.far), (a, far[a.branch]), (b, far[b.branch])):
            off = math.degrees(math.asin(min(1.0, abs(float(np.dot(g.direction, normal))))))
            worst = max(worst, off)
            if off > PLANE_TOL:
                raise AssemblyError(self.said(f"node {n}: the leg to {name} is {off:.3g}° out of the junction's plane "
                    f"(at most {PLANE_TOL:g}° for a wye)"), code="ypiece_asymmetric", where=self.where([n, name]), value=off, limit={"max": PLANE_TOL})
        proj = [_unit(g.direction - np.dot(g.direction, normal) * normal) for g in (stem, a, b)]
        axis = -proj[0]
        ha, hb = _angle(axis, proj[1]), _angle(axis, proj[2])
        sa = _unit(proj[1] - np.dot(proj[1], axis) * axis)
        sb = _unit(proj[2] - np.dot(proj[2], axis) * axis)
        if float(np.dot(sa, sb)) > 0:
            raise AssemblyError(self.said(f"node {n}: both legs, to {far[a.branch]} and {far[b.branch]}, "
                            f"leave on one side of the stem; a wye's daughters leave on "
                            f"either side"), code="ypiece_asymmetric", where=self.where([n]), value=[ha, hb])
        total = ha + hb
        asym = abs(ha - hb) / 2
        if asym > SYMMETRY_TOL:
            raise AssemblyError(self.said(f"node {n}: daughters at {ha:.3g}° and {hb:.3g}° from the stem; a wye is "
                f"symmetric, and each may turn at most {SYMMETRY_TOL:g}° ({asym:.3g}° here)"), code="ypiece_asymmetric", where=self.where([n]), value=asym, limit={"max": SYMMETRY_TOL})
        from ...assembly.limits import WYE_ANGLE_MAX, WYE_ANGLE_MIN
        if not float(WYE_ANGLE_MIN) <= total <= float(WYE_ANGLE_MAX):
            raise AssemblyError(self.said(f"node {n}: a wye of {total:.4g}° between its daughters; a Wye is "
                            f"{float(WYE_ANGLE_MIN):g}° to {float(WYE_ANGLE_MAX):g}°"), code="angle_out_of_range", where=self.where([n]), value=total, limit={"min": float(WYE_ANGLE_MIN), "max": float(WYE_ANGLE_MAX)})
        half = total / 2
        stem_len, daughter = _wye_lengths(R, half)
        ball = max(BALL_MARGIN * daughter, rmax)
        j = _Junction(n, "wye", stem, [a, b], c, axis=axis, angle=total,
                      out_of_plane=worst, asymmetry=asym)
        j.stem_ball = max(BALL_MARGIN * stem_len, rmax)
        h = math.radians(half)
        sb = -sa
        for g, s in ((a, sa), (b, sb)):
            q = math.cos(h) * axis + math.sin(h) * s
            j.starts[g.branch] = (c + ball * q, q, ball, R)
        return j

    # -- the model --
    def model(self) -> NetworkModel:
        from ...assembly import AssemblyError
        inlet = self._tree()
        self._branches(inlet)
        for n in list(self.key):
            deg = len(self.nodes[n].edges)
            if deg > 3:
                if not self.split:
                    raise AssemblyError(self.said(f"node {n} joins {deg} edges; hexmesh has no cross (a junction of "
                        f"three legs at most)"), code="cross_unsupported", where=self.where([n]), value=deg, limit={"max": 3}, hint="read_centrelines(..., split_junctions=True) splits it into "
                             "junctions of three legs joined by short segments")
                self._split(n)
        juncs: dict[str, _Junction] = {}
        for n in sorted((k for k in self.key if len(self.children.get(k, [])) == 2),
                        key=lambda k: self.nodes[k].index):
            j = juncs[n] = self._classify(n)
            self.report["junctions"][n] = {"form": j.form, "angle": round(j.angle, 6)}
            if j.form == "wye":
                self.report["junctions"][n].update(out_of_plane=round(j.out_of_plane, 6),
                                                   asymmetry=round(j.asymmetry, 6))
        self.juncs = juncs
        rmin = min(n.radius for n in self.nodes.values())
        model = NetworkModel(snap_tolerance=1e-3 * rmin, snap_source="centrelines")
        self.m = model
        self.names = self._end_names(inlet)
        order = deque([inlet])
        while order:
            n = order.popleft()
            for i in self.children.get(n, []):
                self._emit(i)
                order.append(self.branches[i].child)
        self.report["junction_forms"] = {
            f: sum(1 for j in juncs.values() if j.form == f) for f in ("tee", "wye")}
        model.report["centrelines"] = self.report
        return model

    def _end_names(self, inlet: str) -> dict[str, str]:
        from ...assembly import AssemblyError
        ends = sorted((v for v in self.nodes.values() if len(v.edges) == 1), key=lambda v: v.index)
        names, k = {}, 0
        for v in ends:
            if v.name:
                names[v.id] = v.name
            else:
                k += 1
                names[v.id] = f"end{k}"
        dup = [x for x in names.values() if list(names.values()).count(x) > 1]
        if dup:
            raise AssemblyError(self.said(f"two ends would be named {dup[0]!r}"), code="terminal_name_duplicate", where=self.where([n for n, x in names.items() if x == dup[0]]))
        return names

    def _prov(self, record: str, rid: str) -> Provenance:
        return Provenance(source=self.source, format=FORMAT, record=record, record_id=rid)

    def _port(self, pos, radius, prov, flow=None) -> Port:
        return self.m.add_port(pos, section=Section(nominal=2 * radius, diameter=2 * radius),
                               provenance=prov, flow=flow)

    def _emit(self, i: int) -> None:
        """The parts of branch *i*: a reducer where its leg is narrower than
        the junction's port, runs and steps along it, and the junction or
        end at its child."""
        from ...assembly import AssemblyError
        b = self.branches[i]
        u, v = b.parent, b.child
        label = _label(f"{u}_{v}")
        prov = self._prov("edge", f"{u}–{v}")
        radii = self._radii(b)
        pts = list(b.points)
        start_pts: list[tuple[np.ndarray, float]] = []
        need = 0.0
        if u in self.juncs:
            j = self.juncs[u]
            s, q, ball, port_r = j.starts[i]
            leg_r = next(r for r in radii)
            start_pts.append((s, port_r))
            need += ball
            if abs(leg_r - port_r) > self.rtol * port_r:
                L = abs(port_r - leg_r) / math.tan(math.radians(REDUCER_HALF_ANGLE))
                start_pts.append((s + L * q, leg_r))
                need += L
                self.report["steps"].append({"edge": f"{u}–{v}", "at": u, "from": port_r,
                                             "to": leg_r, "length": L})
            cut_u = ball + (L if len(start_pts) > 1 else 0.0)
        else:
            cut_u = 0.0
            start_pts.append((pts[0], radii[0]))
        end_pts: list[tuple[np.ndarray, float]] = []
        cut_v = 0.0
        if v in self.juncs:
            jv = self.juncs[v]
            cut_v = jv.stem_ball
            need += cut_v
            R = jv.stem.size
            end_pts.append((jv.centre - cut_v * jv.axis, R))
            if jv.form == "wye":
                end_pts.append((jv.centre, R))
        else:
            end_pts.append((pts[-1], radii[-1]))
        length = _length(pts)
        if length < need - self.m.snap_tolerance:
            raise AssemblyError(self.said(f"edge {u}–{v} is {length:.4g} m long; its junctions need {need:.4g} m "
                f"({need - length:.4g} m more)"), code="run_length_too_short", where=self.where([u, v]), value=length, limit={"min": need}, hint=f"lengthen the edge between {u} and {v} by {need - length:.4g} m")
        cu, cv = self.nodes[u].pos, self.nodes[v].pos
        middle = [(p, r) for p, r in zip(pts[1:-1], radii[1:-1])
                  if (u not in self.juncs or np.linalg.norm(p - cu) > cut_u + self.m.snap_tolerance)
                  and (v not in self.juncs or np.linalg.norm(p - cv) > cut_v + self.m.snap_tolerance)]
        route = start_pts + middle + end_pts
        clean: list[tuple[np.ndarray, float]] = []
        for p, r in route:
            if clean and np.linalg.norm(p - clean[-1][0]) <= self.m.snap_tolerance:
                continue
            clean.append((p, r))
        self._pieces(clean, label, prov, u, v, port_step=len(start_pts) > 1)
        if v in self.juncs:
            self._junction(self.juncs[v])
        else:
            self.m.add_part(Terminal, [self._port(cv, radii[-1], self._prov("node", v))],
                            name=self.names[v], type="END", provenance=self._prov("node", v))
        if u == self.report["inlet"]:
            self.m.add_part(Terminal, [self._port(cu, radii[0], self._prov("node", u), "in")],
                            name=self.names[u], type="END", provenance=self._prov("node", u))

    def _pieces(self, route, label, prov, u, v, port_step=False) -> None:
        """Runs of one size as polylines, the segments between as reducers."""
        runs: list[list[tuple[np.ndarray, float]]] = []
        for p, r in route:
            if runs and abs(r - runs[-1][0][1]) <= self.rtol * runs[-1][0][1]:
                runs[-1].append((p, r))
            else:
                runs.append([(p, r)])
        means = [float(np.mean([r for _, r in run])) for run in runs]
        for run, mean in zip(runs, means):
            rs = [r for _, r in run]
            if max(rs) - min(rs) > 1e-12 * mean:
                self.report["means"].append({"edge": f"{u}–{v}", "radius": mean,
                                             "range": [min(rs), max(rs)]})
        k = 0
        for n, (run, mean) in enumerate(zip(runs, means)):
            if n > 0:
                k += 1
                a, b = runs[n - 1][-1][0], run[0][0]
                self.m.add_part(Reducer, [self._port(a, means[n - 1], prov),
                                          self._port(b, mean, prov)],
                                name=f"{label}_reducer{k}", type="REDUCER", provenance=prov)
                if not (port_step and n == 1):
                    self.report["steps"].append({"edge": f"{u}–{v}", "from": means[n - 1],
                                                 "to": mean,
                                                 "length": float(np.linalg.norm(b - a))})
            if len(run) > 1:
                ports = [self._port(p, mean, prov) for p, _ in run]
                self.m.add_part(Polyline, ports,
                                name=label if len(runs) == 1 else f"{label}_{n + 1}",
                                type="EDGE", provenance=prov)

    def _junction(self, j: _Junction) -> None:
        prov = self._prov("node", j.node)
        name = _label(f"node_{j.node}")
        R = j.stem.size
        if j.form == "tee":
            run, branch = j.legs
            a = j.centre - j.stem_ball * j.axis
            self.m.add_part(Straight, [self._port(a, R, prov),
                                       self._port(j.starts[run.branch][0], R, prov)],
                            name=f"{name}_run", type="RUN", provenance=prov)
            s, _, _, port_r = j.starts[branch.branch]
            self.m.add_part(Junction, [self._port(j.centre, R, prov), self._port(s, port_r, prov)],
                            name=name, type="TEE", form="tap", centre=j.centre.copy(),
                            provenance=prov)
        else:
            left, right = j.legs
            self.m.add_part(Junction, [self._port(j.centre, R, prov),
                                       self._port(j.starts[left.branch][0], R, prov),
                                       self._port(j.starts[right.branch][0], R, prov)],
                            name=name, type="WYE", form="wye", centre=j.centre.copy(),
                            provenance=prov)


def _label(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9_]+", "_", text).strip("_") or "edge"


def _describe(part, at, name) -> str:
    p = part.provenance
    what = "edge" if p.record == "edge" else "node"
    return f"{what} {p.record_id} ({name})"


register_formatter(FORMAT, _describe)


def _reread(source, options: dict) -> NetworkModel:
    """``model.IMPORTERS["hexmesh-centrelines"]``: the model of a logged import."""
    return read_centrelines(source, **options)


IMPORTERS[FORMAT] = _reread


# --- the writer --------------------------------------------------------------------

def write_centrelines(asm, path: str | Path | None = None, *, unit: str = "m") -> JSONObject:
    """*asm*'s centreline graph in the format ``read_centrelines`` reads:
    its open ends and junction centres as nodes, the runs between them as
    edges through every interface, a bend's or other curved sweep's
    stations and a spline's own points.  Radii are each section's core
    radius (shells aren't written).  Written to *path* as JSON if given;
    returned either way.  *unit*: of the file's numbers.

    A section that isn't a circle, a ``Transition``, ``Switch``,
    ``Closure`` or ``Head``, an offset tee and a profiled reducer can't be
    written:
    ``ReaderError`` names the fitting.  Not promised for 1.0.
    """
    from ...assembly import Reducer as AReducer, SplinePipe, Straight as AStraight
    if unit not in UNITS:
        raise ReaderError(_said("write_centrelines", f"unit {unit!r} is not one of {', '.join(UNITS)}"), code="reader_format_invalid", where=_where("write_centrelines", "unit"), value=unit)
    scale = UNITS[unit]

    def radius(spec, e=None) -> float:
        shape = spec.core_shape
        if not shape.is_round:
            raise ReaderError(_said("write_centrelines", f"{e.name if e is not None else 'a section'}: its section isn't a "
                       f"circle; the format's sections are circles"), code="reader_format_invalid", where=_labelled(e))
        from ...sections import circle_radius
        return float(circle_radius(shape))

    def xyz(p) -> list[float]:
        return [float(x) / scale for x in p]

    junctions = [e for e in asm.edges if len(e.ports) > 2]
    for e in asm.edges:
        name = type(e.fitting).__name__
        if e.kind == "close":
            raise ReaderError(_said("write_centrelines", f"{e.name}: a closure makes a loop; a graph here is a tree"), code="reader_format_invalid", where=_labelled(e))
        if name in ("Transition", "Switch", "Closure"):
            raise ReaderError(_said("write_centrelines", f"{e.name}: a {name} can't be written (the format has circles only)"), code="reader_format_invalid", where=_labelled(e))
        if name == "Head":
            raise ReaderError(_said("write_centrelines", f"{e.name}: a Head can't be written (the format's ends are open)"), code="reader_format_invalid", where=_labelled(e))
        if name == "Tee" and abs(getattr(e.fitting, "offset", 0.0) or 0.0) > 0:
            raise ReaderError(_said("write_centrelines", f"{e.name}: an offset tee can't be written (a branch leaves its "
                       f"junction node)"), code="reader_format_invalid", where=_labelled(e))
        if isinstance(e.fitting, AReducer) and getattr(e.fitting, "profile", None) is not None:
            raise ReaderError(_said("write_centrelines", f"{e.name}: a profiled reducer can't be written (radii step, "
                       f"or vary linearly, between points)"), code="reader_format_invalid", where=_labelled(e))
    node_of: dict[int, str] = {}           # interface index → node id (open ends)
    nodes: list[JSONObject] = []
    used: set[str] = set()

    def fresh(base: str) -> str:
        nid, k = base, 1
        while nid in used:
            k += 1
            nid = f"{base}_{k}"
        used.add(nid)
        return nid

    for i in asm.open_interfaces():
        pname = asm.patch_name(i)
        nid = fresh(pname)
        node_of[i.index] = nid
        node: JSONObject = {"id": nid, "position": xyz(i.frame.position),
                            "radius": radius(i.spec) / scale, "name": _label(pname)}
        if i is asm.inlet:
            node["inlet"] = True
        nodes.append(node)
    junction_of: dict[int, str] = {}       # junction edge index → node id
    for e in junctions:
        nid = fresh(e.name)
        junction_of[e.index] = nid
        inlet = e.ports[0].frame                 # the centre: run_length along the inlet
        nodes.append({"id": nid, "position": xyz(inlet.position + e.fitting.run_length * inlet.normal),
                      "radius": radius(e.ports[0].spec, e) / scale})

    def inner(e) -> list[np.ndarray]:
        """A two-port fitting's points between its ports."""
        f = e.fitting
        if isinstance(f, (AStraight, AReducer)):
            return []
        if isinstance(f, SplinePipe):
            return [np.asarray(p, float) for p in f.points[1:]][:-1] if len(f.points) > 2 else []
        if hasattr(f, "path"):
            p = f.path(e.ports[0].frame, e.ports[1].frame, e.ports[0].spec)
            return [fr.position for fr in p.frames[1:-1]]
        return []

    edges: list[JSONObject] = []
    starts = [(asm.inlet, node_of[asm.inlet.index], False)]
    for e in junctions:
        for o in e.ports[1:]:
            starts.append((o, junction_of[e.index], True))
    while starts:
        iface, nid, at_junction = starts.pop(0)
        points: list[JSONObject] = []
        if at_junction:
            points.append({"position": xyz(iface.frame.position),
                           "radius": radius(iface.spec) / scale})
        cur = iface
        while True:
            nxt = [e for e in cur.edges if e.ports[0] is cur]
            if not nxt:
                end = node_of[cur.index]
                if points and points[-1]["position"] == xyz(cur.frame.position):
                    points.pop()
                break
            e = nxt[0]
            if len(e.ports) > 2:
                if not points or points[-1]["position"] != xyz(cur.frame.position):
                    points.append({"position": xyz(cur.frame.position),
                                   "radius": radius(cur.spec) / scale})
                end = junction_of[e.index]
                break
            r_in = radius(e.ports[0].spec, e) / scale
            for p in inner(e):
                points.append({"position": xyz(p), "radius": r_in})
            cur = e.ports[1]
            if cur.is_open:
                end = node_of[cur.index]
                break
            points.append({"position": xyz(cur.frame.position),
                           "radius": radius(cur.spec) / scale})
        edge: JSONObject = {"nodes": [nid, end]}
        if points:
            edge["points"] = points
        edges.append(edge)
    doc: JSONObject = {"format": FORMAT, "version": VERSION, "unit": unit,
                       "nodes": nodes, "edges": edges}
    if path is not None:
        Path(path).write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8", newline="\n")
    return doc
