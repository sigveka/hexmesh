"""The square bend's OpenFOAM stages: setup, run, extract (task 0213).

``setup``: gmshToFoam with the boundary roles, checkMesh, and laminar
steady simpleFoam's dictionaries.  ``run``: simpleFoam (Poiseuille's
stage).  ``extract``: a bend level's velocity at the measured points and
the symmetry lines (``quantities.sample``, linear from the cell
centres), or the inlet level's cells; ``solver.json``.

OpenFOAM v2406 in Docker by default.
"""
from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from hexmesh.study import openfoam as of                       # noqa: E402

_spec = importlib.util.spec_from_file_location("poiseuille_openfoam",
                                               ROOT / "validation/poiseuille/openfoam.py")
pois = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pois)                  # the run stage

HDR = of.header
CASE = pois.CASE
LOG = pois.LOG
#: the run stage: simpleFoam on *n_proc* processes, as Poiseuille's
run = pois.run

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

U0 = """dimensions      [0 1 -1 0 0 0 0];
internalField   uniform ({u} 0 0);
boundaryField
{{
    fluid_inlet     {{ type fixedValue; value uniform ({u} 0 0); }}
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


def write_case(case: Path, problem: dict) -> None:
    for d in ("0", "constant", "system"):
        (case / d).mkdir(parents=True, exist_ok=True)
    end_time = problem["time"]["stop"]["max_iterations"]
    files = {
        "system/controlDict": HDR("dictionary", "controlDict", "system")
        + CONTROL.format(end_time=end_time),
        "system/fvSchemes": HDR("dictionary", "fvSchemes", "system") + SCHEMES,
        "system/fvSolution": HDR("dictionary", "fvSolution", "system") + SOLUTION,
        "constant/transportProperties": HDR("dictionary", "transportProperties", "constant")
        + f"transportModel  Newtonian;\nnu              "
          f"{of.num(problem['fluid']['kinematic_viscosity'])};\n",
        "constant/turbulenceProperties": HDR("dictionary", "turbulenceProperties", "constant")
        + "simulationType  laminar;\n",
        "0/U": HDR("volVectorField", "U", "0")
        + U0.format(u=of.num(problem["boundaries"]["fluid_inlet"]["value"][0])),
        "0/p": HDR("volScalarField", "p", "0") + P0,
    }
    for name, text in files.items():
        (case / name).write_text(text, encoding="utf-8", newline="\n")


def setup(d: Path, problem: dict, remove) -> None:
    """The case in ``d/case``; ``d/setup.json`` holds checkMesh's facts."""
    d = Path(d)
    case = d / CASE
    remove(case)
    case.mkdir(parents=True)
    mesh = json.loads((d / "mesh.json").read_text(encoding="utf-8"))
    write_case(case, problem)
    of.convert(case, d / mesh["files"]["gmsh2"],
               keep_orientation=mesh["quality"]["min_scaled_jacobian"] > 0)
    check = of.check_mesh(case)
    (d / "setup.json").write_text(json.dumps({f"check_{key}": v for key, v in check.items()},
                                             indent=1), encoding="utf-8", newline="\n")


def _fields(case: Path):
    mesh = case / "constant/polyMesh"
    pts, faces = of.read_points(mesh / "points"), of.read_faces(mesh / "faces")
    owner, neigh = of.read_labels(mesh / "owner"), of.read_labels(mesh / "neighbour")
    U = of.read_internal(of.latest_time(case) / "U", 3)
    fc, sf = of.face_geometry(pts, faces)
    cc, _ = of.cell_geometry(fc, sf, owner, neigh, len(U))
    return cc, U


def extract(d: Path, problem: dict, sets: dict | None, sample, write_samples) -> None:
    """With *sets* (a bend level: set → ``[(key, points)]``), U at each
    entry's points by *sample(cc, U, points)*, an entry at a time; without
    (the inlet level), every cell.  Into ``d/samples``; and
    ``d/solver.json``."""
    d = Path(d)
    cc, U = _fields(d / CASE)
    if sets is None:
        s = problem["samples"]["cells"]
        write_samples(d / "samples/cells.csv", s["columns"],
                      zip(cc[:, 0], cc[:, 1], cc[:, 2], U[:, 0], U[:, 1], U[:, 2]))
    else:
        for name, entries in sets.items():
            rows = []
            for key, pts in entries:
                u = sample(cc, U, pts)
                second = np.arange(len(pts)) if name == "stations" else \
                    np.linspace(0.02, 0.98, len(pts))
                rows += zip(np.full(len(pts), key), second, pts[:, 0], pts[:, 1], pts[:, 2],
                            u[:, 0], u[:, 1], u[:, 2])
            write_samples(d / "samples" / f"{name}.csv", problem["samples"][name]["columns"],
                          rows)
    log = (d / LOG).read_text(encoding="utf-8", errors="replace")
    steps = re.findall(r"^Time = (\d+)", log, re.M)
    facts = json.loads((d / "setup.json").read_text(encoding="utf-8"))
    (d / "solver.json").write_text(json.dumps({
        **facts, "steps": int(steps[-1]) if steps else 0,
        "converged": "solution converged in" in log}, indent=1),
        encoding="utf-8", newline="\n")
