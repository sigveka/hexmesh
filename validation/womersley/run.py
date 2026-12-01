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
Womersley flow: pulsatile laminar flow in a straight pipe, against the
exact solution (decision 0012, docs/tasks/0067).

The first time-dependent case.  It checks the transient solver path and
the time-varying, spatially varying inlet that the pulsatile stenosis
(task 0068) needs.  Run as stages (task 0213, on 0198's):

========  ======================  =============================================
stage     code                    writes
========  ======================  =============================================
mesh      ``mesh.py``             ``mesh/pipe.msh``, ``mesh.json``
setup     ``openfoam.py``         ``case/`` (the inlet's boundaryData), ``setup.json``
run       ``openfoam.py``         ``run.json`` (the march, period by period)
extract   ``openfoam.py``         ``samples/plane*.csv`` (the last period), ``solver.json``
evaluate  ``quantities.py``       ``level.json``
plot      ``quantities.py``       ``plots/centreline.png``
========  ======================  =============================================

Levels k1, k2, k4 (every density parameter doubled per level), and
``<level>-dt2``: the level with Δt halved, warm-started from its periodic
state (its base level's directory, which must be there).  Usage::

    python3 validation/womersley/run.py [--levels k1 k2 k4] [--dt-halved]
                                        [--np N] [--work DIR] [--json FILE]
                                        [--keep-work]

or one level: ``python3 -m validation run womersley --level k1``.
Prints one JSON object per level, and the convergence tables.  Results go
to ``results.json`` here (task 0093): levels already in it are reused,
and each level's directory is deleted once its results are stored.

OpenFOAM v2406 in Docker (decision 0012's toolchain), unless ``--openfoam``
says otherwise.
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

from hexmesh.study.openfoam import V2406, set_runner          # noqa: E402


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


conv = _load("convergence", ROOT / "validation/tools/convergence.py")    # richardson() (0089)
stored = _load("stored", ROOT / "validation/tools/results.py")          # results.json (0093)
house = _load("housekeeping", ROOT / "validation/tools/housekeeping.py")  # clean-up (0208)
st = _load("stages", ROOT / "validation/tools/stages.py")
drv_ = _load("driver", ROOT / "validation/tools/driver.py")             # the interface (0213)
march_ = _load("march", ROOT / "validation/tools/march.py")   # the chunked run (0213)
mesh_ = _load("womersley_mesh", HERE / "mesh.py")
foam_ = _load("womersley_openfoam", HERE / "openfoam.py")
qty = _load("womersley_quantities", HERE / "quantities.py")

# the names the pulsatile stenosis and the tests use
D, R, LENGTH, X_A, X_M, X_B, BASE, LEVELS = (mesh_.D, mesh_.R, mesh_.LENGTH, mesh_.X_A,
                                             mesh_.X_M, mesh_.X_B, mesh_.BASE, mesh_.LEVELS)
assembly, meshes = mesh_.assembly, mesh_.meshes
U_C, RE, NU, ALPHA, OMEGA, PERIOD, A = (qty.U_C, qty.RE, qty.NU, qty.ALPHA, qty.OMEGA,
                                        qty.PERIOD, qty.A)
PLANES, PHASES, T0, SAMPLES = qty.PLANES, qty.PHASES, qty.T0, qty.SAMPLES
MAX_PERIODS, PERIODIC_TOL, DPDX_AMPLITUDE = qty.MAX_PERIODS, qty.PERIODIC_TOL, qty.DPDX_AMPLITUDE
exact_u, exact_dpdx, fit_dpdx, phase_rows = (qty.exact_u, qty.exact_dpdx, qty.fit_dpdx,
                                             qty.phase_rows)
CONTROL, SCHEMES, SOLUTION, ZONE, U0, P0 = (foam_.CONTROL, foam_.SCHEMES, foam_.SOLUTION,
                                            foam_.ZONE, foam_.U0, foam_.P0)
_header, _vectors, time_name = foam_._header, foam_._vectors, foam_.time_name
PROBLEM = qty.PROBLEM
assert tuple(qty.BASE["n_layers"]) == tuple(BASE["n_layers"]), "quantities.py's BASE is mesh.py's"

# --- the driver interface (validation/tools/driver.py, task 0213) ------------------

CASE = "womersley"
LEVEL_ARGS = {**{n: {"level": n, "factor": f, "dt_factor": 1.0} for n, f in LEVELS.items()},
              **{f"{n}-dt2": {"level": f"{n}-dt2", "base": n, "factor": f, "dt_factor": 2.0}
                 for n, f in LEVELS.items()}}
#: ``python3 -m validation run womersley --level L`` reproduces the stored
#: level when these are within these tolerances, relative to the stored
#: value.  The stored levels are rounded from RESULTS.md (the amplitude to
#: 6 digits, the profile error to 3): today's k1 is within 1.0e-6 and 1.7e-5
REPRODUCE = {"dpdx_amplitude": 1e-5, "profile_max_all": 1e-3}
MSH = mesh_.MSH
_SAMPLES = tuple(f"samples/{n}.csv" for n in PROBLEM["samples"])
FILES = {
    "mesh": ((), (MSH, "mesh.json")),
    "setup": ((MSH, "mesh.json"), ("case/", "setup.json")),
    "run": (("case/", "setup.json"), ("run.json",)),
    "extract": (("case/", "setup.json", "run.json"), (*_SAMPLES, "solver.json")),
    "evaluate": ((*_SAMPLES, "solver.json", "mesh.json"), ("level.json",)),
    "plot": (_SAMPLES, ("plots/centreline.png",)),
}
OPTIONAL: dict[str, tuple[str, ...]] = {}
_OF = st.code(HERE / "openfoam.py", ROOT / "hexmesh/study/openfoam.py",
              ROOT / "validation/tools/march.py", HERE / "problem.json")
_QTY = st.code(HERE / "quantities.py", HERE / "problem.json")
SOURCES = {"mesh": st.code(HERE / "mesh.py", ROOT / "hexmesh"), "setup": (*_OF, *_QTY),
           "run": (*_OF, *_QTY), "extract": _OF, "evaluate": _QTY, "plot": _QTY}


def _self():
    """This driver as the interface's functions take it."""
    import types
    return types.SimpleNamespace(**globals())


def timing(args: dict) -> dict:
    """The level's march: start, period, steps per period, Δt (dt_factor
    2: Δt halved), and the base level a warm start comes from."""
    steps = int(round(BASE["steps"] * args["factor"] * args["dt_factor"]))
    return {"t0": T0, "period": PERIOD, "steps": steps, "dt": PERIOD / steps,
            "base": args.get("base")}


def mesh(lv) -> None:
    mesh_.mesh(lv.dir, lv.args["factor"])


def setup(lv) -> None:
    foam_.setup(lv.dir, PROBLEM, timing(lv.args), qty.exact_u, house.remove)


def run(lv) -> None:
    def judge(probe, period_start):
        return qty.phase_values(probe, period_start, st.read_samples)
    foam_.run(lv.dir, PROBLEM, timing(lv.args), lv.n_proc, qty.exact_u, st.write_samples,
              judge, qty.change, house.tidy, march_.march)


def extract(lv) -> None:
    foam_.extract(lv.dir, PROBLEM, timing(lv.args), st.write_samples)


def evaluate(lv) -> None:
    qty.evaluate(lv.dir, lv.args, st.read_samples)


def plot(lv) -> None:
    qty.plot(lv.dir, st.read_samples)


def richardson(f1, f2, f3, r=2.0) -> dict:
    """Coarse → fine values f1, f2, f3, by the shared function (task 0089);
    the GCI is absolute for a quantity whose exact value is 0 (|f3| ≤ 0.01)."""
    return conv.richardson(f1, f2, f3, r, scale=None if abs(f3) > 1e-2 else 1.0)


def summarise(rows: list[dict]) -> dict:
    space = [r for r in rows if r["dt_factor"] == 1]
    space.sort(key=lambda r: r["factor"])
    out = {}
    if len(space) == 3:
        # The centreline value is sampled at the four faces nearest the
        # axis, which move with the level, so extrapolate its signed error
        # against the exact profile at the same points (exact limit 0), in
        # units of u_c.  The pressure-gradient amplitude is one quantity.
        errs = [(r["u_axis_peak"] - r["u_axis_peak_exact"]) / U_C for r in space]
        rich = richardson(*errs)
        out["u_axis_peak_err"] = {"values": errs, "exact": 0.0, **rich,
                                  "extrapolated_err": rich["extrapolated"]}
        vals = [r["dpdx_amplitude"] for r in space]
        rich = richardson(*vals)
        if rich["extrapolated"] is not None:
            rich["extrapolated_err"] = (rich["extrapolated"] - DPDX_AMPLITUDE) / DPDX_AMPLITUDE
        out["dpdx_amplitude"] = {"values": vals, "exact": DPDX_AMPLITUDE, **rich}
        errs = [r["profile_max_all"] for r in space]
        out["profile_max_all"] = {"values": errs, "orders": [math.log2(a / b) for a, b
                                                             in zip(errs, errs[1:])]}
    for h in (r for r in rows if r["dt_factor"] != 1):
        fine = next((r for r in space if r["level"] == h["level"]), None)
        if fine is None:
            continue
        out[f"time_step_{h['level']}"] = {
            "u_axis_peak_change": abs(h["u_axis_peak"] - fine["u_axis_peak"]) / U_C,
            "space_error_fine": abs(fine["u_axis_peak"] - fine["u_axis_peak_exact"]) / U_C,
            "dpdx_amplitude_change": abs(h["dpdx_amplitude"] - fine["dpdx_amplitude"]) / DPDX_AMPLITUDE,
            "dpdx_amplitude_space_error": abs(fine["dpdx_amplitude_err"]),
        }
        # second order in time: the error at Δt is 4/3 of the change on halving
        out[f"time_step_{h['level']}"]["note"] = "time error at the level's Δt ≈ 4/3 × change"
    return out


def level_name(level: str, dt_factor: float = 1.0) -> str:
    """The level's name in results.json, like its case directory."""
    return level if dt_factor == 1 else f"{level}-dt{dt_factor:g}"


def main(argv=None) -> dict:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--levels", nargs="+", default=list(LEVELS), choices=list(LEVELS),
                    help='meshes to run: k1, k2, k4, where k multiplies the cells along each direction (default: all)')
    ap.add_argument("--dt-halved", nargs="?", const="last", metavar="LEVEL",
                    help="also run LEVEL (default: the finest given) with Δt halved, "
                         "warm-started from its periodic state")
    ap.add_argument("--np", type=int, default=1, help="MPI processes (levels k2 and up)")
    ap.add_argument("--work", type=Path, default=HERE / "work",
                    help="folder for each level's directory (default: validation/womersley/work/, not committed); a level's directory is deleted once its results are stored, unless --keep-work")
    stored.add_arguments(ap, HERE)
    stored.add_openfoam_argument(ap, V2406)
    args = ap.parse_args(argv)
    set_runner(args.openfoam)
    # levels already in results.json (same level and time step) are reused,
    # so a stopped series resumes; the file is rewritten after every level
    store = stored.Store(args.json, "womersley")
    halved = args.levels[-1] if args.dt_halved == "last" else args.dt_halved
    rows = []
    for name in args.levels:
        n = args.np if LEVELS[name] > 1 else 1
        # the Δt-halved run warm-starts from this level's case: keep it until then
        keep = args.keep_work or (name == halved and level_name(halved, 2.0)
                                  not in {lv["name"] for lv in store.levels()
                                          if lv["precision"] == stored.FULL})
        rows.append(drv_.run_level(_self(), store, name, args.work, keep, n_proc=n))
        print(json.dumps({k: v for k, v in rows[-1].items() if k != "phases"}), flush=True)
    if halved:
        rows.append(drv_.run_level(_self(), store, level_name(halved, 2.0), args.work,
                                   args.keep_work, n_proc=args.np))
        print(json.dumps({k: v for k, v in rows[-1].items() if k != "phases"}), flush=True)
        if not args.keep_work:
            stored.remove_work(args.work / halved)
    summary = summarise(rows)
    print(json.dumps(summary, indent=1), flush=True)
    return summary


def _centre_err(r: dict) -> float:
    """Signed centreline error at peak flow, in u_c (stored as such where
    the level is rounded from RESULTS.md)."""
    if "u_axis_peak_err" in r:
        return r["u_axis_peak_err"]
    return (r["u_axis_peak"] - r["u_axis_peak_exact"]) / U_C


def recheck(data: dict) -> list[dict]:
    """Every Richardson row and gate from ``results.json`` (task 0093):
    max profile error ≤ 1 % of u_c at every phase (finest level), the
    centreline error and pressure-gradient amplitude extrapolated within
    0.3 %, amplitude within 1 % and phase within 2° (finest), the
    time-step split, and periodicity."""
    space = sorted((r for r in data["levels"] if r["dt_factor"] == 1), key=lambda r: r["factor"])
    fine = space[-1]
    out = [stored.row("max profile error, every phase (finest)", gate="≤ 1 % of u_c",
                      ok=fine["profile_max_all"] <= 1e-2, value=f"{fine['profile_max_all']:.2%}")]
    rich = richardson(*(_centre_err(r) for r in space))
    ok, why = conv.gate_extrapolated(rich, 0.0, 3e-3, relative=False)
    out.append(stored.row("centreline error at peak (u_c), extrapolated", rich=rich,
                          gate="within 0.3 %", ok=ok,
                          value="" if rich["extrapolated"] is None else f"{rich['extrapolated']:+.1e}",
                          note=why))
    rich = richardson(*(r["dpdx_amplitude"] for r in space))
    ok, why = conv.gate_extrapolated(rich, DPDX_AMPLITUDE, 3e-3)
    out.append(stored.row("pressure-gradient amplitude, extrapolated", rich=rich,
                          gate="within 0.3 %", ok=ok,
                          value="" if rich["extrapolated"] is None else
                          f"{(rich['extrapolated'] - DPDX_AMPLITUDE) / DPDX_AMPLITUDE:+.3%}",
                          note=why))
    out.append(stored.row("pressure-gradient amplitude (finest)", gate="within 1 %",
                          ok=abs(fine["dpdx_amplitude_err"]) <= 1e-2,
                          value=f"{fine['dpdx_amplitude_err']:+.3%}"))
    out.append(stored.row("pressure-gradient phase (finest)", gate="within 2°",
                          ok=abs(fine["dpdx_phase_deg"]) <= 2,
                          value=f"{fine['dpdx_phase_deg']:.3f}°"))
    for h in (r for r in data["levels"] if r["dt_factor"] != 1):
        base = next(r for r in space if r["level"] == h["level"])
        change = (h["u_axis_peak_change"] if "u_axis_peak_change" in h
                  else abs(_centre_err(h) - _centre_err(base)))
        space_err = abs(_centre_err(base))
        out.append(stored.row(f"time step ({h['level']}): centreline", gate="time error < space error",
                              ok=4 / 3 * change < space_err,
                              value=f"{4 / 3 * change:.1e} vs {space_err:.2e}"))
        change = (h["dpdx_amplitude_change"] if "dpdx_amplitude_change" in h
                  else abs(h["dpdx_amplitude"] - base["dpdx_amplitude"]) / DPDX_AMPLITUDE)
        space_err = abs(base["dpdx_amplitude_err"])
        out.append(stored.row(f"time step ({h['level']}): amplitude", gate="time error < space error",
                              ok=4 / 3 * change < space_err,
                              value=f"{4 / 3 * change:.2e} vs {space_err:.2e}"))
    worst = max(r["periodic_change"] for r in data["levels"])
    out.append(stored.row("periodicity", gate="change < 0.1 % between periods",
                          ok=worst < PERIODIC_TOL,
                          value=f"≤ {worst:.1e}; periods "
                                + ", ".join(str(r["periods"]) for r in data["levels"])))
    return out


if __name__ == "__main__":
    main()
