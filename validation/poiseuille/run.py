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
Laminar Hagen–Poiseuille validation (decision 0012, docs/tasks/0020).

Steady laminar flow in a straight pipe, three refinement levels:

    hexmesh Assembly → write_openfoam → gmshToFoam → apply_boundary_roles
    → checkMesh → topoSet → simpleFoam → post-processing in Python

and signed errors against two references (decision 0015): the exact
circle, and Poiseuille for the equivalent circle of the meshed
cross-section (an inscribed polygon).  Richardson extrapolation of the
three levels gives observed orders, extrapolated values and the fine-level
GCI [celik_and_ghia_etal_2008].  A checkMesh-only sweep reports how
non-orthogonality and skewness grow with ``n_arc``.  Usage::

    python3 validation/poiseuille/run.py [--levels coarse medium fine]
                                         [--work DIR] [--json FILE] [--no-trend]
                                         [--keep-work]

Prints one JSON object per level, and the convergence tables.  Results go
to ``results.json`` here (task 0093): levels already in it are reused,
and each level's case directory is deleted once its results are stored.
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
sys.path.insert(0, str(HERE.parents[1]))

import gmsh                                                    # noqa: E402

from hexmesh import Assembly, PipeSpec, Session, Straight      # noqa: E402
# Shared OpenFOAM helpers (task 0043), moved from this script.
from hexmesh.study.openfoam import (                           # noqa: E402
    convert, foam, header as _header, latest_time as _latest_time,
    read_faces, read_internal, read_labels, read_patch_faces, read_patch_values,
    openfoam_version, read_points, read_zone, run_solver, runner,
)

# Richardson / GCI, shared by every case (task 0089).
_spec = importlib.util.spec_from_file_location("convergence",
                                               HERE.parent / "tools/convergence.py")
conv = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(conv)
_spec = importlib.util.spec_from_file_location("stored", HERE.parent / "tools/results.py")
stored = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(stored)                # results.json (task 0093)
_spec = importlib.util.spec_from_file_location("housekeeping", HERE.parent / "tools/housekeeping.py")
house = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(house)                 # clean-up that never stops a run (task 0208)

# --- physics -----------------------------------------------------------------
D = 0.02                  # pipe diameter [m]
R = D / 2
NU = 1e-6                 # kinematic viscosity [m²/s]
RE = 100
U_MEAN = RE * NU / D      # 5e-3 m/s
LENGTH = 30 * D
X_A, X_B, X_MID = 15 * D, 25 * D, 20 * D       # measurement planes, profile
DP_EXACT = 32 * NU * U_MEAN * (X_B - X_A) / D**2   # kinematic, p/ρ
U_MAX_EXACT = 2 * U_MEAN
PLANES = {"planeA": X_A, "planeB": X_B, "planeM": X_MID}   # face zones (topoSet)

# --- refinement: every density parameter doubles per level (8× cells) -------
BASE = dict(n_arc=6, n_radial=3, n_layers=(24, 16, 8))     # 15 D, 10 D, 5 D
LEVELS = {"coarse": 1, "medium": 2, "fine": 4}


def assembly(factor: int) -> Assembly:
    spec = PipeSpec(n_arc=BASE["n_arc"] * factor).core(
        "fluid", radius=R, n_radial=BASE["n_radial"] * factor)
    asm = Assembly(spec, position=[0, 0, 0], direction=[1, 0, 0], up=[0, 0, 1])
    # interfaces at the measurement planes, so p is sampled on mesh faces
    for length, n in zip((X_A, X_B - X_A, LENGTH - X_B), BASE["n_layers"]):
        asm.add(Straight(length, n_layers=n * factor))
    return asm


def meshes():
    """(label, caption, build) per mesh shown in README.md
    (``docs/gallery/build.py --validation``)."""
    return [(name, f"{name}: n_arc {BASE['n_arc'] * f}, n_radial {BASE['n_radial'] * f}, "
                   f"{sum(BASE['n_layers']) * f} axial layers",
             lambda f=f: assembly(f)) for name, f in LEVELS.items()]


# --- OpenFOAM dictionaries ---------------------------------------------------

CONTROL = """application     simpleFoam;
startFrom       startTime;
startTime       0;
stopAt          endTime;
endTime         {end_time};
deltaT          1;
writeControl    timeStep;
writeInterval   {end_time};
purgeWrite      0;
writeFormat     ascii;
writePrecision  12;
writeCompression off;
timeFormat      general;
timePrecision   6;
runTimeModifiable false;
"""

# pipeCyclic's schemes without the turbulence entries
SCHEMES = """ddtSchemes      { default steadyState; }
gradSchemes     { default Gauss linear; }
divSchemes
{
    default         none;
    div(phi,U)      bounded Gauss limitedLinearV 1;
    div((nuEff*dev2(T(grad(U))))) Gauss linear;
}
laplacianSchemes { default Gauss linear corrected; }
interpolationSchemes { default linear; }
snGradSchemes   { default corrected; }
"""

# pipeCyclic's solvers and relaxation; residual control tightened (task 0020)
SOLUTION = """solvers
{
    p
    {
        solver          GAMG;
        smoother        GaussSeidel;
        tolerance       1e-09;
        relTol          0.05;
    }
    U
    {
        solver          smoothSolver;
        smoother        symGaussSeidel;
        tolerance       1e-10;
        relTol          0.1;
    }
}
SIMPLE
{
    nNonOrthogonalCorrectors 0;
    residualControl
    {
        p               1e-6;
        U               1e-7;
    }
}
relaxationFactors
{
    fields          { p 0.3; }
    equations       { U 0.7; }
}
"""

TOPOSET = """actions
(
{actions}
);
"""

ZONE = """    {{ name {n}Set; type faceSet; action new; source boxToFace;
      box ({x0} -1 -1) ({x1} 1 1); }}
    {{ name {n}; type faceZoneSet; action new; source setToFaceZone;
      faceSet {n}Set; }}"""

U0 = """dimensions      [0 1 -1 0 0 0 0];
internalField   uniform (0 0 0);
boundaryField
{{
    fluid_inlet  {{ type fixedValue; value uniform ({u} 0 0); }}
    fluid_outlet {{ type zeroGradient; }}
    fluid_wall   {{ type noSlip; }}
}}
"""

P0 = """dimensions      [0 2 -2 0 0 0 0];
internalField   uniform 0;
boundaryField
{
    fluid_inlet  { type zeroGradient; }
    fluid_outlet { type fixedValue; value uniform 0; }
    fluid_wall   { type zeroGradient; }
}
"""


def write_case(case: Path, end_time: int) -> None:
    for d in ("0", "constant", "system"):
        (case / d).mkdir(parents=True, exist_ok=True)
    files = {
        "system/controlDict": _header("dictionary", "controlDict", "system")
        + CONTROL.format(end_time=end_time),
        "system/fvSchemes": _header("dictionary", "fvSchemes", "system") + SCHEMES,
        "system/fvSolution": _header("dictionary", "fvSolution", "system") + SOLUTION,
        "system/topoSetDict": _header("dictionary", "topoSetDict", "system")
        + TOPOSET.format(actions="\n".join(
            ZONE.format(n=n, x0=x - 1e-3 * D, x1=x + 1e-3 * D)
            for n, x in PLANES.items())),
        "constant/transportProperties": _header("dictionary", "transportProperties",
                                                "constant")
        + f"transportModel  Newtonian;\nnu              {NU};\n",
        "constant/turbulenceProperties": _header("dictionary", "turbulenceProperties",
                                                 "constant")
        + "simulationType  laminar;\n",
        "0/U": _header("volVectorField", "U", "0") + U0.format(u=U_MEAN),
        "0/p": _header("volScalarField", "p", "0") + P0,
    }
    for name, text in files.items():
        (case / name).write_text(text, encoding="utf-8", newline="\n")


# --- post-processing ---------------------------------------------------------
#
# In Python, from the ASCII case files with hexmesh.study.openfoam's
# readers: function objects abort on this OpenFOAM build
# (docs/integrations/openfoam.md, "function objects").

def results(case: Path) -> dict:
    import numpy as np
    mesh = case / "constant/polyMesh"
    pts, faces = read_points(mesh / "points"), read_faces(mesh / "faces")
    owner, neigh = read_labels(mesh / "owner"), read_labels(mesh / "neighbour")
    t = _latest_time(case)
    p = read_internal(t / "p", 1)
    U = read_internal(t / "U", 3)

    def face_geom(ids):
        c, a = [], []
        for f in ids:
            q = pts[faces[f]]
            c.append(q.mean(axis=0))
            a.append(0.5 * np.linalg.norm(np.cross(q[2] - q[0], q[3] - q[1])))
        return np.array(c), np.array(a)

    def face_values(ids, field):
        # linear interpolation; the axial spacing is uniform (one cell
        # length in every fitting), so the weights are exactly 1/2
        return 0.5 * (field[owner[ids]] + field[neigh[ids]])

    p_avg = {}
    for name in ("planeA", "planeB"):
        ids = read_zone(mesh / "faceZones", name)
        _, a = face_geom(ids)
        p_avg[name] = float(np.sum(a * face_values(ids, p)) / a.sum())
    dp = p_avg["planeA"] - p_avg["planeB"]

    ids = read_zone(mesh / "faceZones", "planeM")
    c, a = face_geom(ids)
    u = face_values(ids, U)[:, 0]
    r = np.hypot(c[:, 1], c[:, 2])
    exact = 2 * U_MEAN * (1 - (r / R) ** 2)
    # u_max is the centreline value.  No face centre lies on the axis (the
    # nearest four are ~0.12 R off it at the coarse level, a 1.5 % offset in
    # the exact profile), so fit u = c0 - c2 r² to the faces within R/3 and
    # take c0.  The four-face mean, and the exact profile sampled at the
    # same faces, are reported too.
    fit = r < R / 3
    c0, _ = np.linalg.lstsq(np.column_stack([np.ones(fit.sum()), r[fit] ** 2]),
                            u[fit], rcond=None)[0]
    u_max = float(c0)
    near = np.argsort(r)[:4]
    u_max_sampled_exact = float(exact[near].mean())
    q_in = -float(read_patch_values(t / "phi", "fluid_inlet").sum())
    q_out = float(read_patch_values(t / "phi", "fluid_outlet").sum())
    q_exact = U_MEAN * math.pi * R**2
    # meshed geometry: Poiseuille for the circle of the inlet's own area A,
    # carrying the measured Q (decision 0015)
    _, a_in = face_geom(read_patch_faces(mesh / "boundary", "fluid_inlet"))
    area = float(a_in.sum())
    dp_mesh = 8 * math.pi * NU * (X_B - X_A) * q_out / area**2
    u_max_mesh = 2 * q_out / area
    dp_e, u_e = (dp - DP_EXACT) / DP_EXACT, (u_max - U_MAX_EXACT) / U_MAX_EXACT
    return {
        "dp": dp, "dp_err": abs(dp_e), "dp_err_signed": dp_e,
        "u_max": u_max, "u_max_err": abs(u_e), "u_max_err_signed": u_e,
        "area": area, "area_err_signed": (area - math.pi * R**2) / (math.pi * R**2),
        "dp_ref_mesh": dp_mesh, "dp_err_mesh": (dp - dp_mesh) / dp_mesh,
        "u_max_ref_mesh": u_max_mesh, "u_max_err_mesh": (u_max - u_max_mesh) / u_max_mesh,
        "u_max_fit_faces": int(fit.sum()),
        "u_near_axis": float(u[near].mean()),
        "u_max_axis_offset": float(r[near].mean()),
        "u_max_sampling_err": abs(u_max_sampled_exact - U_MAX_EXACT) / U_MAX_EXACT,
        "q_in": q_in, "q_out": q_out,
        "mass_err": abs(q_out - q_in) / q_in,
        "q_err": abs(q_in - q_exact) / q_exact,
        "q_plane_err": abs(float(np.sum(a * u)) - q_exact) / q_exact,
        "profile_err": float(np.max(np.abs(u - exact)) / U_MAX_EXACT),
        "profile": sorted(zip(r.tolist(), u.tolist())),
    }


def setup_case(case: Path, name: str, factor: int, end_time: int, keep_msh: bool = False) -> dict:
    """Mesh level *factor* into a new *case*, write the dictionaries,
    convert, checkMesh and topoSet.  Returns the mesh's values, which
    :func:`level_values` completes after the solve."""
    house.remove(case)
    case.mkdir(parents=True)
    with Session(f"poiseuille-{name}"):
        asm = assembly(factor)
        cells = asm.cell_count()
        print(f"[{name}] predicted cells: {cells}", flush=True)
        msh = case / "pipe.msh"
        asm.write_openfoam(msh)
        sj = asm.check_quality("scaled_jacobian").worst
        counts = stored.counts(asm)
    write_case(case, end_time)
    # every hex right-handed: skip gmshToFoam's orientation test (task 0108)
    retyped = convert(case, msh, keep_orientation=sj > 0)
    if not keep_msh:
        msh.unlink()
    check = foam("checkMesh", case, "log.checkMesh")
    foam("topoSet", case, "log.topoSet")
    return {
        "level": name, "factor": factor, "cells": cells, **counts,
        "cells_foam": int(re.search(r"cells:\s+(\d+)", check).group(1)),
        "mesh_ok": "Mesh OK." in check, "retyped": retyped,
        "patches": sorted(re.findall(r"^\s+(fluid_\w+)\s*$",
                                     (case / "constant/polyMesh/boundary").read_text(encoding="utf-8"), re.M)),
        "min_scaled_jacobian": sj,
        "max_non_orthogonality": float(
            re.search(r"non-orthogonality Max: ([\d.e+-]+)", check).group(1)),
        "max_skewness": float(re.search(r"Max skewness = ([\d.e+-]+)", check).group(1)),
    }


def level_values(case: Path, mesh: dict, solve: str) -> dict:
    """*mesh* (from :func:`setup_case`), the solve's convergence from its
    log, and the flow's values from the case."""
    m = re.search(r"SIMPLE solution converged in (\d+) iterations", solve)
    times = re.findall(r"^Time = (\d+)$", solve, re.M)
    out = {**mesh, "converged": m is not None,
           "iterations": int(m.group(1)) if m else int(times[-1])}
    out.update(results(case))
    return out


def run_level(name: str, factor: int, work: Path, end_time: int) -> dict:
    case = work / name
    mesh = setup_case(case, name, factor, end_time, keep_msh=True)
    return level_values(case, mesh, foam("simpleFoam", case, "log.simpleFoam"))


def orders(rows: list[dict], key: str) -> list[float]:
    return [math.log2(a[key] / b[key]) for a, b in zip(rows, rows[1:])]


TREND_N_ARC = (6, 12, 24, 48, 96)


def trend_assembly(n_arc: int) -> Assembly:
    """:func:`nonorth_trend`'s pipe at *n_arc*."""
    spec = PipeSpec(n_arc=n_arc).core("fluid", radius=R, n_radial=n_arc // 2)
    asm = Assembly(spec, position=[0, 0, 0], direction=[1, 0, 0], up=[0, 0, 1])
    asm.add(Straight(2 * D, n_layers=4))
    return asm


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
    ap.add_argument("--end-time", type=int, default=20000,
                    help="the solver's last iteration (default %(default)s); the solve stops earlier once its residuals converge")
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
                             lambda n=name: run_level(n, LEVELS[n], args.work, args.end_time),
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
# `check` compares it with the reference in the card.

TRY = {"try_np2": "coarse"}      # level → the stored level whose mesh it solves
END_TIME = 20000                 # main()'s default


def check_level(level: str) -> None:
    """Raise ``ValueError`` unless *level* is one the volunteer tool can
    run (no gmsh, no OpenFOAM)."""
    if level not in TRY:
        raise ValueError(f"poiseuille has no volunteer level {level!r} (levels: {', '.join(TRY)})")


def prepare(level: str, d: Path, mesh_only: bool = False) -> dict:
    """Mesh *level* into ``d/case`` and set the case up, or with
    *mesh_only* only write its mesh.  Returns ``{"msh": path, "check":
    …}``; the tool hashes the mesh and deletes it."""
    check_level(level)
    d.mkdir(parents=True, exist_ok=True)
    factor = LEVELS[TRY[level]]
    if mesh_only:
        msh = d / f"{level}.msh"
        with Session(f"poiseuille-{level}"):
            assembly(factor).write_openfoam(str(msh))
        return {"msh": msh, "check": None}
    mesh = setup_case(d / "case", level, factor, END_TIME, keep_msh=True)
    (d / "case" / "mesh.json").write_text(json.dumps(mesh), encoding="utf-8", newline="\n")
    return {"msh": d / "case" / "pipe.msh",
            "check": {k: mesh[k] for k in ("mesh_ok", "cells_foam", "max_non_orthogonality",
                                           "max_skewness")}}


def run(level: str, d: Path, n_proc: int) -> None:
    """Solve *level* on *n_proc* processes.  A run cut short starts again
    from the initial fields: it takes seconds."""
    check_level(level)
    case = d / "case"
    log = case / "log.simpleFoam"
    if log.exists() and "SIMPLE solution converged" in log.read_text(encoding="utf-8"):
        return
    for t in case.iterdir():                   # an earlier attempt's times and processors
        if t.is_dir() and (t.name.startswith("processor")
                           or (t.name != "0" and re.fullmatch(r"[\d.e+-]+", t.name))):
            house.remove(t)               # leftovers would change where the solver starts
    run_solver(case, "simpleFoam", n_proc=n_proc, log="log.simpleFoam")


def solve_s(level: str, d: Path) -> float | None:
    """The run's solver time (task 0175): ``log.simpleFoam``'s last
    ``ClockTime``.  A run cut short starts again and overwrites the log,
    so only the last attempt counts."""
    check_level(level)
    log = d / "case" / "log.simpleFoam"
    return stored.clock_s(log.read_text(encoding="utf-8", errors="replace")) if log.exists() else None


def collect(level: str, d: Path) -> dict:
    """The solved level's values, as :func:`run_level` returns them.
    Refuses a level that hasn't converged."""
    check_level(level)
    case = d / "case"
    log = case / "log.simpleFoam"
    if not log.exists():
        raise ValueError(f"{level} hasn't run: run the job first")
    mesh = json.loads((case / "mesh.json").read_text(encoding="utf-8"))
    values = level_values(case, mesh, log.read_text(encoding="utf-8"))
    if not values["converged"]:
        raise ValueError(f"{level} didn't converge in {values['iterations']} iterations")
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
