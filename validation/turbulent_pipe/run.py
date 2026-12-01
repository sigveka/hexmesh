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
Fully developed turbulent pipe flow, RANS k-ω SST (decision 0012, task 0049).

    python3 validation/turbulent_pipe/run.py                 # every case
    python3 validation/turbulent_pipe/run.py --cases lowre_550 --np 4

A periodic pipe: hexmesh's inlet and outlet faces become a translational
cyclic pair (``createPatch``), and ``meanVelocityForce`` drives the bulk
velocity to U_b.  Steady ``simpleFoam``; post-processing in Python.

**Cases.**  Re_b of the El Khoury et al. DNS at Re_τ = 550 (19 000) and
1000 (37 700), and 10⁵ (friction factor only), each with

- **lowre**: wall-resolved, the wall cell 1 viscous unit high at the
  design u_τ (``first_cell``; the achieved y⁺ is measured);
- **wf**: wall functions (``kqRWallFunction``, ``omegaWallFunction``,
  ``nutkWallFunction``: OpenFOAM's standard pairing, reported), the wall
  cell 100 viscous units high (its centre near y⁺ 50);
- **wfu**, **wfs**: the same with ``nutUWallFunction`` (reported) and
  ``nutUSpaldingWallFunction`` (the gated wall-function variant, task
  0049's design answer Q3).

lowre_550 runs at k = 1, 2, 4 (``refined(k)``: n_arc, n_radial and the axial
layers ×k, the radial growth its k-th root, so the wall cell shrinks too).
The flow is axially uniform, so the axial count matters only through cell
aspect; it is scaled with the rest.  The other cases run at one level.

**Quantities.**  The wall shear stress follows exactly from the momentum
balance of the periodic pipe, τ_w = (dp/dx) V / A_wall, with dp/dx the
force ``meanVelocityForce`` applied; f = 8 τ_w / U_b².  U_c / U_b and
u⁺(y⁺) are interpolated from the cell centres of one cross-section along
the 45° radius.  References: McKeon et al. (2005) eq. 3.5 for f, the DNS
(``data/``, CC-BY-4.0) for U_c / U_b and u⁺.

**Stages** (task 0213, on 0198's): ``mesh.py`` (``mesh/mesh.msh``, the
cases), ``openfoam.py`` (setup, run, extract: ``case/``, ``samples/cells``,
``wall``, ``drive``, ``solver.json``), ``quantities.py`` (evaluate, plot),
``problem.json``.  One level: ``python3 -m validation run turbulent_pipe
--level wfs_550_k1``.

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


conv = _load("convergence", ROOT / "validation/tools/convergence.py")   # richardson() (0089)
stored = _load("stored", ROOT / "validation/tools/results.py")          # results.json (0093)
house = _load("housekeeping", ROOT / "validation/tools/housekeeping.py")
st = _load("stages", ROOT / "validation/tools/stages.py")
drv_ = _load("driver", ROOT / "validation/tools/driver.py")             # the interface (0213)
mesh_ = _load("turbulent_pipe_mesh", HERE / "mesh.py")
foam_ = _load("turbulent_pipe_openfoam", HERE / "openfoam.py")
qty = _load("turbulent_pipe_quantities", HERE / "quantities.py")

R, D, U_B, LENGTH, N_ARC, N_LAYERS, GROWTH_MAX = (mesh_.R, mesh_.D, mesh_.U_B, mesh_.LENGTH,
                                                  mesh_.N_ARC, mesh_.N_LAYERS, mesh_.GROWTH_MAX)
CASES, mckeon, design_u_tau, wall_ring = mesh_.CASES, mesh_.mckeon, mesh_.design_u_tau, \
    mesh_.wall_ring
assembly, meshes = mesh_.assembly, mesh_.meshes
YPLUS_SAMPLES, DNS, blasius, read_dns = qty.YPLUS_SAMPLES, qty.DNS, qty.blasius, qty.read_dns
PROBLEM = qty.PROBLEM
#: the set-up the turbulent bend and the junction loss's precursor reuse
CONTROL, SCHEMES, SOLUTION, TURBULENCE, FVOPTIONS, CREATE_PATCH, WALL, DIMS = (
    foam_.CONTROL, foam_.SCHEMES, foam_.SOLUTION, foam_.TURBULENCE, foam_.FVOPTIONS,
    foam_.CREATE_PATCH, foam_.WALL, foam_.DIMS)


# --- the driver interface (validation/tools/driver.py, task 0213) ------------------

CASE = "turbulent_pipe"
LEVEL_ARGS = {f"{n}_k{k}": {"level": f"{n}_k{k}", "case": n, "k": k}
              for n, c in CASES.items() for k in c["levels"]}
#: ``python3 -m validation run turbulent_pipe --level L`` reproduces the
#: stored level when these are within these tolerances, relative to the
#: stored value (full precision on v2406, hexmesh of 2026-11-05: today's
#: lowre_550_k1 is within 8.8e-6 of it, the wall-function levels 3e-8)
REPRODUCE = {"f": 2e-5, "uc_over_ub": 2e-5}
MSH = mesh_.MSH
_SAMPLES = tuple(f"samples/{n}.csv" for n in PROBLEM["samples"])
FILES = {
    "mesh": ((), (MSH, "mesh.json")),
    "setup": ((MSH, "mesh.json"), ("case/", "setup.json")),
    "run": (("case/",), (foam_.LOG,)),
    "extract": (("case/", foam_.LOG, "setup.json"), (*_SAMPLES, "solver.json")),
    "evaluate": ((*_SAMPLES, "mesh.json"), ("level.json",)),
    "plot": (("level.json",), ("plots/u_plus.png",)),
}
OPTIONAL = {"evaluate": ("solver.json",)}
_OF = st.code(HERE / "openfoam.py", ROOT / "validation/poiseuille/openfoam.py",
              ROOT / "hexmesh/study/openfoam.py", HERE / "problem.json")
_QTY = st.code(HERE / "quantities.py", HERE / "mesh.py", HERE / "problem.json", *qty.DNS.values())
SOURCES = {"mesh": st.code(HERE / "mesh.py", ROOT / "hexmesh"),
           "setup": (*_OF, HERE / "mesh.py"),        # the case's ν and wall treatment
           "run": _OF, "extract": _OF, "evaluate": _QTY, "plot": _QTY}


def _self():
    """This driver as the interface's functions take it."""
    import types
    return types.SimpleNamespace(**globals())


def mesh(lv) -> None:
    mesh_.mesh(lv.dir, lv.args["case"], lv.args["k"])


def setup(lv) -> None:
    name = lv.args["case"]
    foam_.setup(lv.dir, PROBLEM, mesh_.nu(name), CASES[name]["wall"], house.remove)


def run(lv) -> None:
    foam_.run(lv.dir, lv.n_proc, house.remove)


def extract(lv) -> None:
    foam_.extract(lv.dir, PROBLEM, st.write_samples)


def evaluate(lv) -> None:
    qty.evaluate(lv.dir, lv.args["case"], lv.args["k"], st.read_samples)


def plot(lv) -> None:
    qty.plot(lv.dir, lv.args["case"])


# --- analysis -----------------------------------------------------------------

def analyse(levels: list[dict]) -> dict:
    """lowre_550's Richardson / GCI on f and U_c / U_b (k = 1, 2, 4)."""
    rows = sorted((lv for lv in levels if lv["case"] == "lowre_550"), key=lambda r: r["k"])
    if [r["k"] for r in rows] != [1, 2, 4]:
        return {}
    return {q: conv.richardson(*(r[q] for r in rows)) for q in ("f", "uc_over_ub")}


def table(levels: list[dict]) -> str:
    lines = ["| case | k | cells | y⁺ first (max) | Re_τ | f | f vs McKeon | U_c/U_b | "
             "U_c vs DNS | steps |", "|---|---|---|---|---|---|---|---|---|---|"]
    for r in levels:
        uc = f"{100 * r['uc_err']:+.2f} %" if "uc_err" in r else "—"
        lines.append(f"| {r['case']} | {r['k']} | {r['cells']} | {r['yplus_first_max']:.2f} | "
                     f"{r['re_tau']:.0f} | {r['f']:.5f} | {100 * r['f_err_mckeon']:+.2f} % | "
                     f"{r['uc_over_ub']:.4f} | {uc} | {r['steps']} |")
    return "\n".join(lines)


# The gated wall treatments (task 0049, design answers 2026-11-06): the
# mesh's part is gated, the turbulence model's reported.  The validated
# wall-function variant is Spalding's law; nutk and nutU are reported.
F_GATE = {"lowre": 0.03, "wfs": 0.05}
UC_LIMIT = 0.03                 # U_c/U_b against the DNS: reported (SST's wake)


def recheck(data: dict) -> list[dict]:
    """The gates from ``results.json`` (task 0049, design answers Q1-Q3):
    f within 3 % of McKeon (wall-resolved, finest level) and 5 %
    (Spalding wall functions); lowre_550's f and U_c/U_b converging under
    refinement (GCI reported).  U_c/U_b against the DNS, and the nutk and
    nutU wall functions, are reported."""
    rich = analyse(data["levels"])
    out = []
    for q in ("f", "uc_over_ub"):
        if q in rich:
            r = rich[q]
            note = f"GCI {r['gci_fine']:.2%}" if r["status"] == "converging" else r["note"]
            if q == "f" and r["status"] == "converging":
                ext = r["extrapolated"] / mckeon(CASES["lowre_550"]["re_b"]) - 1
                note += f"; extrapolated {ext:+.2%} from McKeon (converging slowly)"
            out.append(stored.row(f"lowre_550 {q} (k = 1, 2, 4)", rich=r,
                                  gate="converging", ok=r["status"] == "converging",
                                  note=note))
    for name in sorted({lv["case"] for lv in data["levels"]}):
        c = CASES[name]
        lv = max((x for x in data["levels"] if x["case"] == name), key=lambda x: x["k"])
        lim = F_GATE.get(c["wall"])
        out.append(stored.row(f"{name} f (k = {lv['k']})",
                              gate=f"within {lim:.0%} of McKeon" if lim else None,
                              ok=abs(lv["f_err_mckeon"]) <= lim if lim else None,
                              value=f"{lv['f_err_mckeon']:+.2%}",
                              note=f"y+ first {lv['yplus_first_max']:.2f}"))
        if "uc_err" in lv:
            within = abs(lv["uc_err"]) <= UC_LIMIT
            out.append(stored.row(f"{name} U_c/U_b (k = {lv['k']})",
                                  value=f"{lv['uc_err']:+.2%}",
                                  note=f"3 % comparison with the DNS: "
                                       f"{'within' if within else 'missed'}"))
    return out


def main(argv=None) -> dict:
    ap = argparse.ArgumentParser(description=__doc__.strip().split("\n\n")[0])
    ap.add_argument("--cases", nargs="+", choices=list(CASES), default=list(CASES),
                    help="cases to run: 'lowre' resolves the wall (first cell at y+ 1), 'wf' uses wall functions (y+ 100), 'wfu' and 'wfs' the velocity-based nutU and Spalding's law (nutUSpalding: the gated variant); 550 and 1000 are the DNS friction Reynolds numbers, 1e5 a bulk Reynolds number without DNS (default: all of %(choices)s)")
    ap.add_argument("--levels", nargs="+", type=int, default=None,
                    help="override every case's levels")
    ap.add_argument("--work", type=Path, default=HERE / "work",
                    help="folder for each level's OpenFOAM case (default: validation/turbulent_pipe/work/, not committed); a level's case is deleted once its results are stored, unless --keep-work")
    ap.add_argument("--np", type=int, default=1, dest="n_proc",
                    help="MPI processes per solve (check other runs first, CLAUDE.md)")
    stored.add_arguments(ap, HERE)
    stored.add_openfoam_argument(ap, V2406)
    args = ap.parse_args(argv)
    from hexmesh.study.openfoam import set_runner
    set_runner(args.openfoam)
    store = stored.Store(args.json, "turbulent_pipe")
    store.put_extra("references", {
        "f": "McKeon, Zagarola & Smits (2005) eq. 3.5",
        "profiles": "El Khoury et al. (2013), Zenodo 10.5281/zenodo.7352880, CC-BY-4.0"})
    for name in args.cases:
        for k in args.levels or CASES[name]["levels"]:
            if f"{name}_k{k}" not in LEVEL_ARGS:          # --levels outside the case's own
                LEVEL_ARGS[f"{name}_k{k}"] = {"level": f"{name}_k{k}", "case": name, "k": k}
            r = drv_.run_level(_self(), store, f"{name}_k{k}", args.work, args.keep_work,
                               n_proc=args.n_proc)
            print(f"[{name} k={k}] f {r['f']:.5f} ({100 * r['f_err_mckeon']:+.2f} % McKeon), "
                  f"U_c/U_b {r['uc_over_ub']:.4f}, y+ {r['yplus_first_max']:.2f}, "
                  f"steps {r['steps']}", flush=True)
    rich = analyse(store.levels())
    if rich:
        store.put_extra("richardson_lowre_550", rich)
    print(table(sorted(store.levels(), key=lambda r: (r["case"], r["k"]))))
    return rich


if __name__ == "__main__":
    main()
