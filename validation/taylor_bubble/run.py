#!/usr/bin/env python3
"""
A Taylor bubble rising in stagnant liquid (VOF, interFoam), against
Nogueira et al. (2004) and Viana et al.'s (2003) correlation (task 0079).

Run as stages (task 0213):

========  ======================  =============================================
stage     code                    writes
========  ======================  =============================================
mesh      ``mesh.py``             ``mesh/mesh.msh``, ``mesh.json``
setup     ``openfoam.py``         ``case/`` (α of the initial bubble), ``setup.json``
run       ``openfoam.py``         ``run.json``
extract   ``openfoam.py``         ``samples/{nose,layers,sectors}.csv``, ``solver.json``
evaluate  ``quantities.py``       ``level.json``
plot      ``quantities.py``       ``plots/shape.png``
========  ======================  =============================================

Levels ``<case>_k<k>``: the gated cases μ = 0.200 and 0.043 Pa s at
k = 1, 2, 3 (k3 a volunteer level), and the reported μ = 1.5 and 0.109
at k = 1.  The bubble starts 5 D long (``BUBBLE``); the checks of its
length and of σ ± 10 % are in task 0079.  Usage::

    python3 validation/taylor_bubble/run.py [--levels …] [--np N]
        [--work DIR] [--json FILE] [--keep-work]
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

from hexmesh.study.openfoam import V2406                       # noqa: E402


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


conv = _load("convergence", ROOT / "validation/tools/convergence.py")
stored = _load("stored", ROOT / "validation/tools/results.py")
house = _load("housekeeping", ROOT / "validation/tools/housekeeping.py")
st = _load("stages", ROOT / "validation/tools/stages.py")
drv_ = _load("driver", ROOT / "validation/tools/driver.py")
mesh_ = _load("taylor_mesh", HERE / "mesh.py")
foam_ = _load("taylor_openfoam", HERE / "openfoam.py")
qty = _load("taylor_quantities", HERE / "quantities.py")
corr = _load("taylor_correlation", HERE / "correlation.py")

PROBLEM = json.loads((HERE / "problem.json").read_text(encoding="utf-8"))

# --- the driver interface (validation/tools/driver.py, task 0213) ------------------

CASE = "taylor_bubble"
GATED = ("mu0200", "mu0043")
SERIES_K = (1, 2, 3)


#: the bubble's initial length (× D): its film settles 2.5–3.5 D below the
#: nose (k = 1, μ = 0.043), which a 3 D bubble's wake cuts off
BUBBLE = 5.0


def _args(case: str, k: int, bubble: float = BUBBLE, sigma_factor: float = 1.0) -> dict:
    return {"case": case, "k": k, "bubble": bubble, "sigma_factor": sigma_factor}


#: the reported cases run at k = 1 only (the user, 2026-12-11)
REPORTED = ("mu1500", "mu0109")
_LEVELS = {**{f"{c}_k{k}": _args(c, k) for c in GATED for k in SERIES_K},
           **{f"{c}_k1": _args(c, 1) for c in REPORTED}}
LEVEL_ARGS = {n: {"level": n, **a} for n, a in _LEVELS.items()}
#: a rerun reproduces the stored level within these (relative)
REPRODUCE = {"ub": 1e-3, "delta": 1e-2}
MSH = mesh_.MSH
_SAMPLES = tuple(f"samples/{n}.csv" for n in PROBLEM["samples"])
FILES = {
    "mesh": ((), (MSH, "mesh.json")),
    "setup": ((MSH, "mesh.json"), ("case/", "setup.json")),
    "run": (("case/",), ("run.json",)),
    "extract": (("case/", "setup.json", "run.json"), (*_SAMPLES, "solver.json")),
    "evaluate": ((*_SAMPLES, "solver.json", "mesh.json"), ("level.json",)),
    "plot": (("level.json", *_SAMPLES), ("plots/shape.png",)),
}
OPTIONAL: dict[str, tuple[str, ...]] = {}
_OF = st.code(HERE / "openfoam.py", HERE / "quantities.py", ROOT / "hexmesh/study/openfoam.py",
              HERE / "problem.json", HERE / "mesh.py")
_QTY = st.code(HERE / "quantities.py", HERE / "correlation.py", HERE / "mesh.py",
               HERE / "problem.json")
SOURCES = {"mesh": st.code(HERE / "mesh.py", ROOT / "hexmesh"), "setup": _OF, "run": _OF,
           "extract": _OF, "evaluate": _QTY, "plot": _QTY}


def _self():
    """This driver as the interface's functions take it."""
    import types
    return types.SimpleNamespace(**globals())


def mesh(lv) -> None:
    mesh_.mesh(lv.dir, lv.args["case"], lv.args["k"])


def setup(lv) -> None:
    a = lv.args
    c = mesh_.CASES[a["case"]]
    foam_.setup(lv.dir, c, sigma=mesh_.sigma(a["case"]) * a["sigma_factor"],
                rho_g=mesh_.RHO_AIR, nu_g=mesh_.NU_AIR, d_tube=mesh_.D, length=mesh_.LENGTH,
                film=c["delta"], bubble=a["bubble"], end=PROBLEM["time"]["end"][a["case"]],
                remove=house.remove)


def run(lv) -> None:
    foam_.run(lv.dir, lv.n_proc)
    foam_.record_run(lv.dir)


def extract(lv) -> None:
    foam_.extract(lv.dir, 4 * mesh_.N_ARC * lv.args["k"], st.write_samples)


def evaluate(lv) -> None:
    out = qty.evaluate(lv.dir, lv.args["case"], lv.args["k"], st.read_samples,
                       lv.args["sigma_factor"])
    out.update(level=lv.args["level"], bubble=lv.args["bubble"],
               sigma_factor=lv.args["sigma_factor"])
    (lv.dir / "level.json").write_text(json.dumps(out, indent=1), encoding="utf-8",
                                       newline="\n")


def plot(lv) -> None:
    qty.plot(lv.dir, st.read_samples)


# --- the volunteer hooks (decision 0044) --------------------------------------------

#: the levels a card offers: the finest of each gated series (k = 3, 8.2
#: million cells), which would take days here
VOLUNTEER_LEVELS = tuple(f"{c}_k3" for c in GATED)


def check_level(level: str) -> None:
    """Raise ``ValueError`` unless *level* is one this driver runs."""
    if level not in LEVEL_ARGS:
        raise ValueError(f"{CASE} has no level {level!r} (levels: {', '.join(LEVEL_ARGS)})")


def recompute(values: dict) -> dict:
    """What a level's stored numbers must equal, from its own U_B, δ and
    spread and the case's data (``check`` compares them): the errors
    against the measured values and Viana's correlation, and the cells."""
    c = mesh_.CASES[values["case"]]
    g = math.sqrt(mesh_.G * mesh_.D)
    r_num, eo = corr.numbers(mesh_.D, c["rho"], mesh_.RHO_AIR, c["mu"], values["sigma"])
    fr_v = corr.froude(r_num, eo)
    spread = values.get("spread")
    return {"cells": mesh_.assembly(values["case"], values["factor"]).cell_count(),
            "R": r_num, "Eo": eo,
            "ub_err": values["ub"] / c["ub"] - 1, "fr": values["ub"] / g,
            "fr_measured": c["ub"] / g, "fr_viana": fr_v, "ub_viana_err": fr_v * g / c["ub"] - 1,
            "delta_err": values["delta"] / c["delta"] - 1,
            "spread_cells": spread / values["cell_dr"] if spread else None}


# --- analysis -----------------------------------------------------------------------

#: U_B within 5 % and δ within 10 % of the measured, the spread below one
#: radial cell, at the finest stored level (task 0079, provisional)
UB_TOL, DELTA_TOL = 0.05, 0.10


def series(data: dict, case: str) -> list[dict]:
    """*case*'s stored series levels, coarsest first."""
    have = {lv["name"]: lv for lv in data["levels"]}
    return [stored.series(data, name=f"{case}_k{k}")[0] for k in SERIES_K
            if f"{case}_k{k}" in have]


def extrapolate(rows: list[dict]) -> dict:
    """Richardson on U_B and δ over three levels (ratios from the factors)."""
    if len(rows) < 3:
        return {}
    ks = [r["factor"] for r in rows]
    r21, r32 = ks[2] / ks[1], ks[1] / ks[0]
    return {"ratios": [r21, r32],
            **{key: conv.richardson(*(r[key] for r in rows), r21, r32)
               for key in ("ub", "delta")}}


def recheck(data: dict) -> list[dict]:
    """The Richardson rows and the gates of each gated case, at its finest
    stored level."""
    out = []
    for case in GATED:
        rows = series(data, case)
        if not rows:
            continue
        rich = extrapolate(rows)
        for key in ("ub", "delta"):
            if key in rich:
                out.append(stored.row(f"{case}: {key}", rich=rich[key]))
        f = rows[-1]
        out.append(stored.row(f"{case}: U_B ({f['name']})",
                              gate=f"within {UB_TOL:.0%} of the measured",
                              ok=abs(f["ub_err"]) <= UB_TOL,
                              value=f"{f['ub']:.4f} m/s, {f['ub_err']:+.1%}"))
        out.append(stored.row(f"{case}: δ ({f['name']})",
                              gate=f"within {DELTA_TOL:.0%} of the measured",
                              ok=abs(f["delta_err"]) <= DELTA_TOL,
                              value=f"{f['delta'] * 1e3:.2f} mm, {f['delta_err']:+.1%}"))
        out.append(stored.row(f"{case}: axisymmetry ({f['name']})",
                              gate="α = 0.5 radius spread below one radial cell",
                              ok=f["spread_cells"] is not None and f["spread_cells"] < 1,
                              value=f"{f['spread_cells']:.2f} cells"))
    return out


def table(rows: list[dict]) -> str:
    lines = ["| Level | Cells | film cells | steps | wall time (s) | U_B (m/s) | vs measured "
             "| Viana vs measured | δ (mm) | vs measured | film at (D) | spread (cells) |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(
            f"| {r['level']} | {r['cells']} | {r['film_cells']} | {r['time_steps']} "
            f"| {r['exec_time']:.0f} | {r['ub']:.4f} | {r['ub_err']:+.1%} "
            f"| {r['ub_viana_err']:+.1%} | {r['delta'] * 1e3:.2f} | {r['delta_err']:+.1%} "
            f"| {r['film_from_d']:.2f}–{r['film_to_d']:.2f} | {r['spread_cells']:.2f} |")
    return "\n".join(lines)


def main(argv=None) -> dict:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--levels", nargs="+", default=[*(f"{c}_k{k}" for c in GATED for k in (1, 2)), *(f"{c}_k1" for c in REPORTED)],
                    choices=list(LEVEL_ARGS), help="levels to run (default: %(default)s)")
    ap.add_argument("--work", type=Path, default=HERE / "work",
                    help="folder for each level's directory (default: validation/taylor_bubble/work/, not committed)")
    ap.add_argument("--np", type=int, default=1, dest="n_proc", help="MPI processes for interFoam")
    stored.add_arguments(ap, HERE)
    stored.add_openfoam_argument(ap, V2406)
    args = ap.parse_args(argv)
    from hexmesh.study.openfoam import set_runner
    set_runner(args.openfoam)
    store = stored.Store(args.json, CASE)
    rows = []
    for name in args.levels:
        r = drv_.run_level(_self(), store, name, args.work, args.keep_work, n_proc=args.n_proc)
        rows.append({**r, "level": name})
        print(json.dumps({k: v for k, v in r.items() if not isinstance(v, list)}), flush=True)
    print(table(rows))
    return {"levels": rows}


if __name__ == "__main__":
    main()
