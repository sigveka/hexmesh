"""The stenosis's mesh stage (task 0213, on 0198's stages).

A straight pipe from x = −3 D to 16 D with a profiled Reducer, the cosine
constriction, at |x| ≤ L/2.  Both runs next to the constriction are
graded to meet its axial spacing; ``refined(k)`` doubles every count.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from hexmesh import Assembly, PipeSpec, Profile, Reducer, Session, Straight   # noqa: E402

D = 1.0
R = D / 2
S0 = 0.25                 # 75 % area reduction: throat radius D/4
L_STEN = 2 * D            # eq. 2.1 of the paper: L = 2D
X_IN, X_OUT = -3 * D, 16 * D   # domain: 3 D upstream, 16 D downstream (p. 5)
X_SPLIT = 13 * D          # downstream: graded up to here, uniform after

# --- the coarse level; refined(k) doubles every count -----------------------
# Both runs next to the constriction are graded to meet its axial spacing,
# L_STEN / sten, so no cell length jumps there.
BASE = dict(n_arc=6, n_radial=3, up=16, sten=36, near=80, far=10)
# k = 1 ("coarse") has no steady axisymmetric state; it stays for the
# pipeline test (tests/validation_suite/test_validation.py).
LEVELS = {"coarse": 1, "k2": 2, "k3": 3, "k4": 4, "k5": 5, "k6": 6}   # k5, k6: volunteers
DEFAULT_LEVELS = ["k2", "k3", "k4"]


def growth(first: float, length: float, n: int) -> float:
    """The ratio q of consecutive cells whose first is *first* and whose *n*
    cells fill *length* (bisection)."""
    lo, hi = 1.0 + 1e-12, 2.0
    for _ in range(200):
        q = 0.5 * (lo + hi)
        lo, hi = (q, hi) if first * (q ** n - 1) / (q - 1) < length else (lo, q)
    return 0.5 * (lo + hi)


def assembly(k: int = 1) -> Assembly:
    spec = PipeSpec(n_arc=BASE["n_arc"]).core("fluid", radius=R, n_radial=BASE["n_radial"])
    h = L_STEN / BASE["sten"]
    up, near = -L_STEN / 2 - X_IN, X_SPLIT - L_STEN / 2
    asm = Assembly(spec, position=[X_IN, 0, 0], direction=[1, 0, 0], up=[0, 0, 1])
    asm.add(Straight(up, n_layers=BASE["up"],
                     axial_grading=1 / growth(h, up, BASE["up"])))
    asm.add(Reducer(spec, length=L_STEN, n_layers=BASE["sten"], profile=Profile.cosine(S0)))
    asm.add(Straight(near, n_layers=BASE["near"],
                     axial_grading=growth(h, near, BASE["near"])))
    asm.add(Straight(X_OUT - X_SPLIT, n_layers=BASE["far"]))
    return asm if k == 1 else asm.refined(k)


def meshes():
    """(label, caption, build) per mesh shown in README.md
    (``docs/gallery/build.py --validation``)."""
    return [(name, f"{name}: n_arc {BASE['n_arc'] * k}, n_radial {BASE['n_radial'] * k}, "
                   f"{sum(BASE[n] for n in ('up', 'sten', 'near', 'far')) * k} axial layers",
             lambda k=k: assembly(k))
            for name, k in ((n, LEVELS[n]) for n in DEFAULT_LEVELS)]


MSH = "mesh/stenosis.msh"


def mesh(d: Path, k: int) -> dict:
    """Write level *k* into *d* (``MSH``, with its roles) and ``mesh.json``."""
    msh = Path(d) / MSH
    msh.parent.mkdir(parents=True, exist_ok=True)
    with Session(f"stenosis-{k}"):
        asm = assembly(k)
        asm.write_openfoam(msh)
        record = {"format": "hexmesh.validation.mesh", "version": 1,
                  "cells": asm.cell_count(),
                  "quality": {"min_scaled_jacobian": asm.check_quality("scaled_jacobian").worst},
                  "counts": {"n_arc": BASE["n_arc"] * k},
                  "files": {"gmsh2": MSH, "roles": MSH.replace(".msh", ".roles.json")}}
    roles = json.loads((Path(d) / record["files"]["roles"]).read_text(encoding="utf-8"))
    record["groups"] = sorted(roles["groups"])
    (Path(d) / "mesh.json").write_text(json.dumps(record, indent=1), encoding="utf-8",
                                       newline="\n")
    return record
