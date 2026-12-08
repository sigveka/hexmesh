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
Pulsatile flow through the smooth cosine constriction (decision 0012,
docs/tasks/0068), against the DNS of Varghese, Frankel & Fischer (2007),
Part 2 [varghese_and_frankel_etal_2007b], Purdue database.

The steady stenosis's mesh (task 0032) and the Womersley inlet (task
0067).  Run as stages (task 0213, on 0198's):

========  ======================  =============================================
stage     code                    writes
========  ======================  =============================================
mesh      ``mesh.py``             ``mesh/stenosis.msh``, ``mesh.json``
setup     ``openfoam.py``         ``case/`` (the sets function object), ``setup.json``
run       ``openfoam.py``         ``run.json`` (the march, period by period)
extract   ``openfoam.py``         ``samples/*.csv`` (the last period), ``solver.json``
evaluate  ``quantities.py``       ``level.json``
plot      ``quantities.py``       ``plots/centreline.png``
========  ======================  =============================================

Inlet: α = 7.5, A = 0.667, Re = 600 on the mean centreline velocity
(u_c = D = 1, ν = 1/600; bulk Re 300).  The database's velocities are in
u_c units already (its u_i = 0.5 is the mean bulk velocity, u_c / 2).

Phases: the paper gives t/T ≈ 0.09 + k/6 for the database's six files,
read from its fig. 1.  Each file's flow rate (conserved along the pipe)
fixes its phase on the inlet waveform more precisely; the run writes at
both (``problem.json``'s phases, which ``main`` checks against the
files), and the comparison uses the flow-rate phases (task 0068, *Agent
notes*).  Levels coarse, k2, k3, k4, and ``<level>-co0.25``: the level at
Co 0.25, warm-started from its periodic state (its base level's
directory, which must be there).  Usage::

    python3 validation/stenosis_pulsatile/run.py [--levels coarse k2 k3] [--np N]
        [--dt-halved [LEVEL]] [--periods-max N] [--work DIR] [--json FILE]
        [--keep-work] [--reference DIR] [--openfoam native|docker:IMAGE]

or one level: ``python3 -m validation run stenosis_pulsatile --level coarse``
(the DNS comparison when the files are in the work directory's
``reference/``).

Results go to ``results.json`` here (task 0093): levels already in it are
reused, and each level's directory is deleted once its results are
stored (the downloaded reference stays in the work directory).

The reference files carry no licence: without ``--reference`` they are
downloaded into the work directory (git-ignored) once.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from hexmesh.study.openfoam import V2406, set_runner          # noqa: E402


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
mesh_ = _load("stenosis_pulsatile_mesh", HERE / "mesh.py")
foam_ = _load("stenosis_pulsatile_openfoam", HERE / "openfoam.py")
qty = _load("stenosis_pulsatile_quantities", HERE / "quantities.py")

LEVELS, DEFAULT_LEVELS, meshes = mesh_.LEVELS, mesh_.DEFAULT_LEVELS, mesh_.meshes
D, R, L_STEN, U_C, NU, PERIOD = qty.D, qty.R, qty.L_STEN, qty.U_C, qty.NU, qty.PERIOD
NOMINAL, STATIONS, R_PROBE, MAX_CO = qty.NOMINAL, qty.STATIONS, qty.R_PROBE, qty.MAX_CO
INLET_SAMPLES, PERIODIC_TOL, MAX_PERIODS = qty.INLET_SAMPLES, qty.PERIODIC_TOL, qty.MAX_PERIODS
read_reference, reference_phases, flow_rate = (qty.read_reference, qty.reference_phases,
                                               qty.flow_rate)
features, compare, change = qty.features, qty.compare, qty.change
CONTROL, LINE, U0, sets_text = foam_.CONTROL, foam_.LINE, foam_.U0, foam_.sets_text
PROBLEM = qty.PROBLEM

# --- the driver interface (validation/tools/driver.py, task 0213) ------------------

CASE = "stenosis_pulsatile"
#: the level at a smaller Courant number: Co halved
SMALL_CO = MAX_CO / 2
LEVEL_ARGS = {**{n: {"level": n, "k": k, "max_co": MAX_CO} for n, k in LEVELS.items()},
              **{f"{n}-co{SMALL_CO:g}": {"level": f"{n}-co{SMALL_CO:g}", "base": n, "k": k,
                                         "max_co": SMALL_CO} for n, k in LEVELS.items()}}
#: task 0197: k4 starts from k2's periodic state, mapped onto its mesh: k2
#: is periodic in about 2.4 h at 4 cores, and saves k4 (about 20 h a
#: period) its first period from rest; k3 would cost 20 h of its own
MAP_FROM = {"k4": "k2"}
for _n, _src in MAP_FROM.items():
    LEVEL_ARGS[_n]["map_from"] = _src
#: ``python3 -m validation run stenosis_pulsatile --level L`` reproduces the
#: stored level when these are within these tolerances, relative to the
#: stored value.  The stored levels are rounded from RESULTS.md
REPRODUCE: dict[str, float] = {}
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
OPTIONAL = {"evaluate": qty.REFERENCES}
_OF = st.code(HERE / "openfoam.py", ROOT / "hexmesh/study/openfoam.py",
              ROOT / "validation/tools/march.py", HERE / "problem.json",
              ROOT / "validation/womersley/openfoam.py", ROOT / "validation/stenosis/quantities.py",
              ROOT / "validation/stenosis/problem.json")
_QTY = st.code(HERE / "quantities.py", HERE / "problem.json",
               ROOT / "validation/womersley/quantities.py", ROOT / "validation/womersley/problem.json",
               ROOT / "validation/stenosis/quantities.py", ROOT / "validation/stenosis/problem.json")
SOURCES = {"mesh": st.code(HERE / "mesh.py", ROOT / "validation/stenosis/mesh.py",
                           ROOT / "hexmesh"),
           "setup": _OF, "run": (*_OF, *_QTY), "extract": _OF, "evaluate": _QTY, "plot": _QTY}


def _self():
    """This driver as the interface's functions take it."""
    import types
    return types.SimpleNamespace(**globals())


def timing(args: dict) -> dict:
    """The level's march: the period, the first time step, the Courant
    number, the base level a warm start comes from, and a cap on the
    periods (``max_periods``, if the level's arguments set one)."""
    return {"period": PERIOD, "dt": PERIOD / INLET_SAMPLES / 20, "co": args["max_co"],
            "base": args.get("base"), "max_periods": args.get("max_periods")}


def mesh(lv) -> None:
    mesh_.mesh(lv.dir, lv.args["k"])


def setup(lv) -> None:
    foam_.setup(lv.dir, PROBLEM, timing(lv.args), house.remove)


def run(lv) -> None:
    """The march; a level with ``map_from`` first runs that level in
    ``source/`` to its periodic state and maps it on (``start.json``), then
    deletes it.  Each part resumes where it stopped."""
    def judge(probe):
        return qty.rows(probe, st.read_samples)
    src_name = lv.args.get("map_from")
    if src_name and not (lv.dir / "start.json").exists():
        src = st.Level(CASE, src_name, lv.dir / "source", LEVEL_ARGS[src_name], lv.n_proc)
        if not (src.dir / "setup.json").exists():
            mesh(src)
            setup(src)
        run(src)
        start = foam_.map_start(lv.dir, src.dir / foam_.CASE, PERIOD)
        rec = json.loads((src.dir / "run.json").read_text(encoding="utf-8"))
        start["mapped_from"] = {"level": src_name, **{k: rec[k] for k in (
            "periods", "periodic_change", "exec_time", "time_steps")}}
        (lv.dir / "start.json").write_text(json.dumps(start, indent=1), encoding="utf-8",
                                           newline="\n")
        house.tidy(src.dir)
    foam_.run(lv.dir, PROBLEM, timing(lv.args), lv.n_proc, qty.wom.exact_u, st.write_samples,
              judge, qty.change, house.tidy, march_.march)


def extract(lv) -> None:
    foam_.extract(lv.dir, PROBLEM, st.write_samples)


def evaluate(lv) -> None:
    if lv.args["level"] in VOLUNTEER_LEVELS:         # the gates need the DNS (task 0197)
        try:
            qty.download((lv.dir / qty.REFERENCES[0]).parent)
        except OSError as e:
            raise SystemExit(f"the DNS files couldn't be downloaded ({e}); save vel_p1.dat … "
                             f"vel_p6.dat in {(lv.dir / qty.REFERENCES[0]).parent} and "
                             "collect again") from None
    qty.evaluate(lv.dir, lv.args, st.read_samples)


def plot(lv) -> None:
    qty.plot(lv.dir, st.read_samples)


# --- the volunteer hooks (decision 0044; task 0197) ---------------------------------

#: the level the card offers: k1-k3 give order 1.05 with k1 outside the
#: asymptotic range, so k4 makes k2-k4
VOLUNTEER_LEVELS = ("k4",)


def check_level(level: str) -> None:
    """Raise ``ValueError`` unless *level* is one the volunteer tool can
    run (no gmsh, no OpenFOAM)."""
    if level not in VOLUNTEER_LEVELS:
        raise ValueError(f"stenosis_pulsatile has no volunteer level {level!r} "
                         f"(levels: {', '.join(VOLUNTEER_LEVELS)})")


def solve_s(level: str, d: Path) -> float | None:
    """The run's solver time: its periods', plus the mapped start's source
    level's (``start.json``; its directory is deleted)."""
    check_level(level)
    own = d / "run.json"
    if not own.exists():
        return None
    total = json.loads(own.read_text(encoding="utf-8"))["exec_time"]
    start = d / "start.json"
    if start.exists():
        total += json.loads(start.read_text(encoding="utf-8")).get(
            "mapped_from", {}).get("exec_time", 0.0)
    return total


def recompute(values: dict) -> dict:
    """What a level's stored numbers must equal, from its own (``check``
    compares them): its cells, and whether its last change makes it
    periodic."""
    return {"cells": mesh_.assembly(values["factor"]).cell_count(),
            "periodic": values["periodic_change"] < PROBLEM["time"]["stop"]["periodic_change"]}


def summarise(rows: list[dict]) -> dict:
    """Throat peak at peak flow (p2, flow-rate phase, x = 0) per level,
    and its Richardson extrapolation over three levels (ratios from k);
    the x = −2D departure from Womersley per level and phase."""
    space = sorted((r for r in rows if r["max_co"] == MAX_CO), key=lambda r: r["factor"])
    pick = lambda r, f: next(c for c in r["comparison"]
                             if c["file"] == f and c["kind"] == "flow_rate")
    out = {"throat_peak": {r["level"]: pick(r, "vel_p2.dat")["stations"]["0.0"]["centre"]
                           for r in space},
           "dns_throat_peak": pick(space[0], "vel_p2.dat")["stations"]["0.0"]["dns_centre"]
           if space else None,
           "upstream_womersley_max": {r["level"]: {c["file"]: c["stations"]["-2.0"]["womersley_max"]
                                                   for c in r["comparison"] if c["kind"] == "flow_rate"}
                                      for r in space}}
    if len(space) >= 3:
        f3, f2, f1 = (out["throat_peak"][r["level"]] for r in space[-3:])
        k3, k2, k1 = (r["factor"] for r in space[-3:])
        out["throat_peak_richardson"] = conv.richardson(f3, f2, f1, k1 / k2, k2 / k3)
    for h in (r for r in rows if r["max_co"] != MAX_CO):
        base = next((r for r in space if r["level"] == h["level"]), None)
        if base is not None:
            a = pick(base, "vel_p2.dat")["stations"]["0.0"]["centre"]
            b = pick(h, "vel_p2.dat")["stations"]["0.0"]["centre"]
            out[f"time_step_{h['level']}"] = {"throat_peak": [a, b], "change": abs(b - a),
                                             "space_change": (abs(a - out["throat_peak"][space[-1]["level"]])
                                                              if base is not space[-1] else None)}
    return out


def level_name(level: str, co: float = MAX_CO) -> str:
    """The level's name in results.json, like its case directory."""
    return level if co == MAX_CO else f"{level}-co{co:g}"


def main(argv=None) -> dict:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--levels", nargs="+", default=DEFAULT_LEVELS, choices=list(LEVELS),
                    help='meshes to run: coarse, k2, k3, k4, where k multiplies the cells along each direction (default: %(default)s)')
    ap.add_argument("--np", type=int, default=1,
                    help='MPI processes per solve (default: %(default)s)')
    ap.add_argument("--dt-halved", nargs="?", const="last", metavar="LEVEL",
                    help=f"also run LEVEL (default: the finest given) at Co {SMALL_CO:g}, "
                         "warm-started from its periodic state")
    ap.add_argument("--periods-max", type=int, default=MAX_PERIODS,
                    help='most pulse periods to run while waiting for a periodic state (default: %(default)s)')
    ap.add_argument("--work", type=Path, default=HERE / "work",
                    help="folder for each level's directory (default: validation/stenosis_pulsatile/work/, not committed); a level's directory is deleted once its results are stored, unless --keep-work")
    stored.add_arguments(ap, HERE)
    ap.add_argument("--reference", type=Path, help="folder with vel_p1…6.dat")
    stored.add_openfoam_argument(ap, V2406)
    args = ap.parse_args(argv)
    set_runner(args.openfoam)
    args.work.mkdir(parents=True, exist_ok=True)

    # the DNS files, where evaluate looks for them: the work directory's reference/
    local = (args.work / "level" / qty.REFERENCES[0]).resolve().parent
    if args.reference is not None and args.reference.resolve() != local:
        local.mkdir(parents=True, exist_ok=True)
        for i in range(1, 7):
            src = args.reference / f"vel_p{i}.dat"
            if src.exists():
                shutil.copyfile(src, local / src.name)
    refs = [read_reference(f) for f in qty.download(local)]
    phases = reference_phases(refs)
    targets = qty.targets(phases)
    if targets != PROBLEM["time"]["stop"]["phases"]:
        raise SystemExit(f"the DNS files give the phases {targets}, problem.json "
                         f"{PROBLEM['time']['stop']['phases']}")
    print(json.dumps({"phases": [(p["file"], round(p["nominal"], 4), round(p["phase"], 4))
                                 for p in phases]}), flush=True)
    store = stored.Store(args.json, "stenosis_pulsatile")
    store.put_extra("phases", phases)
    store.put_extra("targets", targets)
    if args.periods_max != MAX_PERIODS:
        for a in LEVEL_ARGS.values():
            a["max_periods"] = args.periods_max

    halved = args.levels[-1] if args.dt_halved == "last" else args.dt_halved
    full = {lv["name"] for lv in store.levels() if lv["precision"] == stored.FULL}
    rows = []
    for name in args.levels:
        # the Δt-halved run warm-starts from this level's case: keep it until then
        keep = args.keep_work or (name == halved and level_name(halved, SMALL_CO) not in full)
        rows.append(drv_.run_level(_self(), store, name, args.work, keep, n_proc=args.np))
    if halved:
        rows.append(drv_.run_level(_self(), store, level_name(halved, SMALL_CO), args.work,
                                   args.keep_work, n_proc=args.np))
        if not args.keep_work:
            stored.remove_work(args.work / halved)
    summary = summarise(rows)
    print(json.dumps(summary, indent=1), flush=True)
    return {"meta": {"phases": phases, "targets": targets}, "levels": rows, "summary": summary}


def _throat(r: dict) -> tuple[float, float]:
    """(ours, the DNS's) centreline velocity at x = 0, p2, flow-rate phase;
    stored as such where the level is rounded from RESULTS.md."""
    if "throat_peak" in r:
        return r["throat_peak"], r["dns_throat_peak"]
    c = next(c for c in r["comparison"] if c["file"] == "vel_p2.dat" and c["kind"] == "flow_rate")
    s = c["stations"]["0.0"]
    return s["centre"], s["dns_centre"]


#: gate 1 (task 0068 Q2): within 5 % of the DNS, and above 3.65 u_c
THROAT_TOL, THROAT_MIN = 0.05, 3.65


def recheck(data: dict) -> list[dict]:
    """Every Richardson row and gate from ``results.json`` (task 0093):
    the throat peak at peak flow (finest level) within 5 % of the DNS and
    above 3.65 u_c; the flow features of the paper's §3.1, as judged in
    RESULTS.md (``extra.feature_verdicts``); the three-level Richardson
    and the time-step change, reported."""
    # the three finest levels (task 0197: a volunteer's k4 makes k2-k4)
    space = sorted((r for r in data["levels"] if r["max_co"] == MAX_CO),
                   key=lambda r: r["factor"])[-3:]
    vals = [_throat(r)[0] for r in space]
    ks = [r["factor"] for r in space]
    out = [stored.row("throat peak (p2, x = 0)",
                      rich=conv.richardson(*vals, ks[2] / ks[1], ks[1] / ks[0]),
                      note=("reported: the coarse level is outside the asymptotic range"
                            if space[0]["factor"] == 1 else "reported"))]
    ours, dns = _throat(space[-1])
    err = (ours - dns) / dns
    out.append(stored.row(f"throat peak, {space[-1]['name']}",
                          gate=f"within {THROAT_TOL:.0%} of the DNS and above {THROAT_MIN} u_c",
                          ok=abs(err) <= THROAT_TOL and ours > THROAT_MIN,
                          value=f"{ours:.3f}, {err:+.1%}"))
    every = [r for r in data["levels"] if r["max_co"] == MAX_CO]
    for h in (r for r in data["levels"] if r["max_co"] != MAX_CO):
        base = next(r for r in every if r["level"] == h["level"])
        change = (h["throat_peak_change"] if "throat_peak_change" in h
                  else abs(_throat(h)[0] - _throat(base)[0]))
        out.append(stored.row(f"time step ({h['name']})",
                              value=f"throat peak change {change:.4f} u_c"))
    verdicts = data["extra"].get("feature_verdicts", [])
    out.append(stored.row("flow features of §3.1", gate="present, as in the DNS",
                          ok=bool(verdicts) and all(v["verdict"] == "present" for v in verdicts),
                          value=f"{sum(v['verdict'] == 'present' for v in verdicts)} of "
                                f"{len(verdicts)} present",
                          note="the verdicts are RESULTS.md's judgement, stored, not recomputed"))
    return out

if __name__ == "__main__":
    main()
