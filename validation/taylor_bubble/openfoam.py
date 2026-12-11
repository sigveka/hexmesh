"""The Taylor bubble's OpenFOAM stages: setup, run (task 0079).

``setup``: gmshToFoam, checkMesh, and interFoam's dictionaries (laminar,
gravity along −z, MULES with ``cAlpha 1``, maxCo = maxAlphaCo = ``MAX_CO``),
every patch a no-slip wall (the tube is closed), and the initial
``alpha.liquid`` written by Python: a gas cylinder of length ``bubble``
(× D, 5 in the driver) and radius R − ``film``, its tail ``TAIL`` above the bottom, with a
hemispherical cap.  A sampled line on the axis writes α every
``AXIS_EVERY`` seconds, for the nose's position against time; the fields
are written at the end only.

OpenFOAM v2406 in Docker (``set_runner``); the dictionaries follow
v2406's ``interFoam/laminar/damBreak``.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from hexmesh.study import openfoam as of                       # noqa: E402

HD = of.header
CASE = "case"
LOG = "case/log.interFoam"
MAX_CO = 0.2
TAIL = 1.0                 # the bubble's tail above the bottom, × D
AXIS_EVERY = 0.005         # [s]
AXIS_POINTS = 4000

CONTROL = """application     interFoam;
startFrom       startTime;
startTime       0;
stopAt          endTime;
endTime         {end};
deltaT          1e-5;
writeControl    adjustable;
writeInterval   {end};
purgeWrite      0;
writeFormat     ascii;
writePrecision  8;
writeCompression off;
timeFormat      general;
timePrecision   8;
runTimeModifiable no;
adjustTimeStep  yes;
maxCo           {co};
maxAlphaCo      {co};
maxDeltaT       1e-3;

functions
{{
    axis
    {{
        type            sets;
        libs            (sampling);
        writeControl    adjustableRunTime;
        writeInterval   {every};
        interpolationScheme cellPoint;
        setFormat       raw;
        fields          (alpha.liquid);
        sets
        {{
            axis {{ type uniform; axis z; start (1e-7 1e-7 0); end (1e-7 1e-7 {length});
                   nPoints {points}; }}
        }}
    }}
    gas
    {{
        type            volFieldValue;
        libs            (fieldFunctionObjects);
        writeControl    timeStep;
        writeInterval   20;
        writeFields     false;
        log             false;
        regionType      all;
        operation       volIntegrate;
        fields          (alpha.liquid);
    }}
}}
"""

SCHEMES = """ddtSchemes      { default Euler; }
gradSchemes     { default Gauss linear; }
divSchemes
{
    div(rhoPhi,U)   Gauss linearUpwind grad(U);
    div(phi,alpha)  Gauss vanLeer;
    div(phirb,alpha) Gauss linear;
    div(((rho*nuEff)*dev2(T(grad(U))))) Gauss linear;
}
laplacianSchemes { default Gauss linear corrected; }
interpolationSchemes { default linear; }
snGradSchemes   { default corrected; }
"""

SOLUTION = """solvers
{
    "alpha.liquid.*"
    {
        nAlphaCorr      2;
        nAlphaSubCycles 1;
        cAlpha          1;
        MULESCorr       yes;
        nLimiterIter    5;
        solver          smoothSolver;
        smoother        symGaussSeidel;
        tolerance       1e-8;
        relTol          0;
    }
    "pcorr.*"       { solver PCG; preconditioner DIC; tolerance 1e-5; relTol 0; }
    p_rgh           { solver GAMG; smoother DIC; tolerance 1e-7; relTol 0.05; }
    p_rghFinal      { $p_rgh; relTol 0; }
    U               { solver smoothSolver; smoother symGaussSeidel; tolerance 1e-6; relTol 0; }
}
PIMPLE
{
    momentumPredictor   no;
    nOuterCorrectors    1;
    nCorrectors         3;
    nNonOrthogonalCorrectors 0;
    pRefCell            0;
    pRefValue           0;
}
relaxationFactors { equations { ".*" 1; } }
"""

FIELDS = {   # name: (class, dimensions, internal, every patch)
    "U": ("volVectorField", "[0 1 -1 0 0 0 0]", "uniform (0 0 0)", "type noSlip;"),
    "p_rgh": ("volScalarField", "[1 -1 -2 0 0 0 0]", "uniform 0",
              "type fixedFluxPressure; value uniform 0;"),
}


def transport(case: dict, sigma: float, rho_g: float, nu_g: float) -> str:
    return ("phases          (liquid air);\n"
            f"liquid {{ transportModel Newtonian; nu {of.num(case['mu'] / case['rho'])}; "
            f"rho {of.num(case['rho'])}; }}\n"
            f"air    {{ transportModel Newtonian; nu {of.num(nu_g)}; rho {of.num(rho_g)}; }}\n"
            f"sigma           {of.num(sigma)};\n")


def gas(c: np.ndarray, d: float, film: float, bubble: float) -> np.ndarray:
    """True for cell centres *c* inside the initial bubble."""
    rb = d / 2 - film
    tail, top = TAIL * d, (TAIL + bubble) * d - rb      # the cylinder; the cap above
    r = np.hypot(c[:, 0], c[:, 1])
    body = (r < rb) & (c[:, 2] >= tail) & (c[:, 2] <= top)
    cap = np.hypot(r, c[:, 2] - top) < rb
    return body | (cap & (c[:, 2] > top))


def centres(case: Path) -> np.ndarray:
    mesh = case / "constant/polyMesh"
    pts, faces = of.read_points(mesh / "points"), of.read_faces(mesh / "faces")
    owner, neigh = of.read_labels(mesh / "owner"), of.read_labels(mesh / "neighbour")
    fc, sf = of.face_geometry(pts, faces)
    return of.cell_geometry(fc, sf, owner, neigh, int(owner.max()) + 1)[0]


def _field(cls: str, name: str, dims: str, internal: str, patch: str) -> str:
    return (HD(cls, name, "0") + f"dimensions      {dims};\ninternalField   {internal};\n"
            f'boundaryField\n{{\n    ".*" {{ {patch} }}\n}}\n')


def setup(d: Path, case: dict, *, sigma: float, rho_g: float, nu_g: float, d_tube: float,
          length: float, film: float, bubble: float, end: float, remove) -> dict:
    """The case in ``d/case``; ``d/setup.json`` holds checkMesh's facts and
    the initial gas volume."""
    d = Path(d)
    c = d / CASE
    remove(c)
    for sub in ("0", "constant", "system"):
        (c / sub).mkdir(parents=True)
    files = {
        "system/controlDict": HD("dictionary", "controlDict", "system") + CONTROL.format(
            end=of.num(end), co=of.num(MAX_CO), every=of.num(AXIS_EVERY),
            length=of.num(length), points=AXIS_POINTS),
        "system/fvSchemes": HD("dictionary", "fvSchemes", "system") + SCHEMES,
        "system/fvSolution": HD("dictionary", "fvSolution", "system") + SOLUTION,
        "constant/transportProperties": HD("dictionary", "transportProperties", "constant")
        + transport(case, sigma, rho_g, nu_g),
        "constant/turbulenceProperties": HD("dictionary", "turbulenceProperties", "constant")
        + "simulationType  laminar;\n",
        "constant/g": HD("uniformDimensionedVectorField", "g", "constant")
        + "dimensions      [0 1 -2 0 0 0 0];\nvalue           (0 0 -9.81);\n",
    }
    for name, text in files.items():
        (c / name).write_text(text, encoding="utf-8", newline="\n")
    mesh = json.loads((d / "mesh.json").read_text(encoding="utf-8"))
    of.convert(c, d / mesh["files"]["gmsh2"],
               keep_orientation=mesh["quality"]["min_scaled_jacobian"] > 0)
    for name, (cls, dims, internal, patch) in FIELDS.items():
        (c / "0" / name).write_text(_field(cls, name, dims, internal, patch), encoding="utf-8",
                                    newline="\n")
    alpha = np.where(gas(centres(c), d_tube, film, bubble), 0.0, 1.0)
    values = "\n".join("0" if a == 0 else "1" for a in alpha)
    (c / "0/alpha.liquid").write_text(
        _field("volScalarField", "alpha.liquid", "[0 0 0 0 0 0 0]",
               f"nonuniform List<scalar>\n{len(alpha)}\n(\n{values}\n)", "type zeroGradient;"),
        encoding="utf-8", newline="\n")
    check = of.check_mesh(c)
    facts = {f"check_{k}": v for k, v in check.items()}
    facts["gas_cells"] = int((alpha == 0).sum())
    (d / "setup.json").write_text(json.dumps(facts, indent=1), encoding="utf-8", newline="\n")
    return facts


def run(d: Path, n_proc: int) -> str:
    """interFoam on *n_proc* processes, slabs along the axis."""
    return of.run_solver(Path(d) / CASE, "interFoam", n_proc=n_proc, log="log.interFoam",
                         axis=2)


def record_run(d: Path) -> dict:
    """``run.json``: steps, the solver's time and the last Δt, from the log."""
    import re
    log = (Path(d) / LOG).read_text(encoding="utf-8", errors="replace")
    rec = {"time_steps": len(re.findall(r"^Time = ", log, re.M)),
           "exec_time": float(re.findall(r"ExecutionTime = ([\d.e+-]+) s", log)[-1]),
           "end_time": float(re.findall(r"^Time = (\S+)", log, re.M)[-1]),
           "last_delta_t": float(re.findall(r"^deltaT = (\S+)", log, re.M)[-1])}
    (Path(d) / "run.json").write_text(json.dumps(rec, indent=1), encoding="utf-8", newline="\n")
    return rec


def extract(d: Path, n_sectors: int, write_samples) -> None:
    """``samples/nose.csv`` (t, the nose's z), ``samples/layers.csv`` (z,
    the bubble's equivalent radius r_b per layer of cells) and
    ``samples/sectors.csv`` (layer, sector, the α = 0.5 radius, the radial
    cell size there; the layers where r_b > R/2) from the last state;
    ``solver.json`` (setup's and run's facts and the liquid volume's drift)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("taylor_quantities", HERE / "quantities.py")
    q = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(q)
    d = Path(d)
    case = d / CASE
    t, zn = q.nose_track(case / "postProcessing/axis")
    write_samples(d / "samples/nose.csv", ["t", "z"], zip(t, zn))
    mesh = case / "constant/polyMesh"
    pts, faces = of.read_points(mesh / "points"), of.read_faces(mesh / "faces")
    owner, neigh = of.read_labels(mesh / "owner"), of.read_labels(mesh / "neighbour")
    fc, sf = of.face_geometry(pts, faces)
    c, v = of.cell_geometry(fc, sf, owner, neigh, int(owner.max()) + 1)
    alpha = of.read_internal(of.latest_time(case) / "alpha.liquid", 1).ravel()
    zs, rb, groups = q.layer_radii(c, v, alpha)
    write_samples(d / "samples/layers.csv", ["z", "r_b"], zip(zs, rb))
    r_tube = float(np.hypot(pts[:, 0], pts[:, 1]).max())
    which = np.nonzero(rb > 0.5 * r_tube)[0]
    write_samples(d / "samples/sectors.csv", ["layer", "sector", "r", "cell_dr"],
                  q.sector_radii(c, alpha, groups, n_sectors, which))
    vol = np.loadtxt(next((case / "postProcessing/gas").glob("*/volFieldValue.dat")))
    facts = json.loads((d / "setup.json").read_text(encoding="utf-8"))
    run = json.loads((d / "run.json").read_text(encoding="utf-8"))
    (d / "solver.json").write_text(json.dumps({
        **facts, **run, "liquid_volume": float(vol[0, 1]),
        "liquid_volume_drift": float(abs(vol[-1, 1] - vol[0, 1]) / vol[0, 1])},
        indent=1), encoding="utf-8", newline="\n")
