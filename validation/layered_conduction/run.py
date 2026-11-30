#!/usr/bin/env python3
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
Conduction through a heated, multi-layer cylinder (decision 0012,
docs/tasks/0034): a rod with uniform heat generation in a steel shell
and an insulation shell, solids only, against the exact solution.  Run
as stages (task 0213, on 0198's):

========  ======================  =============================================
stage     code                    writes
========  ======================  =============================================
mesh      ``mesh.py``             ``mesh/layers.msh``, ``mesh.json``
setup     ``openfoam.py``         ``case/`` (three regions), ``setup.json``
run       ``openfoam.py``         ``case/log.chtMultiRegionSimpleFoam``
extract   ``openfoam.py``         ``samples/*.csv`` (cells, faces), ``solver.json``
evaluate  ``quantities.py``       ``level.json``
plot      ``quantities.py``       ``plots/profile.png``
========  ======================  =============================================

Two variants (``problem.json``): the outer surface held at T₃
(``fixed``), and convection to T∞ (``convection``).  Three levels,
``n_arc`` 6 / 12 / 24.  Usage::

    python3 validation/layered_conduction/run.py [--levels 1 2 4]
        [--variants fixed convection] [--work DIR] [--json FILE] [--keep-work]

or one level: ``python3 -m validation run layered_conduction --level
fixed-1``.  Results go to ``results.json`` here (task 0093): levels
already in it are reused, and each level's directory is deleted once its
results are stored.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


conv = _load("convergence", ROOT / "validation/tools/convergence.py")   # richardson() (0089)
stored = _load("stored", ROOT / "validation/tools/results.py")          # results.json (0093)
house = _load("housekeeping", ROOT / "validation/tools/housekeeping.py")
st = _load("stages", ROOT / "validation/tools/stages.py")
drv_ = _load("driver", ROOT / "validation/tools/driver.py")             # the interface (0213)
mesh_ = _load("layered_mesh", HERE / "mesh.py")
foam_ = _load("layered_openfoam", HERE / "openfoam.py")
qty = _load("layered_quantities", HERE / "quantities.py")

R1, R2, R3, LENGTH, BASE = mesh_.R1, mesh_.R2, mesh_.R3, mesh_.LENGTH, mesh_.BASE
assembly, meshes = mesh_.assembly, mesh_.meshes
K, Q3, T_OUT, H_CONV, REGIONS, exact = qty.K, qty.Q3, qty.T_OUT, qty.H_CONV, qty.REGIONS, qty.exact
PROBLEM = qty.PROBLEM
VARIANTS = tuple(PROBLEM["variants"])


# --- the driver interface (validation/tools/driver.py, task 0213) ------------------

CASE = "layered_conduction"
LEVEL_ARGS = {f"{v}-{k}": {"level": f"{v}-{k}", "variant": v, "k": k}
              for v in VARIANTS for k in (1, 2, 4)}
#: ``python3 -m validation run layered_conduction --level L`` reproduces the
#: stored level when these are within these tolerances, relative to the
#: stored value (the stored levels are rounded from RESULTS.md to 4
#: digits; the port's v2406 level 1 is within 5.2e-5 of them)
REPRODUCE = {"t0_err": 1e-4, "t1_err": 1e-4, "t2_err": 1e-4}
MSH = mesh_.MSH
_SAMPLES = tuple(f"samples/{n}.csv" for n in PROBLEM["samples"])
FILES = {
    "mesh": ((), (MSH, "mesh.json")),
    "setup": ((MSH, "mesh.json"), ("case/", "setup.json")),
    "run": (("case/",), (foam_.LOG,)),
    "extract": (("case/", foam_.LOG, "setup.json"), (*_SAMPLES, "solver.json")),
    "evaluate": ((*_SAMPLES, "mesh.json"), ("level.json",)),
    "plot": (tuple(f"samples/{r}.csv" for r in REGIONS), ("plots/profile.png",)),
}
OPTIONAL = {"evaluate": ("solver.json",)}
_OF = st.code(HERE / "openfoam.py", ROOT / "hexmesh/study/openfoam.py", HERE / "problem.json")
_QTY = st.code(HERE / "quantities.py", HERE / "problem.json")
SOURCES = {"mesh": st.code(HERE / "mesh.py", ROOT / "hexmesh"), "setup": _OF, "run": _OF,
           "extract": _OF, "evaluate": _QTY, "plot": _QTY}


def _self():
    """This driver as the interface's functions take it."""
    import types
    return types.SimpleNamespace(**globals())


def mesh(lv) -> None:
    mesh_.mesh(lv.dir, lv.args["k"])


def setup(lv) -> None:
    foam_.setup(lv.dir, PROBLEM, lv.args["variant"], lv.args["k"], house.remove)


def run(lv) -> None:
    foam_.run(lv.dir)


def extract(lv) -> None:
    foam_.extract(lv.dir, PROBLEM, st.write_samples)


def evaluate(lv) -> None:
    qty.evaluate(lv.dir, lv.args["variant"], lv.args["k"], st.read_samples)


def plot(lv) -> None:
    qty.plot(lv.dir, lv.args["variant"], st.read_samples)


def main(argv=None) -> dict:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--levels", nargs="+", type=int, default=[1, 2, 4],
                    help="refinement levels k to run: k multiplies the coarsest mesh's cells along each refined direction (default: %(default)s)")
    ap.add_argument("--variants", nargs="+", default=["fixed", "convection"],
                    choices=["fixed", "convection"],
                    help="outer boundary: a 'fixed' temperature, or 'convection' to the ambient (default: both)")
    ap.add_argument("--work", type=Path, default=HERE / "work",
                    help="folder for each level's OpenFOAM case (default: validation/layered_conduction/work/, not committed); a level's case is deleted once its results are stored, unless --keep-work")
    stored.add_arguments(ap, HERE)
    stored.add_openfoam_argument(ap, "native")
    args = ap.parse_args(argv)
    from hexmesh.study.openfoam import set_runner
    set_runner(args.openfoam)
    store = stored.Store(args.json, "layered_conduction")
    store.put_extra("exact", {v: {k: x for k, x in exact(v).items() if k != "profile"}
                              for v in ("fixed", "convection")})
    data = {"variants": {}}
    for variant in args.variants:
        rows = []
        for k in args.levels:
            r = drv_.run_level(_self(), store, f"{variant}-{k}", args.work, args.keep_work)
            print(json.dumps({key: v for key, v in r.items() if key != "checks"}), flush=True)
            rows.append(r)
        rich = {}
        if len(rows) == 3:
            for key in ("t0", "t1", "t2") + (("t3",) if variant == "convection" else ()):
                rich[key] = conv.richardson(*(r[key] for r in rows))
        data["variants"][variant] = {"levels": rows, "richardson": rich}
    return data


#: largest |imbalance| through an interface or the outer wall, relative
#: to the heat in: case.json's limit ≤ 1e-8 (accepted 2026-11-03, task
#: 0093; measured 5e-12 to 1.2e-9)
BALANCE_TOL = 1e-8
#: case.json's "L2 order per region": 2 ± 0.2
ORDER_TOL = 0.2


def _balance(r: dict) -> float:
    keys = [k for k in ("balance_rod", "balance_steel", "balance_outer") if k in r]
    return max(abs(r[k]) for k in keys) if keys else abs(r["balance_max"])


def recheck(data: dict) -> list[dict]:
    """Every Richardson row and gate from ``results.json`` (task 0093):
    Mesh OK, the energy balance, extrapolated T₀, T(r₁), T(r₂) within
    0.1 % of the rise, and the L2 order ≈ 2 per region; per variant."""
    out = []
    for variant in ("fixed", "convection"):
        lv = sorted(stored.series(data, variant=variant), key=lambda r: r["k"])
        out.append(stored.row(f"Mesh OK, every region ({variant})", gate="every level",
                              ok=all(r["mesh_ok"] for r in lv)))
        worst = max(_balance(r) for r in lv)
        out.append(stored.row(f"energy balance ({variant})", gate=f"≤ {BALANCE_TOL:g}",
                              ok=worst <= BALANCE_TOL, value=f"≤ {worst:.1e}"))
        keys = ("t0", "t1", "t2") + (("t3",) if variant == "convection" else ())
        for key in keys:
            # signed error as a fraction of the rise: exact 0, absolute GCI
            rich = conv.richardson(*(r[f"{key}_err"] for r in lv), scale=1.0)
            if key == "t3":
                out.append(stored.row(f"{key} ({variant})", rich=rich,
                                      value="" if rich["extrapolated"] is None
                                      else f"{rich['extrapolated']:+.5%}"))
                continue
            ok, why = conv.gate_extrapolated(rich, 0.0, 1e-3, relative=False)
            out.append(stored.row(f"{key} ({variant}), extrapolated", rich=rich,
                                  gate="within 0.1 % of the rise", ok=ok,
                                  value="" if rich["extrapolated"] is None
                                  else f"{rich['extrapolated']:+.5%}", note=why))
        orders = {reg: [math.log2(a["l2"][reg] / b["l2"][reg]) for a, b in zip(lv, lv[1:])]
                  for reg in REGIONS}
        ok = all(abs(o - 2) <= ORDER_TOL for os_ in orders.values() for o in os_)
        out.append(stored.row(f"L2 order per region ({variant})", gate=f"≈ 2 (± {ORDER_TOL})",
                              ok=ok, value="; ".join(f"{reg} {', '.join(f'{o:.2f}' for o in os_)}"
                                                    for reg, os_ in orders.items())))
    return out


if __name__ == "__main__":
    main()
