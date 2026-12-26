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
Intent layer serialisation (DESIGN.md §3, docs/tasks/0006).

An assembly is saved as the record of how it was built, not as geometry:

* ``inlet``: pose (``position``, ``normal``, ``up``) and spec of the first
  interface (index 0), and ``nozzle`` (drum and nozzle name) for a network
  started with ``Assembly.from_nozzle``; the drum then sets the pose;
* ``edges``: in creation order, each a fitting (``type`` + dataclass
  fields) with ``source`` (the interface index it was added from),
  ``close`` (the ``[source, target]`` interfaces it joins), or
  ``prepend: true`` (placed upstream of the inlet), and its ``label`` if
  set;
* ``names``: interface index → name, for every named interface;
* ``equipment``: indices of the interfaces marked as equipment ends
  (omitted when none);
* ``tail``: the interface index ``add(fitting)`` continues from;
* ``axial_cell`` if set.  Every saved fitting holds its
  resolved ``n_layers``, so ``axial_cell`` only matters for fittings added
  after loading.

Replaying the edges recreates the interfaces in the same order, so
interface indices are stable.  Outlet frames follow from the fittings;
only a frame set by hand after ``add()`` is stored, under ``frames``, as an
override.

Lengths are in the user's unit and are stored unconverted.  Angles are in
degrees.  :func:`upgrade` converts older versions: version 1 stored
``PipeSpec.rot`` in radians (decision 0024); version 2 used the names from
before decision 0053; version 3 saved a profile as a tuple
(``["cosine", s0]``).  A spec without ``kind`` is concentric.

Input-only fitting fields (``toward``) are resolved by ``Assembly.add()``
and never saved.
"""

from __future__ import annotations

import dataclasses
import json
import math
import re
from typing import TYPE_CHECKING, Any

import numpy as np

from .errors import AssemblyError, AssemblyTypeError
from ..core.shape import SHAPES, as_outline, shape_from_dict
from ..core.spec import PipeSpec
from . import limits
from .fittings import (
    Bend, Closure, Elbow, MiterBend, Reducer, SplinePipe, Straight, Transition,
)
from .interface import Frame
from .profile import Profile
from .switch import Switch
from .tee import Tee
from .wye import Wye
from .head import Head

if TYPE_CHECKING:
    from .assembler import Assembly

FORMAT = "hexmesh.assembly"
VERSION = 4          # 4: profiles as objects, a section kind; 3: the 1.0 names, no lc;
                     # 2: PipeSpec.rot in degrees (1: radians)

# Version 2's field names → version 3's (decision 0053, task 0166), as the
# parts of a name they are: ``branch_mprg`` → ``branch_radial_grading``.
_RENAMED = {"nang_w": "n_width", "nang_h": "n_height", "nang": "n_arc", "nrad": "n_radial",
            "mprg": "radial_grading", "mbmp": "arc_bump"}

# Explicit registry: no plugins or entry points (DESIGN §6.1).
FITTING_TYPES = {cls.__name__: cls for cls in (
    Straight, Bend, MiterBend, Elbow, Reducer, Transition, SplinePipe, Closure, Tee, Wye,
    Switch, Head,
)}
#: registered fittings that aren't promised for 1.0 (decision 0087): the
#: schema marks them ``"x-promised": false`` and docs/api-1.0.json leaves
#: them out (tools/api_inventory.py)
NOT_PROMISED_FITTINGS = frozenset({"Head"})


def _plain(v):
    """Numbers, tuples, arrays and specs as JSON-native values."""
    if isinstance(v, PipeSpec):
        return v.to_dict()
    if any(isinstance(v, kind) for kind in SHAPES.values()):     # a duct tap's branch
        return as_outline(v, "a fitting's shape field").to_dict()
    if isinstance(v, np.generic):
        return v.item()
    if isinstance(v, (tuple, list, np.ndarray)):
        return [_plain(x) for x in v]
    return v


def _tuples(v):
    """Inverse of _plain for tuple-valued fields (lists become tuples, and
    dicts inside them specs, as in ``stack_changes``, or shapes, tagged
    by ``type``)."""
    if isinstance(v, dict):
        return shape_from_dict(v) if v.get("type") in SHAPES else PipeSpec.from_dict(v)
    return tuple(_tuples(x) for x in v) if isinstance(v, list) else v


def _frame_to_dict(f: Frame) -> dict:
    return {"position": _plain(f.position), "normal": _plain(f.normal),
            "up": _plain(f.up)}


def _frame_from_dict(d: dict) -> Frame:
    # Stored frames are already orthonormal; rebuild them bit for bit
    # rather than renormalising through Frame.from_vectors.
    return Frame(*(np.array(d[k], dtype=float) for k in ("position", "normal", "up")))


def _same_frame(a: Frame, b: Frame) -> bool:
    return all(np.array_equal(getattr(a, k), getattr(b, k))
               for k in ("position", "normal", "up"))


def fitting_to_dict(fitting) -> dict:
    name = type(fitting).__name__
    if FITTING_TYPES.get(name) is not type(fitting):
        raise AssemblyTypeError(f"cannot serialise fitting type {name}",
                                code="fitting_not_serialisable", value=name)
    d: dict[str, Any] = {"type": name}
    for f in dataclasses.fields(fitting):
        v = getattr(fitting, f.name)
        if f.metadata.get("input") and v is None:
            continue
        d[f.name] = v.to_dict() if isinstance(v, (PipeSpec, Profile)) else _plain(v)
    return d


def fitting_from_dict(d: dict):
    d = dict(d)
    name = d.pop("type")
    try:
        cls = FITTING_TYPES[name]
    except KeyError:
        raise AssemblyError(f"unknown fitting type {name!r}; known: "
                            f"{', '.join(sorted(FITTING_TYPES))}",
                            code="fitting_type_unknown", value=name,
                            limit=sorted(FITTING_TYPES)) from None
    kw: dict[str, Any] = {}
    for f in dataclasses.fields(cls):
        if f.name not in d:
            continue
        v = d.pop(f.name)
        if f.type == "PipeSpec":
            kw[f.name] = PipeSpec.from_dict(v)
        elif "Profile" in f.type and v is not None:
            kw[f.name] = Profile.from_dict(v)
        else:
            kw[f.name] = _tuples(v)
    if d:
        raise AssemblyError(f"{name}: unknown fields {sorted(d)}",
                            code="fitting_fields_unknown", where={"label": name}, value=sorted(d))
    return cls(**kw)


def to_dict(asm: "Assembly") -> dict:
    first = asm.interfaces[0]
    edges = []
    for edge in asm.edges:
        e: dict[str, Any] = {"fitting": fitting_to_dict(edge.fitting)}
        if edge.label is not None:
            e["label"] = edge.label
        src, *outs = edge.ports
        if edge.kind == "close":
            e["close"] = [src.index, outs[0].index]
        elif edge.kind == "prepend":
            e["prepend"] = True
        else:
            e["source"] = src.index
            placed = [fr for fr, _ in edge.fitting.ports(src.frame, src.spec)]
            frames = {str(k): _frame_to_dict(o.frame)
                      for k, (o, fr) in enumerate(zip(outs, placed))
                      if not _same_frame(o.frame, fr)}
            if frames:
                e["frames"] = frames
        edges.append(e)
    d = {
        "format": FORMAT, "version": VERSION,
        "inlet": {**_frame_to_dict(first.frame), "spec": first.spec.to_dict(),
                  **({"nozzle": {"drum": asm._nozzle[0].to_dict(), "name": asm._nozzle[1]}}
                     if asm._nozzle is not None else {})},
        "edges": edges,
        "names": {str(i.index): i.name for i in asm.interfaces if i.name is not None},
        "tail": None if asm._tail is None else asm._tail.index,
    }
    marked = [i.index for i in asm.interfaces if i.equipment]
    if marked:
        d["equipment"] = marked
    if asm.axial_cell is not None:
        d["axial_cell"] = asm.axial_cell
    return d


def _rot_to_degrees(v):
    """Every spec dict inside *v* with ``rot`` converted radians → degrees."""
    if isinstance(v, dict):
        out = {k: _rot_to_degrees(x) for k, x in v.items()}
        if "core" in out and "shells" in out and "rot" in out:
            out["rot"] = math.degrees(out["rot"])
        return out
    if isinstance(v, list):
        return [_rot_to_degrees(x) for x in v]
    return v


def _renamed_key(key: str) -> str:
    for old, new in _RENAMED.items():
        key = re.sub(rf"(?<![A-Za-z]){old}(?![A-Za-z])", new, key)
    return key


def _rename_fields(v):
    """Every dict key inside *v* with version 2's names renamed (no ``lc``)."""
    if isinstance(v, dict):
        return {_renamed_key(k): _rename_fields(x) for k, x in v.items() if k != "lc"}
    if isinstance(v, list):
        return [_rename_fields(x) for x in v]
    return v


def _profile_object(v):
    """A version-3 profile (``["cosine", s0]``, ``["venturi", beta,
    divergent]`` or a table of pairs) as its version-4 object."""
    if not isinstance(v, list):
        return v
    if v and isinstance(v[0], str):
        kind, *args = v
        names = {"cosine": ("s0",), "venturi": ("beta", "divergent")}.get(kind, ())
        return {"kind": kind, **dict(zip(names, args))}
    return {"kind": "table", "points": v}


def _profiles_to_objects(d: dict) -> dict:
    """*d* with every saved fitting's ``profile`` as an object (version 3 → 4)."""
    edges = []
    for e in d.get("edges", []):
        f = e.get("fitting", {})
        if "profile" in f:
            e = {**e, "fitting": {**f, "profile": _profile_object(f["profile"])}}
        edges.append(e)
    return {**d, "edges": edges}


def upgrade(d: dict) -> dict:
    """A saved description at the current :data:`VERSION`."""
    if d.get("format") != FORMAT:
        raise AssemblyError(f"not a {FORMAT} description (format={d.get('format')!r})",
                            code="description_format_invalid", where={"field": "format"},
                            value=d.get("format"), limit=FORMAT)
    if d.get("version") == 1:
        d = {**_rot_to_degrees(d), "version": 2}
    if d.get("version") == 2:
        d = {**_rename_fields(d), "version": 3}
    if d.get("version") == 3:
        d = {**_profiles_to_objects(d), "version": VERSION}
    if d.get("version") != VERSION:
        raise AssemblyError(f"unsupported {FORMAT} version {d.get('version')!r}",
                            code="description_version_unsupported", where={"field": "version"},
                            value=d.get("version"))
    return d


def from_dict(cls, d: dict) -> "Assembly":
    d = upgrade(d)
    inlet = d["inlet"]
    if "nozzle" in inlet:
        from .equipment import Drum
        asm = cls.from_nozzle(Drum.from_dict(inlet["nozzle"]["drum"]),
                              inlet["nozzle"]["name"],
                              axial_cell=d.get("axial_cell"))
    else:
        asm = cls(PipeSpec.from_dict(inlet["spec"]),
                  axial_cell=d.get("axial_cell"))
        asm.inlet.frame = _frame_from_dict(inlet)
    for e in d["edges"]:
        fitting = fitting_from_dict(e["fitting"])
        ifaces = asm.interfaces
        if "close" in e:
            src, tgt = e["close"]
            asm.close(ifaces[src], ifaces[tgt], fitting, label=e.get("label"))
            continue
        if e.get("prepend"):
            asm.prepend(fitting, label=e.get("label"))
            continue
        out = asm.add(ifaces[e["source"]], fitting, label=e.get("label"))
        outs = out if isinstance(out, list) else [out]
        for k, fr in e.get("frames", {}).items():
            outs[int(k)].frame = _frame_from_dict(fr)
    names = d.get("names", {})
    marked = set(d.get("equipment", []))
    for iface in asm.interfaces:
        iface.name = names.get(str(iface.index))
        iface.equipment = iface.equipment or iface.index in marked
    tail = d.get("tail")
    asm._tail = None if tail is None else asm.interfaces[tail]
    return asm


# --- uniform refinement (task 0026, decision 0015) ----------------------------

# Axial cell counts per fitting type.  Everything else in a fitting is
# geometry or topology (MiterBend.n_cuts included) and stays.
AXIAL_COUNTS = ("n_layers", "n_run", "n_branch", "n_turn", "n_split", "n_wall")


def refine_spec_dict(d: dict, k: int) -> dict:
    """A :meth:`PipeSpec.to_dict` description at k× the density: every
    angular and radial count × k, every radial ``radial_grading`` → ``radial_grading ** (1/k)``
    so each coarse cell splits into k cells of the same growth.  Topology
    (``n_outer``, ``rot``, layers), ``arc_bump``, geometry and an H core's
    ``wall_bump`` are unchanged: the same ``Bump`` at k× the cells nests."""
    d = json.loads(json.dumps(d))
    for key in ("n_arc", "n_width", "n_height"):
        if d.get(key) is not None:
            d[key] *= k
    shapes = [d["core"]["shape"]] + [sh["outer"] for sh in d["shells"] if "outer" in sh]
    for shape in shapes:
        for key in ("n_arc", "n_width", "n_height"):
            if key in shape:
                shape[key] *= k
        if "arcs" in shape:          # a circle's per-arc counts (task 0147), each × k
            shape["arcs"] = [n * k for n in shape["arcs"]]
    for layer in (d["core"], *d["shells"]):
        layer["n_radial"] *= k
        layer["radial_grading"] = layer.get("radial_grading", 1.0) ** (1.0 / k)
    # an H core's wall_bump is kept (its first_cell= or radial_grading= resolved to
    # it): a Bump at the same coefficient and k× the cells puts every k-th
    # node on a coarse one (task 0084)
    return d


def _refine_fitting_dict(d: dict, k: int) -> dict:
    d = dict(d)
    split = d.get("n_split") if d.get("type") == "Wye" else None
    for key in AXIAL_COUNTS:
        if key in d:
            d[key] *= k
    if split is not None:             # task 0056: more turning layers fold a wye
        d["n_split"] = max(split, min(split * k, limits.WYE_N_SPLIT_MAX))
    if "axial_grading" in d:
        d["axial_grading"] **= 1.0 / k
    if "outlet" in d:
        d["outlet"] = refine_spec_dict(d["outlet"], k)
    if isinstance(d.get("branch"), dict):    # a duct tap's branch shape: its counts
        d["branch"] = {key: v * k if key in ("n_arc", "n_width", "n_height") else
                       [n * k for n in v] if key == "arcs" else v
                       for key, v in d["branch"].items()}
    if d.get("type") == "Tee" and d.get("n_radial") is not None:   # an H main's ring (task 0086)
        d["n_radial"] *= k
        d["radial_grading"] = d.get("radial_grading", 1.0) ** (1.0 / k)
    if d.get("type") == "Tee" and d.get("branch_radial_grading") is not None:   # task 0131
        d["branch_radial_grading"] **= 1.0 / k
    if d.get("type") == "Head" and d.get("n_height") is not None:   # task 0273
        d["n_height"] *= k
    if "stack_changes" in d:          # (axial cell index, spec): cell i → cell k·i
        d["stack_changes"] = [[i * k, refine_spec_dict(spec, k)]
                              for i, spec in d["stack_changes"]]
    return d


def refined_dict(d: dict, k: int) -> dict:
    """:func:`to_dict` output at k× the density in every direction."""
    d = upgrade(json.loads(json.dumps(d)))
    inlet = d["inlet"]
    inlet["spec"] = refine_spec_dict(inlet["spec"], k)
    if "nozzle" in inlet:
        for n in inlet["nozzle"]["drum"]["nozzles"]:
            n["spec"] = refine_spec_dict(n["spec"], k)
    for e in d["edges"]:
        e["fitting"] = _refine_fitting_dict(e["fitting"], k)
    if d.get("axial_cell") is not None:   # for fittings added later
        d["axial_cell"] /= k
    return d


def dumps(asm: "Assembly") -> str:
    """Human-readable JSON: indented, sorted keys."""
    return json.dumps(to_dict(asm), indent=2, sort_keys=True) + "\n"
