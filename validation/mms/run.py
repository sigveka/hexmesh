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
Manufactured solutions for steady conduction on every fitting's mesh
(task 0074, V1; RESEARCH §7.9), run as stages (task 0213, on 0198's).

    python3 validation/mms/run.py                  # every case, k = 1, 2, 4
    python3 validation/mms/run.py --cases tee bend --levels 1 2
    python3 validation/mms/run.py --slope           # task 0109's series, then its table

or one level: ``python3 -m validation run mms --level tee_k2``.

**The method.**  The exact field is

    T_m = sin(a x + 0.3) · sin(b y + 0.7) · sin(c z + 1.1),

with a, b, c set per case from its k = 1 mesh's bounding box
(``mesh.wave_numbers``).  It is not symmetric about any plane, and
−∇²T_m = (a² + b² + c²) T_m.  ``laplacianFoam`` solves ∇·(D_T ∇T) + S = 0
steadily, with D_T = 1, the source S = (a² + b² + c²) T_m as an
``exprField`` in a ``scalarSemiImplicitSource``, and T = T_m on every
patch (``exprFixedValue``).  Both are evaluated by OpenFOAM at the cell and
face centres (v2406; docs/integrations/openfoam.md).  The exact solution
is T_m: the error is T − T_m at the cell centres, whose amplitude is 1.

One conductivity in every layer: layers, stack changes and shells are mesh
topology here, not interface physics.  The levels are ``refined(k)``
(8× the cells per k doubling), named ``<case>_k<k>``.

========  ======================  ==============================================
stage     code                    writes
========  ======================  ==============================================
mesh      ``mesh.py``             ``mesh/mesh.msh``, ``mesh/hexes.csv``,
                                  ``mesh/fittings.json``, ``mesh.json``
setup     ``openfoam.py``         ``case/`` (gmshToFoam, checkMesh), ``setup.json``
run       ``openfoam.py``         ``case/log.laplacianFoam``
extract   ``openfoam.py``         ``samples/{cells,faces,walls}.csv``, ``solver.json``
evaluate  ``quantities.py``       ``level.json``
plot      ``quantities.py``       ``plots/fittings.png``
========  ======================  ==============================================

**Per level** (``results.json``): the L2 and max error overall and in the
case's fittings under test (*focus*) and the rest; where the max error
sits (its fitting, and whether its cell touches a boundary); the mesh
checks.  Each OpenFOAM cell is matched to its fitting by the nearest hex
centroid of the gmsh mesh.

OpenFOAM v2406 in Docker by default (decision 0012's toolchain).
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

from hexmesh.study import openfoam as of                       # noqa: E402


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
mesh_ = _load("mms_mesh", HERE / "mesh.py")
foam_ = _load("mms_openfoam", HERE / "openfoam.py")
qty = _load("mms_quantities", HERE / "quantities.py")

LEVELS, R, CASES, assembly, meshes = mesh_.LEVELS, mesh_.R, mesh_.CASES, mesh_.assembly, mesh_.meshes
SCHEME_EDITS, LIMITED, FLAGGED, VARIANTS = (mesh_.SCHEME_EDITS, mesh_.LIMITED, mesh_.FLAGGED,
                                            mesh_.VARIANTS)
SLOPE_S0, WALL_FLUX, DIAGNOSTIC = mesh_.SLOPE_S0, mesh_.WALL_FLUX, mesh_.DIAGNOSTIC
wave_numbers = mesh_.wave_numbers
PHASES, exact, PROBLEM = qty.PHASES, qty.exact, qty.PROBLEM
CONTROL, SCHEMES, SOLUTION, schemes = foam_.CONTROL, foam_.SCHEMES, foam_.SOLUTION, foam_.schemes
_expr, _grad_expr, write_case = foam_._expr, foam_._grad_expr, foam_.write_case
#: a fitting whose order falls this far below the straight's is flagged (task 0074)
ORDER_FLAG = 0.3


# --- the driver interface (validation/tools/driver.py, task 0213) ------------------

CASE = "mms"
#: every case at k = 1 … 4 (the stored levels are k = 1, 2, 4, and
#: duct_tap_rect at k = 3)
LEVEL_ARGS = {f"{c}_k{k}": {"level": f"{c}_k{k}", "case": c, "k": k,
                            "scheme_edits": [list(e) for e in SCHEME_EDITS.get(c, ())],
                            "wall_flux": c in WALL_FLUX}
              for c in CASES for k in (1, 2, 3, 4)}
#: ``python3 -m validation run mms --level L`` reproduces the stored level
#: when these are within these relative tolerances (stored at full
#: precision on v2406)
REPRODUCE = {"all.l2": 1e-6}
MSH = mesh_.MSH
assert qty.HEX_COLUMNS == mesh_.HEX_COLUMNS and qty.FITTINGS == mesh_.FITTINGS
_SAMPLES = ("samples/cells.csv", "samples/faces.csv", "samples/walls.csv")
FILES = {
    "mesh": ((), (MSH, mesh_.HEXES, mesh_.FITTINGS, "mesh.json")),
    "setup": ((MSH, mesh_.FITTINGS, "mesh.json"), ("case/", "setup.json")),
    "run": (("case/",), (foam_.LOG,)),
    "extract": (("case/", foam_.LOG, "setup.json"), (*_SAMPLES, "solver.json")),
    "evaluate": ((*_SAMPLES, mesh_.HEXES, mesh_.FITTINGS, "mesh.json"), ("level.json",)),
    "plot": (("level.json", mesh_.FITTINGS), ("plots/fittings.png",)),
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
    mesh_.mesh(lv.dir, lv.args["case"], lv.args["k"])


def setup(lv) -> None:
    foam_.setup(lv.dir, PROBLEM, lv.args, house.remove)


def run(lv) -> None:
    foam_.run(lv.dir, lv.n_proc)


def extract(lv) -> None:
    foam_.extract(lv.dir, PROBLEM, st.write_samples)


def evaluate(lv) -> None:
    qty.evaluate(lv.dir, lv.args, st.read_samples)


def plot(lv) -> None:
    qty.plot(lv.dir)


# --- analysis -----------------------------------------------------------------

def orders(values: list[float], ks: list[int]) -> list[float]:
    """Observed order between successive levels k (refinement ratio k_b / k_a)."""
    return [math.log(a / b) / math.log(kb / ka)
            for a, b, ka, kb in zip(values, values[1:], ks, ks[1:])]


def analyse(levels: list[dict]) -> dict:
    """Per case: L2 and max errors by level, their orders overall and in the
    focus fittings, and the flags (order more than ORDER_FLAG below the
    straight's)."""
    by, failed = {}, {}
    for lv in levels:
        if lv["converged"]:
            by.setdefault(lv["case"], []).append(lv)
        else:
            failed.setdefault(lv["case"], []).append(lv["k"])
    out = {}
    for name, rows in by.items():
        rows = sorted(rows, key=lambda r: r["k"])
        if len(rows) < 2:
            continue
        ks = [r["k"] for r in rows]
        out[name] = {
            "k": [r["k"] for r in rows], "cells": [r["cells"] for r in rows],
            "l2": [r["all"]["l2"] for r in rows], "max": [r["all"]["max"] for r in rows],
            "focus_l2": [r["focus"]["l2"] for r in rows],
            "order_l2": orders([r["all"]["l2"] for r in rows], ks),
            "order_max": orders([r["all"]["max"] for r in rows], ks),
            "order_focus_l2": orders([r["focus"]["l2"] for r in rows], ks),
            "order_focus_max": orders([r["focus"]["max"] for r in rows], ks),
            "not_converged_k": failed.get(name, []),
            "falls": all(b < a for a, b in zip([r["all"]["l2"] for r in rows],
                                                 [r["all"]["l2"] for r in rows][1:])),
            "max_at": rows[-1]["max_at"],
        }
    base = out.get("straight")
    if base:
        ref = base["order_focus_l2"][-1]
        for a in out.values():
            a["flag"] = a["order_focus_l2"][-1] < ref - ORDER_FLAG
    return out


def table(analysis: dict) -> str:
    lines = ["| case | k | cells (finest) | L2 | order L2 (all) | order L2 (fitting) | "
             "order max (fitting) | max error at | flag |", "|---|---|---|---|---|---|---|---|---|"]
    for name, a in analysis.items():
        at = a["max_at"]
        lines.append(
            f"| {name} | {', '.join(map(str, a['k']))} | {a['cells'][-1]} | "
            + ", ".join(f"{v:.3g}" for v in a["l2"])
            + " | " + ", ".join(f"{v:.2f}" for v in a["order_l2"])
            + " | " + ", ".join(f"{v:.2f}" for v in a["order_focus_l2"])
            + " | " + ", ".join(f"{v:.2f}" for v in a["order_focus_max"])
            + f" | {at['fitting']}{' (boundary cell)' if at['boundary_cell'] else ''} | "
            + ("**yes**" if a.get("flag") else "") + " |")
    return "\n".join(lines)


def slope_series(levels: list[dict]) -> list[dict]:
    """Task 0109, per constriction: the wall's design slope, the fitting's
    wall non-orthogonality (median, max) by level, and the L2 orders in the
    fitting, overall and split at the wall, for the exact-value wall and the
    exact-flux control."""
    by = {}
    for lv in levels:
        if lv["case"] in SLOPE_S0 or lv["case"] in WALL_FLUX:
            by.setdefault(lv["case"], {})[lv["k"]] = lv
    out = []
    for name, s0 in SLOPE_S0.items():
        row = {"case": name, "s0": s0, "slope": math.degrees(math.atan(math.pi * s0 / 2))}
        for tag, case in (("", name), ("flux_", f"{name}_flux")):
            got = by.get(case, {})
            ks = sorted(k for k, lv in got.items() if lv["converged"])
            if len(ks) < 2:
                continue
            rows = [got[k] for k in ks]
            row[f"{tag}k"] = ks
            row[f"{tag}l2"] = [r["focus"]["l2"] for r in rows]
            row[f"{tag}order"] = orders(row[f"{tag}l2"], ks)
            for part in ("wall", "off_wall"):
                v = [r[f"focus_{part}_cells"]["l2"] for r in rows]
                row[f"{tag}{part}_l2"] = v
                row[f"{tag}{part}_order"] = orders(v, ks)
            if not tag:
                row["nonorth_median"] = [r["focus_wall_nonorth"]["median"] for r in rows]
                row["nonorth_max"] = [r["focus_wall_nonorth"]["max"] for r in rows]
        out.append(row)
    return out


def slope_table(series: list[dict]) -> str:
    """The series as a Markdown table (RESULTS.md)."""
    f = lambda v, p=2: ", ".join(f"{x:.{p}f}" for x in v) if v else "–"
    g = lambda v: ", ".join(f"{x:.3g}" for x in v) if v else "–"
    lines = ["| s0 | max slope | wall non-orth. median, k 1, 2, 4 | max | L2 in the fitting | "
             "order (1→2, 2→4) | at the wall | off the wall | exact-flux control: order | "
             "control: at the wall, off it |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for r in series:
        lines.append(
            f"| {r['s0']:g} | {r['slope']:.1f}° | {f(r.get('nonorth_median'), 1)} | "
            f"{f(r.get('nonorth_max'), 1)} | {g(r.get('l2'))} | {f(r.get('order'))} | "
            f"{f(r.get('wall_order'))} | {f(r.get('off_wall_order'))} | "
            f"{f(r.get('flux_order'))} | {f(r.get('flux_wall_order'))}; "
            f"{f(r.get('flux_off_wall_order'))} |")
    return "\n".join(lines)


def recheck(data: dict) -> list[dict]:
    """Per case, from ``results.json`` (task 0093): the gate, the L2 error
    falls with refinement over the converged levels; the orders (overall
    and in the fittings under test) and the flag are reported.  Task 0109's
    slope series is a measurement, not gated: :func:`slope_series`."""
    out = []
    for name, a in analyse(data["levels"]).items():
        if name in SLOPE_S0 or name in WALL_FLUX:
            continue
        ks = ", ".join(map(str, a["k"]))
        note = (f"order L2 {', '.join(f'{v:.2f}' for v in a['order_l2'])}; in the fitting "
                f"{', '.join(f'{v:.2f}' for v in a['order_focus_l2'])}"
                + ("; flagged (more than 0.3 below the straight)" if a.get("flag") else "")
                + (f"; not converged at k = {a['not_converged_k']}" if a["not_converged_k"] else ""))
        out.append(stored.row(f"{name}: L2 error of T (k = {ks})", gate="falls with refinement",
                              ok=a["falls"], value=", ".join(f"{v:.3g}" for v in a["l2"]),
                              note=note))
    return out




def main(argv=None) -> dict:
    ap = argparse.ArgumentParser(description=__doc__.strip().split("\n\n")[0])
    ap.add_argument("--cases", nargs="+", choices=list(CASES), default=None,
                    help='fittings to check, one case each (default: the 16 fittings; see CASES in mesh.py for the diagnostic variants)')
    ap.add_argument("--slope", action="store_true",
                    help="task 0109's series (the default cases become its eight), then its table")
    ap.add_argument("--levels", nargs="+", type=int, default=list(LEVELS), choices=(1, 2, 3, 4),
                    help="refinement levels k to run: k multiplies the coarsest mesh's cells along each refined direction (default: %(default)s)")
    ap.add_argument("--work", type=Path, default=HERE / "work",
                    help="folder for each level's OpenFOAM case (default: validation/mms/work/, not committed); a level's case is deleted once its results are stored, unless --keep-work")
    ap.add_argument("--np", type=int, default=1, dest="n_proc",
                    help="MPI processes per solve (check other runs first, CLAUDE.md)")
    stored.add_arguments(ap, HERE)
    stored.add_openfoam_argument(ap, of.V2406)
    args = ap.parse_args(argv)
    if args.cases is None:
        args.cases = ([*SLOPE_S0, *sorted(WALL_FLUX)] if args.slope
                      else [c for c in CASES if c not in set(SLOPE_S0) | WALL_FLUX])
    of.set_runner(args.openfoam)
    store = stored.Store(args.json, "mms")
    store.put_extra("method", {"field": "sin(a x + 0.3) sin(b y + 0.7) sin(c z + 1.1)",
                               "source": "(a² + b² + c²) T_m", "D_T": 1,
                               "wave_numbers": "2π / max(extent / 1.5, 2 R)"})
    failed = {}
    for name in args.cases:
        for k in args.levels:
            level = f"{name}_k{k}"
            try:
                r = drv_.run_level(_self(), store, level, args.work, args.keep_work,
                                   n_proc=args.n_proc)
            except Exception as e:                 # the next case still runs
                failed[level] = f"{type(e).__name__}: {e}"
                print(f"[{name} k={k}] FAILED {failed[level]}", flush=True)
                break
            print(f"[{name} k={k}] L2 {r['all']['l2']:.4g}, max {r['all']['max']:.4g}, "
                  f"focus L2 {r['focus']['l2']:.4g}, steps {r['steps']}", flush=True)
    if failed:
        print("failed: " + json.dumps(failed, indent=1))
    analysis = analyse(store.levels())
    print(table(analysis))
    if args.slope:
        print(slope_table(slope_series(store.levels())))
    return analysis


if __name__ == "__main__":
    main()
