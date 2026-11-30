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
Solid rod with uniform heat generation (decision 0012, docs/tasks/0033),
run as stages (task 0213, on 0198's).

Steady conduction with a uniform source in a rod whose wall is held at
T_w: the same Poisson equation as Poiseuille flow, with no pressure or
convection, so it tests the O-H cross-section on its own.  The stages:

========  ======================  =========================================
stage     code                    writes
========  ======================  =========================================
mesh      ``mesh.py``             ``mesh/rod.msh``, ``mesh.json``
setup     ``openfoam.py``         ``case/`` (gmshToFoam, checkMesh), ``setup.json``
run       ``openfoam.py``         ``case/log.laplacianFoam``
extract   ``openfoam.py``         ``samples/{cells,wall}.csv``, ``solver.json``
evaluate  ``quantities.py``       ``level.json``
plot      ``quantities.py``       ``plots/profile.png``
========  ======================  =========================================

Two series of five levels (``n_arc`` 6 → 96, ``n_radial`` = ``n_arc`` / 2):
uniform, and radially graded (``mesh.py``).  Usage::

    python3 validation/heated_rod/run.py [--levels 1 2 4 8 16] [--series uniform graded]
                                         [--work DIR] [--json FILE] [--keep-work]

or one level: ``python3 -m validation run heated_rod --level uniform-1``.
Results go to ``results.json`` here (task 0093): levels already in it are
reused, and each level's directory is deleted once its results are
stored.
"""

from __future__ import annotations

import argparse
import importlib.util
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
mesh_ = _load("heated_rod_mesh", HERE / "mesh.py")
foam_ = _load("heated_rod_openfoam", HERE / "openfoam.py")
qty = _load("heated_rod_quantities", HERE / "quantities.py")

R, LENGTH, BASE, FIRST_CELL = mesh_.R, mesh_.LENGTH, mesh_.BASE, mesh_.FIRST_CELL
LEVELS, SERIES, assembly, meshes = mesh_.LEVELS, mesh_.SERIES, mesh_.assembly, mesh_.meshes
DT, SU, T_W, DT0_EXACT, t_exact = qty.DT, qty.SU, qty.T_W, qty.DT0_EXACT, qty.t_exact
PROBLEM = qty.PROBLEM


# --- the driver interface (validation/tools/driver.py, task 0213) ------------------

CASE = "heated_rod"
LEVEL_ARGS = {f"{s}-{k}": {"level": f"{s}-{k}", "series": s, "k": k}
              for s in SERIES for k in LEVELS}
#: ``python3 -m validation run heated_rod --level L`` reproduces the stored
#: level when these are within these relative tolerances (stored at full
#: precision; v1912 and v2406 agree to the last digit here)
REPRODUCE = {"dt0": 1e-6, "l2_err": 1e-6}
MSH = mesh_.MSH
FILES = {
    "mesh": ((), (MSH, "mesh.json")),
    "setup": ((MSH, "mesh.json"), ("case/", "setup.json")),
    "run": (("case/",), (foam_.LOG,)),
    "extract": (("case/", foam_.LOG, "setup.json"),
                ("samples/cells.csv", "samples/wall.csv", "solver.json")),
    "evaluate": (("samples/cells.csv", "samples/wall.csv", "mesh.json"), ("level.json",)),
    "plot": (("samples/cells.csv",), ("plots/profile.png",)),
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
    mesh_.mesh(lv.dir, lv.args["series"], lv.args["k"])


def setup(lv) -> None:
    foam_.setup(lv.dir, PROBLEM, house.remove)


def run(lv) -> None:
    foam_.run(lv.dir)


def extract(lv) -> None:
    foam_.extract(lv.dir, PROBLEM, st.write_samples)


def evaluate(lv) -> None:
    qty.evaluate(lv.dir, lv.args["series"], lv.args["k"], st.read_samples)


def plot(lv) -> None:
    qty.plot(lv.dir, st.read_samples)


# --- analysis ----------------------------------------------------------------

def orders(rows: list[dict], key: str) -> list[float]:
    return [math.log2(a[key] / b[key]) for a, b in zip(rows, rows[1:])]


def analyse(rows: list[dict]) -> dict:
    out = {"order_l2": orders(rows, "l2_err"), "order_max": orders(rows, "max_err"),
           "order_region_l2": {k: [math.log2(a["region_l2"][k] / b["region_l2"][k])
                                   for a, b in zip(rows, rows[1:])]
                               for k in rows[0]["region_l2"]},
           "order_dt0": orders(rows, "dt0_err_signed") if all(
               r["dt0_err_signed"] for r in rows) else None}
    if len(rows) >= 3:
        rich = conv.richardson(*(r["dt0"] for r in rows[-3:]))
        rich["extrapolated_err"] = (None if rich["extrapolated"] is None
                                    else (rich["extrapolated"] - DT0_EXACT) / DT0_EXACT)
        out["richardson_dt0"] = rich
    return out


def table(rows: list[dict]) -> str:
    lines = ["| series | n_arc | n_radial | cells | Mesh OK | max non-orth. (°) | max skewness "
             "| energy balance | ΔT₀ error | L2 error | max error (at r/R) |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(
            f"| {r['series']} | {r['n_arc']} | {r['n_radial']} | {r['cells']} | {r['mesh_ok']} "
            f"| {r['max_non_orthogonality']:.1f} | {r['max_skewness']:.3f} "
            f"| {r['energy_err']:.1e} | {r['dt0_err_signed']:+.4%} | {r['l2_err']:.3e} "
            f"| {r['max_err']:.3e} ({r['max_err_r']:.2f}) |")
    return "\n".join(lines)


def main(argv=None) -> dict:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--levels", nargs="+", type=int, default=list(LEVELS),
                    help="refinement levels k to run: k multiplies the coarsest mesh's cells along each refined direction (default: %(default)s)")
    ap.add_argument("--series", nargs="+", default=list(SERIES), choices=SERIES,
                    help="mesh series: 'uniform' cells, or 'graded' towards the wall (default: both)")
    ap.add_argument("--work", type=Path, default=HERE / "work",
                    help="folder for each level's OpenFOAM case (default: validation/heated_rod/work/, not committed); a level's case is deleted once its results are stored, unless --keep-work")
    stored.add_arguments(ap, HERE)
    stored.add_openfoam_argument(ap, "native")
    args = ap.parse_args(argv)
    from hexmesh.study.openfoam import set_runner
    set_runner(args.openfoam)
    store = stored.Store(args.json, "heated_rod")
    store.put_extra("exact", {"dt0": DT0_EXACT})
    data = {"exact": {"dt0": DT0_EXACT}, "series": {}}
    for series in args.series:
        rows = [drv_.run_level(_self(), store, f"{series}-{k}", args.work, args.keep_work)
                for k in args.levels]
        data["series"][series] = {"levels": rows, "analysis": analyse(rows) if len(rows) > 1 else {}}
        print(f"\n{series}:\n" + table(rows))
        a = data["series"][series]["analysis"]
        if a:
            print("observed order, L2: " + ", ".join(f"{o:.2f}" for o in a["order_l2"]))
            print("observed order, max: " + ", ".join(f"{o:.2f}" for o in a["order_max"]))
            for k, o in a["order_region_l2"].items():
                print(f"observed order, L2 {k}: " + ", ".join(f"{v:.2f}" for v in o))
            if "richardson_dt0" in a:
                rd = a["richardson_dt0"]
                if rd["status"] != "converging":
                    print(f"ΔT₀ Richardson (last three): {rd['status']}: {rd['note']}")
                    continue
                print(f"ΔT₀ Richardson (last three): order {rd['order']:.2f}, extrapolated "
                      f"{rd['extrapolated']:.8f} ({rd['extrapolated_err']:+.4%} vs exact), "
                      f"GCI fine {rd['gci_fine']:.3%}")
    return data


def recheck(data: dict) -> list[dict]:
    """Every Richardson row and gate from ``results.json`` (task 0093):
    ΔT₀ over the three finest levels of each series, extrapolated within
    0.1 % of exact (decision 0015)."""
    out = []
    for s in SERIES:
        lv = sorted(stored.series(data, series=s), key=lambda r: r["k"])[-3:]
        rich = conv.richardson(*(r["dt0"] for r in lv))
        ok, why = conv.gate_extrapolated(rich, DT0_EXACT, 1e-3)
        err = "" if rich["extrapolated"] is None else f"{(rich['extrapolated'] - DT0_EXACT) / DT0_EXACT:+.3%}"
        out.append(stored.row(f"ΔT₀ ({s}, k = {', '.join(str(r['k']) for r in lv)})", rich=rich,
                               gate="extrapolated ΔT₀ within 0.1 % of exact", ok=ok,
                               value=err, note=why))
    return out


if __name__ == "__main__":
    main()
