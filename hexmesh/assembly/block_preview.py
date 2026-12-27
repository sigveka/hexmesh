"""
The blocks of every fitting, before meshing: one straight-edged hexahedron
per block, written as a VTK file (``hexmesh check --blocks``, task 0272).

A junction's blocks are its ``layout()``.  A sweep's are its section's
patches between consecutive stations of its ``path()``: one block per
patch per slab.  The corners are exact; the curved edges are drawn
straight.  Each block carries its fitting, the fitting's type, its
material, its cell counts and its smallest corner scaled Jacobian, by the
formula of ``BlockLayout.corner_jacobians`` (which ``validate()`` uses).

Pure: no gmsh.  No ``__all__``, so outside the 1.0 promise, as
``assembly.irregular`` (task 0269).
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np

from ..quality_hex import corner_scaled_jacobians
from .blocks import _EDGES, BlockLayout, _key, face_patches, face_vertices
from .corners import frame_offset
from .interface import Frame, rotate


def _carried(frame: Frame, spec, steps: int) -> Frame:
    """*frame* rolled by *steps* corner steps, so its corner 0 is the
    corner *steps* of the face built at *frame*."""
    if steps == 0:
        return frame
    a = 2 * math.pi * steps / spec.n_outer
    return Frame(frame.position, frame.normal, rotate(frame.up, frame.normal, a))


def _stretch(lay: BlockLayout, prefix, frame: Frame, stretch) -> None:
    """A miter's station face, stretched ``(b, s)`` about its centre."""
    if stretch is None:
        return
    b, s = stretch
    b = np.asarray(b, dtype=float)
    for vid, p in lay.coords.items():
        if isinstance(vid, tuple) and vid[0] == prefix:
            lay.coords[vid] = p + (s - 1.0) * b * float((p - frame.position) @ b)


def sweep_layout(fitting, frames, spec) -> BlockLayout:
    """A sweep's blocks as a ``BlockLayout``: its stations' faces, joined
    slab by slab, each slab's patches one block."""
    path = fitting.path(frames[0], frames[1], spec)
    lay = BlockLayout()
    carried = path.frames[0]
    for k, f in enumerate(path.frames):
        s = path.spec_at(k, spec)
        if k:
            carried = _carried(f, s, frame_offset(carried, f, s))
        face_vertices(lay, k, carried, s, port=False)
        _stretch(lay, k, carried, path.stretch_at(k))
    for k, n in enumerate(path.layers):
        for material, cyc in face_patches(k, path.slab_spec(k, spec)):
            top = tuple((k + 1, *v[1:]) for v in cyc)
            for a, b in zip(cyc, top):
                lay.edge(a, b, divisions=int(n))
            lay.block(cyc + top, material)
    return lay


def _pieces(fitting, frames, spec):
    """(piece, frames, spec) of every part with blocks of its own: a
    composite's parts (a tee on an H main: its switch legs and its O-H
    junction; a transition to or from an H face: its blend and its
    switch), or the fitting itself."""
    from .duct_tap import TapTemplate
    from .tee import Tee
    if isinstance(fitting, Tee) and fitting._template(spec) is not None:
        fitting = fitting._template(spec)
    composite = ((isinstance(fitting, TapTemplate) and spec.layout == "h")
                 or (hasattr(fitting, "_h_end") and fitting._h_end(spec) is not None))
    if composite:
        for part, fr, s in fitting._parts(frames, spec):
            yield from _pieces(part, list(fr), s)
        return
    yield fitting, list(frames), spec


def piece_layout(piece, frames, spec) -> BlockLayout | None:
    """A piece's blocks: its ``layout()``, or its sweep's stations;
    ``None`` for one with neither."""
    if hasattr(piece, "layout"):
        return piece.layout(frames, spec)
    if hasattr(piece, "path"):
        return sweep_layout(piece, frames, spec)
    return None


def blocks(asm) -> tuple[list[dict], list[str]]:
    """Every block of a validated *asm*: ``{fitting, name, type, part,
    block, material, counts, min_sj, corners}``, and the names of fittings
    with no blocks to show.  *part* is the composite's part (0 for a
    plain fitting), *block* the index in that part's layout."""
    out, skipped = [], []
    for e in asm._edges:
        pieces = list(_pieces(e.fitting, e.frames, e.ports[0].spec))
        for part, (piece, frames, spec) in enumerate(pieces):
            lay = piece_layout(piece, frames, spec)
            if lay is None:
                skipped.append(e.name)
                continue
            classes = lay._division_classes()
            for bi, (ids, material) in enumerate(lay.blocks):
                corners = np.array([lay.coords[v] for v in ids])
                counts = [int(classes[_key(ids[g[0][0]], ids[g[0][1]])][0])
                          for g in _EDGES.values()]
                out.append({"fitting": e.index, "name": e.name,
                            "type": type(e.fitting).__name__,
                            "part": part, "part_type": type(piece).__name__,
                            "block": bi, "material": material, "counts": counts,
                            "min_sj": float(corner_scaled_jacobians(corners).min()),
                            "corners": corners})
    return out, skipped


def worst(found: list[dict]) -> dict | None:
    """The block with the smallest corner scaled Jacobian."""
    if not found:
        return None
    b = min(found, key=lambda b: b["min_sj"])
    return {"fitting": b["name"], "type": b["type"], "part": b["part"],
            "part_type": b["part_type"], "block": b["block"], "material": b["material"],
            "value": b["min_sj"]}


def _strings(name: str, values: list[str]) -> list[str]:
    # legacy VTK: one value a line, spaces escaped as %20
    return [f"{name} 1 {len(values)} string"] + [v.replace(" ", "%20") or "%00"
                                                  for v in values]


def write_vtk(found: list[dict], path: str | Path) -> Path:
    """Legacy ASCII VTK: one hexahedron per block, with cell data."""
    path = Path(path)
    pts = np.vstack([b["corners"] for b in found]) if found else np.zeros((0, 3))
    n = len(found)
    lines = ["# vtk DataFile Version 3.0", "hexmesh blocks (straight edges)", "ASCII",
             "DATASET UNSTRUCTURED_GRID", f"POINTS {len(pts)} double"]
    lines += [f"{x:.17g} {y:.17g} {z:.17g}" for x, y, z in pts]
    lines.append(f"CELLS {n} {9 * n}")
    lines += ["8 " + " ".join(str(8 * i + j) for j in range(8)) for i in range(n)]
    lines.append(f"CELL_TYPES {n}")
    lines += ["12"] * n                                    # VTK_HEXAHEDRON
    lines.append(f"CELL_DATA {n}")
    lines.append("FIELD blocks 11")
    for key, kind in (("fitting", "int"), ("part", "int"), ("block", "int")):
        lines += [f"{key} 1 {n} {kind}"] + [str(b[key]) for b in found]
    lines += _strings("fitting_name", [b["name"] for b in found])
    lines += _strings("type", [b["type"] for b in found])
    lines += _strings("part_type", [b["part_type"] for b in found])
    lines += _strings("material", [b["material"] for b in found])
    materials = sorted({b["material"] for b in found})
    lines += [f"material_id 1 {n} int"] + [str(materials.index(b["material"])) for b in found]
    lines += [f"counts 3 {n} int"] + [" ".join(map(str, b["counts"])) for b in found]
    lines += [f"cells 1 {n} int"] + [str(int(np.prod(b["counts"]))) for b in found]
    lines += [f"min_sj 1 {n} double"] + [f"{b['min_sj']:.17g}" for b in found]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return path
