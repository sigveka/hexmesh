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
Smooth cosine constriction, steady laminar flow at Re = 500 (decision 0012,
docs/tasks/0032), against the DNS of Varghese, Frankel & Fischer (2007),
Part 1 [varghese_and_frankel_etal_2007], Purdue database.

Run as stages (task 0213, on 0198's):

========  ======================  =============================================
stage     code                    writes
========  ======================  =============================================
mesh      ``mesh.py``             ``mesh/stenosis.msh``, ``mesh.json``
setup     ``openfoam.py``         ``case/`` (the parabolic inlet), ``setup.json``
run       ``openfoam.py``         ``run.json`` (the march, chunk by chunk)
extract   ``openfoam.py``         ``samples/*.csv`` (the last state), ``solver.json``
evaluate  ``quantities.py``       ``level.json``
plot      ``quantities.py``       ``plots/centreline.png``
========  ======================  =============================================

``simpleFoam`` doesn't converge on this case (its iteration is unstable
around the steady state), so the flow is marched in time from rest until
it stops changing: the centreline and both reattachment measures move by
less than 0.1 % over 5 time units (task 0032, design answer to Q1).

Levels k = 2, 3, 4 of ``refined(k)``; k = 1 has no steady axisymmetric
state.  Compared with the DNS: centreline axial velocity at x/D = −2 … 15,
and the reattachment point, both where the wall shear stress vanishes and
where the axial velocity at r = 0.48 D turns positive (the database's
measure).  Richardson extrapolation at the non-constant ratios 4/3 and 3/2
[celik_and_ghia_etal_2008].  Usage::

    python3 validation/stenosis/run.py [--levels k2 k3 k4] [--np N]
        [--reference vel.dat | --no-reference]
        [--work DIR] [--json FILE] [--keep-work]

or one level: ``python3 -m validation run stenosis --level k2`` (the DNS
comparison when ``re500_vel.dat`` is in the work directory's
``reference/``).

Results go to ``results.json`` here (task 0093): levels already in it are
reused, and each level's directory is deleted once its results are
stored (the downloaded reference stays in the work directory).

The reference is the database's Re = 500 axisymmetric steady file
(``Axi_stdy/Re500/vel.dat``).  It carries no licence, so it is not in the
repository: without ``--reference`` it is downloaded into the work
directory (git-ignored) once; ``--no-reference`` skips the comparison.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import shutil
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from hexmesh.study.openfoam import V2406                       # noqa: E402


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


conv = _load("convergence", ROOT / "validation/tools/convergence.py")    # task 0089
stored = _load("stored", ROOT / "validation/tools/results.py")          # task 0093
house = _load("housekeeping", ROOT / "validation/tools/housekeeping.py")  # task 0208
st = _load("stages", ROOT / "validation/tools/stages.py")
drv_ = _load("driver", ROOT / "validation/tools/driver.py")             # the interface (0213)
march_ = _load("march", ROOT / "validation/tools/march.py")   # the chunked run (0213)
mesh_ = _load("stenosis_mesh", HERE / "mesh.py")
foam_ = _load("stenosis_openfoam", HERE / "openfoam.py")
qty = _load("stenosis_quantities", HERE / "quantities.py")

# the names the pulsatile stenosis and the tests use
D, R, S0, L_STEN, X_IN, X_OUT, X_SPLIT, BASE, LEVELS, DEFAULT_LEVELS = (
    mesh_.D, mesh_.R, mesh_.S0, mesh_.L_STEN, mesh_.X_IN, mesh_.X_OUT, mesh_.X_SPLIT,
    mesh_.BASE, mesh_.LEVELS, mesh_.DEFAULT_LEVELS)
growth, assembly, meshes = mesh_.growth, mesh_.assembly, mesh_.meshes
U_MEAN, RE, NU, DNS_U, R_PROBE, CHUNK, STEADY_TOL = (qty.U_MEAN, qty.RE, qty.NU, qty.DNS_U,
                                                     qty.R_PROBE, qty.CHUNK, qty.STEADY_TOL)
REFERENCE_URL = qty.REFERENCE_URL
radius, read_reference, reference_reattachment, compare, last_rise, crossings = (
    qty.radius, qty.read_reference, qty.reference_reattachment, qty.compare, qty.last_rise,
    qty.crossings)
U0, CONTROL, SCHEMES, SOLUTION = foam_.U0, foam_.CONTROL, foam_.SCHEMES, foam_.SOLUTION
write_case, parabolic_inlet, residuals = foam_.write_case, foam_.parabolic_inlet, foam_.residuals
PROBLEM = qty.PROBLEM

# --- the driver interface (validation/tools/driver.py, task 0213) ------------------

CASE = "stenosis"
LEVEL_ARGS = {n: {"level": n, "k": k} for n, k in LEVELS.items()}
#: ``python3 -m validation run stenosis --level L`` reproduces the stored
#: level when these are within these tolerances, relative to the stored
#: value (stored at full precision on v2406: today's k2 is within 1.5e-6, on
#: the probe's reattachment)
REPRODUCE = {"u_peak": 1e-5, "x_reattachment": 1e-5, "x_reattachment_probe": 1e-5}
MSH = mesh_.MSH
_SAMPLES = tuple(f"samples/{n}.csv" for n in PROBLEM["samples"])
FILES = {
    "mesh": ((), (MSH, "mesh.json")),
    "setup": ((MSH, "mesh.json"), ("case/", "setup.json")),
    "run": (("case/",), ("run.json",)),
    "extract": (("case/", "setup.json", "run.json"), (*_SAMPLES, "solver.json")),
    "evaluate": ((*_SAMPLES, "solver.json", "mesh.json"), ("level.json",)),
    "plot": (("level.json",), ("plots/centreline.png",)),
}
OPTIONAL = {"evaluate": (qty.REFERENCE,)}
_OF = st.code(HERE / "openfoam.py", ROOT / "hexmesh/study/openfoam.py",
              ROOT / "validation/tools/march.py", HERE / "problem.json",
              ROOT / "validation/poiseuille/openfoam.py")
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
    foam_.setup(lv.dir, PROBLEM, lv.args["k"], house.remove)


def run(lv) -> None:
    def measure(probe, time):
        return qty.state(probe, time, st.read_samples)
    problem = PROBLEM
    if lv.args.get("max_time") is not None:      # --end-time: a shorter march (the quick check)
        stop = {**PROBLEM["time"]["stop"], "max_time": lv.args["max_time"]}
        problem = {**PROBLEM, "time": {**PROBLEM["time"], "stop": stop}}
    foam_.run(lv.dir, problem, lv.n_proc, st.write_samples, measure, qty.change, house.tidy,
              march_.march)


def extract(lv) -> None:
    foam_.extract(lv.dir, PROBLEM, st.write_samples)


def evaluate(lv) -> None:
    if lv.args["level"] in VOLUNTEER_LEVELS:         # the gates need the DNS (task 0197)
        try:
            qty.download(lv.dir / qty.REFERENCE)
        except OSError as e:
            raise SystemExit(f"the DNS file ({REFERENCE_URL}) couldn't be downloaded ({e}); "
                             f"save it as {lv.dir / qty.REFERENCE} and collect again") from None
    qty.evaluate(lv.dir, lv.args["level"], lv.args["k"], st.read_samples)


def plot(lv) -> None:
    qty.plot(lv.dir, st.read_samples)


# --- the volunteer hooks (decision 0044; task 0197) ---------------------------------

#: the levels the card offers: the series k2-k4 is oscillatory, so k5 (and
#: k6) test whether it turns monotone
VOLUNTEER_LEVELS = ("k5", "k6")


def check_level(level: str) -> None:
    """Raise ``ValueError`` unless *level* is one the volunteer tool can
    run (no gmsh, no OpenFOAM)."""
    if level not in VOLUNTEER_LEVELS:
        raise ValueError(f"stenosis has no volunteer level {level!r} "
                         f"(levels: {', '.join(VOLUNTEER_LEVELS)})")


def solve_s(level: str, d: Path) -> float | None:
    """The run's solver time: its chunks' (``run.json``), as the stored
    levels' ``exec_time``."""
    check_level(level)
    rec = Path(d) / "run.json"
    if not rec.exists():
        return None
    got = json.loads(rec.read_text(encoding="utf-8"))
    return got.get("exec_time") if isinstance(got, dict) else None


def recompute(values: dict) -> dict:
    """What a level's stored numbers must equal, from its own series (the
    centreline, the probe line, the wall shear) and the database's
    reattachment as ``results.json`` stores it (``check`` compares them)."""
    xs, uc = np.array(values["centreline"], float).T
    px, pu = np.array(values["probe"], float).T
    tx, tw = np.array(values["wall_shear"], float).T
    peak = int(np.argmax(uc))
    sep, att = crossings(tx, tw)
    stations = np.arange(1.0, 16.0)
    out = {"cells": assembly(values["factor"]).cell_count(),
           "u_peak": float(uc[peak]), "x_peak": float(xs[peak]),
           "x_separation": sep, "x_reattachment": att,
           "x_reattachment_probe": last_rise(px, pu),
           "x_reattachment_stations": last_rise(stations, np.interp(stations, px, pu)),
           "mass_err": abs(values["q_out"] - values["q_in"]) / values["q_in"]}
    data = json.loads((HERE / "results.json").read_text(encoding="utf-8"))
    ref = data["extra"].get("reference", {}).get("reattachment")
    if ref is not None:
        for key in ("x_reattachment", "x_reattachment_probe"):
            out[key + "_err"] = None if out[key] is None else (out[key] - ref) / ref
    return out


def table(rows: list[dict]) -> str:
    lines = ["| Level | Cells | Mesh OK | min SJ | max non-orth. (°) | max skewness "
             "| steady from t | wall time (s) | mass balance | u_peak / U | x_sep / D "
             "| x_reatt / D: τ_w = 0 | u(0.48 D) = 0 | at 1 D stations "
             "| max centreline err. (of DNS peak) |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        f = (lambda v: "—" if v is None else f"{v:.3f}")
        cmp = r.get("compare")
        centre = ("—" if not cmp else
                  f"{cmp['max_centre_err']:.2%} at x = {cmp['max_centre_err_x']:g}")
        steady = (f"{r['time_to_steady']:g}" if r["steady"]
                  else f"not steady by {r['end_time']:g}")
        lines.append(
            f"| {r['level']} | {r['cells']} | {r['mesh_ok']} | {r['min_scaled_jacobian']:.3f} "
            f"| {r['max_non_orthogonality']:.1f} | {r['max_skewness']:.3f} "
            f"| {steady} | {r['exec_time']:.0f} "
            f"| {r['mass_err']:.1e} | {r['u_peak']:.4f} | {f(r['x_separation'])} "
            f"| {f(r['x_reattachment'])} | {f(r['x_reattachment_probe'])} "
            f"| {f(r['x_reattachment_stations'])} | {centre} |")
    return "\n".join(lines)


def extrapolate(rows: list[dict], ref: dict | None) -> dict:
    """Richardson over three levels: each scalar, and the centreline at
    every database station (the extrapolated value where the series is
    converging, else the finest level's)."""
    ks = [r["factor"] for r in rows]
    r21, r32 = ks[2] / ks[1], ks[1] / ks[0]
    rich = {"ratios": [r21, r32]}
    for key in ("u_peak", "x_separation", "x_reattachment", "x_reattachment_probe"):
        try:
            rich[key] = conv.richardson(*(r[key] for r in rows), r21, r32)
        except TypeError as e:                      # a level without the value
            rich[key] = {"error": str(e)}
    if ref:
        zs = rows[-1]["compare"]["stations"]
        vals = np.array([r["compare"]["centre"] for r in rows])
        best, used = [], 0
        for i in range(len(zs)):
            e = conv.richardson(*vals[:, i], r21, r32)
            ok = e["status"] == "converging"
            best.append(e["extrapolated"] if ok else float(vals[2, i]))
            used += ok
        dns = np.array(rows[-1]["compare"]["dns_centre"])
        peak = rows[-1]["compare"]["dns_peak"]
        err = (np.array(best) - dns) / peak
        i = int(np.argmax(np.abs(err)))
        rich["centreline"] = {"stations": zs, "best": best, "extrapolated_stations": used,
                              "max_err": float(abs(err[i])), "max_err_x": float(zs[i])}
    return rich


def main(argv=None) -> dict:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--levels", nargs="+", default=DEFAULT_LEVELS, choices=list(LEVELS),
                    help='meshes to run: coarse, k2, k3, k4, where k multiplies the cells along each direction (default: %(default)s)')
    ap.add_argument("--reference", type=Path,
                    help="the database's Re = 500 vel.dat (default: download it)")
    ap.add_argument("--no-reference", action="store_true", help="skip the comparison")
    ap.add_argument("--work", type=Path, default=HERE / "work",
                    help="folder for each level's directory (default: validation/stenosis/work/, not committed); a level's directory is deleted once its results are stored, unless --keep-work")
    ap.add_argument("--np", type=int, default=1, dest="n_proc",
                    help="MPI processes for pimpleFoam (levels other than coarse)")
    ap.add_argument("--end-time", type=float, default=None,
                    help="stop the march at this time, steady or not "
                         "(default: problem.json's max_time)")
    stored.add_arguments(ap, HERE)
    stored.add_openfoam_argument(ap, V2406)
    args = ap.parse_args(argv)
    from hexmesh.study.openfoam import set_runner
    set_runner(args.openfoam)
    # the DNS file, where evaluate looks for it: the work directory's reference/
    local = (args.work / "level" / qty.REFERENCE).resolve()
    if args.no_reference:
        ref = None
    else:
        if args.reference is not None and args.reference.resolve() != local:
            local.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(args.reference, local)
        ref = read_reference(qty.download(local))
    store = stored.Store(args.json, "stenosis")
    if ref:
        store.put_extra("reference", {
            "reattachment": reference_reattachment(ref),
            "centre": {str(z): v["centre"] for z, v in sorted(ref.items())}})
    rows = []
    if args.end_time is not None:                # enters the stamps: a different run
        for name in args.levels:
            LEVEL_ARGS[name]["max_time"] = args.end_time
    for name in args.levels:
        r = drv_.run_level(_self(), store, name, args.work, args.keep_work,
                           n_proc=1 if name == "coarse" else args.n_proc)
        print(json.dumps({k: v for k, v in r.items()
                          if k not in ("centreline", "wall_shear", "probe", "compare",
                                       "residual_history")}), flush=True)
        rows.append(r)
    if ref:
        print(f"\nDNS: peak centreline u/U = {max(v['centre'] for v in ref.values()):.4f}, "
              f"reattachment x/D = {reference_reattachment(ref):.3f}\n")
    print(table(rows))
    rich = extrapolate(rows, ref) if len(rows) == 3 else {}
    if rich:
        print("\n" + json.dumps(rich, indent=1))
    return {"levels": rows, "richardson": rich}


#: reattachment within 5 % of the database's, the centreline within 2 %
#: of the DNS peak (decision 0012 as revised in task 0032)
REATTACHMENT_TOL, CENTRELINE_TOL = 0.05, 0.02


def series_levels(data: dict) -> list[str]:
    """The three finest stored levels of k2 … k6 (task 0197: a volunteer's
    k5 makes the series k3-k5, and k6 k4-k6), coarsest first."""
    have = {lv["name"] for lv in data["levels"]}
    return [n for n in LEVELS if n != "coarse" and n in have][-3:]


def recheck(data: dict) -> list[dict]:
    """Every Richardson row and gate from ``results.json`` (task 0093):
    both reattachment measures at the finest level within 5 % of the
    database's, and the centreline (extrapolated where converging, else
    the finest level) within 2 % of the DNS peak.  Over the three finest
    stored levels (:func:`series_levels`)."""
    rows = [stored.series(data, name=n)[0] for n in series_levels(data)]
    rich = extrapolate(rows, data["extra"].get("reference"))
    out = [stored.row(key, rich=rich[key]) for key in
           ("u_peak", "x_separation", "x_reattachment", "x_reattachment_probe")]
    fine = rows[-1]
    for key, what in (("x_reattachment_probe", "u(0.48 D) = 0"), ("x_reattachment", "τ_w = 0")):
        err = fine[f"{key}_err"]
        out.append(stored.row(f"reattachment, {what} ({fine['name']})",
                              gate=f"within {REATTACHMENT_TOL:.0%} of the database's",
                              ok=err is not None and abs(err) <= REATTACHMENT_TOL,
                              value=f"{fine[key]:.3f} D, {err:+.2%}"))
    c = rich["centreline"]
    out.append(stored.row("centreline, x/D = −2 … 15",
                          gate=f"within {CENTRELINE_TOL:.0%} of the DNS peak",
                          ok=c["max_err"] <= CENTRELINE_TOL,
                          value=f"{c['max_err']:.2%} at {c['max_err_x']:g} D "
                                f"({c['extrapolated_stations']} of {len(c['stations'])} "
                                "stations extrapolated)"))
    return out

if __name__ == "__main__":
    main()
