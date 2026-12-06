"""Womersley's OpenFOAM stages: setup, run, extract (task 0213).

``setup``: gmshToFoam with the boundary roles, checkMesh, pimpleFoam's
dictionaries, the exact initial field at the start time, the inlet's
``boundaryData`` and the measurement planes' face zones (topoSet).  A
level with Δt halved starts instead from its base level's last state, the
sibling directory ``../<base>/case`` (run the base level first, and keep
it).  ``run``: one period at a time until periodic, the inlet's
``boundaryData`` written ahead at every solver time step; each period's
planes are sampled to judge it, and the periods before the last are
deleted.  ``extract``: the planes at every write of the last period;
``solver.json``.
"""
from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from hexmesh.study import openfoam as of                       # noqa: E402
from hexmesh.study.openfoam import (                           # noqa: E402
    cell_geometry, convert, face_geometry, foam, header as _header, read_faces, read_labels,
    read_internal, read_patch_faces, read_points, read_zone,
)

CASE = "case"
INLET = "fluid_inlet"

CONTROL = """application     pimpleFoam;
startFrom       latestTime;
startTime       {t0};
stopAt          endTime;
endTime         {end};
deltaT          {dt};
writeControl    timeStep;
writeInterval   {write};
purgeWrite      0;
writeFormat     ascii;
writePrecision  12;
writeCompression off;
timeFormat      fixed;
timePrecision   9;
runTimeModifiable false;
adjustTimeStep  no;
"""

# second order in space (the Poiseuille case's limited scheme) and time
SCHEMES = """ddtSchemes      { default backward; }
gradSchemes     { default Gauss linear; }
divSchemes
{
    default         none;
    div(phi,U)      Gauss limitedLinearV 1;
    div((nuEff*dev2(T(grad(U))))) Gauss linear;
}
laplacianSchemes { default Gauss linear corrected; }
interpolationSchemes { default linear; }
snGradSchemes   { default corrected; }
"""

SOLUTION = """solvers
{
    p     { solver GAMG; smoother GaussSeidel; tolerance 1e-10; relTol 0.01; }
    pFinal { $p; relTol 0; }
    U     { solver smoothSolver; smoother symGaussSeidel; tolerance 1e-12; relTol 0; }
    UFinal { $U; }
}
PIMPLE
{
    momentumPredictor yes;
    nOuterCorrectors 1;
    nCorrectors     3;
    nNonOrthogonalCorrectors 1;
}
"""

ZONE = """    {{ name {n}Set; type faceSet; action new; source boxToFace;
      box ({x0} -1 -1) ({x1} 1 1); }}
    {{ name {n}; type faceZoneSet; action new; source setToFaceZone;
      faceSet {n}Set; }}"""

U0 = """dimensions      [0 1 -1 0 0 0 0];
internalField   nonuniform List<vector>
{n}
(
{values}
);
boundaryField
{{
    fluid_inlet
    {{
        type            timeVaryingMappedFixedValue;
        mapMethod       nearest;
        offset          (0 0 0);
        value           uniform (0 0 0);
    }}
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



def _vectors(a) -> str:
    return "\n".join(f"({of.num(x)} {of.num(y)} {of.num(z)})" for x, y, z in a)


def time_name(t: float) -> str:
    return f"{t:.9f}"


def mesh_geometry(case: Path):
    mesh = case / "constant/polyMesh"
    pts, faces = read_points(mesh / "points"), read_faces(mesh / "faces")
    owner, neigh = read_labels(mesh / "owner"), read_labels(mesh / "neighbour")
    fc, sf = face_geometry(pts, faces)
    return mesh, pts, faces, owner, neigh, fc, sf


def _planes(problem: dict) -> dict:
    return {n: s["point"][0] for n, s in problem["samples"].items() if s["kind"] == "plane"}


def write_case(case: Path, problem: dict, timing: dict, exact_u) -> None:
    """Dictionaries, the exact initial field at the start, and the inlet's
    boundaryData for the first period (so the BC's linear time
    interpolation is exact at each step)."""
    t0, dt, steps = timing["t0"], timing["dt"], timing["steps"]
    d = problem["geometry"]["diameter"]
    for sub in ("0", "constant", "system"):
        (case / sub).mkdir(parents=True, exist_ok=True)
    write = steps // problem["time"]["stop"]["writes_per_period"]
    files = {
        "system/controlDict": _header("dictionary", "controlDict", "system")
        + CONTROL.format(t0=of.num(t0), end=of.num(t0 + timing["period"]), dt=of.num(dt),
                         write=write),
        "system/fvSchemes": _header("dictionary", "fvSchemes", "system") + SCHEMES,
        "system/fvSolution": _header("dictionary", "fvSolution", "system") + SOLUTION,
        "system/topoSetDict": _header("dictionary", "topoSetDict", "system")
        + "actions\n(\n" + "\n".join(ZONE.format(n=n, x0=x - 1e-3 * d, x1=x + 1e-3 * d)
                                     for n, x in _planes(problem).items()) + "\n);\n",
        "constant/transportProperties": _header("dictionary", "transportProperties", "constant")
        + f"transportModel  Newtonian;\nnu              {of.num(problem['fluid']['kinematic_viscosity'])};\n",
        "constant/turbulenceProperties": _header("dictionary", "turbulenceProperties", "constant")
        + "simulationType  laminar;\n",
        "constant/momentumTransport": _header("dictionary", "momentumTransport", "constant")
        + "simulationType  laminar;\n",
    }
    for name, text in files.items():
        (case / name).write_text(text, encoding="utf-8", newline="\n")
    mesh, pts, faces, owner, neigh, fc, sf = mesh_geometry(case)
    cc, _ = cell_geometry(fc, sf, owner, neigh, int(owner.max()) + 1)
    u0 = np.zeros_like(cc)
    u0[:, 0] = exact_u(np.hypot(cc[:, 1], cc[:, 2]), t0)
    start = case / time_name(t0)
    start.mkdir(exist_ok=True)
    (start / "U").write_text(_header("volVectorField", "U", time_name(t0))
                             + U0.format(n=len(u0), values=_vectors(u0)), encoding="utf-8",
                             newline="\n")
    (start / "p").write_text(_header("volScalarField", "p", time_name(t0)) + P0,
                             encoding="utf-8", newline="\n")
    xi = fc[np.array(read_patch_faces(mesh / "boundary", INLET))]
    bd = case / "constant/boundaryData" / INLET
    bd.mkdir(parents=True, exist_ok=True)
    (bd / "points").write_text(_header("vectorField", "points") + f"{len(xi)}\n(\n"
                               + _vectors(xi) + "\n)\n", encoding="utf-8", newline="\n")
    write_inlet(case, xi, [t0 + i * dt for i in range(steps + 1)], exact_u)


def write_inlet(case: Path, xi, times, exact_u) -> None:
    bd = case / "constant/boundaryData" / INLET
    r = np.hypot(xi[:, 1], xi[:, 2])
    for t in times:
        d = bd / time_name(t)
        if d.exists():
            continue
        d.mkdir()
        u = np.zeros_like(xi)
        u[:, 0] = exact_u(r, t)
        (d / "U").write_text(_header("vectorField", "U") + f"{len(u)}\n(\n" + _vectors(u)
                             + "\n)\n", encoding="utf-8", newline="\n")


def patch_vectors(path: Path, patch: str) -> np.ndarray:
    """A patch's nonuniform vector ``value`` list (``read_patch_values``
    reads scalars only)."""
    text = of._strip_header(path.read_text(encoding="utf-8"))
    j = text.index("boundaryField")
    j += re.search(rf"^\s*{patch}\s*\{{", text[j:], re.M).end()
    k = re.compile(r"(?<!\w)value\s").search(text, j).start()
    _, body = of._list_body(text, k)
    return np.array(body.replace("(", " ").replace(")", " ").split(), float).reshape(-1, 3)


def _time_dirs(case: Path) -> list[Path]:
    return sorted((d for d in case.iterdir() if re.fullmatch(r"[\d.]+", d.name)
                   and (d / "U").exists()), key=lambda d: float(d.name))


def warm_start(src: Path, case: Path, dt: float) -> float:
    """*case* from *src*'s mesh, dictionaries and last state (with its
    old-time fields, so ``backward`` restarts exactly), at time step *dt*.
    Returns the start time: a whole number of periods after T0, so the
    phases stay on the samples."""
    last = _time_dirs(src)[-1]
    shutil.copytree(src, case, ignore=lambda d, names: [
        n for n in names if Path(d) == src and (re.fullmatch(r"[\d.]+", n)
                                                or n.startswith(("processor", "log.")))])
    shutil.rmtree(case / "constant/boundaryData/fluid_inlet")
    (case / "constant/boundaryData/fluid_inlet").mkdir()
    shutil.copy(src / "constant/boundaryData/fluid_inlet/points",
                case / "constant/boundaryData/fluid_inlet/points")
    shutil.copytree(last, case / last.name)
    tfile = case / last.name / "uniform/time"
    # a restart takes deltaT from uniform/time, not controlDict; deltaT0
    # stays the old step, which backward handles
    tfile.write_text(re.sub(r"^(deltaT\s+)[^;]+;", rf"\g<1>{dt};", tfile.read_text(encoding="utf-8"),
                            count=1, flags=re.M), encoding="utf-8", newline="\n")
    return float(last.name)


def setup(d: Path, problem: dict, timing: dict, exact_u, remove) -> None:
    """The case in ``d/case``; ``d/setup.json`` holds checkMesh's facts
    and the march's start.  *timing*: ``t0``, ``period``, ``steps`` (per
    period), ``dt``, and ``base`` for a warm start."""
    d = Path(d)
    case = d / CASE
    remove(case)
    facts = {"steps_per_period": timing["steps"], "dt": timing["dt"]}
    if timing.get("base"):
        src = d.parent / timing["base"] / CASE
        if not src.exists():
            raise FileNotFoundError(f"{src} isn't there: a level with Δt halved starts from its "
                                    f"base level's last state, so run {timing['base']} first "
                                    "and keep its directory")
        facts.update(start=warm_start(src, case, timing["dt"]), warm_start=True)
    else:
        case.mkdir(parents=True)
        mesh = json.loads((d / "mesh.json").read_text(encoding="utf-8"))
        msh = (d / mesh["files"]["gmsh2"]).resolve()
        sj = mesh["quality"]["min_scaled_jacobian"]
        (case / "system").mkdir(exist_ok=True)       # gmshToFoam needs the dictionaries
        for name, text in (("controlDict", CONTROL.format(t0=of.num(timing["t0"]),
                                                          end=of.num(timing["t0"]),
                                                          dt=of.num(timing["dt"]), write=1)),
                           ("fvSchemes", SCHEMES), ("fvSolution", SOLUTION)):
            (case / "system" / name).write_text(_header("dictionary", name, "system") + text,
                                                encoding="utf-8", newline="\n")
        # every hex right-handed: skip gmshToFoam's orientation test (task 0108)
        retyped = convert(case, msh, keep_orientation=sj > 0)
        check = foam("checkMesh", case, log="log.checkMesh")
        write_case(case, problem, timing, exact_u)
        foam("topoSet", case, log="log.topoSet")
        facts.update(cells_foam=int(re.search(r"cells:\s+(\d+)", check).group(1)),
                     mesh_ok="Mesh OK." in check, retyped=retyped,
                     max_non_orthogonality=float(re.search(
                         r"non-orthogonality Max: ([\d.e+-]+)", check).group(1)),
                     start=timing["t0"], warm_start=False)
    (d / "setup.json").write_text(json.dumps(facts, indent=1), encoding="utf-8", newline="\n")


def _period_dirs(case: Path, start: float, period: float, p: int, dt: float) -> list[Path]:
    """Period *p*'s written times: after its start, up to its end."""
    return [t for t in _time_dirs(case)
            if start + (p - 1) * period + dt / 2 < float(t.name) <= start + p * period + dt / 2]


def samples(d: Path, problem: dict, write_samples, out: Path, times: list[Path]) -> None:
    """``out/samples/<plane>.csv``: each plane's faces at *times*; a face's
    value is the mean of its two cells (uniform axial spacing)."""
    mesh, pts, faces, owner, neigh, fc, sf = mesh_geometry(Path(d) / CASE)
    fields = {t: (read_internal(t / "U", 3), read_internal(t / "p", 1)) for t in times}
    for name, s in problem["samples"].items():
        ids = read_zone(mesh / "faceZones", name)
        a = np.linalg.norm(sf[ids], axis=1)
        rows = []
        for t, (U, p) in fields.items():
            v = (0.5 * (U[owner[ids], 0] + U[neigh[ids], 0]) if s["columns"][-1] == "Ux"
                 else 0.5 * (p[owner[ids]] + p[neigh[ids]]))
            rows += zip([float(t.name)] * len(ids), fc[ids, 0], fc[ids, 1], fc[ids, 2], a, v)
        write_samples(Path(out) / "samples" / f"{name}.csv", s["columns"], rows)


def run(d: Path, problem: dict, timing: dict, n_proc: int, exact_u, write_samples,
        judge, change, tidy, march) -> None:
    """pimpleFoam one period at a time (*march*, the shared loop:
    ``validation/tools/march.py``) until periodic: *judge(probe,
    period_start)* is the period's phase values from its samples in
    *probe*, *change(prev, cur)* their change between periods.
    ``run.json``: the march."""
    d = Path(d)
    case = d / CASE
    facts = json.loads((d / "setup.json").read_text(encoding="utf-8"))
    stop = problem["time"]["stop"]
    start, dt, steps, period = facts["start"], timing["dt"], timing["steps"], timing["period"]
    geom = mesh_geometry(case)
    centres = geom[5][np.array(read_patch_faces(geom[0] / "boundary", INLET))]
    r_in = np.hypot(centres[:, 1], centres[:, 2])
    write = steps // stop["writes_per_period"]
    probe = d / "probe"
    inlet_check = 0.0

    def one(rows: list) -> dict:
        nonlocal inlet_check
        p = len(rows) + 1
        end = start + p * period
        write_inlet(case, centres, [start + i * dt for i in range(p * steps + 1)], exact_u)
        (case / "system/controlDict").write_text(
            _header("dictionary", "controlDict", "system")
            + CONTROL.format(t0=of.num(start), end=of.num(end), dt=of.num(dt), write=write),
            encoding="utf-8", newline="\n")
        log = of.run_solver(case, "pimpleFoam", n_proc=n_proc, log=f"log.pimpleFoam.{p}")
        if "FOAM FATAL" in log:
            raise RuntimeError(f"pimpleFoam failed in period {p}")
        written = _period_dirs(case, start, period, p, dt)
        for t in written:
            inlet_check = max(inlet_check, float(np.abs(
                patch_vectors(t / "U", INLET)[:, 0] - exact_u(r_in, float(t.name))).max()))
        samples(d, problem, write_samples, probe, written)
        row = {"p": p, "phases": judge(probe, start + (p - 1) * period), "change": None}
        if rows:
            row["change"] = change(rows[-1]["phases"], row["phases"])
            print(f"[{d.name}] period {p}: change {row['change']:.2e}", flush=True)
        else:
            print(f"[{d.name}] period {p} done", flush=True)
        return row

    def after(rows: list, done: bool) -> None:
        # keep this period for extract (and its last time for the restart)
        for t in _period_dirs(case, start, period, rows[-1]["p"] - 1, dt):
            tidy(t)

    rows = march(one, stop=lambda r: bool(r) and r[-1]["change"] is not None
                 and r[-1]["change"] < stop["periodic_change"],
                 limit=lambda r: len(r) >= stop["max_periods"], after=after)
    p = rows[-1]["p"]
    changes = [[r["p"], r["change"]] for r in rows[1:]]
    tidy(probe)
    (d / "run.json").write_text(json.dumps({
        "periods": p, "changes": changes, "inlet_applied_err": inlet_check,
    }, indent=1), encoding="utf-8", newline="\n")


def extract(d: Path, problem: dict, timing: dict, write_samples) -> None:
    """``samples/<plane>.csv`` at every write of the last period, and
    ``solver.json``."""
    d = Path(d)
    facts = json.loads((d / "setup.json").read_text(encoding="utf-8"))
    march = json.loads((d / "run.json").read_text(encoding="utf-8"))
    last = _period_dirs(d / CASE, facts["start"], timing["period"], march["periods"],
                        timing["dt"])
    samples(d, problem, write_samples, d, last)
    (d / "solver.json").write_text(json.dumps({**facts, **march}, indent=1), encoding="utf-8",
                                   newline="\n")
