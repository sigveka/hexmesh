"""The helical pipe's OpenFOAM stages: setup, run, extract (task 0213).

``setup``: the level's case in ``case/`` (gmshToFoam with the boundary
roles, checkMesh, simpleFoam's dictionaries with the parabolic inlet as
an expression); for a mapped start (``mesh/source.json``) the
source level's case in ``source/`` too.  ``run``: simpleFoam in chunks
of ``time.stop.chunk`` iterations until converged or the step limit,
resumably (only ``0`` and the latest fields are kept, and f is recorded
after each chunk); a mapped start solves its source first, maps its
field (``mapFields``) and deletes it.  ``extract``: every cell's centre,
volume, p and U at the latest state; ``solver.json``.

The run directory's layout is the one volunteers' runs have had since
decision 0044: ``case/``, ``source/`` until mapped, ``source.json``.
"""
from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from hexmesh.study import openfoam as of                       # noqa: E402

CASE = "case"
SOURCE = "source"
#: a mapped start's source mesh record, as mesh.py writes it
SOURCE_JSON = "mesh/source.json"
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


def write_case(case: Path, problem: dict, re_: float, inlet_centre, inlet_tangent) -> None:
    stop = problem["time"]["stop"]
    u_b = problem["boundaries"]["fluid_inlet"]["value"]
    d = problem["geometry"]["diameter"]
    a = d / 2
    for sub in ("0", "constant", "system"):
        (case / sub).mkdir(parents=True, exist_ok=True)
    files = {
        "system/controlDict": HDR("dictionary", "controlDict", "system")
        + CONTROL.format(end_time=stop["max_iterations"], chunk=stop["chunk"]),
        "system/fvSchemes": HDR("dictionary", "fvSchemes", "system") + SCHEMES,
        "system/fvSolution": HDR("dictionary", "fvSolution", "system") + SOLUTION,
        "constant/transportProperties": HDR("dictionary", "transportProperties", "constant")
        + f"transportModel  Newtonian;\nnu              {of.num(u_b * d / re_)};\n",
        "constant/turbulenceProperties": HDR("dictionary", "turbulenceProperties", "constant")
        + "simulationType  laminar;\n",
        "0/U": HDR("volVectorField", "U", "0") + U0.format(
            u2=of.num(2 * u_b), c=_vec(inlet_centre), t=_vec(inlet_tangent), a2=of.num(a * a)),
        "0/p": HDR("volScalarField", "p", "0") + P0,
    }
    for name, text in files.items():
        (case / name).write_text(text, encoding="utf-8", newline="\n")


def _setup_case(case: Path, msh: Path, sj: float, problem: dict, re_: float, inlet) -> dict:
    """*msh* into a new *case*, converted and checked; ``setup.json``
    (which marks it set up) holds checkMesh's facts."""
    case.mkdir(parents=True)
    write_case(case, problem, re_, *inlet)
    of.convert(case, msh, keep_orientation=sj > 0)
    meta = {"check": of.check_mesh(case), "init_from": None, "wall_s": 0.0}
    (case / "setup.json").write_text(json.dumps(meta), encoding="utf-8", newline="\n")
    return meta


def setup(d: Path, problem: dict, re_: float, inlet, remove) -> None:
    """``d/case`` (and ``d/source`` for a mapped start) from ``mesh.json``'s
    meshes; *inlet*: the inlet's centre and unit tangent.  ``d/setup.json``
    holds the level's checkMesh facts."""
    d = Path(d)
    mesh = json.loads((d / "mesh.json").read_text(encoding="utf-8"))
    source = d / SOURCE_JSON
    for sub in (CASE, SOURCE):
        remove(d / sub)
    remove(d / "source.json")
    meta = _setup_case(d / CASE, (d / mesh["files"]["gmsh2"]).resolve(),
                       mesh["quality"]["min_scaled_jacobian"], problem, re_, inlet)
    if source.exists():
        s = json.loads(source.read_text(encoding="utf-8"))
        _setup_case(d / SOURCE, (d / s["files"]["gmsh2"]).resolve(),
                    s["quality"]["min_scaled_jacobian"], problem, re_, inlet)
    (d / "setup.json").write_text(json.dumps(meta["check"], indent=1), encoding="utf-8",
                                  newline="\n")


def _map_fields(case: Path, init_from: Path) -> None:
    of.foam(f"mapFields {Path(init_from).resolve()} -consistent -sourceTime latestTime",
            case, log="log.mapFields", mounts=[Path(init_from).resolve()])


def solve(case: Path, problem: dict, n_proc: int, measure, tidy, march, say: str) -> dict:
    """Solve the set-up *case* in chunks (*march*, the shared loop:
    ``validation/tools/march.py``) until converged or the step limit,
    resuming from its latest time and ``f_history.json``; *measure(case)*
    is f after a chunk.  Returns ``setup.json``'s record with ``steps``,
    ``converged`` and ``f_history``."""
    t0 = time.monotonic()
    stop = problem["time"]["stop"]
    end_time = stop["max_iterations"]
    setup = case / "setup.json"
    meta = json.loads(setup.read_text(encoding="utf-8"))
    hist_path = case / "f_history.json"
    if hist_path.exists() and json.loads(hist_path.read_text(encoding="utf-8")):
        print(f"[{say}] resuming at step {_latest_step(case)}", flush=True)

    def one(hist: list) -> dict:
        _set_end_time(case, min(_latest_step(case) + stop["chunk"], end_time))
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
        return {"step": _latest_step(case), "f": measure(case),
                "converged": "solution converged in" in log}

    def after(hist: list, done: bool) -> None:
        nonlocal t0
        _purge(case, tidy)                 # the chunk's record is written: its old times go
        meta["wall_s"] += time.monotonic() - t0
        t0 = time.monotonic()
        setup.write_text(json.dumps(meta), encoding="utf-8", newline="\n")
        print(f"[{say}] step {hist[-1]['step']}: f {hist[-1]['f']:.6f}"
              + (", converged" if hist[-1]["converged"] else ""), flush=True)

    hist = march(one, stop=lambda h: bool(h) and h[-1]["converged"],
                 limit=lambda h: _latest_step(case) >= end_time, record=hist_path, after=after)
    converged = bool(hist) and hist[-1]["converged"]
    meta["wall_s"] += time.monotonic() - t0
    setup.write_text(json.dumps(meta), encoding="utf-8", newline="\n")
    return {**meta, "steps": _latest_step(case), "converged": converged, "f_history": hist}


def run(d: Path, problem: dict, n_proc: int, measure, stored_f, tidy, march) -> None:
    """Solve the level in *d*, resumably: a mapped start's source first,
    then the mapping (the source is deleted), then the level.
    *stored_f()*: the stored source level's f, or None.  ``run.json``:
    the level's chunks."""
    d = Path(d)
    case, src = d / CASE, d / SOURCE
    source = d / SOURCE_JSON
    meta = json.loads((case / "setup.json").read_text(encoding="utf-8"))
    if source.exists() and meta["init_from"] is None:
        n_src = json.loads(source.read_text(encoding="utf-8"))["n_arc"]
        s = solve(src, problem, n_proc, measure, tidy, march, f"{d.name} source")
        ref = stored_f()
        f = s["f_history"][-1]["f"] if s["f_history"] else measure(src)
        (d / "source.json").write_text(json.dumps({
            "n_arc": n_src, "steps": s["steps"], "converged": s["converged"],
            "f": f, "wall_s": s["wall_s"], "solve_s": clock(src),
            "f_vs_stored": None if ref is None else f / ref - 1}), encoding="utf-8",
            newline="\n")
        _map_fields(case, src)
        meta["init_from"] = f"n_arc {n_src}, mapped"
        (case / "setup.json").write_text(json.dumps(meta), encoding="utf-8", newline="\n")
        # cleanup only: under OneDrive, Windows may refuse to remove an
        # emptied directory it has synced ([WinError 5]; task 0173)
        tidy(src)
    r = solve(case, problem, n_proc, measure, tidy, march, d.name)
    (d / "run.json").write_text(json.dumps({k: r[k] for k in (
        "steps", "converged", "init_from", "wall_s", "f_history")}, indent=1),
        encoding="utf-8", newline="\n")


def clock(case: Path) -> float | None:
    """The solver time of *case*'s chunks: each chunk's last ``ClockTime``
    (every chunk starts the solver again, so its clock from zero), over
    ``log.simpleFoam.all`` (the finished chunks) and
    ``log.simpleFoam.stopped`` (chunks stopped part-way: their last
    ``ClockTime`` line).  None when neither log has one."""
    from importlib.util import module_from_spec, spec_from_file_location
    spec = spec_from_file_location("stored", ROOT / "validation/tools/results.py")
    stored = module_from_spec(spec)
    spec.loader.exec_module(stored)
    chunks = []
    for name in ("log.simpleFoam.all", "log.simpleFoam.stopped"):
        path = case / name
        if path.exists():
            text = path.read_text(encoding="utf-8", errors="replace")
            chunks += re.split(r"(?m)^(?=Exec\s*:)", text)
    return stored.clock_s(*chunks)


def samples(case: Path, problem: dict, write_samples, out: Path) -> None:
    """``out/samples/cells.csv``: every cell at *case*'s latest time."""
    mesh = case / "constant/polyMesh"
    pts, faces = of.read_points(mesh / "points"), of.read_faces(mesh / "faces")
    owner, neigh = of.read_labels(mesh / "owner"), of.read_labels(mesh / "neighbour")
    t = of.latest_time(case)
    p = of.read_internal(t / "p", 1).ravel()
    U = of.read_internal(t / "U", 3)
    fc, sf = of.face_geometry(pts, faces)
    cc, vol = of.cell_geometry(fc, sf, owner, neigh, len(p))
    write_samples(Path(out) / "samples" / "cells.csv", problem["samples"]["cells"]["columns"],
                  zip(cc[:, 0], cc[:, 1], cc[:, 2], vol, p, U[:, 0], U[:, 1], U[:, 2]))


def extract(d: Path, problem: dict, write_samples) -> None:
    """``samples/cells.csv`` at the latest state, and ``solver.json``."""
    d = Path(d)
    samples(d / CASE, problem, write_samples, d)
    march = json.loads((d / "run.json").read_text(encoding="utf-8"))
    src = d / "source.json"
    (d / "solver.json").write_text(json.dumps({
        "check": json.loads((d / "setup.json").read_text(encoding="utf-8")), **march,
        "source": json.loads(src.read_text(encoding="utf-8")) if src.exists() else None,
    }, indent=1), encoding="utf-8", newline="\n")


def _latest_step(case: Path) -> int:
    return int(float(of.latest_time(case).name))


def _purge(case: Path, tidy) -> None:
    """Delete every time but 0 and the latest.  ``purgeWrite`` can't: it
    forgets the times of earlier solver runs (docs/integrations/openfoam.md)."""
    latest = of.latest_time(case)
    for d in case.iterdir():
        if d.is_dir() and d != latest and d.name != "0" and re.fullmatch(r"[\d.e+-]+", d.name):
            tidy(d)


def _set_end_time(case: Path, end: int) -> None:
    path = case / "system/controlDict"
    text = re.sub(r"^endTime\s+\d+;", f"endTime         {end};",
                  path.read_text(encoding="utf-8"), count=1, flags=re.M)
    path.write_text(text, encoding="utf-8", newline="\n")


