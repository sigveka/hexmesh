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
Heated multi-layer pipe with laminar flow, full conjugate heat transfer
(decision 0012, docs/tasks/0035): Poiseuille flow in a fluid core inside
a steel shell and an insulation shell, uniform heat flux into the outer
surface, against the exact developed solution.  Run as stages (task
0213, on 0198's):

========  ======================  =============================================
stage     code                    writes
========  ======================  =============================================
mesh      ``mesh.py``             ``mesh/pipe.msh``, ``mesh.json``
setup     ``openfoam.py``         ``case/`` (three regions), ``setup.json``
run       ``openfoam.py``         ``run.json`` (the march, chunk by chunk)
extract   ``openfoam.py``         ``samples/*.csv`` (planes, faces), ``solver.json``
evaluate  ``quantities.py``       ``level.json``
plot      ``quantities.py``       ``plots/walls.png``
========  ======================  =============================================

Exact, thermally and hydrodynamically developed, uniform flux: the bulk
temperature rises at q′/(ṁ c_p); the fluid side has Nu = 48/11; each
solid layer's temperature drop is q′/(2π k) ln(r_out/r_in).  Three
levels by ``Assembly.refined(k)``, k = 1 / 2 / 3 (k = 4 would take about
37 h here).  Usage::

    python3 validation/heated_pipe/run.py [--levels 1 2 3] [--np N]
        [--work DIR] [--json FILE] [--keep-work] [--openfoam native|docker:IMAGE]

or one level: ``python3 -m validation run heated_pipe --level k1``.
Results go to ``results.json`` here (task 0093): levels already in it
are reused, and each level's directory is deleted once its results are
stored.

OpenFOAM v2406 in Docker by default (decision 0012's toolchain): v1912's
buoyant and CHT solvers diverge on non-orthogonal meshes, which every
hexmesh mesh is (docs/integrations/openfoam.md).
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


# Richardson at non-constant ratios (levels 1, 2, 3), shared (task 0089)
conv = _load("convergence", ROOT / "validation/tools/convergence.py")
stored = _load("stored", ROOT / "validation/tools/results.py")          # results.json (0093)
house = _load("housekeeping", ROOT / "validation/tools/housekeeping.py")
st = _load("stages", ROOT / "validation/tools/stages.py")
drv_ = _load("driver", ROOT / "validation/tools/driver.py")             # the interface (0213)
march_ = _load("march", ROOT / "validation/tools/march.py")   # the chunked run (0213)
mesh_ = _load("heated_pipe_mesh", HERE / "mesh.py")
foam_ = _load("heated_pipe_openfoam", HERE / "openfoam.py")
qty = _load("heated_pipe_quantities", HERE / "quantities.py")

R1, R2, R3, D, LENGTH, X_A, X_B, BASE = (mesh_.R1, mesh_.R2, mesh_.R3, mesh_.D, mesh_.LENGTH,
                                         mesh_.X_A, mesh_.X_B, mesh_.BASE)
assembly, meshes = mesh_.assembly, mesh_.meshes
K, K_F, Q_OUT, NU_EXACT, exact = qty.K, qty.K_F, qty.Q_OUT, qty.NU_EXACT, qty.exact
PROBLEM = qty.PROBLEM


# --- the driver interface (validation/tools/driver.py, task 0213) ------------------

CASE = "heated_pipe"
LEVEL_ARGS = {f"k{k}": {"level": f"k{k}", "k": k} for k in (1, 2, 3)}
#: ``python3 -m validation run heated_pipe --level L`` reproduces the stored
#: level when these are within these tolerances, relative to the stored
#: value.  The stored levels are rounded from RESULTS.md, and their
#: absolute drops and dT_b/dx sit 0.3-0.9 % off today's runs, while the
#: errors against the meshed reference agree to their 3 digits (task
#: 0213 notes): so the errors, and nu (6 digits; today's k1 is within 1e-6)
REPRODUCE = {"nu": 1e-5, "dt_steel_err": 5e-3, "dt_insulation_err": 5e-3}
MSH = mesh_.MSH
_SAMPLES = tuple(f"samples/{n}.csv" for n in PROBLEM["samples"])
FILES = {
    "mesh": ((), (MSH, "mesh.json")),
    "setup": ((MSH, "mesh.json"), ("case/", "setup.json")),
    "run": (("case/",), ("run.json",)),
    "extract": (("case/", "setup.json", "run.json"), (*_SAMPLES, "solver.json")),
    "evaluate": ((*_SAMPLES, "mesh.json"), ("level.json",)),
    "plot": (tuple(f"samples/{n}.csv" for n in qty.WALLS.values()), ("plots/walls.png",)),
}
OPTIONAL = {"evaluate": ("solver.json",)}
_OF = st.code(HERE / "openfoam.py", ROOT / "hexmesh/study/openfoam.py",
              ROOT / "validation/tools/march.py", HERE / "problem.json")
_QTY = st.code(HERE / "quantities.py", HERE / "problem.json")
SOURCES = {"mesh": st.code(HERE / "mesh.py", ROOT / "hexmesh"), "setup": _OF,
           "run": (*_OF, *_QTY), "extract": _OF, "evaluate": _QTY, "plot": _QTY}


def _self():
    """This driver as the interface's functions take it."""
    import types
    return types.SimpleNamespace(**globals())


def mesh(lv) -> None:
    mesh_.mesh(lv.dir, lv.args["k"])


def setup(lv) -> None:
    foam_.setup(lv.dir, PROBLEM, house.remove)


def run(lv) -> None:
    def measure(probe):
        foam_.samples(lv.dir, PROBLEM, st.write_samples, probe)
        return qty.results(probe, st.read_samples)
    foam_.run(lv.dir, PROBLEM, lv.n_proc, measure, house.remove, march_.march)


def extract(lv) -> None:
    foam_.extract(lv.dir, PROBLEM, st.write_samples)


def evaluate(lv) -> None:
    qty.evaluate(lv.dir, lv.args["k"], st.read_samples)


def plot(lv) -> None:
    qty.plot(lv.dir, st.read_samples)


def extrapolate(rows: list[dict]) -> dict:
    """Richardson over three levels [celik_and_ghia_etal_2008], at the
    ratios their k give (3/2 and 2 for k = 1, 2, 3)."""
    if len(rows) != 3:
        return {}
    c, m, f = sorted(rows, key=lambda r: r["k"])
    out = {}
    for key in ("nu", "dt_steel", "dt_insulation", "dtb_dx"):
        out[key] = conv.richardson(c[key], m[key], f[key], f["k"] / m["k"], m["k"] / c["k"])
    return out


def main(argv=None) -> dict:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--levels", nargs="+", type=int, default=[1, 2, 3],
                    help="refinement levels k to run: k multiplies the coarsest mesh's cells along each refined direction (default: %(default)s; all three take about 17 h at 4 processes)")
    ap.add_argument("--work", type=Path, default=HERE / "work",
                    help="folder for each level's OpenFOAM case (default: validation/heated_pipe/work/, not committed); a level's case is deleted once its results are stored, unless --keep-work")
    ap.add_argument("--np", type=int, default=1, dest="n_proc",
                    help="MPI processes (levels above 1)")
    stored.add_arguments(ap, HERE)
    stored.add_openfoam_argument(ap, V2406)
    args = ap.parse_args(argv)
    from hexmesh.study.openfoam import set_runner
    set_runner(args.openfoam)
    # levels already in results.json are reused, so the levels can run separately
    store = stored.Store(args.json, "heated_pipe")
    rows = []
    for k in args.levels:
        r = drv_.run_level(_self(), store, f"k{k}", args.work, args.keep_work,
                           n_proc=1 if k == 1 else args.n_proc)
        print(json.dumps({key: v for key, v in r.items()
                          if key not in ("checks", "residual_history")}, default=float),
              flush=True)
        rows.append(r)
    return {"levels": rows, "richardson": extrapolate(rows)}


def recheck(data: dict) -> list[dict]:
    """Every Richardson row and gate from ``results.json`` (task 0093):
    Mesh OK and the energy balance within 0.1 % at every level;
    extrapolated Nu within 1 % of 48/11 and the solid ΔTs within 0.5 % of
    their mesh-exact values (the finest level's)."""
    lv = sorted(data["levels"], key=lambda r: r["k"])
    out = [stored.row("Mesh OK per region", gate="every level", ok=all(r["mesh_ok"] for r in lv),
                      value=", ".join("yes" if r["mesh_ok"] else "no" for r in lv)),
           stored.row("energy balance", gate="within 0.1 % at every level",
                      ok=all(abs(r["energy_err"]) <= 1e-3 for r in lv),
                      value=f"≤ {max(abs(r['energy_err']) for r in lv):.1e}")]
    rich = extrapolate(lv)
    limits = {"nu": 1e-2, "dt_steel": 5e-3, "dt_insulation": 5e-3, "dtb_dx": None}
    for key, limit in limits.items():
        exact = NU_EXACT if key == "nu" else lv[-1][key] / (1 + lv[-1][f"{key}_err"])
        r = rich[key]
        if limit is None:
            out.append(stored.row(key, rich=r))
            continue
        ok, why = conv.gate_extrapolated(r, exact, limit)
        err = "" if r["extrapolated"] is None else f"{(r['extrapolated'] - exact) / exact:+.4%}"
        out.append(stored.row(f"{key}, extrapolated", rich=r,
                              gate=f"within {limit:.1%} of exact", ok=ok, value=err, note=why))
    return out


if __name__ == "__main__":
    main()
