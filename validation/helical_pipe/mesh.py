"""The helical pipe's mesh stage (task 0213, on 0198's stages).

A ``SplinePipe`` through ``PER_TURN`` points per turn of the exact helix,
clamped to the helix tangent at both ends, after a short straight.  The
level's mesh is ``MSH``; a level with a mapped start (``MAP_FROM``) also
writes its source level's mesh, ``SOURCE_MSH``.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from hexmesh import Assembly, PipeSpec, Session, SplinePipe, Straight  # noqa: E402
from hexmesh.assembly.fittings import _cubic_spline                     # noqa: E402


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


stored = _load("stored", ROOT / "validation/tools/results.py")          # counts (0098)
qty = _load("helical_pipe_quantities", HERE / "quantities.py")
D, A, R_C, B, TURNS, L_TURN, L_IN = qty.D, qty.A, qty.R_C, qty.B, qty.TURNS, qty.L_TURN, qty.L_IN
LAYERS_PER_TURN, helix, tangent, project = (qty.LAYERS_PER_TURN, qty.helix, qty.tangent,
                                            qty.project)
PER_TURN = 32                 # spline points per turn (Agent notes: 3.4e-4 d)

# --- the levels: n_arc, with the axial layers scaled alike -------------------
# The gated series is n_arc 12, 16, 24 (task 0075, design answer Q3): n_arc 8
# wasn't in the asymptotic range at De 270-340.  Its runs stay in
# results.json, reported.
LEVELS = (12, 16, 24)
#: level → the level whose converged field starts it (design answer to Q4)
MAP_FROM = {24: 16}
LAYERS_IN = {8: 3, 12: 4, 16: 6, 24: 9}
MSH = "mesh/mesh.msh"
SOURCE_MSH = "mesh/source.msh"
#: a mapped start's source mesh record (mesh.json's schema has no room for it)
SOURCE_JSON = "mesh/source.json"


def spline_points(per_turn: int = PER_TURN) -> np.ndarray:
    return helix(np.linspace(0, 2 * np.pi * TURNS, TURNS * per_turn + 1))


def spline_deviation(per_turn: int = PER_TURN, n: int = 100001) -> dict:
    """The largest distance, in d, of hexmesh's spline (``_cubic_spline``,
    clamped as ``SplinePipe`` clamps it) from the exact helix."""
    T = 2 * np.pi * TURNS
    curve = _cubic_spline(spline_points(per_turn), tangent(0.0), tangent(T))
    u = np.linspace(0, 1, n)
    _, dist = project(curve(u)[0], u * T)
    inner = (u > 0.1) & (u < 0.9)
    return {"points_per_turn": per_turn, "max_over_d": float(dist.max() / D),
            "interior_max_over_d": float(dist[inner].max() / D),
            "chord_sag_over_d": {str(n_arc): float((L_TURN / LAYERS_PER_TURN[n_arc]) ** 2
                                                  * (R_C / (R_C ** 2 + B ** 2)) / 8 / D)
                                 for n_arc in LEVELS}}


def assembly(n_arc: int = LEVELS[0]) -> Assembly:
    spec = PipeSpec(n_arc=n_arc).core("fluid", radius=A, n_radial=n_arc // 2)
    t0, T = tangent(0.0), 2 * np.pi * TURNS
    asm = Assembly(spec, position=list(helix(0.0) - L_IN * t0), direction=list(t0),
                   up=[1.0, 0.0, 0.0])
    asm.add(Straight(L_IN, n_layers=LAYERS_IN[n_arc]))
    asm.add(SplinePipe(points=tuple(map(tuple, spline_points())), n_layers=TURNS * LAYERS_PER_TURN[n_arc],
                       end_tangent=tuple(tangent(T))))
    return asm


def meshes():
    """(label, caption, build) per mesh shown in README.md."""
    return [(f"n{n}", f"n_arc {n}, {LAYERS_PER_TURN[n]} layers per turn",
             lambda n=n: assembly(n)) for n in LEVELS[:2]]


def _write(asm: Assembly, msh: Path) -> dict:
    msh.parent.mkdir(parents=True, exist_ok=True)
    asm.write_openfoam(str(msh))
    return {"cells": asm.cell_count(),
            "quality": {"min_scaled_jacobian": asm.check_quality("scaled_jacobian").worst},
            "counts": stored.counts(asm)}


def mesh(d: Path, re_: int, n_arc: int) -> dict:
    """Write level (re_, n_arc) into *d* (``MSH``, with its roles; and
    ``SOURCE_MSH`` and its record ``SOURCE_JSON`` for a mapped start) and
    ``mesh.json``."""
    d = Path(d)
    with Session(f"helix-{re_}-{n_arc}"):
        record = {"format": "hexmesh.validation.mesh", "version": 1,
                  **_write(assembly(n_arc), d / MSH),
                  "files": {"gmsh2": MSH, "roles": MSH.replace(".msh", ".roles.json")}}
    if n_arc in MAP_FROM:
        with Session(f"helix-{re_}-{MAP_FROM[n_arc]}"):
            src = _write(assembly(MAP_FROM[n_arc]), d / SOURCE_MSH)
        (d / SOURCE_JSON).write_text(json.dumps({
            "n_arc": MAP_FROM[n_arc], **src, "files": {
                "gmsh2": SOURCE_MSH, "roles": SOURCE_MSH.replace(".msh", ".roles.json")}},
            indent=1), encoding="utf-8", newline="\n")
    else:
        (d / SOURCE_JSON).unlink(missing_ok=True)
    roles = json.loads((d / record["files"]["roles"]).read_text(encoding="utf-8"))
    record["groups"] = sorted(roles["groups"])
    (d / "mesh.json").write_text(json.dumps(record, indent=1), encoding="utf-8", newline="\n")
    return record
