"""The turbulent pipe's OpenFOAM stages: setup, run, extract (task 0213).

``setup``: gmshToFoam with the boundary roles, ``createPatch`` (the inlet
and outlet become a translational cyclic pair), the fields for the
level's wall treatment, checkMesh, and steady simpleFoam's dictionaries
with ``meanVelocityForce`` driving the bulk velocity.  ``run``:
simpleFoam (Poiseuille's stage).  ``extract``: every cell, the wall's
faces, and the force applied at each iteration; ``solver.json``.

OpenFOAM v2406 in Docker by default.
"""
from __future__ import annotations

import importlib.util
import json
import math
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

H = of.header
CASE = pois.CASE
LOG = pois.LOG
#: the run stage: simpleFoam on *n_proc* processes, as Poiseuille's
run = pois.run
R = 0.05
D = 2 * R
U_B = 1.0
LENGTH = R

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
    div(phi,k)      bounded Gauss linearUpwind grad(k);
    div(phi,omega)  bounded Gauss linearUpwind grad(omega);
    div((nuEff*dev2(T(grad(U))))) Gauss linear;
}
laplacianSchemes { default Gauss linear corrected; }
interpolationSchemes { default linear; }
snGradSchemes   { default corrected; }
wallDist        { method meshWave; }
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
    "(U|k|omega)"
    {
        solver          smoothSolver;
        smoother        symGaussSeidel;
        tolerance       1e-12;
        relTol          0.1;
    }
}
SIMPLE
{
    nNonOrthogonalCorrectors 0;
    pRefCell        0;
    pRefValue       0;
    residualControl
    {
        p               1e-6;
        U               1e-7;
        "(k|omega)"     1e-7;
    }
}
relaxationFactors
{
    fields          { p 0.3; }
    equations       { U 0.7; "(k|omega)" 0.7; }
}
"""

TURBULENCE = """simulationType  RAS;
RAS
{
    RASModel        kOmegaSST;
    turbulence      on;
    printCoeffs     on;
}
"""

FVOPTIONS = """momentumSource
{{
    type            meanVelocityForce;
    active          true;
    selectionMode   all;
    fields          (U);
    Ubar            ({u} 0 0);
}}
"""

CREATE_PATCH = """pointSync       false;
patches
(
    {{
        name            cyc_in;
        patchInfo
        {{
            type            cyclic;
            neighbourPatch  cyc_out;
            transform       translational;
            separationVector ({L} 0 0);
        }}
        constructFrom   patches;
        patches         (fluid_inlet);
    }}
    {{
        name            cyc_out;
        patchInfo
        {{
            type            cyclic;
            neighbourPatch  cyc_in;
            transform       translational;
            separationVector (-{L} 0 0);
        }}
        constructFrom   patches;
        patches         (fluid_outlet);
    }}
);
"""

#: wall boundary condition per field and wall treatment
WALL = {
    "lowre": {"U": "type noSlip;", "p": "type zeroGradient;",
              "k": "type fixedValue; value uniform 0;",
              "omega": "type omegaWallFunction; value uniform {omega};",
              "nut": "type nutLowReWallFunction; value uniform 0;"},
    "wf": {"U": "type noSlip;", "p": "type zeroGradient;",
           "k": "type kqRWallFunction; value uniform {k};",
           "omega": "type omegaWallFunction; value uniform {omega};",
           "nut": "type nutkWallFunction; value uniform 0;"},
}
WALL["wfu"] = dict(WALL["wf"], nut="type nutUWallFunction; value uniform 0;")
WALL["wfs"] = dict(WALL["wf"], nut="type nutUSpaldingWallFunction; value uniform 0;")
DIMS = {"U": "[0 1 -1 0 0 0 0]", "p": "[0 2 -2 0 0 0 0]", "k": "[0 2 -2 0 0 0 0]",
        "omega": "[0 0 -1 0 0 0 0]", "nut": "[0 2 -1 0 0 0 0]"}


def write_system(case: Path, end_time: int, nu: float) -> None:
    for d in ("0", "constant", "system"):
        (case / d).mkdir(parents=True, exist_ok=True)
    files = {
        "system/controlDict": H("dictionary", "controlDict", "system")
        + CONTROL.format(end_time=end_time),
        "system/fvSchemes": H("dictionary", "fvSchemes", "system") + SCHEMES,
        "system/fvSolution": H("dictionary", "fvSolution", "system") + SOLUTION,
        "system/createPatchDict": H("dictionary", "createPatchDict", "system")
        + CREATE_PATCH.format(L=of.num(LENGTH)),
        "constant/transportProperties": H("dictionary", "transportProperties", "constant")
        + f"transportModel  Newtonian;\nnu              {of.num(nu)};\n",
        "constant/turbulenceProperties": H("dictionary", "turbulenceProperties", "constant")
        + TURBULENCE,
        "constant/fvOptions": H("dictionary", "fvOptions", "constant")
        + FVOPTIONS.format(u=of.num(U_B)),
    }
    for name, text in files.items():
        (case / name).write_text(text, encoding="utf-8", newline="\n")


def write_fields(case: Path, wall: str) -> None:
    """Initial fields: U_b everywhere, 5 % intensity, a 0.07 D mixing length."""
    k = 1.5 * (0.05 * U_B) ** 2
    omega = math.sqrt(k) / (0.09 ** 0.25 * 0.07 * D)
    internal = {"U": f"uniform ({of.num(U_B)} 0 0)", "p": "uniform 0", "k": f"uniform {of.num(k)}",
                "omega": f"uniform {of.num(omega)}", "nut": "uniform 0"}
    for f, dims in DIMS.items():
        cls = "volVectorField" if f == "U" else "volScalarField"
        w = WALL[wall][f].format(k=of.num(k), omega=of.num(omega))
        text = (H(cls, f, "0") + f"dimensions      {dims};\ninternalField   {internal[f]};\n"
                "boundaryField\n{\n    cyc_in      { type cyclic; }\n"
                f"    cyc_out     {{ type cyclic; }}\n    fluid_wall  {{ {w} }}\n}}\n")
        (case / "0" / f).write_text(text, encoding="utf-8", newline="\n")


def setup(d: Path, problem: dict, nu: float, wall: str, remove) -> None:
    """The case in ``d/case``; ``d/setup.json`` holds checkMesh's facts."""
    d = Path(d)
    case = d / CASE
    remove(case)
    case.mkdir(parents=True)
    mesh = json.loads((d / "mesh.json").read_text(encoding="utf-8"))
    write_system(case, problem["time"]["stop"]["max_iterations"], nu)
    # every hex right-handed: skip gmshToFoam's orientation test (task 0108)
    of.convert(case, d / mesh["files"]["gmsh2"],
               keep_orientation=mesh["quality"]["min_scaled_jacobian"] > 0)
    of.foam("createPatch -overwrite", case, log="log.createPatch")
    write_fields(case, wall)
    check = of.check_mesh(case)
    (d / "setup.json").write_text(json.dumps({f"check_{key}": v for key, v in check.items()},
                                             indent=1), encoding="utf-8", newline="\n")


def extract(d: Path, problem: dict, write_samples) -> None:
    """``samples/cells.csv``, ``samples/wall.csv``, ``samples/drive.csv``
    and ``solver.json``."""
    d = Path(d)
    case = d / CASE
    mesh = case / "constant/polyMesh"
    pts, faces = of.read_points(mesh / "points"), of.read_faces(mesh / "faces")
    owner, neigh = of.read_labels(mesh / "owner"), of.read_labels(mesh / "neighbour")
    t = of.latest_time(case)
    U = of.read_internal(t / "U", 3)
    fc, sf = of.face_geometry(pts, faces)
    cc, vol = of.cell_geometry(fc, sf, owner, neigh, len(U))
    write_samples(d / "samples/cells.csv", problem["samples"]["cells"]["columns"],
                  zip(cc[:, 0], cc[:, 1], cc[:, 2], vol, U[:, 0]))
    s = problem["samples"]["wall"]
    wall = of.read_patch_faces(mesh / "boundary", s["group"])
    area = np.linalg.norm(sf[wall], axis=1)
    n = sf[wall] / area[:, None]
    dist = np.abs(np.einsum("ij,ij->i", cc[owner[wall]] - fc[wall], n))
    f = fc[wall]
    write_samples(d / "samples/wall.csv", s["columns"],
                  zip(f[:, 0], f[:, 1], f[:, 2], area, n[:, 0], n[:, 1], n[:, 2], dist))
    log = (d / LOG).read_text(encoding="utf-8", errors="replace")
    grads = [float(v) for v in re.findall(r"pressure gradient = ([-\d.eE+]+)", log)]
    write_samples(d / "samples/drive.csv", problem["samples"]["drive"]["columns"],
                  ((i + 1, g) for i, g in enumerate(grads)))
    steps = re.findall(r"^Time = (\d+)", log, re.M)
    facts = json.loads((d / "setup.json").read_text(encoding="utf-8"))
    (d / "solver.json").write_text(json.dumps({
        **facts, "steps": int(steps[-1]) if steps else 0,
        "converged": "solution converged in" in log}, indent=1),
        encoding="utf-8", newline="\n")
