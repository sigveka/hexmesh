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
Turbulent rectangular ducts against the KTH DNS, Reynolds-stress RANS (task 0180).

**Draft** (2026-12-08): task 0180 is blocked on set A's model (its
*Questions for design*).  Named ``run_draft.py`` so that the case tools
don't take the folder for a finished case; it becomes ``run.py`` with
``case.json`` when set A is settled.

    python3 validation/kth_duct/fetch.py                    # the DNS, once
    python3 validation/kth_duct/run.py                      # every case
    python3 validation/kth_duct/run.py --cases ebrsm_ar1 --np 4

A streamwise-periodic duct (half-height h, half-width AR h): hexmesh's
inlet and outlet faces become a translational cyclic pair, and
``meanVelocityForce`` holds the bulk velocity.  Steady ``simpleFoam``;
the comparison with the DNS (Vinuesa et al. 2018: AR 1 and 3 at Re_tau
180, fetched at run time) in Python.

**Cases** (``mesh.py``): EBRSM, a Reynolds-stress model resolved to the
wall, at AR 1 and 3 on the H section, k = 1, 2, 4 (``refined(k)``: the
wall cell falls as 1/k); AR 1 on the O-H section at k = 2, a mesh
comparison; k-ω SST at the finest level, a baseline that makes no
secondary flow.  Reported, not gated: the model's limits dominate
(task 0180, set A).

**Stages** (task 0213's interface): ``mesh.py``, ``openfoam.py`` (setup,
run, extract), ``quantities.py`` (evaluate, plot), ``problem.json``.
One level: ``python3 -m validation run kth_duct --level ebrsm_ar1_k1``.

OpenFOAM v2406 in Docker by default.
"""

from __future__ import annotations

import argparse
import importlib.util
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


conv = _load("convergence", ROOT / "validation/tools/convergence.py")
stored = _load("stored", ROOT / "validation/tools/results.py")
house = _load("housekeeping", ROOT / "validation/tools/housekeeping.py")
st = _load("stages", ROOT / "validation/tools/stages.py")
drv_ = _load("driver", ROOT / "validation/tools/driver.py")
mesh_ = _load("kth_duct_mesh", HERE / "mesh.py")
foam_ = _load("kth_duct_openfoam", HERE / "openfoam.py")
qty = _load("kth_duct_quantities", HERE / "quantities.py")
fetch_ = _load("kth_duct_fetch", HERE / "fetch.py")

CASES = mesh_.CASES
PROBLEM = qty.PROBLEM
assembly, meshes = mesh_.assembly, mesh_.meshes


# --- the driver interface (validation/tools/driver.py, task 0213) ------------------

CASE = "kth_duct"
LEVEL_ARGS = {f"{n}_k{k}": {"level": f"{n}_k{k}", "case": n, "k": k}
              for n, c in CASES.items() for k in c["levels"]}
#: ``python3 -m validation run kth_duct --level L`` reproduces the stored
#: level within these, relative to the stored value
REPRODUCE = {"cf": 2e-5, "sec_peak": 1e-4}
MSH = mesh_.MSH
_SAMPLES = tuple(f"samples/{n}.csv" for n in PROBLEM["samples"])
FILES = {
    "mesh": ((), (MSH, "mesh.json")),
    "setup": ((MSH, "mesh.json"), ("case/", "setup.json")),
    "run": (("case/",), (foam_.LOG,)),
    "extract": (("case/", foam_.LOG, "setup.json"), (*_SAMPLES, "solver.json")),
    "evaluate": ((*_SAMPLES, "mesh.json"), ("level.json",)),
    "plot": (("level.json",), ("plots/bisector.png",)),
}
OPTIONAL = {"evaluate": ("solver.json",)}
_OF = st.code(HERE / "openfoam.py", ROOT / "validation/poiseuille/openfoam.py",
              ROOT / "validation/turbulent_pipe/openfoam.py",
              ROOT / "hexmesh/study/openfoam.py", HERE / "problem.json")
_QTY = st.code(HERE / "quantities.py", HERE / "mesh.py", HERE / "fetch.py",
               HERE / "dns_files.json", HERE / "problem.json")
SOURCES = {"mesh": st.code(HERE / "mesh.py", ROOT / "hexmesh"),
           "setup": (*_OF, HERE / "mesh.py"),        # the case's ν and model
           "run": _OF, "extract": _OF, "evaluate": _QTY, "plot": _QTY}


def _self():
    """This driver as the interface's functions take it."""
    import types
    return types.SimpleNamespace(**globals())


def mesh(lv) -> None:
    mesh_.mesh(lv.dir, lv.args["case"], lv.args["k"])


def setup(lv) -> None:
    name = lv.args["case"]
    foam_.setup(lv.dir, PROBLEM, mesh_.nu(name), CASES[name]["model"], house.remove)


def run(lv) -> None:
    foam_.run(lv.dir, lv.n_proc, house.remove)


def extract(lv) -> None:
    foam_.extract(lv.dir, PROBLEM, st.write_samples)


def evaluate(lv) -> None:
    fetch_.fetch((CASES[lv.args["case"]]["ar"],))
    qty.evaluate(lv.dir, lv.args["case"], lv.args["k"], st.read_samples)


def plot(lv) -> None:
    qty.plot(lv.dir, lv.args["case"])


# --- analysis -----------------------------------------------------------------

SERIES = ("ebrsm_ar1", "ebrsm_ar3")
QUANTITIES = ("cf", "sec_peak")


def analyse(levels: list[dict]) -> dict:
    """Richardson / GCI on Cf and the secondary-flow peak, per series
    (k = 1, 2, 4)."""
    out = {}
    for name in SERIES:
        rows = sorted((lv for lv in levels if lv["case"] == name), key=lambda r: r["k"])
        if [r["k"] for r in rows] == [1, 2, 4]:
            out[name] = {q: conv.richardson(*(r[q] for r in rows)) for q in QUANTITIES}
    return out


def table(levels: list[dict]) -> str:
    lines = ["| case | k | cells | y⁺ first (max) | Re_τ | Cf vs DNS | U_c/U_b vs DNS | "
             "secondary peak (DNS) | steps |", "|---|---|---|---|---|---|---|---|---|"]
    for r in levels:
        uc = f"{100 * r['uc_err']:+.2f} %" if r.get("uc_err") is not None else "—"
        sec = (f"{r['sec_peak']:.4f} ({r['dns_sec_peak']:.4f})" if r.get("sec_peak")
               else f"— ({r['dns_sec_peak']:.4f})")
        lines.append(f"| {r['case']} | {r['k']} | {r['cells']} | {r['yplus_first_max']:.2f} | "
                     f"{r['re_tau']:.0f} | {100 * r['cf_err']:+.2f} % | {uc} | {sec} | "
                     f"{r.get('steps', '—')} |")
    return "\n".join(lines)


def recheck(data: dict) -> list[dict]:
    """Set A is reported, not gated (task 0180): each series' convergence
    of Cf and of the secondary-flow peak, and each case's finest level
    against the DNS."""
    rich = analyse(data["levels"])
    out = []
    for name, qs in rich.items():
        for q, r in qs.items():
            note = f"GCI {r['gci_fine']:.2%}" if r["status"] == "converging" else r["note"]
            out.append(stored.row(f"{name} {q} (k = 1, 2, 4)", rich=r, note=note))
    for name in sorted({lv["case"] for lv in data["levels"]}):
        lv = max((x for x in data["levels"] if x["case"] == name), key=lambda x: x["k"])
        out.append(stored.row(f"{name} Cf (k = {lv['k']})", value=f"{lv['cf_err']:+.2%}",
                              note=f"against the DNS's Cf {lv['dns_cf']}; y+ first "
                                   f"{lv['yplus_first_max']:.2f}"))
        sec = lv.get("sec_peak")
        out.append(stored.row(f"{name} secondary-flow peak (k = {lv['k']})",
                              value=f"{sec:.4f}" if sec else "none",
                              note=f"the DNS's {lv['dns_sec_peak']:.4f} U_b"))
    return out


def main(argv=None) -> dict:
    ap = argparse.ArgumentParser(description=__doc__.strip().split("\n\n")[0])
    ap.add_argument("--cases", nargs="+", choices=list(CASES), default=list(CASES),
                    help="cases to run (default: all of %(choices)s)")
    ap.add_argument("--levels", nargs="+", type=int, default=None,
                    help="override every case's levels")
    ap.add_argument("--work", type=Path, default=HERE / "work",
                    help="folder for each level's OpenFOAM case (default: validation/kth_duct/work/, not committed); a level's case is deleted once its results are stored, unless --keep-work")
    ap.add_argument("--np", type=int, default=1, dest="n_proc",
                    help="MPI processes per solve (check other runs first, CLAUDE.md)")
    stored.add_arguments(ap, HERE)
    stored.add_openfoam_argument(ap, V2406)
    args = ap.parse_args(argv)
    from hexmesh.study.openfoam import set_runner
    set_runner(args.openfoam)
    fetch_.fetch()
    store = stored.Store(args.json, "kth_duct")
    store.put_extra("references", {
        "dns": "Vinuesa, Schlatter & Nagib (2018), Phys. Rev. Fluids 3, 054606; data "
               "https://www.mech.kth.se/~rvinuesa/DuctData/ (no licence stated; fetched)"})
    for name in args.cases:
        for k in args.levels or CASES[name]["levels"]:
            if f"{name}_k{k}" not in LEVEL_ARGS:
                LEVEL_ARGS[f"{name}_k{k}"] = {"level": f"{name}_k{k}", "case": name, "k": k}
            r = drv_.run_level(_self(), store, f"{name}_k{k}", args.work, args.keep_work,
                               n_proc=args.n_proc)
            print(f"[{name} k={k}] Cf {100 * r['cf_err']:+.2f} % DNS, secondary peak "
                  f"{r['sec_peak'] or 0:.4f} (DNS {r['dns_sec_peak']:.4f}), "
                  f"y+ {r['yplus_first_max']:.2f}, steps {r.get('steps')}", flush=True)
    rich = analyse(store.levels())
    if rich:
        store.put_extra("richardson", rich)
    print(table(sorted(store.levels(), key=lambda r: (r["case"], r["k"]))))
    return rich


if __name__ == "__main__":
    main()
