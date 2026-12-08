"""The stenosis's OpenFOAM stages: setup, run, extract (task 0213).

``setup``: gmshToFoam with the boundary roles, checkMesh, pimpleFoam's
dictionaries (laminar, from rest) and the parabolic inlet at the face
centres.  ``run``: pimpleFoam in chunks of ``time.stop.chunk`` until the
state stops changing, each chunk's state measured from the extract's
samples.  ``extract``: the cells' axial velocity, the wall faces with
their cells' velocity, the inlet and outlet fluxes, at the last state;
``solver.json``.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from hexmesh.study import openfoam as of                       # noqa: E402

CASE = "case"


def _load(name: str, path: Path):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


pois = _load("poiseuille_openfoam", ROOT / "validation/poiseuille/openfoam.py")

U0 = """dimensions      [0 1 -1 0 0 0 0];
internalField   uniform (0 0 0);
boundaryField
{
    fluid_inlet  { type fixedValue; value uniform (0 0 0); }
    fluid_outlet { type zeroGradient; }
    fluid_wall   { type noSlip; }
}
"""


CONTROL = """application     pimpleFoam;
startFrom       latestTime;
startTime       0;
stopAt          endTime;
endTime         {end_time:g};
deltaT          {delta_t:g};
adjustTimeStep  yes;
maxCo           0.8;
writeControl    adjustableRunTime;
writeInterval   {chunk:g};
purgeWrite      2;
writeFormat     ascii;
writePrecision  12;
writeCompression off;
timeFormat      general;
timePrecision   8;
runTimeModifiable false;
"""

# the Poiseuille case's schemes, in time (Euler) and without `bounded`
SCHEMES = pois.SCHEMES.replace("default steadyState;", "default Euler;").replace(
    "bounded Gauss", "Gauss")

# the Poiseuille case's solvers for the final correctors too; no relaxation
SOLUTION = """solvers
{
    "(p|pFinal)"
    {
        solver          GAMG;
        smoother        GaussSeidel;
        tolerance       1e-09;
        relTol          0.05;
    }
    "(U|UFinal)"
    {
        solver          smoothSolver;
        smoother        symGaussSeidel;
        tolerance       1e-10;
        relTol          0.1;
    }
}
PIMPLE
{
    nOuterCorrectors 1;
    nCorrectors     2;
    nNonOrthogonalCorrectors 0;
}
"""


def write_case(case: Path, problem: dict, end_time: float, delta_t: float) -> None:
    """pimpleFoam, laminar, from rest (the inlet value is set by
    ``parabolic_inlet`` after conversion)."""
    for d in ("0", "constant", "system"):
        (case / d).mkdir(parents=True, exist_ok=True)
    files = {
        "system/controlDict": of.header("dictionary", "controlDict", "system")
        + CONTROL.format(end_time=end_time, delta_t=delta_t, chunk=problem["time"]["stop"]["chunk"]),
        "system/fvSchemes": of.header("dictionary", "fvSchemes", "system") + SCHEMES,
        "system/fvSolution": of.header("dictionary", "fvSolution", "system") + SOLUTION,
        "constant/transportProperties": of.header("dictionary", "transportProperties",
                                                  "constant")
        + f"transportModel  Newtonian;\nnu              {of.num(problem['fluid']['kinematic_viscosity'])};\n",
        "constant/turbulenceProperties": of.header("dictionary", "turbulenceProperties",
                                                   "constant")
        + "simulationType  laminar;\n",
        "0/U": of.header("volVectorField", "U", "0") + U0,
        "0/p": of.header("volScalarField", "p", "0") + pois.P0,
    }
    for name, text in files.items():
        (case / name).write_text(text, encoding="utf-8", newline="\n")


def set_end_time(case: Path, end_time: float) -> None:
    path = case / "system/controlDict"
    path.write_text(re.sub(r"^endTime\s+\S+;", f"endTime         {end_time:g};",
                           path.read_text(encoding="utf-8"), flags=re.M), encoding="utf-8", newline="\n")


def parabolic_inlet(case: Path, u_mean: float, r_pipe: float) -> float:
    """Replace the uniform inlet value in 0/U by a parabolic profile at the
    inlet face centres, scaled so its discrete flow rate is u_mean · A_mesh.
    Returns the scale (1 + the discrete-flow correction)."""
    mesh = case / "constant/polyMesh"
    pts, faces = of.read_points(mesh / "points"), of.read_faces(mesh / "faces")
    ids = of.read_patch_faces(mesh / "boundary", "fluid_inlet")
    c, sf = of.face_geometry(pts, [faces[i] for i in ids])
    a = np.linalg.norm(sf, axis=1)
    r = np.hypot(c[:, 1], c[:, 2])
    u = 2 * u_mean * (1 - (r / r_pipe) ** 2)
    scale = u_mean * a.sum() / float((u * a).sum())
    u *= scale
    values = "\n".join(f"({v:.12g} 0 0)" for v in u)
    path = case / "0/U"
    text = path.read_text(encoding="utf-8")
    text = re.sub(r"fluid_inlet\s*\{[^}]*\}",
                  f"fluid_inlet  {{ type fixedValue; value nonuniform List<vector>\n"
                  f"{len(u)}\n(\n{values}\n); }}", text)
    path.write_text(text, encoding="utf-8", newline="\n")
    return scale


def setup(d: Path, problem: dict, k: int, remove) -> None:
    """The case in ``d/case``; ``d/setup.json`` holds checkMesh's facts and
    the inlet's scale."""
    d = Path(d)
    case = d / CASE
    remove(case)
    case.mkdir(parents=True)
    mesh = json.loads((d / "mesh.json").read_text(encoding="utf-8"))
    stop, geo = problem["time"]["stop"], problem["geometry"]
    # first step well under Co 0.8 at the throat (u ≈ 8, cell ≈ L/(36k));
    # adjustTimeStep grows it
    write_case(case, problem, min(stop["chunk"], stop["max_time"]),
               delta_t=0.1 * geo["constriction"]["length"] / (36 * k) / 8)
    msh = (d / mesh["files"]["gmsh2"]).resolve()
    # every hex right-handed: skip gmshToFoam's orientation test (task 0108)
    retyped = of.convert(case, msh, keep_orientation=mesh["quality"]["min_scaled_jacobian"] > 0)
    check = of.foam("checkMesh", case, log="log.checkMesh")
    scale = parabolic_inlet(case, problem["boundaries"]["fluid_inlet"]["value"],
                            geo["diameter"] / 2)
    (d / "setup.json").write_text(json.dumps({
        "cells_foam": int(re.search(r"cells:\s+(\d+)", check).group(1)),
        "mesh_ok": "Mesh OK." in check, "retyped": retyped,
        "max_non_orthogonality": float(
            re.search(r"non-orthogonality Max: ([\d.e+-]+)", check).group(1)),
        "max_skewness": float(re.search(r"Max skewness = ([\d.e+-]+)", check).group(1)),
        "inlet_scale": scale,
    }, indent=1), encoding="utf-8", newline="\n")


def samples(d: Path, problem: dict, write_samples, out: Path) -> float:
    """``out/samples/*.csv`` at the case's latest time; returns that time."""
    case = Path(d) / CASE
    mesh = case / "constant/polyMesh"
    pts, faces = of.read_points(mesh / "points"), of.read_faces(mesh / "faces")
    owner, neigh = of.read_labels(mesh / "owner"), of.read_labels(mesh / "neighbour")
    fc, sf = of.face_geometry(pts, faces)
    cc, _ = of.cell_geometry(fc, sf, owner, neigh, int(owner.max()) + 1)
    t = of.latest_time(case)
    U = of.read_internal(t / "U", 3)
    s = problem["samples"]
    out = Path(out) / "samples"
    write_samples(out / "cells.csv", s["cells"]["columns"],
                  zip(cc[:, 0], cc[:, 1], cc[:, 2], U[:, 0]))
    wall = of.read_patch_faces(mesh / "boundary", s["wall"]["group"])
    cell = owner[wall]
    n = sf[wall] / np.linalg.norm(sf[wall], axis=1)[:, None]      # outward
    dist = np.einsum("ij,ij->i", fc[wall] - cc[cell], n)
    uw = U[cell]
    write_samples(out / "wall.csv", s["wall"]["columns"],
                  zip(fc[wall, 0], fc[wall, 1], fc[wall, 2], n[:, 0], n[:, 1], n[:, 2], dist,
                      uw[:, 0], uw[:, 1], uw[:, 2]))
    for name in ("inlet", "outlet"):
        ids = of.read_patch_faces(mesh / "boundary", s[name]["group"])
        phi = of.read_patch_values(t / "phi", s[name]["group"])
        write_samples(out / f"{name}.csv", s[name]["columns"],
                      zip(fc[ids, 0], fc[ids, 1], fc[ids, 2], phi))
    return float(t.name)


def run(d: Path, problem: dict, n_proc: int, write_samples, measure, change, tidy,
        march) -> None:
    """pimpleFoam in chunks (*march*, the shared loop:
    ``validation/tools/march.py``) until two successive states agree:
    *measure(probe, time)* is the state from samples written to *probe*,
    *change(prev, cur)* the relative changes.  ``run.json``: the march;
    ``chunks.json`` its rows so far, read back on a restart."""
    d = Path(d)
    case = d / CASE
    stop = problem["time"]["stop"]
    chunk, max_time = stop["chunk"], stop["max_time"]
    probe = d / "probe"

    def one(rows: list) -> dict:
        end = min(rows[-1]["end"] + chunk, max_time) if rows else min(chunk, max_time)
        set_end_time(case, end)
        of.run_solver(case, "pimpleFoam", n_proc=n_proc, log=f"log.pimpleFoam.{end:g}")
        state = measure(probe, samples(d, problem, write_samples, probe))
        row = {"end": end, "state": state, "change": None, "steady": False}
        if rows:
            row["change"] = {"time": state["time"], **change(rows[-1]["state"], state)}
            print(f"[{d.name}] t = {end:g}: {json.dumps(row['change'])}", flush=True)
            row["steady"] = all(v < stop["steady_change"] for k_, v in row["change"].items()
                                if k_ != "time")
        return row

    def after(rows: list, done: bool) -> None:
        if not done:                     # the last chunk keeps every time it wrote
            prune(case, keep=2, tidy=tidy)

    # chunks.json: a stopped run resumes after its last chunk (a volunteer's
    # k5 takes days; task 0197), as pimpleFoam starts from the latest time
    rows = march(one, stop=lambda r: bool(r) and r[-1]["steady"],
                 limit=lambda r: bool(r) and r[-1]["end"] >= max_time, after=after,
                 record=d / "chunks.json")
    states = [r["state"] for r in rows]
    changes = [r["change"] for r in rows[1:]]
    steady, end = rows[-1]["steady"], rows[-1]["end"]
    tidy(probe)
    (d / "run.json").write_text(json.dumps({
        "steady": steady, "end_time": end,
        # the first state of the steady pair: the flow was steady from there
        "time_to_steady": states[-2]["time"] if steady else None,
        "changes": changes,
    }, indent=1), encoding="utf-8", newline="\n")


def _logs(case: Path) -> list[str]:
    """The chunks' logs, in order."""
    chunk = re.compile(r"log\.pimpleFoam\.([\d.e+-]+)")    # not the parallel run's .decomposePar, …
    paths = sorted((p for p in case.glob("log.pimpleFoam.*") if chunk.fullmatch(p.name)),
                   key=lambda p: float(chunk.fullmatch(p.name).group(1)))
    return [p.read_text(encoding="utf-8", errors="replace") for p in paths]


def extract(d: Path, problem: dict, write_samples) -> None:
    """``samples/*.csv`` at the last state, and ``solver.json``."""
    d = Path(d)
    time = samples(d, problem, write_samples, d)
    logs = _logs(d / CASE)
    hist = residuals("".join(logs))
    facts = json.loads((d / "setup.json").read_text(encoding="utf-8"))
    march = json.loads((d / "run.json").read_text(encoding="utf-8"))
    (d / "solver.json").write_text(json.dumps({
        **facts, **march, "time": time,
        "time_steps": sum(len(re.findall(r"^Time = ", lg, re.M)) for lg in logs),
        "exec_time": sum(float(re.findall(r"ExecutionTime = ([\d.e+-]+) s", lg)[-1])
                         for lg in logs),
        "final_residuals": {f: v[-1] for f, v in hist.items()},
        "residual_history": {f: v[::max(1, len(v) // 200)] for f, v in hist.items()},
    }, indent=1), encoding="utf-8", newline="\n")


def prune(case: Path, keep: int, tidy) -> None:
    """Drop all but the last *keep* time directories, reconstructed and
    per processor (purgeWrite counts only one run's writes, and every
    chunk is a run)."""
    for root in [case, *case.glob("processor*")]:
        times = sorted((d for d in root.iterdir() if d.is_dir() and d.name != "0"
                        and re.fullmatch(r"[\d.e+-]+", d.name)), key=lambda d: float(d.name))
        for d in times[:-keep]:
            tidy(d)


def residuals(log: str) -> dict[str, list[float]]:
    """Initial residual per time step of p and each U component (the first
    solve of each field in a step)."""
    out: dict[str, list[float]] = {}
    for block in re.split(r"^Time = \S+$", log, flags=re.M)[1:]:
        seen = set()
        for f, v in re.findall(r"Solving for (\w+), Initial residual = ([\d.e+-]+)", block):
            if f not in seen:
                seen.add(f)
                out.setdefault(f, []).append(float(v))
    return out


