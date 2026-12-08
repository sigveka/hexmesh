"""The KTH duct's OpenFOAM stages: setup, run, extract (task 0180).

``setup``: gmshToFoam with the boundary roles, ``createPatch`` (the inlet
and outlet become a translational cyclic pair), the fields of the level's
model, checkMesh, and steady simpleFoam's dictionaries with
``meanVelocityForce`` holding the bulk velocity.  ``run``: simpleFoam
(Poiseuille's stage).  ``extract``: every cell (centre, volume, U and the
Reynolds stresses R, which ``turbulenceFields`` writes for either
model), the wall's faces, and the force at each iteration;
``solver.json``.

**Models.**  ``EBRSM`` (Manceau's elliptic-blending Reynolds-stress model,
v2406): a Reynolds-stress closure that integrates to the wall, so the
y⁺ < 1 meshes are its intended use; boundary conditions and schemes as
v2406's ``verificationAndValidation/turbulenceModels/planeChannel``
(epsilonWallFunction with lowReCorrection, R and k ~0, f = 0 at the
wall).  ``kOmegaSST``: the baseline, set up as turbulent_pipe's lowre.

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


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


pois = _load("poiseuille_openfoam", ROOT / "validation/poiseuille/openfoam.py")
pipe = _load("turbulent_pipe_openfoam", ROOT / "validation/turbulent_pipe/openfoam.py")

HD = of.header
CASE = pois.CASE
LOG = pois.LOG
#: the run stage: simpleFoam on *n_proc* processes, as Poiseuille's
run = pois.run
H = 0.05
U_B = 1.0
LENGTH = H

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
functions
{{
    stresses
    {{
        type            turbulenceFields;
        libs            (fieldFunctionObjects);
        fields          (R);
        executeControl  writeTime;
        writeControl    writeTime;
    }}
}}
"""

SCHEMES = """ddtSchemes      { default steadyState; }
gradSchemes     { default Gauss linear; }
divSchemes
{
    default         none;
    div(phi,U)      bounded Gauss linearUpwind grad(U);
    turbulence      bounded Gauss limitedLinear 1;
    div(phi,k)      $turbulence;
    div(phi,omega)  $turbulence;
    div(phi,epsilon) $turbulence;
    div(phi,f)      $turbulence;
    div(phi,R)      $turbulence;
    div((nuEff*dev2(T(grad(U))))) Gauss linear;
    div((nu*dev2(T(grad(U)))))    Gauss linear;
    div(R)          Gauss linear;
}
laplacianSchemes { default Gauss linear corrected; }
interpolationSchemes { default linear; }
snGradSchemes   { default corrected; }
wallDist        { method meshWave; }
"""

#: SIMPLE with p relaxed (turbulent_pipe's), and U, the turbulence and R
#: relaxed below the plane-channel tutorial's 0.7/0.5/0.4: with those (and
#: with SIMPLEC, as the tutorial) EBRSM diverged within 45 iterations in the
#: duct (2026-12-08, AR 1, k = 1)
SOLUTION = """solvers
{
    p
    {
        solver          GAMG;
        smoother        GaussSeidel;
        tolerance       1e-10;
        relTol          0.05;
    }
    "(U|k|omega|epsilon|R)"
    {
        solver          smoothSolver;
        smoother        symGaussSeidel;
        tolerance       1e-12;
        relTol          0.1;
    }
    f
    {
        solver          PBiCGStab;
        preconditioner  DIC;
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
        U               1e-8;
        "(k|omega|epsilon|f|R)" 1e-7;
    }
}
relaxationFactors
{
    fields          { p 0.3; }
    equations
    {
        U               0.5;
        "(k|omega|epsilon|f)" 0.3;
        R               0.2;
    }
}
"""

#: EBRSM starts from the uniform fields, not v2406's ``setTurbulenceFields``
#: (the plane-channel tutorial's other set-up): from that start it converged
#: to a second steady state, Cf 43 % above the DNS's at AR 1, k = 1, where
#: the uniform start gives +6 % (2026-12-08, docs/integrations/openfoam.md)
TURBULENCE = """simulationType  RAS;
RAS
{{
    RASModel        {model};
    turbulence      on;
    printCoeffs     on;
}}
"""

#: per model: field → (class, dimensions, internal value, wall condition)
SYMM = "volSymmTensorField"


def fields(model: str) -> dict[str, tuple[str, str, str, str]]:
    """The model's fields: U_b everywhere, 5 % intensity, a mixing length of
    0.07 times the hydraulic diameter of the square (4h)."""
    k = 1.5 * (0.05 * U_B) ** 2
    ell = 0.07 * 2 * H
    eps = 0.09 ** 0.75 * k ** 1.5 / ell
    omega = math.sqrt(k) / (0.09 ** 0.25 * ell)
    r = of.num(2 * k / 3)
    out = {
        "U": ("volVectorField", "[0 1 -1 0 0 0 0]", f"uniform ({of.num(U_B)} 0 0)", "type noSlip;"),
        "p": ("volScalarField", "[0 2 -2 0 0 0 0]", "uniform 0", "type zeroGradient;"),
    }
    if model in ("EBRSM", "SSG", "LRR"):
        out.update({
            "k": ("volScalarField", "[0 2 -2 0 0 0 0]", f"uniform {of.num(k)}",
                  "type fixedValue; value uniform 1e-10;"),
            "epsilon": ("volScalarField", "[0 2 -3 0 0 0 0]", f"uniform {of.num(eps)}",
                        "type epsilonWallFunction; lowReCorrection true; value uniform 0;"),
            "R": (SYMM, "[0 2 -2 0 0 0 0]", f"uniform ({r} 0 0 {r} 0 {r})",
                  "type fixedValue; value uniform (1e-16 1e-16 1e-16 1e-16 1e-16 1e-16);"),
            "nut": ("volScalarField", "[0 2 -1 0 0 0 0]", "uniform 0",
                    "type nutLowReWallFunction; value uniform 0;"),
        })
        if model == "EBRSM":
            out["f"] = ("volScalarField", "[0 0 0 0 0 0 0]", "uniform 1",
                        "type fixedValue; value uniform 0;")
    elif model == "kOmegaSST":
        out.update({
            "k": ("volScalarField", "[0 2 -2 0 0 0 0]", f"uniform {of.num(k)}",
                  "type fixedValue; value uniform 0;"),
            "omega": ("volScalarField", "[0 0 -1 0 0 0 0]", f"uniform {of.num(omega)}",
                      f"type omegaWallFunction; value uniform {of.num(omega)};"),
            "nut": ("volScalarField", "[0 2 -1 0 0 0 0]", "uniform 0",
                    "type nutLowReWallFunction; value uniform 0;"),
        })
    else:
        raise ValueError(f"no set-up for {model}")
    return out


def write_case(case: Path, end_time: int, nu: float, model: str) -> None:
    for d in ("0", "constant", "system"):
        (case / d).mkdir(parents=True, exist_ok=True)
    files = {
        "system/controlDict": HD("dictionary", "controlDict", "system")
        + CONTROL.format(end_time=end_time),
        "system/fvSchemes": HD("dictionary", "fvSchemes", "system") + SCHEMES,
        "system/fvSolution": HD("dictionary", "fvSolution", "system") + SOLUTION,
        "system/createPatchDict": HD("dictionary", "createPatchDict", "system")
        + pipe.CREATE_PATCH.format(L=of.num(LENGTH)),
        "constant/transportProperties": HD("dictionary", "transportProperties", "constant")
        + f"transportModel  Newtonian;\nnu              {of.num(nu)};\n",
        "constant/turbulenceProperties": HD("dictionary", "turbulenceProperties", "constant")
        + TURBULENCE.format(model=model),
        "constant/fvOptions": HD("dictionary", "fvOptions", "constant")
        + pipe.FVOPTIONS.format(u=of.num(U_B)),
    }
    for name, text in files.items():
        (case / name).write_text(text, encoding="utf-8", newline="\n")


def write_fields(case: Path, model: str) -> None:
    for name, (cls, dims, internal, wall) in fields(model).items():
        text = (HD(cls, name, "0") + f"dimensions      {dims};\ninternalField   {internal};\n"
                "boundaryField\n{\n    cyc_in      { type cyclic; }\n"
                f"    cyc_out     {{ type cyclic; }}\n    fluid_wall  {{ {wall} }}\n}}\n")
        (case / "0" / name).write_text(text, encoding="utf-8", newline="\n")


def setup(d: Path, problem: dict, nu: float, model: str, remove) -> None:
    """The case in ``d/case``; ``d/setup.json`` holds checkMesh's facts."""
    d = Path(d)
    case = d / CASE
    remove(case)
    case.mkdir(parents=True)
    mesh = json.loads((d / "mesh.json").read_text(encoding="utf-8"))
    write_case(case, problem["time"]["stop"]["max_iterations"], nu, model)
    # every hex right-handed: skip gmshToFoam's orientation test (task 0108)
    of.convert(case, d / mesh["files"]["gmsh2"],
               keep_orientation=mesh["quality"]["min_scaled_jacobian"] > 0)
    of.foam("createPatch -overwrite", case, log="log.createPatch")
    write_fields(case, model)
    check = of.check_mesh(case)
    (d / "setup.json").write_text(json.dumps({f"check_{key}": v for key, v in check.items()},
                                             indent=1), encoding="utf-8", newline="\n")


def extract(d: Path, problem: dict, write_samples) -> None:
    """``samples/cells.csv`` (U and R per cell), ``samples/wall.csv``,
    ``samples/drive.csv`` and ``solver.json``."""
    d = Path(d)
    case = d / CASE
    mesh = case / "constant/polyMesh"
    pts, faces = of.read_points(mesh / "points"), of.read_faces(mesh / "faces")
    owner, neigh = of.read_labels(mesh / "owner"), of.read_labels(mesh / "neighbour")
    t = of.latest_time(case)
    U = of.read_internal(t / "U", 3)
    R = of.read_internal(t / "turbulenceProperties:R", 6)
    fc, sf = of.face_geometry(pts, faces)
    cc, vol = of.cell_geometry(fc, sf, owner, neigh, len(U))
    write_samples(d / "samples/cells.csv", problem["samples"]["cells"]["columns"],
                  zip(cc[:, 0], cc[:, 1], cc[:, 2], vol, U[:, 0], U[:, 1], U[:, 2],
                      *(R[:, i] for i in range(6))))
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
