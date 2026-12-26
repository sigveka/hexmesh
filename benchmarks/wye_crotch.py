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
Probe: why the wye's crotch wall cells fail ``checkMesh``'s skewness as
``n_arc`` rises, and what changes it (task 0276).  Not part of the test
suite, and it changes nothing in the library: the layout's constants are
set for one case and put back (``knobs``).

    python3 benchmarks/wye_crotch.py --part locate     # 45° and 60°, shelled and bare
    python3 benchmarks/wye_crotch.py --part fixes      # 45°: n_split and the crotch corners
    python3 benchmarks/wye_crotch.py --part grading    # 45°: wall-node spacing at the crotch
    python3 benchmarks/wye_crotch.py --part ceiling    # 40-90°: the skewness against 2.5 cot(angle/2)
    python3 benchmarks/wye_crotch.py --part wide       # 120° (task 0268's specs): n_arc 16-32
    python3 benchmarks/wye_crotch.py --part predicted  # task 0268's wyes: predicted vs meshed

Each case is a wye alone, as in RESEARCH §7.21: R 20 mm, ``n_radial`` 4,
"shelled" with 1 mm steel and 3 mm wrap (one cell each), 40 mm run and
110 mm daughters.  ``checkMesh``'s skewness is
``quality_hex.checkmesh_skewness`` (task 0275, matched to its digits).
For boundary faces the probe also gives the three parts of the measure:
the cell centre's normal distance from the face, the face's extent along
the offset, and the sideways offset itself.

Results merge into ``benchmarks/wye_crotch.json``, case by case.
"""

from __future__ import annotations

import argparse
import collections
import contextlib
import json
import sys
import time
import warnings
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT)]

import hexmesh.assembly.wye as wye_mod  # noqa: E402
from hexmesh import Assembly, PipeSpec, Session, Wye  # noqa: E402
from hexmesh._gmsh import gmsh  # noqa: E402
from hexmesh.quality_hex import (_HEX_FACES, _cell_centres, _quad_centres_areas,  # noqa: E402
                                 checkmesh_skewness, min_scaled_jacobians,
                                 shared_face_angles)

OUT = ROOT / "benchmarks" / "wye_crotch.json"
MM = 1e-3
R = 20 * MM
RINGS = ("hub top", "hub bottom", "crotch", "D_R outer", "D_R top", "D_R crotch",
         "D_R bottom", "D_L outer", "D_L top", "D_L crotch", "D_L bottom")


def spec(n_arc: int, shelled: bool) -> PipeSpec:
    s = PipeSpec(n_arc=n_arc).core("gas", radius=R, n_radial=4)
    if shelled:
        s = s.shell("steel", dR=1 * MM, n_radial=1).shell("wrap", dR=3 * MM, n_radial=1)
    return s


@contextlib.contextmanager
def knobs(**values):
    """Set wye.py's layout constants (``_W_OFFSET``, ``_BULGE``, ``_KINK``,
    ``_F_FRACTION``) for one case, emptying the layout cache, which
    doesn't key on them; put them back after."""
    old = {k: getattr(wye_mod, k) for k in values}
    try:
        for k, v in values.items():
            setattr(wye_mod, k, v)
        wye_mod._LAYOUTS.clear()
        yield
    finally:
        for k, v in old.items():
            setattr(wye_mod, k, v)
        wye_mod._LAYOUTS.clear()


@contextlib.contextmanager
def crotch_grading(kind: str, coef: float, edges: str):
    """Grade the crotch patch's wall and shell edges, each its own
    (``own_grading``), the core's left uniform: *edges* ``"across"`` the
    top and bottom edges (W0-W1, W3-W2, which cross the crease), or
    ``"along"`` the sides (W0-W3, W1-W2, beside it)."""
    pairs = ((0, 1), (3, 2)) if edges == "across" else ((0, 3), (1, 2))
    real = wye_mod.Wye._layout

    def graded(self, frames, spec_):
        lay = real(self, frames, spec_)
        for e in lay.edges.values():
            ends = {e.a, e.b}
            if all(v[0] == "W" for v in ends) and len({v[1] for v in ends}) == 1:
                k = tuple(sorted(v[2] for v in ends))
                if any(tuple(sorted(p)) == k for p in pairs):
                    e.grading, e.own_grading = (kind, coef), True
        return lay
    try:
        wye_mod.Wye._layout = graded
        wye_mod._LAYOUTS.clear()
        yield
    finally:
        wye_mod.Wye._layout = real
        wye_mod._LAYOUTS.clear()


def build(angle: float, n_arc: int, shelled: bool, n_split: int | None = None) -> Assembly:
    asm = Assembly(spec(n_arc, shelled))
    asm.add(Wye(angle=angle, run_length=40 * MM, branch_length=110 * MM, n_split=n_split))
    return asm


def _faces(verts, conn):
    """Every face once: (flat cell·6 + face index of its first cell,
    boundary).  The same pairing as ``checkmesh_skewness``."""
    faces = np.array(_HEX_FACES)
    keys = np.sort(conn[:, faces], axis=-1).reshape(-1, 4)
    order = np.lexsort(keys.T[::-1])
    k = keys[order]
    pair = np.flatnonzero(np.all(k[1:] == k[:-1], axis=1))
    paired = np.zeros(len(order), dtype=bool)
    paired[pair] = paired[pair + 1] = True
    first = np.concatenate([order[pair], order[~paired]])
    boundary = np.r_[np.zeros(len(pair), dtype=bool), np.ones(np.count_nonzero(~paired), dtype=bool)]
    return first, boundary


def boundary_parts(verts, conn):
    """For each boundary face: the owner, the face centre, and the three
    parts of its skewness: normal distance |n·Cpf|, extent along the
    offset, offset |sv|; and the skewness from them."""
    faces = np.array(_HEX_FACES)
    first, boundary = _faces(verts, conn)
    first = first[boundary]
    own = first // 6
    pts = verts[own[:, None], faces[first % 6]]
    fc_all, s_all = _quad_centres_areas(verts[:, faces])
    centres = _cell_centres(fc_all, s_all)
    fc, s = fc_all.reshape(-1, 3)[first], s_all.reshape(-1, 3)[first]
    cpf = fc - centres[own]
    n = s / np.linalg.norm(s, axis=1)[:, None]
    dn = np.einsum("ni,ni->n", n, cpf)
    sv = cpf - n * dn[:, None]
    off = np.linalg.norm(sv, axis=1)
    hat = sv / (off[:, None] + 1e-300)
    ext = np.abs(np.einsum("ni,nki->nk", hat, pts - fc[:, None, :])).max(axis=1)
    skew = off / np.maximum(0.4 * np.abs(dn), ext)
    return own, fc, np.abs(dn), ext, off, skew


def _labels(asm) -> tuple[list[str], list[str]]:
    """Each wye block's name and material, in block (= volume) order."""
    e = asm._edges[0]
    lay = e.fitting.layout(e.frames, e.ports[0].spec)
    names, mats = [], []
    hub = next(i for i, (ids, _) in enumerate(lay.blocks) if ("F", 0, 0) in ids)
    nlev = len(e.ports[0].spec.layer_names)
    for i, (ids, mat) in enumerate(lay.blocks):
        if i < hub:
            port = next(v[0] for v in ids if v[0] in ("A", "L", "R"))
            names.append({"A": "inlet run", "L": "left run", "R": "right run"}[port])
        elif i < hub + 3:
            names.append(("hub core", "D_R core", "D_L core")[i - hub])
        else:
            names.append(RINGS[(i - hub - 3) // nlev])
        mats.append(mat)
    return names, mats


def measure(asm, worst: int = 0) -> dict:
    """Mesh *asm* (a wye alone) and measure it: checkMesh's skewness,
    interior and boundary, where the boundary faces past 4 are, the min
    corner SJ, the max non-orthogonality, and how far the projected wall
    nodes are from the wall.  *worst*: list that many worst boundary
    faces with their parts."""
    t0 = time.time()
    with warnings.catch_warnings(record=True) as seen:
        warnings.simplefilter("always")
        asm.mesh()
    codes = sorted({getattr(w.message, "code", type(w.message).__name__) for w in seen})
    e = asm._edges[0]
    tags, x, _ = gmsh.model.mesh.getNodes()
    pos = np.full(int(tags.max()) + 1, -1)
    pos[tags.astype(int)] = np.arange(len(tags))
    x = x.reshape(-1, 3)
    # _fitting_volumes groups them by material; the fill creates one volume
    # per block, in block order, so the tags in order are the blocks
    vols = sorted(asm._fitting_volumes[e.index])
    conn, block = [], []
    for bi, v in enumerate(vols):
        for t, _, nodes in zip(*gmsh.model.mesh.getElements(3, v)):
            if int(t) == 5:
                conn.append(pos[nodes.reshape(-1, 8).astype(int)])
                block.append(np.full(len(conn[-1]), bi))
    conn, block = np.vstack(conn), np.concatenate(block)
    verts = x[conn]
    names, mats = _labels(asm)
    if len(names) != len(vols):
        raise RuntimeError(f"{len(names)} blocks but {len(vols)} volumes")
    skew, bnd, _, _ = checkmesh_skewness(verts, conn)
    own, fc, dn, ext, off, bskew = boundary_parts(verts, conn)
    if not np.allclose(np.sort(bskew), np.sort(skew[bnd])):
        raise RuntimeError("the probe's boundary skewness differs from quality_hex's")
    o, n, u, dl, dr = e.fitting._axes(e.frames[0])
    right = np.cross(n, u)
    scale = e.ports[0].spec.core_shape.max_extent    # coordinates in core radii

    def at(c, b):
        c = c - o
        return {"block": names[b], "material": mats[b],
                "x_R": round(float(c @ n / scale), 3), "y_R": round(float(c @ right / scale), 3),
                "z_R": round(float(c @ u / scale), 3)}

    def where(i):
        return at(fc[i], block[own[i]])
    past = np.flatnonzero(bskew > 4)
    by_block = collections.Counter(f"{names[block[own[i]]]} / {mats[block[own[i]]]}" for i in past)
    i = int(np.argmax(bskew))
    angles, _, _ = shared_face_angles(verts, conn)
    sj = min_scaled_jacobians(verts)
    j = int(np.argmin(sj))
    outer = e.fitting.wall(e.frames[0], e.ports[0].spec,
                           radius=scale + sum(sh.dR for sh in e.ports[0].spec.shells))
    # the outer wall's faces: boundary faces with all four nodes near it
    faces = np.array(_HEX_FACES)
    first, is_bnd = _faces(verts, conn)
    fnodes = conn[first[is_bnd] // 6][np.arange(int(is_bnd.sum()))[:, None], faces[first[is_bnd] % 6]]
    dist = np.abs(outer.signed_distance(x))
    on = (dist[fnodes] < 0.02 * scale).all(axis=1)
    wall_nodes = np.unique(fnodes[on])
    rec = {
        "cells": int(len(conn)),
        "n_split": e.fitting.n_split,
        "boundary_max": round(float(bskew[i]), 5),
        "interior_max": round(float(skew[~bnd].max()), 5),
        "faces_past_4": int(len(past)),
        "past_4_by_block": dict(sorted(by_block.items())),
        "worst": {**where(i), "normal_distance_mm": round(float(dn[i] / MM), 4),
                  "extent_mm": round(float(ext[i] / MM), 4),
                  "offset_mm": round(float(off[i] / MM), 4)},
        "min_corner_sj": round(float(sj[j]), 4),
        "min_corner_sj_at": at(verts[j].mean(axis=0), block[j]),
        "predicted_min_corner_sj": round(float(
            e.fitting.layout(e.frames, e.ports[0].spec).validate()["min_corner_sj"]), 4),
        "max_nonorth": round(float(angles.max()), 2),
        "outer_wall_max_distance_R": float(np.abs(outer.signed_distance(x[wall_nodes])).max()),
        "seconds": round(time.time() - t0, 1),
        "warning_codes": codes,
    }
    if worst:
        top = np.argsort(bskew)[::-1][:worst]
        rec["worst_faces"] = [{**where(j), "skewness": round(float(bskew[j]), 4),
                               "normal_distance_mm": round(float(dn[j] / MM), 4),
                               "extent_mm": round(float(ext[j] / MM), 4),
                               "offset_mm": round(float(off[j] / MM), 4)} for j in top]
    return rec


def _save(key: str, rec: dict) -> None:
    data = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    data.setdefault("cases", {})[key] = rec
    data["gmsh"] = gmsh.__version__
    OUT.write_text(json.dumps(data, indent=1, sort_keys=True) + "\n", encoding="utf-8",
                   newline="\n")


def run(key: str, make, worst: int = 0, skip: bool = False) -> None:
    if skip and OUT.exists() and key in json.loads(OUT.read_text(encoding="utf-8")).get("cases", {}):
        return
    with Session(key):
        try:
            rec = measure(make(), worst)
        except Exception as exc:        # a fold or a rejection is a result too
            rec = {"error": f"{type(exc).__name__}: {exc}"[:300]}
    _save(key, rec)
    short = {k: rec.get(k) for k in ("cells", "n_split", "boundary_max", "faces_past_4",
                                     "interior_max", "min_corner_sj", "max_nonorth", "error")}
    print(key, short, flush=True)


DENSITIES = (8, 12, 16)


def part_locate(skip):
    for angle in (45, 60):
        for shelled in (True, False):
            for n_arc in DENSITIES:
                run(f"locate {angle} {'sh' if shelled else 'bare'} n_arc{n_arc}",
                    lambda a=angle, n=n_arc, sh=shelled: build(a, n, sh), worst=4, skip=skip)


FIXES = {
    "n_split 2": ({}, 2), "n_split 4": ({}, 4), "n_split 8": ({}, 8), "n_split 12": ({}, 12),
    "W_OFFSET 0.15": ({"_W_OFFSET": 0.15}, None), "W_OFFSET 0.5": ({"_W_OFFSET": 0.5}, None),
    "BULGE 0.1": ({"_BULGE": 0.1}, None), "BULGE 0.6": ({"_BULGE": 0.6}, None),
    "KINK 25": ({"_KINK": 25.0}, None), "KINK 65": ({"_KINK": 65.0}, None),
    "W_OFFSET 0.4": ({"_W_OFFSET": 0.4}, None),
    "BULGE 0.2": ({"_BULGE": 0.2}, None), "BULGE 0.45": ({"_BULGE": 0.45}, None),
    "KINK 40": ({"_KINK": 40.0}, None), "KINK 50": ({"_KINK": 50.0}, None),
}


def part_fixes(skip):
    for label, (values, n_split) in FIXES.items():
        for shelled in (True, False):
            for n_arc in DENSITIES:
                def make(values=values, n_split=n_split, shelled=shelled, n_arc=n_arc):
                    with knobs(**values), warnings.catch_warnings():
                        warnings.simplefilter("ignore")
                        asm = build(45, n_arc, shelled, n_split)
                        asm.validate()
                    return asm
                key = f"fix {label} 45 {'sh' if shelled else 'bare'} n_arc{n_arc}"
                with knobs(**values):           # the layout is built again when meshing
                    run(key, make, skip=skip)


GRADINGS = {"across Bump 0.5": ("Bump", 0.5, "across"), "across Bump 2": ("Bump", 2.0, "across"),
            "along Bump 0.5": ("Bump", 0.5, "along"), "along Bump 2": ("Bump", 2.0, "along")}


def part_grading(skip):
    for label, (kind, coef, edges) in GRADINGS.items():
        for shelled in (True, False):
            for n_arc in DENSITIES:
                key = f"grading {label} 45 {'sh' if shelled else 'bare'} n_arc{n_arc}"
                with crotch_grading(kind, coef, edges):
                    run(key, lambda n=n_arc, sh=shelled: build(45, n, sh), skip=skip)


def part_ceiling(skip):
    """The explanation's test: the worst face's offset over its normal
    distance against cot(angle / 2), and the skewness against its ceiling
    2.5 cot(angle / 2), across angles and densities."""
    for angle in (40, 50, 64, 70, 90, 45, 60):
        for shelled in (True, False):
            for n_arc in (8, 12, 16, 20, 24):
                run(f"ceiling {angle} {'sh' if shelled else 'bare'} n_arc{n_arc}",
                    lambda a=angle, n=n_arc, sh=shelled: build(a, n, sh), skip=skip)


def _moola():
    """Task 0268's benchmark, for its specs and wyes."""
    sys.path.insert(0, str(ROOT / "benchmarks"))
    import junction_moola
    return junction_moola


def part_wide(skip):
    """``Wye(angle=120)`` in task 0268's specs (radius 1; one layer, and
    two with the thickest shell it allows) at n_arc 16, 24 and 32."""
    jm = _moola()
    for layers in (1, 2):
        for n_arc in (10, 12, 14, 16, 20, 24, 28, 32):
            def make(layers=layers, n_arc=n_arc):
                asm = Assembly(jm.spec(n_arc, layers, "Wye", 120.0))
                asm.add(jm.fitting("Wye", 120.0, layers))
                return asm
            run(f"wide 120 {layers}layer n_arc{n_arc}", make, skip=skip)


def part_predicted(skip):
    """Task 0268's wyes: the predicted min corner SJ (the layout's block
    corners, ``Wye.validate``'s measure) beside the meshed one from
    ``benchmarks/junction_moola.json``.  No meshing."""
    jm = _moola()
    meshed = json.loads((ROOT / "benchmarks" / "junction_moola.json").read_text(
        encoding="utf-8"))["cases"]
    data = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    for key, case in sorted(meshed.items()):
        if case.get("fitting") != "Wye" or "all" not in case:
            continue
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            asm = Assembly(jm.spec(case["n_arc"], case["layers"], "Wye", case["angle"]))
            asm.add(jm.fitting("Wye", case["angle"], case["layers"]))
            asm.validate()
        e = asm._edges[0]
        sj = e.fitting.layout(e.frames, e.ports[0].spec).validate()["min_corner_sj"]
        rec = {"predicted_min_corner_sj": round(float(sj), 4), "meshed_min_corner_sj":
               case["all"]["min"]}
        data.setdefault("cases", {})[f"predicted {key}"] = rec
        print(key, rec, flush=True)
    OUT.write_text(json.dumps(data, indent=1, sort_keys=True) + "\n", encoding="utf-8",
                   newline="\n")


PARTS = {"locate": part_locate, "fixes": part_fixes, "grading": part_grading,
         "ceiling": part_ceiling,
         "wide": part_wide, "predicted": part_predicted}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--part", choices=sorted(PARTS), required=True)
    ap.add_argument("--skip-done", action="store_true", help="skip cases already in the JSON")
    args = ap.parse_args()
    PARTS[args.part](args.skip_done)


if __name__ == "__main__":
    main()
