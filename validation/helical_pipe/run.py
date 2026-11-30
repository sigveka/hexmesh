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
Laminar flow in a helical pipe: hexmesh's SplinePipe on the SIET coil
(De Amicis et al. 2014), against Ito's correlation (task 0075).

The coil is the one measured at SIET (De Amicis et al. 2014, Table 2):
tube diameter d = 12.53 mm, helix diameter 1 m, pitch 0.8 m per turn
(κa = 0.0118, λ = τ/κ = 0.255).  A ``SplinePipe`` runs through
``PER_TURN`` points per turn of the exact helix, clamped to the helix
tangent at both ends.  A short straight before it carries a Poiseuille
inlet profile.

Steady laminar ``simpleFoam`` at Re = U_b d / ν = 1800, 2400 and 3000.
That is De = Re √(r/R) = 201, 269 and 336, inside the paper's measured
laminar range (Re ≈ 1750–3200).

The friction factor comes from turn-averaged pressures.  With the flow
developed, p = P(s) + F(section position), with F the same at every
turn (helical symmetry).  So the volume mean of p over one turn of cells
minus the mean over the next is the pressure drop over one turn length
L_turn, and f_D = Δp d / (L_turn · ½ U_b²).  f is reported for every
pair of consecutive turns, so the development is visible.  The gated
value is the pair ``GATED_PAIR``, away from the inlet and the outlet.

Gates (design answer to Q2, fixed before the runs): f within 5 % of Ito
(1959) at each Re, at the finest level; f converging (task 0089) at each
Re; the spline within 0.1 % of d of the helix.  The digitised measured
points of the paper's Fig. 12 (``data/``) are reported, not gated.

Each n_arc 24 solve starts from the converged n_arc 16 field, mapped
(``MAP_FROM``; design answer to Q4).  The flow is steady, so the start
changes only the path to convergence.  The n_arc 16 source is solved
again for the purpose, and its f is checked against the stored level's.

Each solve runs in chunks of ``CHUNK`` (50) steps (design answer to
Q5).  After each chunk the latest fields are kept, older times deleted,
and f appended to the case's ``f_history.json`` (stored in the level as
``f_history``).  An interrupted level (a timeout, a stopped night)
resumes from its latest time when the driver is run again with the same
``--work``; it loses at most one chunk.

Run:   python3 validation/helical_pipe/run.py --np 4      # n_arc 12, 16, 24
Recheck: python3 -m validation.tools.recheck helical_pipe
"""

from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import math
import re
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from hexmesh import Assembly, PipeSpec, Session, SplinePipe, Straight  # noqa: E402
from hexmesh.assembly.fittings import _cubic_spline                     # noqa: E402
from hexmesh.study import openfoam as of                                # noqa: E402

_spec = importlib.util.spec_from_file_location("convergence",
                                               ROOT / "validation/tools/convergence.py")
conv = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(conv)       # richardson() (task 0089)
_spec = importlib.util.spec_from_file_location("stored", ROOT / "validation/tools/results.py")
stored = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(stored)                # results.json (task 0093)
_spec = importlib.util.spec_from_file_location("housekeeping", ROOT / "validation/tools/housekeeping.py")
house = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(house)                 # clean-up that never stops a run (task 0208)

# --- the SIET coil (De Amicis et al. 2014, Table 2) ---------------------------
D = 12.53e-3                  # tube inner diameter [m]
A = D / 2
R_C = 0.5                     # helix radius [m]
B = 0.8 / (2 * math.pi)       # pitch per radian [m/rad]
TURNS = 4
PER_TURN = 32                 # spline points per turn (Agent notes: 3.4e-4 d)
L_TURN = math.hypot(2 * math.pi * R_C, 2 * math.pi * B)   # centreline per turn [m]
L_IN = 5 * D                  # the straight before the coil
U_B = 1.0                     # bulk velocity [m/s]
RES = (1800, 2400, 3000)
GATED_PAIR = 1                # turns 2 → 3 (0-based pair index)
DEV_LIMIT = 1e-3              # spline deviation gate, in d
F_LIMIT = 0.05                # f against Ito

# --- the levels: n_arc, with the axial layers scaled alike -------------------
# The gated series is n_arc 12, 16, 24 (task 0075, design answer Q3): n_arc 8
# wasn't in the asymptotic range at De 270-340.  Its runs stay in
# results.json, reported.
LEVELS = (12, 16, 24)
#: level → the level whose converged field starts it (design answer to Q4)
MAP_FROM = {24: 16}
#: steps per solver chunk: fields are written, f recorded and the case can
#: resume after every chunk (design answer to Q5)
CHUNK = 50
#: the step limit of every solve
END_TIME = 5000
LAYERS_PER_TURN = {8: 130, 12: 195, 16: 260, 24: 390}   # about 2, 1.33, 1, 0.67 d per layer
LAYERS_IN = {8: 3, 12: 4, 16: 6, 24: 9}


def area_ratio(n_arc: int) -> float:
    """The meshed section's area over πa²: the wall is the 4·n_arc-gon of
    the wall nodes on the circle."""
    n = 4 * n_arc
    return n * math.sin(2 * math.pi / n) / (2 * math.pi)

DATA = HERE / "data" / "deamicis_2014_fig12.csv"


def helix(th):
    th = np.asarray(th, dtype=float)
    return np.stack([R_C * np.cos(th), R_C * np.sin(th), B * th], -1)


def _d1(th):
    th = np.asarray(th, dtype=float)
    return np.stack([-R_C * np.sin(th), R_C * np.cos(th), B * np.ones_like(th)], -1)


def _d2(th):
    th = np.asarray(th, dtype=float)
    return np.stack([-R_C * np.cos(th), -R_C * np.sin(th), np.zeros_like(th)], -1)


def tangent(th: float) -> np.ndarray:
    t = _d1(th)
    return t / np.linalg.norm(t)


def project(p: np.ndarray, th0: np.ndarray | None = None) -> tuple[np.ndarray, np.ndarray]:
    """(θ of the nearest helix point, the distance to it) for points *p*,
    by Newton on |helix(θ) − p|², from *th0* (else atan2, unwrapped by z)."""
    if th0 is None:
        phi = np.arctan2(p[:, 1], p[:, 0])
        th0 = phi + 2 * np.pi * np.round((p[:, 2] / B - phi) / (2 * np.pi))
    th = np.array(th0, dtype=float)
    for _ in range(30):
        r = helix(th) - p
        g = np.sum(r * _d1(th), -1)
        h = np.sum(_d1(th) ** 2, -1) + np.sum(r * _d2(th), -1)
        th -= g / h
    return th, np.linalg.norm(helix(th) - p, axis=-1)


def spline_points(per_turn: int = PER_TURN) -> np.ndarray:
    return helix(np.linspace(0, 2 * np.pi * TURNS, TURNS * per_turn + 1))


def spline_deviation(per_turn: int = PER_TURN, n: int = 100001) -> dict:
    """The largest distance, in d, of hexmesh's spline (``_cubic_spline``,
    clamped as ``SplinePipe`` clamps it) from the exact helix."""
    T = 2 * np.pi * TURNS
    curve = _cubic_spline(spline_points(per_turn), tangent(0.0), tangent(T))
    u = np.linspace(0, 1, n)
    _, dist = project(curve(u)[0], u * T)
    inner = (u > 0.1) & (u < 0.9)
    return {"points_per_turn": per_turn, "max_over_d": float(dist.max() / D),
            "interior_max_over_d": float(dist[inner].max() / D),
            "chord_sag_over_d": {str(n_arc): float((L_TURN / LAYERS_PER_TURN[n_arc]) ** 2
                                                  * (R_C / (R_C ** 2 + B ** 2)) / 8 / D)
                                 for n_arc in LEVELS}}


def assembly(n_arc: int = LEVELS[0]) -> Assembly:
    spec = PipeSpec(n_arc=n_arc).core("fluid", radius=A, n_radial=n_arc // 2)
    t0, T = tangent(0.0), 2 * np.pi * TURNS
    asm = Assembly(spec, position=list(helix(0.0) - L_IN * t0), direction=list(t0),
                   up=[1.0, 0.0, 0.0])
    asm.add(Straight(L_IN, n_layers=LAYERS_IN[n_arc]))
    asm.add(SplinePipe(points=tuple(map(tuple, spline_points())), n_layers=TURNS * LAYERS_PER_TURN[n_arc],
                       end_tangent=tuple(tangent(T))))
    return asm


def meshes():
    """(label, caption, build) per mesh shown in README.md."""
    return [(f"n{n}", f"n_arc {n}, {LAYERS_PER_TURN[n]} layers per turn",
             lambda n=n: assembly(n)) for n in LEVELS[:2]]


def ito(re_: float) -> float:
    """Ito (1959), as De Amicis et al. (2014) eq. (2): f_c / f_s =
    21.5 De / (1.56 + log10 De)^5.73, De = Re √(r/R), f_s = 64/Re."""
    de = re_ * math.sqrt(A / R_C)
    return 64 / re_ * 21.5 * de / (1.56 + math.log10(de)) ** 5.73


def read_data(path: Path = DATA) -> list[dict]:
    if not path.exists():
        return []
    rows = csv.DictReader(line for line in path.open(encoding="utf-8")
                          if not line.startswith("#"))
    return [{k: float(v) for k, v in r.items()} for r in rows]


# --- OpenFOAM dictionaries ---------------------------------------------------

HDR = of.header

CONTROL = """application     simpleFoam;
startFrom       latestTime;
startTime       0;
stopAt          endTime;
endTime         {end_time};
deltaT          1;
writeControl    timeStep;
writeInterval   {chunk};
purgeWrite      0;
writeFormat     ascii;
writePrecision  12;
timeFormat      general;
runTimeModifiable false;
"""

SCHEMES = """ddtSchemes      { default steadyState; }
gradSchemes     { default Gauss linear; }
divSchemes
{
    default         none;
    div(phi,U)      bounded Gauss linearUpwind grad(U);
    div((nuEff*dev2(T(grad(U))))) Gauss linear;
}
laplacianSchemes { default Gauss linear corrected; }
interpolationSchemes { default linear; }
snGradSchemes   { default corrected; }
"""

SOLUTION = """solvers
{
    p
    {
        solver          GAMG;
        smoother        GaussSeidel;
        tolerance       1e-10;
        relTol          0.05;
    }
    U
    {
        solver          smoothSolver;
        smoother        symGaussSeidel;
        tolerance       1e-12;
        relTol          0.1;
    }
}
SIMPLE
{
    nNonOrthogonalCorrectors 1;
    consistent      yes;
    residualControl
    {
        p               1e-7;
        U               1e-8;
    }
}
relaxationFactors
{
    equations       { U 0.9; ".*" 0.9; }
}
"""

# the Poiseuille profile at the inlet, about its centre c along its normal t
U0 = """dimensions      [0 1 -1 0 0 0 0];
internalField   uniform (0 0 0);
boundaryField
{{
    fluid_inlet
    {{
        type            uniformFixedValue;
        uniformValue
        {{
            type        expression;
            expression  "{u2}*max(0, 1 - magSqr((pos() - {c}) - ((pos() - {c}) & {t})*{t})/{a2})*{t}";
        }}
    }}
    fluid_outlet    {{ type zeroGradient; }}
    fluid_wall      {{ type noSlip; }}
}}
"""

P0 = """dimensions      [0 2 -2 0 0 0 0];
internalField   uniform 0;
boundaryField
{
    fluid_inlet     { type zeroGradient; }
    fluid_outlet    { type fixedValue; value uniform 0; }
    fluid_wall      { type zeroGradient; }
}
"""


def _vec(v) -> str:
    return "vector({}, {}, {})".format(*map(of.num, v))


def write_case(case: Path, re_: float, end_time: int) -> None:
    for d in ("0", "constant", "system"):
        (case / d).mkdir(parents=True, exist_ok=True)
    t0 = tangent(0.0)
    files = {
        "system/controlDict": HDR("dictionary", "controlDict", "system")
        + CONTROL.format(end_time=end_time, chunk=CHUNK),
        "system/fvSchemes": HDR("dictionary", "fvSchemes", "system") + SCHEMES,
        "system/fvSolution": HDR("dictionary", "fvSolution", "system") + SOLUTION,
        "constant/transportProperties": HDR("dictionary", "transportProperties", "constant")
        + f"transportModel  Newtonian;\nnu              {of.num(U_B * D / re_)};\n",
        "constant/turbulenceProperties": HDR("dictionary", "turbulenceProperties", "constant")
        + "simulationType  laminar;\n",
        "0/U": HDR("volVectorField", "U", "0") + U0.format(
            u2=of.num(2 * U_B), c=_vec(helix(0.0) - L_IN * t0), t=_vec(t0), a2=of.num(A * A)),
        "0/p": HDR("volScalarField", "p", "0") + P0,
    }
    for name, text in files.items():
        (case / name).write_text(text, encoding="utf-8", newline="\n")


# --- post-processing -----------------------------------------------------------

def _fields(case: Path):
    mesh = case / "constant/polyMesh"
    pts, faces = of.read_points(mesh / "points"), of.read_faces(mesh / "faces")
    owner, neigh = of.read_labels(mesh / "owner"), of.read_labels(mesh / "neighbour")
    t = of.latest_time(case)
    p = of.read_internal(t / "p", 1).ravel()
    U = of.read_internal(t / "U", 3)
    fc, sf = of.face_geometry(pts, faces)
    cc, vol = of.cell_geometry(fc, sf, owner, neigh, len(p))
    return cc, vol, p, U


def friction(cc, vol, p, U) -> dict:
    """Turn means of p and of the velocity along the helix tangent
    (volume-weighted, cells binned by the θ of their nearest helix point),
    and f_D per pair of consecutive turns.  The tangential mean over a
    turn is the bulk velocity u_b the mesh carries (Q / A for a uniform
    section): the faceted section is smaller than πa², and the inlet
    parabola is set at face centres, so u_b exceeds U_B by about 1 %.
    f_D = Δp d / (L_turn ½ u_b²), with u_b the mean over the pair's two
    turns, and Re = u_b d / ν: the flow the mesh carries."""
    th, _ = project(cc)
    ut = np.einsum("ij,ij->i", U, _d1(th) / np.linalg.norm(_d1(th), axis=1)[:, None])
    means, bulk = [], []
    for k in range(TURNS):
        m = (th >= 2 * np.pi * k) & (th < 2 * np.pi * (k + 1))
        means.append(float(np.sum(p[m] * vol[m]) / np.sum(vol[m])))
        bulk.append(float(np.sum(ut[m] * vol[m]) / np.sum(vol[m])))
    ub = [0.5 * (bulk[k] + bulk[k + 1]) for k in range(TURNS - 1)]
    f = [(means[k] - means[k + 1]) * D / (L_TURN * 0.5 * ub[k] ** 2) for k in range(TURNS - 1)]
    return {"turn_mean_p": means, "u_bulk_per_turn": bulk, "u_bulk_per_pair": ub,
            "f_per_pair": f}


def run_level(re_: float, n_arc: int, work: Path, end_time: int, n_proc: int,
              init_from: Path | None = None, case: Path | None = None) -> dict:
    """Solve one level in *case* (default ``work/re<Re>_n<n_arc>``),
    started from *init_from*'s latest field, mapped, if given.

    The solve runs in chunks of ``CHUNK`` steps.  Only ``0`` and the
    latest fields are kept (``_purge``), and f after each chunk is appended to
    ``f_history.json``.  A case set up before (``setup.json``) resumes
    from its latest time, so an interrupted level loses at most one
    chunk."""
    t0 = time.monotonic()
    case = case or work / f"re{re_}_n{n_arc}"
    if (case / "setup.json").exists():
        print(f"[re={re_} n_arc={n_arc}] resuming at step {_latest_step(case)}", flush=True)
    else:
        setup_level(case, re_, n_arc, end_time, init_from)
    return solve_level(case, re_, n_arc, end_time, n_proc, t0)


def setup_level(case: Path, re_: float, n_arc: int, end_time: int,
                init_from: Path | None = None, keep_msh: bool = False) -> dict:
    """Mesh level (re_, n_arc) into a new *case*, convert and check it, map
    *init_from*'s latest field if given, and write ``setup.json``, which
    marks the case as set up.  *keep_msh* keeps ``case/mesh.msh``."""
    house.remove(case)
    case.mkdir(parents=True)
    asm = assembly(n_arc)
    with Session(f"helix-{re_}-{n_arc}"):
        cells = asm.cell_count()
        print(f"[re={re_} n_arc={n_arc}] predicted cells: {cells}", flush=True)
        msh = case / "mesh.msh"
        asm.write_openfoam(str(msh))
        sj = asm.check_quality("scaled_jacobian").worst
    write_case(case, re_, end_time)
    of.convert(case, msh, keep_orientation=sj > 0)
    if not keep_msh:
        msh.unlink()
    check = of.check_mesh(case)
    if init_from is not None:
        _map_fields(case, init_from)
    meta = {"cells": cells, "sj": sj, "counts": stored.counts(asm), "check": check,
            "init_from": None if init_from is None else f"n_arc {MAP_FROM[n_arc]}, mapped",
            "wall_s": 0.0}
    (case / "setup.json").write_text(json.dumps(meta), encoding="utf-8", newline="\n")
    return meta


def _map_fields(case: Path, init_from: Path) -> None:
    of.foam(f"mapFields {Path(init_from).resolve()} -consistent -sourceTime latestTime",
            case, "log.mapFields", mounts=[Path(init_from).resolve()])


def solve_level(case: Path, re_: float, n_arc: int, end_time: int, n_proc: int,
                t0: float | None = None, solve: bool = True) -> dict:
    """Solve the set-up *case* in chunks until converged or *end_time*
    (with *solve*; without, only read it), and return the level's
    values.  *t0*: when the level's wall time started."""
    t0 = time.monotonic() if t0 is None else t0
    setup = case / "setup.json"
    meta = json.loads(setup.read_text(encoding="utf-8"))
    hist_path = case / "f_history.json"
    hist = json.loads(hist_path.read_text(encoding="utf-8")) if hist_path.exists() else []
    converged = bool(hist) and hist[-1]["converged"]
    while solve and not converged and _latest_step(case) < end_time:
        stop = min(_latest_step(case) + CHUNK, end_time)
        _set_end_time(case, stop)
        try:
            log = of.run_solver(case, "simpleFoam", n_proc=n_proc)
        except BaseException:              # stopped: keep its log for solve_s (task 0175)
            part = case / "log.simpleFoam"
            if part.exists():
                with open(case / "log.simpleFoam.stopped", "a", encoding="utf-8",
                          newline="\n") as out:
                    out.write(part.read_text(encoding="utf-8", errors="replace"))
            raise
        with open(case / "log.simpleFoam.all", "a", encoding="utf-8", newline="\n") as out:
            out.write(log)
        converged = "solution converged in" in log
        _purge(case)
        fr = friction(*_fields(case))
        hist.append({"step": _latest_step(case), "f": fr["f_per_pair"][GATED_PAIR],
                     "converged": converged})
        hist_path.write_text(json.dumps(hist), encoding="utf-8", newline="\n")
        meta["wall_s"] += time.monotonic() - t0
        t0 = time.monotonic()
        setup.write_text(json.dumps(meta), encoding="utf-8", newline="\n")
        print(f"[re={re_} n_arc={n_arc}] step {hist[-1]['step']}: f {hist[-1]['f']:.6f}"
              + (", converged" if converged else ""), flush=True)
    fr = friction(*_fields(case))
    meta["wall_s"] += time.monotonic() - t0
    return {"re": re_, "n_arc": n_arc, "cells": meta["cells"],
            "layers_per_turn": LAYERS_PER_TURN[n_arc], "area_ratio": area_ratio(n_arc),
            "min_scaled_jacobian": meta["sj"], **meta["counts"],
            **{f"check_{k}": v for k, v in meta["check"].items()},
            "steps": _latest_step(case), "converged": converged,
            **fr, **derived(re_, fr), "init_from": meta["init_from"],
            "wall_s": meta["wall_s"], "f_history": hist}


def derived(re_: float, fr: dict) -> dict:
    """f and the numbers derived from it, from :func:`friction`'s turn
    means: what a volunteer's level is rechecked against."""
    f = fr["f_per_pair"][GATED_PAIR]
    re_b = re_ * fr["u_bulk_per_pair"][GATED_PAIR] / U_B         # ν = U_B d / re_
    return {"re_bulk": re_b, "f": f, "f_ito": ito(re_b), "f_err_ito": f / ito(re_b) - 1,
            "fc_over_fs": f / (64 / re_b),
            "turn_agreement": fr["f_per_pair"][-1] / fr["f_per_pair"][GATED_PAIR] - 1}


def _latest_step(case: Path) -> int:
    return int(float(of.latest_time(case).name))


def _purge(case: Path) -> None:
    """Delete every time but 0 and the latest.  ``purgeWrite`` can't: it
    forgets the times of earlier solver runs (docs/integrations/openfoam.md)."""
    latest = of.latest_time(case)
    for d in case.iterdir():
        if d.is_dir() and d != latest and d.name != "0" and re.fullmatch(r"[\d.e+-]+", d.name):
            house.tidy(d)


def _set_end_time(case: Path, end: int) -> None:
    path = case / "system/controlDict"
    text = re.sub(r"^endTime\s+\d+;", f"endTime         {end};",
                  path.read_text(encoding="utf-8"), count=1, flags=re.M)
    path.write_text(text, encoding="utf-8", newline="\n")


# --- analysis -----------------------------------------------------------------

def analyse(levels: list[dict]) -> dict:
    """Richardson on f at each Re (n_arc 12, 16, 24: ratios 4/3, 1.5)."""
    out = {}
    for re_ in RES:
        rows = sorted((r for r in levels if r["re"] == re_ and r["n_arc"] in LEVELS),
                      key=lambda r: r["n_arc"])
        if [r["n_arc"] for r in rows] == list(LEVELS):
            out[str(re_)] = conv.richardson(*(r["f"] for r in rows),
                                            r21=LEVELS[2] / LEVELS[1], r32=LEVELS[1] / LEVELS[0])
    return out


def table(levels: list[dict]) -> str:
    lines = ["| Re | n_arc | cells | f per turn pair | f (gated pair) | Ito | vs Ito | "
             "fc/fs | steps |", "|---|---|---|---|---|---|---|---|---|"]
    for r in sorted(levels, key=lambda r: (r["re"], r["n_arc"])):
        pairs = ", ".join(f"{x:.5f}" for x in r["f_per_pair"])
        lines.append(f"| {r['re']} | {r['n_arc']} | {r['cells']} | {pairs} | {r['f']:.5f} | "
                     f"{r['f_ito']:.5f} | {r['f_err_ito']:+.2%} | {r['fc_over_fs']:.3f} | "
                     f"{r['steps']} |")
    return "\n".join(lines)


def recheck(data: dict) -> list[dict]:
    """The gates from ``results.json`` (task 0075, design answer Q2): the
    spline within 0.1 % of d of the helix; at each Re, f converging and,
    at the finest level, within 5 % of Ito.  The digitised measured
    points (Fig. 12) and the turn-to-turn agreement are reported."""
    dev = data["extra"]["spline_deviation"]
    out = [stored.row(f"spline vs helix, {dev['points_per_turn']} points per turn",
                      gate=f"within {DEV_LIMIT:.1%} of d", ok=dev["max_over_d"] <= DEV_LIMIT,
                      value=f"{dev['max_over_d']:.2e} d")]
    rich = analyse(data["levels"])
    for re_ in RES:
        r = rich.get(str(re_))
        if r is not None:
            out.append(stored.row(f"Re {re_}: f (n_arc {', '.join(map(str, LEVELS))})", rich=r,
                                  gate="converging",
                                  ok=r["status"] == "converging",
                                  value=f"GCI {r['gci_fine']:.2%}" if r["gci_fine"] is not None
                                  else r["status"], note=r["note"]))
        rows = [lv for lv in data["levels"] if lv["re"] == re_ and lv["n_arc"] in LEVELS]
        if rows:
            lv = max(rows, key=lambda x: x["n_arc"])
            out.append(stored.row(f"Re {re_}: f (n_arc {lv['n_arc']})",
                                  gate=f"within {F_LIMIT:.0%} of Ito",
                                  ok=abs(lv["f_err_ito"]) <= F_LIMIT,
                                  value=f"{lv['f_err_ito']:+.2%}",
                                  note=f"turns 3→4 vs 2→3: {lv['turn_agreement']:+.2%}"))
    return out


def main(argv=None) -> dict:
    ap = argparse.ArgumentParser(description=__doc__.strip().split("\n\n")[0])
    ap.add_argument("--res", nargs="+", type=int, default=list(RES),
                    help='Reynolds numbers to run (default: %(default)s)')
    ap.add_argument("--levels", nargs="+", type=int, default=list(LEVELS),
                    help="meshes, by n_arc, the cells around a quarter of the tube (default: %(default)s; 24 starts from 16's mapped result)")
    ap.add_argument("--work", type=Path, default=HERE / "work",
                    help="folder for each level's OpenFOAM case (default: validation/helical_pipe/work/, not committed); a level's case is deleted once its results are stored, unless --keep-work")
    ap.add_argument("--end-time", type=int, default=END_TIME,
                    help="the solver's last iteration (default %(default)s); the solve stops earlier once its residuals converge")
    ap.add_argument("--np", type=int, default=1, dest="n_proc",
                    help="MPI processes per solve (check other runs first, CLAUDE.md)")
    stored.add_arguments(ap, HERE)
    stored.add_openfoam_argument(ap, of.V2406)
    args = ap.parse_args(argv)
    of.set_runner(args.openfoam)
    store = stored.Store(args.json, "helical_pipe")
    store.put_extra("reference", "De Amicis et al. (2014), the SIET coil; Ito (1959) as their eq. (2)")
    store.put_extra("spline_deviation", spline_deviation())
    for re_ in args.res:
        for n_arc in args.levels:
            r = stored.run_level(store, f"re{re_}_n{n_arc}",
                                 lambda re_=re_, n_arc=n_arc: _mapped_level(store, re_, n_arc, args),
                                 args.work / f"re{re_}_n{n_arc}", args.keep_work)
            print(table([r]), flush=True)
    rich = analyse(store.levels())
    store.put_extra("richardson_f", rich)
    print(table(store.levels()), flush=True)
    return rich


def _mapped_level(store, re_: int, n_arc: int, args) -> dict:
    """Level (re_, n_arc), started from its ``MAP_FROM`` level's field if
    it has one.  That source is solved again in ``work/`` and deleted
    afterwards; its f against the stored level's is kept in extras."""
    src_n_arc = MAP_FROM.get(n_arc)
    if src_n_arc is None:
        return run_level(re_, n_arc, args.work, args.end_time, args.n_proc)
    target = args.work / f"re{re_}_n{n_arc}"
    src = args.work / f"re{re_}_n{src_n_arc}_source"
    if not (target / "setup.json").exists():          # not yet mapped: solve the source
        s = run_level(re_, src_n_arc, args.work, args.end_time, args.n_proc, case=src)
        ref = store.level(f"re{re_}_n{src_n_arc}")
        sources = dict(store.data.get("extra", {}).get("map_sources", {}))
        sources[f"re{re_}_n{n_arc}"] = {
            "n_arc": src_n_arc, "steps": s["steps"], "converged": s["converged"], "f": s["f"],
            "wall_s": s["wall_s"],
            "f_vs_stored": None if ref is None else s["f"] / ref["f"] - 1}
        store.put_extra("map_sources", sources)
        print(f"[re={re_} n_arc={src_n_arc} source] f {s['f']:.5f}, {s['steps']} steps, "
              f"{s['wall_s'] / 60:.0f} min", flush=True)
    try:
        return run_level(re_, n_arc, args.work, args.end_time, args.n_proc, init_from=src)
    finally:
        # the source is needed only until the target is mapped (setup.json)
        if not args.keep_work and (target / "setup.json").exists():
            house.tidy(src)


# --- volunteer runs (validation/volunteer.py; decision 0044) -----------------
# The tool calls these with a run directory *d*: the level's case in
# d/case, a mapped level's source in d/source until it is mapped.

def _parse(level: str) -> tuple[int, int]:
    """(Re, n_arc) of a level name such as ``re3000_n24``."""
    m = re.fullmatch(r"re(\d+)_n(\d+)", level)
    if not m or int(m[1]) not in RES or int(m[2]) not in LAYERS_PER_TURN:
        raise ValueError(f"helical_pipe has no level {level!r}: re<{'|'.join(map(str, RES))}>"
                         f"_n<{'|'.join(map(str, LAYERS_PER_TURN))}>")
    return int(m[1]), int(m[2])


def check_level(level: str) -> None:
    """Raise ``ValueError`` unless this driver can build *level* (the
    tool asks before anything else: no gmsh, no OpenFOAM)."""
    _parse(level)


def prepare(level: str, d: Path, mesh_only: bool = False) -> dict:
    """Mesh *level*, and unless *mesh_only*, set up its case (and its
    mapped start's source case).  Returns ``{"msh": path}``, the mesh as
    written, which the tool hashes and deletes, and ``check``."""
    re_, n_arc = _parse(level)
    d.mkdir(parents=True, exist_ok=True)
    if mesh_only:
        msh = d / f"{level}.msh"
        with Session(f"helix-{re_}-{n_arc}"):
            assembly(n_arc).write_openfoam(str(msh))
        return {"msh": msh, "check": None}
    meta = setup_level(d / "case", re_, n_arc, END_TIME, keep_msh=True)
    if n_arc in MAP_FROM:
        setup_level(d / "source", re_, MAP_FROM[n_arc], END_TIME)
    return {"msh": d / "case" / "mesh.msh", "check": meta["check"]}


def run(level: str, d: Path, n_proc: int) -> None:
    """Solve *level* in *d*, resumably: a mapped level's source first,
    then the mapping (the source is deleted), then the level."""
    re_, n_arc = _parse(level)
    case, src = d / "case", d / "source"
    meta = json.loads((case / "setup.json").read_text(encoding="utf-8"))
    if n_arc in MAP_FROM and meta["init_from"] is None:
        s = solve_level(src, re_, MAP_FROM[n_arc], END_TIME, n_proc)
        ref = stored.Store(HERE / "results.json", "helical_pipe").level(
            f"re{re_}_n{MAP_FROM[n_arc]}")
        (d / "source.json").write_text(json.dumps({
            "n_arc": MAP_FROM[n_arc], "steps": s["steps"], "converged": s["converged"],
            "f": s["f"], "wall_s": s["wall_s"], "solve_s": _clock(src),
            "f_vs_stored": None if ref is None else s["f"] / ref["f"] - 1}), encoding="utf-8", newline="\n")
        _map_fields(case, src)
        meta["init_from"] = f"n_arc {MAP_FROM[n_arc]}, mapped"
        (case / "setup.json").write_text(json.dumps(meta), encoding="utf-8", newline="\n")
        # cleanup only, as in main(): under OneDrive, Windows may refuse to
        # remove an emptied directory it has synced ([WinError 5]; task 0173)
        house.tidy(src)
    solve_level(case, re_, n_arc, END_TIME, n_proc)


def _clock(case: Path) -> float | None:
    """The solver time of *case*'s chunks: each chunk's last ``ClockTime``
    (every chunk starts the solver again, so its clock from zero), over
    ``log.simpleFoam.all`` (the finished chunks) and
    ``log.simpleFoam.stopped`` (chunks stopped part-way: their last
    ``ClockTime`` line).  None when neither log has one."""
    chunks = []
    for name in ("log.simpleFoam.all", "log.simpleFoam.stopped"):
        path = case / name
        if path.exists():
            text = path.read_text(encoding="utf-8", errors="replace")
            chunks += re.split(r"(?m)^(?=Exec\s*:)", text)
    return stored.clock_s(*chunks)


def solve_s(level: str, d: Path) -> float | None:
    """The run's solver time (task 0175): the level's chunks, plus a mapped
    start's, which ``source.json`` keeps (its directory is deleted)."""
    _parse(level)
    own = _clock(d / "case")
    src = d / "source.json"
    before = json.loads(src.read_text(encoding="utf-8")).get("solve_s") if src.exists() else None
    return None if own is None and before is None else (own or 0.0) + (before or 0.0)


def collect(level: str, d: Path) -> dict:
    """The finished level's values as :func:`run_level` returns them, and
    the extras to merge (the mapped start's source).  Refuses a level
    that is still running."""
    re_, n_arc = _parse(level)
    values = solve_level(d / "case", re_, n_arc, END_TIME, 1, solve=False)
    if not values["converged"] and values["steps"] < END_TIME:
        raise ValueError(f"{level} isn't finished (step {values['steps']}, not converged): "
                         "run the job again; it resumes")
    src = d / "source.json"
    extra = ({"map_sources": {level: json.loads(src.read_text(encoding="utf-8"))}}
             if src.exists() else {})
    return {"values": values, "extra": extra}


def recompute(values: dict) -> dict:
    """What a level's stored numbers must equal, recomputed from its turn
    means and counts (``check`` compares them)."""
    fr = {k: values[k] for k in ("turn_mean_p", "u_bulk_per_turn")}
    ub = [0.5 * (a + b) for a, b in zip(fr["u_bulk_per_turn"], fr["u_bulk_per_turn"][1:])]
    f = [(a - b) * D / (L_TURN * 0.5 * u ** 2)
         for a, b, u in zip(fr["turn_mean_p"], fr["turn_mean_p"][1:], ub)]
    fr.update(u_bulk_per_pair=ub, f_per_pair=f)
    n_arc = values["n_arc"]
    return {"cells": assembly(n_arc).cell_count(), "layers_per_turn": LAYERS_PER_TURN[n_arc],
            "area_ratio": area_ratio(n_arc), "u_bulk_per_pair": ub, "f_per_pair": f,
            **derived(values["re"], fr)}


if __name__ == "__main__":
    main()
