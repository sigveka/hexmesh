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
Laminar Hagen–Poiseuille validation (decision 0012, docs/tasks/0020), run
as stages (decision 0060, task 0198).

Steady laminar flow in a straight pipe, three refinement levels.  Each
level runs six stages in its own directory, each reading what the
stages before it wrote:

========  =====================================  ==============================
stage     code                                   writes
========  =====================================  ==============================
mesh      ``mesh.py``                            ``mesh/pipe.msh``, ``mesh.json``
setup     ``openfoam.py`` + ``problem.json``      ``case/``, ``setup.json``
run       ``openfoam.py``                        ``case/log.simpleFoam``
extract   ``openfoam.py``                        ``samples/*.csv``, ``solver.json``
evaluate  ``quantities.py``                      ``level.json``
plot      ``quantities.py``                      ``plots/profile.png``
========  =====================================  ==============================

and signed errors against two references (decision 0015): the exact
circle, and Poiseuille for the equivalent circle of the meshed
cross-section (an inscribed polygon).  Richardson extrapolation of the
three levels gives observed orders, extrapolated values and the fine-level
GCI [celik_and_ghia_etal_2008].  A checkMesh-only sweep reports how
non-orthogonality and skewness grow with ``n_arc``.  Usage::

    python3 validation/poiseuille/run.py [--levels coarse medium fine]
                                         [--work DIR] [--json FILE] [--no-trend]
                                         [--keep-work]

or one level, stage by stage: ``python3 -m validation run poiseuille
--level coarse [--stage S | --from S --to S]``.  Prints one JSON object
per level, and the convergence tables.  Results go to ``results.json``
here (task 0093): levels already in it are reused, and each level's
directory is deleted once its results are stored.
"""

from __future__ import annotations

import argparse
import datetime
import importlib.util
import json
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

import gmsh                                                    # noqa: E402

from hexmesh import Assembly, PipeSpec, Session, Straight      # noqa: E402
from hexmesh.study.openfoam import (                           # noqa: E402
    foam, openfoam_version, runner,
)


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


conv = _load("convergence", HERE.parent / "tools/convergence.py")   # Richardson, GCI (0089)
stored = _load("stored", HERE.parent / "tools/results.py")          # results.json (0093)
house = _load("housekeeping", HERE.parent / "tools/housekeeping.py")  # clean-up (0208)
st = _load("stages", HERE.parent / "tools/stages.py")               # the pipeline (0198)
mesh_ = _load("poiseuille_mesh", HERE / "mesh.py")
foam_ = _load("poiseuille_openfoam", HERE / "openfoam.py")
qty = _load("poiseuille_quantities", HERE / "quantities.py")

# The names other drivers and tools use (heated rod, rect duct, the gallery, …).
D, R, LENGTH = mesh_.D, mesh_.R, mesh_.LENGTH
X_A, X_B, X_MID = mesh_.X_A, mesh_.X_B, mesh_.X_MID
BASE, LEVELS, assembly, meshes = mesh_.BASE, mesh_.LEVELS, mesh_.assembly, mesh_.meshes
NU, U_MEAN, DP_EXACT, U_MAX_EXACT = qty.NU, qty.U_MEAN, qty.DP_EXACT, qty.U_MAX_EXACT
RE = U_MEAN * D / NU
CONTROL, SCHEMES, SOLUTION = foam_.CONTROL, foam_.SCHEMES, foam_.SOLUTION
TOPOSET, ZONE, U0, P0 = foam_.TOPOSET, foam_.ZONE, foam_.U0, foam_.P0
_header, _latest_time = foam_._header, foam_._latest_time
read_faces, read_internal, read_labels = foam_.read_faces, foam_.read_internal, foam_.read_labels
read_patch_faces, read_points = foam_.read_patch_faces, foam_.read_points
PROBLEM = qty.PROBLEM


# --- the stages ------------------------------------------------------------------

def _factor(level: st.Level) -> int:
    return level.args["factor"]


def stages(runner_spec: str | None = None) -> dict:
    """The six stages of a level (``level.args``: ``level`` and
    ``factor``).  *runner_spec*: the OpenFOAM runner, which enters the
    solver stages' stamps (default: the current one)."""
    spec = runner_spec or runner()
    problem = HERE / "problem.json"
    of_code = st.code(HERE / "openfoam.py", ROOT / "hexmesh/study/openfoam.py", problem)
    samples = tuple(f"samples/{n}.csv" for n in PROBLEM["samples"])

    def with_runner(level):
        return {**level.args, "runner": spec}
    return {s.name: s for s in (
        st.Stage("mesh", lambda lv: mesh_.mesh(lv.dir, _factor(lv)),
                 writes=(mesh_.MSH, "mesh.json"),
                 sources=st.code(HERE / "mesh.py", ROOT / "hexmesh")),
        st.Stage("setup", lambda lv: foam_.setup(lv.dir, PROBLEM, house.remove),
                 reads=(mesh_.MSH, "mesh.json"), writes=("case/", "setup.json"),
                 sources=of_code, args=with_runner),
        st.Stage("run", lambda lv: foam_.run(lv.dir, lv.n_proc, house.remove),
                 reads=("case/", "setup.json"), writes=(foam_.LOG,),
                 sources=of_code, args=with_runner),
        st.Stage("extract", lambda lv: foam_.extract(lv.dir, PROBLEM, st.write_samples),
                 reads=("case/", foam_.LOG, "setup.json"), writes=(*samples, "solver.json"),
                 sources=of_code, args=with_runner),
        st.Stage("evaluate", lambda lv: qty.evaluate(lv.dir, lv.args["level"], _factor(lv),
                                                     st.read_samples),
                 reads=(*samples, "mesh.json"), optional=("solver.json",),
                 writes=("level.json",),
                 sources=st.code(HERE / "quantities.py", problem)),
        st.Stage("plot", lambda lv: qty.plot(lv.dir, st.read_samples),
                 reads=("samples/planeM.csv",), writes=("plots/profile.png",),
                 sources=st.code(HERE / "quantities.py", problem)),
    )}


def level(name: str, d: Path, n_proc: int = 1) -> st.Level:
    """Level *name* (a stored level, or the try-out) in directory *d*."""
    factor = LEVELS[TRY.get(name, name)]
    return st.Level("poiseuille", name, Path(d), {"level": name, "factor": factor}, n_proc)


def run_level(name: str, factor: int, work: Path) -> dict:
    """Level *name* (refinement *factor*), every stage, in ``work/name``;
    its values.  The iteration cap is ``problem.json``'s."""
    lv = st.Level("poiseuille", name, work / name, {"level": name, "factor": factor})
    st.run(stages(), lv)
    return json.loads((lv.dir / "level.json").read_text(encoding="utf-8"))


def orders(rows: list[dict], key: str) -> list[float]:
    return [math.log2(a[key] / b[key]) for a, b in zip(rows, rows[1:])]


TREND_N_ARC = (6, 12, 24, 48, 96)


def trend_assembly(n_arc: int) -> Assembly:
    """:func:`nonorth_trend`'s pipe at *n_arc*."""
    spec = PipeSpec(n_arc=n_arc).core("fluid", radius=R, n_radial=n_arc // 2)
    asm = Assembly(spec, position=[0, 0, 0], direction=[1, 0, 0], up=[0, 0, 1])
    asm.add(Straight(2 * D, n_layers=4))
    return asm


def write_case(case: Path, end_time: int) -> None:
    """The case's dictionaries in *case* with *end_time* iterations."""
    foam_.write_case(case, PROBLEM, end_time)


def nonorth_trend(work: Path, n_arcs=TREND_N_ARC, keep_work: bool = False) -> list[dict]:
    """checkMesh only, on a 2 D pipe with this case's cross-section
    (``n_radial`` = ``n_arc`` / 2) and 4 axial layers."""
    rows = []
    for n_arc in n_arcs:
        case = work / f"trend-{n_arc}"
        if case.exists():
            shutil.rmtree(case)
        case.mkdir(parents=True)
        with Session(f"poiseuille-trend-{n_arc}"):
            asm = trend_assembly(n_arc)
            cells = asm.cell_count()
            msh = case / "pipe.msh"
            asm.write_openfoam(msh)
            sj = asm.check_quality("scaled_jacobian").worst
        write_case(case, 1)
        keep = " -keepOrientation" if sj > 0 else ""     # task 0108; checkMesh only, no roles
        foam(f"gmshToFoam{keep} {msh.name}", case, "log.gmshToFoam")
        check = foam("checkMesh", case, "log.checkMesh")
        rows.append({
            "n_arc": n_arc, "n_radial": n_arc // 2, "cells": cells, "mesh_ok": "Mesh OK." in check,
            "max_non_orthogonality": float(
                re.search(r"non-orthogonality Max: ([\d.e+-]+)", check).group(1)),
            "max_skewness": float(re.search(r"Max skewness = ([\d.e+-]+)", check).group(1)),
        })
        print(f"[trend] n_arc {n_arc}: {rows[-1]}", flush=True)
        if not keep_work:
            stored.remove_work(case)
    return rows


def versions() -> dict:
    git = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=HERE,
                         capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "status", "--porcelain", "--", str(HERE.parents[1] / "hexmesh")],
                           cwd=HERE,
                           capture_output=True, text=True).stdout.strip()
    # the version and runner actually used (native or a container; task 0035)
    return {"hexmesh": git + ("+local" if dirty else ""), "gmsh": gmsh.__version__,
            "openfoam": openfoam_version(), "runner": runner(),
            "date": datetime.date.today().isoformat()}


def table(rows: list[dict]) -> str:
    lines = ["| Level | Cells | min SJ | max non-orth. (°) | max skewness | Iterations "
             "| mass balance |",
             "|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(
            f"| {r['level']} | {r['cells']} | {r['min_scaled_jacobian']:.3f} "
            f"| {r['max_non_orthogonality']:.1f} | {r['max_skewness']:.3f} "
            f"| {r['iterations']} | {r['mass_err']:.1e} |")
    lines += ["", "Signed errors; *circle* = exact solution, *mesh* = Poiseuille for the "
              "equivalent circle of the meshed section (area A, measured Q).", "",
              "| Level | A − πR² | Δp (m²/s²) | e(Δp), circle | e(Δp), mesh "
              "| u_max (m/s) | e(u_max), circle | e(u_max), mesh |",
              "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(
            f"| {r['level']} | {r['area_err_signed']:+.3%} | {r['dp']:.6e} "
            f"| {r['dp_err_signed']:+.3%} | {r['dp_err_mesh']:+.3%} | {r['u_max']:.6e} "
            f"| {r['u_max_err_signed']:+.3%} | {r['u_max_err_mesh']:+.3%} |")
    return "\n".join(lines)


def richardson_table(rich: dict) -> str:
    exact = {"dp": DP_EXACT, "u_max": U_MAX_EXACT}
    lines = ["| Quantity | status | observed order | extrapolated | extrapolated − exact "
             "| GCI fine |", "|---|---|---|---|---|---|"]
    for k, r in rich.items():
        if r["status"] != "converging":
            lines.append(f"| {k} | {r['status']} | — | — | — | — |")
            continue
        lines.append(f"| {k} | {r['status']} | {r['order']:.2f} | {r['extrapolated']:.6e} "
                     f"| {(r['extrapolated'] - exact[k]) / exact[k]:+.3%} "
                     f"| {r['gci_fine']:.3%} |")
    return "\n".join(lines)


def trend_table(trend: list[dict]) -> str:
    lines = ["| n_arc | n_radial | cells | Mesh OK | max non-orth. (°) | max skewness |",
             "|---|---|---|---|---|---|"]
    for t in trend:
        lines.append(f"| {t['n_arc']} | {t['n_radial']} | {t['cells']} | {t['mesh_ok']} "
                     f"| {t['max_non_orthogonality']:.1f} | {t['max_skewness']:.3f} |")
    return "\n".join(lines)


def main(argv=None) -> list[dict]:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--levels", nargs="+", default=list(LEVELS), choices=list(LEVELS),
                    help='meshes to run: coarse, medium and fine are k = 1, 2, 4, where k multiplies the cells along each direction (default: all)')
    ap.add_argument("--work", type=Path, default=HERE / "work",
                    help="folder for each level's OpenFOAM case (default: validation/poiseuille/work/, not committed); a level's case is deleted once its results are stored, unless --keep-work")
    stored.add_arguments(ap, HERE)
    stored.add_openfoam_argument(ap, "native")
    ap.add_argument("--no-trend", action="store_true",
                    help="skip the checkMesh-only non-orthogonality sweep")
    args = ap.parse_args(argv)
    from hexmesh.study.openfoam import set_runner
    set_runner(args.openfoam)
    store = stored.Store(args.json, "poiseuille")
    store.put_extra("exact", {"dp": DP_EXACT, "u_max": U_MAX_EXACT})
    rows = []
    for name in args.levels:
        r = stored.run_level(store, name,
                             lambda n=name: run_level(n, LEVELS[n], args.work),
                             args.work / name, args.keep_work)
        print(json.dumps({k: v for k, v in r.items() if k != "profile"}), flush=True)
        rows.append(r)
    print(f"\nexact: dp = {DP_EXACT:.6e}, u_max = {U_MAX_EXACT:.6e}\n")
    print(table(rows))
    rich = {}
    if len(rows) > 1:
        print(f"\nerror ratio order, dp:    {orders(rows, 'dp_err')}")
        print(f"error ratio order, u_max: {orders(rows, 'u_max_err')}")
    if len(rows) == 3:
        rich = {k: conv.richardson(*(r[k] for r in rows)) for k in ("dp", "u_max")}
        print("\n" + richardson_table(rich))
    trend = [] if args.no_trend else store.data["extra"].get("trend")
    if trend is None:
        trend = nonorth_trend(args.work, keep_work=args.keep_work)
        store.put_extra("trend", trend)
    if trend:
        print("\n" + trend_table(trend))
    return rows


def recheck(data: dict) -> list[dict]:
    """Every Richardson row and gate from ``results.json`` (task 0093;
    decision 0015): extrapolated Δp and u_max within 0.1 %, fine |error|
    < 1 %, monotonic decrease, u_max order ≥ 1.5."""
    lv = [stored.series(data, name=n)[0] for n in LEVELS]
    exact = {"dp": DP_EXACT, "u_max": U_MAX_EXACT}
    out = []
    for key in ("dp", "u_max"):
        rich = conv.richardson(*(r[key] for r in lv))
        ok, why = conv.gate_extrapolated(rich, exact[key], 1e-3)
        err = "" if rich["extrapolated"] is None else \
            f"{(rich['extrapolated'] - exact[key]) / exact[key]:+.3%}"
        out.append(stored.row(f"{key}, extrapolated", rich=rich,
                              gate="within 0.1 % of exact", ok=ok, value=err, note=why))
        fine = lv[-1][f"{key}_err"]
        out.append(stored.row(f"{key}, fine |error|", gate="< 1 %", ok=fine < 0.01,
                              value=f"{fine:.3%}"))
        errs = [r[f"{key}_err"] for r in lv]
        out.append(stored.row(f"{key}, error over levels", gate="decreases monotonically",
                              ok=all(a > b for a, b in zip(errs, errs[1:])),
                              value=", ".join(f"{e:.3%}" for e in errs)))
        if key == "u_max":
            ok = rich["status"] == "converging" and rich["order"] >= 1.5
            out.append(stored.row("u_max, observed order", rich=rich, gate="≥ 1.5", ok=ok,
                                  value=conv.describe(rich)))
    return out


# --- the volunteer try-out (decision 0044's note of 2026-11-18; task 0176) ----------------
#
# The coarse mesh on 2 processes: decomposePar, mpirun and reconstructPar
# run, in a minute or two.  It validates nothing (the stored levels do);
# `check` compares it with the reference in the card.  The hooks are the
# stages: prepare is mesh and setup, run is run, collect is extract and
# evaluate (decision 0060).

TRY = {"try_np2": "coarse"}      # level → the stored level whose mesh it solves
#: ``python3 -m validation run poiseuille --level L``: a re-run reproduces the
#: stored level when these are within these relative tolerances (the stored
#: levels hold 7 digits; the try-out's 1e-5 across platforms, task 0176)
REPRODUCE = {"dp": 1e-5, "u_max": 1e-5}
END_TIME = PROBLEM["time"]["stop"]["max_iterations"]


def check_level(level: str) -> None:
    """Raise ``ValueError`` unless *level* is one the volunteer tool can
    run (no gmsh, no OpenFOAM)."""
    if level not in TRY:
        raise ValueError(f"poiseuille has no volunteer level {level!r} (levels: {', '.join(TRY)})")


def prepare(level_name: str, d: Path, mesh_only: bool = False) -> dict:
    """The mesh and setup stages of *level_name* in *d*, or with
    *mesh_only* the mesh stage alone.  Returns ``{"msh": path, "check":
    …}``; the tool fingerprints the mesh and deletes it."""
    check_level(level_name)
    lv = level(level_name, d)
    st.run(stages(), lv, only=("mesh",) if mesh_only else ("mesh", "setup"))
    msh = lv.dir / mesh_.MSH
    if mesh_only:
        return {"msh": msh, "check": None}
    facts = json.loads((lv.dir / "setup.json").read_text(encoding="utf-8"))
    return {"msh": msh, "check": {k: facts[k] for k in ("mesh_ok", "cells_foam",
                                                        "max_non_orthogonality",
                                                        "max_skewness")}}


def run(level_name: str, d: Path, n_proc: int) -> None:
    """The run stage of *level_name* on *n_proc* processes.  A run cut
    short starts again from the initial fields: it takes seconds."""
    check_level(level_name)
    st.run(stages(), level(level_name, d, n_proc), only=("run",))


def solve_s(level_name: str, d: Path) -> float | None:
    """The run's solver time (task 0175): ``log.simpleFoam``'s last
    ``ClockTime``.  A run cut short starts again and overwrites the log,
    so only the last attempt counts."""
    check_level(level_name)
    log = Path(d) / foam_.LOG
    return stored.clock_s(log.read_text(encoding="utf-8", errors="replace")) if log.exists() else None


def collect(level_name: str, d: Path) -> dict:
    """The extract and evaluate stages: the solved level's values.
    Refuses a level that hasn't run or converged."""
    check_level(level_name)
    if not (Path(d) / foam_.LOG).exists():
        raise ValueError(f"{level_name} hasn't run: run the job first")
    lv = level(level_name, d)
    st.run(stages(), lv, only=("extract", "evaluate"))
    values = json.loads((lv.dir / "level.json").read_text(encoding="utf-8"))
    if not values["converged"]:
        raise ValueError(f"{level_name} didn't converge in {values['iterations']} iterations")
    return {"values": {**values, "steps": values["iterations"]}, "extra": {}}   # the schema's name


def recompute(values: dict) -> dict:
    """What a level's numbers must equal, from its Δp, u_max and flow
    rates (``check`` compares them)."""
    dp_e = (values["dp"] - DP_EXACT) / DP_EXACT
    u_e = (values["u_max"] - U_MAX_EXACT) / U_MAX_EXACT
    return {"dp_err": abs(dp_e), "dp_err_signed": dp_e,
            "u_max_err": abs(u_e), "u_max_err_signed": u_e,
            "dp_err_mesh": (values["dp"] - values["dp_ref_mesh"]) / values["dp_ref_mesh"],
            "mass_err": abs(values["q_out"] - values["q_in"]) / values["q_in"],
            "cells": assembly(LEVELS[TRY.get(values["level"], values["level"])]).cell_count()}



if __name__ == "__main__":
    main()
