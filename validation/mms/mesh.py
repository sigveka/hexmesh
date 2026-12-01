"""The MMS cases' mesh stage (task 0213, on 0198's stages).

Each case is an Assembly with a fitting under test (the *focus*) between
straights (:data:`CASES`); the diagnostic series reuse a case's mesh with
other schemes (:data:`SCHEME_EDITS`) or wall conditions
(:data:`WALL_FLUX`).  A level is ``refined(k)`` of its case.  Besides the
mesh, the stage writes what only gmsh knows: every hex's vertex centroid,
fitting and block (``mesh/hexes.csv``), and ``mesh/fittings.json`` (the
fittings' names, the focus, the wave numbers from the k = 1 mesh's
bounding box, gmshToFoam's would-be flips and the largest edge ratio).
"""
from __future__ import annotations

import importlib.util
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

import gmsh                                                    # noqa: E402
from hexmesh import (Assembly, Bend, CircleShape, MiterBend, PipeSpec, Profile, Reducer,  # noqa: E402
                     Session, SplinePipe, Straight, Tee, Transition, Wye)
from hexmesh.core.shape import RectShape                       # noqa: E402
from hexmesh.study import openfoam as of                       # noqa: E402

_spec = importlib.util.spec_from_file_location("stored", ROOT / "validation/tools/results.py")
stored = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(stored)                # counts() (task 0098)
_spec = importlib.util.spec_from_file_location("stages", ROOT / "validation/tools/stages.py")
st = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(st)                    # write_samples() (task 0198)

LEVELS = (1, 2, 4)
R = 0.05                  # main radius [m]; lengths are in R
MSH = "mesh/mesh.msh"
HEXES = "mesh/hexes.csv"
FITTINGS = "mesh/fittings.json"
#: hexes.csv's columns
HEX_COLUMNS = ["x", "y", "z", "fitting", "block"]



# --- the cases ---------------------------------------------------------------

def _pipe(radius=R, shells=0):
    spec = PipeSpec(n_arc=6).core("body", radius=radius, n_radial=3)
    for i in range(shells):
        spec = spec.shell(f"shell{i + 1}", dR=0.2 * radius, n_radial=2)
    return spec


def _asm(spec):
    return Assembly(spec, position=[0, 0, 0], direction=[1, 0, 0], up=[0, 0, 1])


def straight():
    a = _asm(_pipe())
    a.add(Straight(8 * R, n_layers=8))
    return a, [0]


def bend():
    a = _asm(_pipe())
    a.add(Straight(2 * R, n_layers=2))
    a.add(Bend(3 * R, 90, n_layers=8))
    a.add(Straight(2 * R, n_layers=2))
    return a, [1]


def miter():
    a = _asm(_pipe())
    a.add(Straight(2 * R, n_layers=2))
    a.add(MiterBend(radius=4 * R, angle=90, n_cuts=3, n_layers=2))
    a.add(Straight(2 * R, n_layers=2))
    return a, [1]


def spline():
    a = _asm(_pipe())
    a.add(Straight(2 * R, n_layers=2))
    a.add(SplinePipe(points=[(2 * R, 0, 0), (6 * R, 2 * R, 1.5 * R), (10 * R, 1 * R, 4 * R)],
                     n_layers=16))
    return a, [1]


def reducer(s0=0.4):
    a = _asm(_pipe())
    a.add(Straight(2 * R, n_layers=2))
    # a cosine constriction to (1 - 2 s0) of the radius, back to the inlet's.
    # The exact field is defined everywhere, so the chords' distance from the
    # true profile doesn't enter the error: chord_tol is relaxed
    a.add(Reducer(_pipe(), length=4 * R, n_layers=8, profile=Profile.cosine(s0), chord_tol=0.05))
    a.add(Straight(2 * R, n_layers=2))
    return a, [1]


def transition():
    a = _asm(_pipe())
    a.add(Straight(2 * R, n_layers=2))
    duct = PipeSpec(n_width=6, n_height=6).core("body", half_w=1.2 * R, half_h=0.8 * R)
    a.add(Transition(duct, length=4 * R, n_layers=6))
    a.add(Straight(2 * R, n_layers=2))
    return a, [1]


def _tee(shells):
    a = _asm(_pipe(shells=shells))
    a.add(Straight(2 * R, n_layers=2))
    main, branch = a.add(Tee(run_length=2 * R, branch_length=3 * R, branch_radius=0.5 * R))
    a.add(main, Straight(2 * R, n_layers=2))
    a.add(branch, Straight(2 * R, n_layers=2))
    return a, [1]


def tee():
    return _tee(0)


def tee_shells():
    return _tee(2)


def stack_change():
    """Insulation stopping inside a straight: the shell ends at cell 4."""
    a = _asm(_pipe(shells=2))
    a.add(Straight(8 * R, n_layers=8, stack_changes=((4, _pipe(shells=1)),)))
    return a, [0]


def _wye(angle, shells):
    a = _asm(_pipe(shells=shells))
    a.add(Straight(2 * R, n_layers=2))
    left, right = a.add(Wye(angle=angle, run_length=1.5 * R, branch_length=4 * R))
    a.add(left, Straight(2 * R, n_layers=2))
    a.add(right, Straight(2 * R, n_layers=2))
    return a, [1]


def wye60():
    return _wye(60, 0)


def wye90():
    return _wye(90, 0)


def wye60_shell():
    return _wye(60, 1)


def wye90_shell():
    return _wye(90, 1)


def _duct(n=8):
    return PipeSpec(n_width=n, n_height=n).core("body", half_w=2 * R, half_h=R)


def duct_tap(branch):
    a = _asm(_duct())
    a.add(Straight(2 * R, n_layers=2))
    main, tap = a.add(Tee(branch=branch, branch_length=3 * R))
    a.add(main, Straight(2 * R, n_layers=2))
    a.add(tap, Straight(2 * R, n_layers=2))
    return a, [1]


def duct_tap_rect():
    return duct_tap(RectShape(0.8 * R, 0.6 * R, n_width=8, n_height=8))


def duct_tap_round():
    return duct_tap(CircleShape(0.6 * R, n_arc=8))


def duct():
    a = _asm(PipeSpec(n_width=12, n_height=6).core("body", half_w=2 * R, half_h=R))
    a.add(Straight(8 * R, n_layers=8))
    return a, [0]


CASES = {f.__name__: f for f in (
    straight, bend, miter, spline, reducer, transition, tee, tee_shells, stack_change,
    wye60, wye90, wye60_shell, wye90_shell, duct_tap_rect, duct_tap_round, duct)}
#: diagnostic series: a case's mesh with other schemes, as ``fvSchemes``
#: edits (old, new).  The duct taps' explicit non-orthogonal correction stops
#: contracting at k = 3 (task 0074, Agent notes); "limited corrected 0.5"
#: converges but is a different scheme
LIMITED = [("Gauss linear corrected", "Gauss linear limited corrected 0.5")]
SCHEME_EDITS = {"duct_tap_rect_lim": LIMITED, "duct_tap_round_lim": LIMITED}
CASES.update({"duct_tap_rect_lim": duct_tap_rect, "duct_tap_round_lim": duct_tap_round})
#: the fittings flagged in the first study (task 0074, Q1), and the design
#: answer's checks on them: ``_loc`` the same scheme again, for where the
#: error sits; ``_lsq`` least-squares cell gradients; ``_skew`` skew-corrected
#: interpolation.  Orders that recover with a skew-aware scheme point at the
#: scheme on the mesh, not at the mesh's geometry
FLAGGED = ("miter", "reducer", "transition", "tee", "tee_shells")
VARIANTS = {"loc": [],
            "lsq": [("gradSchemes     { default Gauss linear; }",
                     "gradSchemes     { default pointCellsLeastSquares; }")],
            "skew": [("interpolationSchemes { default linear; }",
                      "interpolationSchemes { default skewCorrected linear; }")]}
for _case in FLAGGED:
    for _v, _edits in VARIANTS.items():
        CASES[f"{_case}_{_v}"] = CASES[_case]
        SCHEME_EDITS[f"{_case}_{_v}"] = _edits
#: the baseline under the least-squares gradients, for the ``_lsq`` orders
CASES["straight_lsq"] = CASES["straight"]
SCHEME_EDITS["straight_lsq"] = VARIANTS["lsq"]
#: task 0109: the cosine reducer at four constrictions.  Over L = 4 R the
#: wall's largest slope is atan(π s0 / 2): 4.5°, 8.9°, 17.4° and 32.1° (s0 =
#: 0.4 is 0074's ``reducer``, run again under its own name for the wall
#: measurements).  Each ``_flux`` twin is the same mesh with the exact wall
#: flux imposed (:data:`WALL_FLUX`)
SLOPE_S0 = {"reducer_s005": 0.05, "reducer_s010": 0.1, "reducer_s020": 0.2,
            "reducer_s040": 0.4}
#: cases whose walls (patches ``*_wall``) take the exact normal gradient
#: n·∇T_m instead of T_m: v2406 applies no non-orthogonal correction on a
#: boundary patch, so this removes the wall's snGrad error (task 0109)
WALL_FLUX = set()
for _name, _s0 in SLOPE_S0.items():
    CASES[_name] = CASES[f"{_name}_flux"] = (lambda s0=_s0: reducer(s0))
    WALL_FLUX.add(f"{_name}_flux")
#: the series and diagnostics, left out of the README's mesh gallery
DIAGNOSTIC = set(SCHEME_EDITS) | set(SLOPE_S0) | WALL_FLUX


def assembly(case: str, k: int = 1) -> tuple[Assembly, list[int]]:
    asm, focus = CASES[case]()
    return (asm if k == 1 else asm.refined(k)), focus


def meshes():
    """(label, caption, build) per mesh shown in README.md."""
    return [(name, f"{name}, k = 1", lambda n=name: assembly(n)[0]) for name in CASES
            if name not in DIAGNOSTIC]


# --- the manufactured solution ----------------------------------------------


def wave_numbers(lo: np.ndarray, hi: np.ndarray, d: float) -> np.ndarray:
    """a, b, c: 1.5 wavelengths along each extent of the bounding box, but
    no wavelength shorter than the main diameter *d*."""
    return 2 * math.pi / np.maximum((hi - lo) / 1.5, d)



# --- one level ----------------------------------------------------------------

def _centroids(asm: Assembly) -> tuple[np.ndarray, np.ndarray, int, np.ndarray, float]:
    """Every hex's vertex centroid and its fitting index, from the mesh in
    the current gmsh session; how many hexes gmshToFoam's orientation test
    would flip; each hex's gmsh volume (its block); and the largest ratio of
    a hex's longest to shortest edge."""
    tags, x, _ = gmsh.model.mesh.getNodes()
    pos = np.full(int(tags.max()) + 1, -1)
    pos[tags.astype(int)] = np.arange(len(tags))
    x = x.reshape(-1, 3)
    cents, owners, flips, blocks, ratio = [], [], 0, [], 0.0
    for index, vols in asm.fitting_volumes().items():
        for v in vols:
            for _t, _, nodes in zip(*gmsh.model.mesh.getElements(3, v)):
                p = x[pos[nodes.reshape(len(nodes) // 8, 8).astype(int)]]
                cents.append(p.mean(axis=1))
                owners.append(np.full(len(p), index))
                blocks.append(np.full(len(p), v))
                flips += int(of.foam_would_invert(p).sum())
                ends = np.asarray(_HEX_EDGES)
                e = np.linalg.norm(p[:, ends[:, 1]] - p[:, ends[:, 0]], axis=2)
                ratio = max(ratio, float((e.max(axis=1) / e.min(axis=1)).max()))
    return np.vstack(cents), np.concatenate(owners), flips, np.concatenate(blocks), ratio


#: a hex's 12 edges (gmsh vertex order)
_HEX_EDGES = ((0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4),
              (0, 4), (1, 5), (2, 6), (3, 7))



def mesh(d: Path, case: str, k: int) -> dict:
    """Level *k* of *case* into *d*: ``MSH`` with its roles, ``HEXES``,
    ``FITTINGS`` and ``mesh.json``."""
    d = Path(d)
    msh = d / MSH
    msh.parent.mkdir(parents=True, exist_ok=True)
    asm, focus = assembly(case, k)
    with Session(f"mms-{case}-{k}"):
        cells = asm.cell_count()
        print(f"[{case} k={k}] predicted cells: {cells}", flush=True)
        asm.write_openfoam(str(msh))
        sj = asm.check_quality("scaled_jacobian").worst
        cents, owners, flips, blocks, edge_ratio = _centroids(asm)
        lo, hi = cents.min(axis=0), cents.max(axis=0)
    names = {e.index: e.name for e in asm.edges}
    # the wave numbers come from the k = 1 mesh, so every level solves the same problem
    a1, _ = assembly(case, 1)
    if k != 1:
        with Session(f"mms-{case}-box"):
            a1.mesh()
            c1 = _centroids(a1)[0]
            lo, hi = c1.min(axis=0), c1.max(axis=0)
    w = wave_numbers(lo, hi, 2 * R)
    st.write_samples(d / HEXES, HEX_COLUMNS,
                     zip(cents[:, 0], cents[:, 1], cents[:, 2], owners, blocks))
    (d / FITTINGS).write_text(json.dumps({
        "names": {str(i): n for i, n in names.items()}, "focus": focus,
        "wave_numbers": w.tolist(), "gmshToFoam_would_invert": flips,
        "max_edge_ratio": edge_ratio}, indent=1), encoding="utf-8", newline="\n")
    record = {"format": "hexmesh.validation.mesh", "version": 1, "cells": cells,
              "quality": {"min_scaled_jacobian": sj}, "counts": stored.counts(asm),
              "files": {"gmsh2": MSH, "roles": MSH.replace(".msh", ".roles.json"),
                        "hexes": HEXES, "fittings": FITTINGS}}
    roles = json.loads((d / record["files"]["roles"]).read_text(encoding="utf-8"))
    record["groups"] = sorted(roles["groups"])
    (d / "mesh.json").write_text(json.dumps(record, indent=1), encoding="utf-8", newline="\n")
    return record
