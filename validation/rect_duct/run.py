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
Fully developed laminar flow in rectangular ducts (decision 0012, V1;
docs/tasks/0071): aspect ratios 1, 2 and 4, Re 100 on the hydraulic
diameter, against the exact series solution.  Run as stages (task 0213,
on 0198's):

========  ======================  =============================================
stage     code                    writes
========  ======================  =============================================
mesh      ``mesh.py``             ``mesh/`` (gmsh, or the control's blockMesh)
setup     ``openfoam.py``         ``case/``, ``setup.json``
run       ``openfoam.py``         ``case/log.simpleFoam``
extract   ``openfoam.py``         ``samples/*.csv`` (planes, ends), ``solver.json``
evaluate  ``quantities.py``       ``level.json``
plot      ``quantities.py``       ``plots/profile.png``
========  ======================  =============================================

The inlet carries the exact developed profile (a nonuniform fixedValue,
written once at the face centres and scaled to the discrete flow rate),
and the initial field is the same profile, so the duct is developed from
end to end and can be short.  Four mesh kinds (``mesh.py``), three levels
each by ``Assembly.refined(k)``, k = 1, 2, 4 (constant ratio 2).  Usage::

    python3 validation/rect_duct/run.py [--ratios 1 2 4] [--levels 1 2 4]
        [--meshes h hg oh cartesian] [--np N]
        [--work DIR] [--json FILE] [--keep-work] [--openfoam native|docker:IMAGE]
    python3 validation/rect_duct/run.py --check-series

or one level: ``python3 -m validation run rect_duct --level h_ar2_k1``.
Results go to ``results.json`` here (task 0093): levels already in it
are reused, and each level's directory is deleted once its results are
stored.

OpenFOAM v2406 in Docker by default (decision 0012's toolchain).
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from hexmesh.study.openfoam import V2406                       # noqa: E402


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
mesh_ = _load("rect_duct_mesh", HERE / "mesh.py")
foam_ = _load("rect_duct_openfoam", HERE / "openfoam.py")
qty = _load("rect_duct_quantities", HERE / "quantities.py")

DH, RATIOS, LENGTH, BASE, LEVELS, MESHES = (mesh_.DH, mesh_.RATIOS, mesh_.LENGTH, mesh_.BASE,
                                            mesh_.LEVELS, mesh_.MESHES)
X_A, X_M, X_B, HG_RATIOS, HG_FIRST_CELL = mesh_.X_A, mesh_.X_M, mesh_.X_B, mesh_.HG_RATIOS, \
    mesh_.HG_FIRST_CELL
assembly, meshes, control_cells, block_mesh_dict, half_sides, level_name = (
    mesh_.assembly, mesh_.meshes, mesh_.control_cells, mesh_.block_mesh_dict, mesh_.half_sides,
    mesh_.level_name)
NU, U_MEAN, FRE_TABLE, SERIES_TERMS = qty.NU, qty.U_MEAN, qty.FRE_TABLE, qty.SERIES_TERMS
exact, check_series, flow_per_gradient, velocity_per_gradient, centre_fit = (
    qty.exact, qty.check_series, qty.flow_per_gradient, qty.velocity_per_gradient, qty.centre_fit)
PROBLEM = qty.PROBLEM
DEFAULT_MESHES = ("h", "hg")         # the H default (0.4.0); oh, cartesian by --meshes


# --- the driver interface (validation/tools/driver.py, task 0213) ------------------

CASE = "rect_duct"
LEVEL_ARGS = {level_name(m, r, k): {"level": level_name(m, r, k), "mesh": m, "ratio": r, "k": k}
              for m in MESHES for r in RATIOS for k in LEVELS
              if m != "hg" or r in HG_RATIOS}
#: ``python3 -m validation run rect_duct --level L`` reproduces the stored
#: level when these are within these tolerances, relative to the stored
#: value (stored at full precision on v2406)
REPRODUCE = {"fRe": 1e-6, "u_c": 1e-6}
MSH = mesh_.MSH
_SAMPLES = tuple(f"samples/{n}.csv" for n in PROBLEM["samples"])
FILES = {
    "mesh": ((), ("mesh/", "mesh.json")),
    "setup": (("mesh/", "mesh.json"), ("case/", "setup.json")),
    "run": (("case/",), (foam_.LOG,)),
    "extract": (("case/", foam_.LOG, "setup.json"), (*_SAMPLES, "solver.json")),
    "evaluate": ((*_SAMPLES, "mesh.json"), ("level.json",)),
    "plot": (("samples/planeM.csv",), ("plots/profile.png",)),
}
OPTIONAL = {"evaluate": ("solver.json",)}
_OF = st.code(HERE / "openfoam.py", ROOT / "validation/poiseuille/openfoam.py",
              ROOT / "hexmesh/study/openfoam.py", HERE / "problem.json")
_QTY = st.code(HERE / "quantities.py", HERE / "problem.json")
SOURCES = {"mesh": st.code(HERE / "mesh.py", ROOT / "hexmesh"),
           "setup": (*_OF, *_QTY),        # the inlet's exact profile
           "run": _OF, "extract": _OF, "evaluate": _QTY, "plot": _QTY}


def _self():
    """This driver as the interface's functions take it."""
    import types
    return types.SimpleNamespace(**globals())


def mesh(lv) -> None:
    mesh_.mesh(lv.dir, lv.args["mesh"], lv.args["ratio"], lv.args["k"])


def setup(lv) -> None:
    foam_.setup(lv.dir, PROBLEM, qty.profile(lv.args["ratio"]), house.remove)


def run(lv) -> None:
    foam_.run(lv.dir, lv.n_proc, house.remove)


def extract(lv) -> None:
    foam_.extract(lv.dir, PROBLEM, st.write_samples)


def evaluate(lv) -> None:
    qty.evaluate(lv.dir, lv.args, st.read_samples)


def plot(lv) -> None:
    qty.plot(lv.dir, lv.args["ratio"], st.read_samples)


# --- the analysis over levels --------------------------------------------------------

def extrapolate(rows: list[dict]) -> dict:
    """Richardson per mesh and aspect ratio over k = 1, 2, 4 (ratio 2)
    [celik_and_ghia_etal_2008], on f·Re, u_c, and u_c net of the centre
    fit's own bias (decision 0015 amendment 3): the fit applied to the
    solution minus the fit applied to the exact field at the same faces,
    over u_c, whose exact limit is 0."""
    out = {}
    for mesh in MESHES:
        for ratio in sorted({r["ratio"] for r in rows if r.get("mesh", "oh") == mesh}):
            lv = sorted((r for r in rows if r.get("mesh", "oh") == mesh and r["ratio"] == ratio),
                        key=lambda r: r["k"])
            if [r["k"] for r in lv] != list(LEVELS):
                continue
            e = exact(ratio)
            out.setdefault(mesh, {})[ratio] = {}
            for key, ref in (("fRe", e["fRe"]), ("u_c", e["u_c"])):
                rich = conv.richardson(*(r[key] for r in lv))
                rich["ext_err_signed"] = (None if rich["extrapolated"] is None
                                          else (rich["extrapolated"] - ref) / ref)
                out[mesh][ratio][key] = rich
            net = conv.richardson(*(r["u_c_err_signed"] - r["u_c_sampling_err"] for r in lv),
                                  scale=1.0)
            net["ext_err_signed"] = net["extrapolated"]
            net["fit_bias_fine"] = lv[-1]["u_c_sampling_err"]
            out[mesh][ratio]["u_c_net"] = net
    return out


def versus_control(rows: list[dict]) -> list[dict]:
    """Each hexmesh section's error (O-H, H) over the control's, per ratio
    and level (about the same cells per section, the same axial cells)."""
    by = {(r.get("mesh", "oh"), r["ratio"], r["k"]): r for r in rows}
    out = []
    for (mesh, ratio, k), hm in sorted(by.items()):
        cart = by.get(("cartesian", ratio, k))
        if mesh == "cartesian" or cart is None:
            continue
        out.append({"mesh": mesh, "ratio": ratio, "k": k, f"cells_{mesh}": hm["cells"],
                    "cells_cartesian": cart["cells"],
                    **{f"{q}_ratio": abs(hm[f"{q}_err_signed"]) / abs(cart[f"{q}_err_signed"])
                       for q in ("fRe", "u_c")}})
    return out


def main(argv=None) -> dict:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--ratios", nargs="+", type=int, default=list(RATIOS),
                    help='duct aspect ratios width/height to run (default: %(default)s)')
    ap.add_argument("--levels", nargs="+", type=int, default=list(LEVELS),
                    help="refinement levels k to run: k multiplies the coarsest mesh's cells along each refined direction (default: %(default)s)")
    ap.add_argument("--meshes", nargs="+", choices=MESHES, default=list(DEFAULT_MESHES),
                    help="hexmesh's O-H section, the Cartesian control, hexmesh's H "
                         "section uniform (task 0084) or graded (hg, a/b 2 only); "
                         "default h hg (the H default, task 0087); "
                         "--meshes oh cartesian for the comparison")
    ap.add_argument("--work", type=Path, default=HERE / "work",
                    help="folder for each level's OpenFOAM case (default: validation/rect_duct/work/, not committed); a level's case is deleted once its results are stored, unless --keep-work")
    ap.add_argument("--np", type=int, default=1, dest="n_proc",
                    help="MPI processes per solve (default 1; check other runs first, "
                         "CLAUDE.md)")
    stored.add_arguments(ap, HERE)
    stored.add_openfoam_argument(ap, V2406)
    ap.add_argument("--check-series", action="store_true",
                    help="print the exact solution's checks and stop")
    args = ap.parse_args(argv)
    if args.check_series:
        data = check_series()
        print(json.dumps(data, indent=1))
        return data
    from hexmesh.study.openfoam import set_runner
    set_runner(args.openfoam)
    # levels already in results.json are reused, so they can run separately
    store = stored.Store(args.json, "rect_duct")
    store.put_extra("exact", {r: exact(r) for r in RATIOS})
    store.put_extra("series", check_series())
    rows = []
    for mesh in args.meshes:
        for ratio in args.ratios:
            if mesh == "hg" and ratio not in HG_RATIOS:
                continue
            for k in args.levels:
                name = level_name(mesh, ratio, k)
                r = drv_.run_level(_self(), store, name, args.work, args.keep_work,
                                   n_proc=args.n_proc)
                print(json.dumps(r, default=float), flush=True)
                rows.append(r)
    data = {"levels": rows, "richardson": extrapolate(rows),
            "versus_control": versus_control(rows)}
    print(json.dumps(data["richardson"], indent=1, default=float))
    return data



#: case.json's Cartesian-control limit: observed order 2 ± 0.2, status
#: converging (accepted 2026-11-03, task 0093)
ORDER_TOL = 0.2


def _gates(data: dict, rich: dict, mesh: str, label: str, ratio: int) -> list[dict]:
    """The V1 gates on one mesh series at one aspect ratio."""
    c = rich[mesh][ratio]
    fine = stored.series(data, name=level_name(mesh, ratio, LEVELS[-1]))[0]
    out = []
    for key, what in (("fRe", "f·Re"), ("u_c_net", "u_c, net of the fit's bias")):
        r = c[key]
        ok, why = (conv.gate_extrapolated(r, 0.0, 1e-3, relative=False) if key == "u_c_net"
                   else conv.gate_extrapolated(r, exact(ratio)["fRe"], 1e-3))
        out.append(stored.row(f"{what}, extrapolated ({label}, a/b {ratio})", rich=r,
                              gate="within 0.1 % of exact", ok=ok,
                              value="" if r["ext_err_signed"] is None
                              else f"{r['ext_err_signed']:+.3%}", note=why))
    for key in ("fRe", "u_c"):
        err = fine[f"{key}_err_signed"]
        out.append(stored.row(f"{key}, finest |error| ({label}, a/b {ratio})", gate="< 1 %",
                              ok=abs(err) < 0.01, value=f"{err:+.3%}"))
        r = c[key]
        ok = r["status"] == "converging" and abs(r["order"] - 2) <= ORDER_TOL
        out.append(stored.row(f"{key}, observed order ({label}, a/b {ratio})", rich=r,
                              gate=f"near 2 (± {ORDER_TOL})", ok=ok, value=conv.describe(r)))
    return out


def recheck(data: dict) -> list[dict]:
    """Every Richardson row and gate from ``results.json`` (task 0093;
    decision 0015 amendments 2 and 3), per aspect ratio.  The Cartesian
    control and hexmesh's H section (the accepted hexmesh result, task
    0084), each: extrapolated f·Re and u_c (net of the centre fit's bias)
    within 0.1 % of exact, finest |error| < 1 %, observed order near 2.
    The O-H rows reported."""
    rich = extrapolate(data["levels"])
    out = []
    for ratio in RATIOS:
        for mesh, label in (("cartesian", "control"), ("h", "H")):
            out += _gates(data, rich, mesh, label, ratio)
        for key in ("fRe", "u_c", "u_c_net"):
            out.append(stored.row(f"{key} (O-H, a/b {ratio})", rich=rich["oh"][ratio][key],
                                  note="reported against the control (amendment 2)"))
        if ratio in HG_RATIOS and ratio in rich.get("hg", {}):
            for key in ("fRe", "u_c", "u_c_net"):
                r = rich["hg"][ratio][key]
                out.append(stored.row(f"{key} (graded H, a/b {ratio})", rich=r,
                                      value="" if r["ext_err_signed"] is None
                                      else f"{r['ext_err_signed']:+.3%}",
                                      note="reported (task 0084 step 9)"))
    return out


if __name__ == "__main__":
    main()
