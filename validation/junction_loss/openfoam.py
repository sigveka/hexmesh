"""The tee's OpenFOAM stages: setup, run, extract (task 0213, on 0198's
stages).

``setup``: the tee's case (``tee/``: gmshToFoam with the boundary roles,
the fields for the configuration's flows, checkMesh) and on a fixed-wall
level the precursor's (``precursor/``, task 0049's periodic pipe).
``run``: the precursor, then the tee: steady ``simpleFoam`` (or
``pimpleFoam`` from rest, the ``*_transient`` study levels), or on a
time-accurate level (task 0186) the steady start, then ``pimpleFoam``
chunks of half a flow-through in ``transient/`` until the time means
settle, resumably.  ``extract``: each branch's layer pressures, the
ports' areas, a time-accurate level's station layers at every step, the
precursor's f; ``solver.json``: checkMesh, the run's record and the
wall's y⁺.

OpenFOAM v2406 in Docker by default.
"""
from __future__ import annotations

import importlib.util
import json
import math
import re
import shutil
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from hexmesh.study import openfoam as of                       # noqa: E402


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


house = _load("housekeeping", "validation/tools/housekeeping.py")    # clean-up that never stops a run (0208)
march_ = _load("march", "validation/tools/march.py")                # the chunked run (0213)
tpf = _load("turbulent_pipe_openfoam", "validation/turbulent_pipe/openfoam.py")   # the precursor's templates
tpm = _load("turbulent_pipe_mesh", "validation/turbulent_pipe/mesh.py")           # McKeon with the low-Re term
qty = _load("junction_loss_quantities", "validation/junction_loss/quantities.py")
mesh_ = _load("junction_loss_mesh", "validation/junction_loss/mesh.py")

D, R, U_TOTAL, RE, PRECURSOR = qty.D, qty.R, qty.U_TOTAL, qty.RE, mesh_.PRECURSOR
CONFIGS, PATCH, BRANCHES, F_GATE, STATIONS = (qty.CONFIGS, qty.PATCH, qty.BRANCHES, qty.F_GATE,
                                       qty.STATIONS)
TA_CHUNK, TA_SETTLE, TA_MEAN_TOL, TA_MAX, TA_CO = (qty.TA_CHUNK, qty.TA_SETTLE, qty.TA_MEAN_TOL,
                                                   qty.TA_MAX, qty.TA_CO)
nu, flow_through, ta_stop = qty.nu, qty.flow_through, qty.ta_stop

# --- OpenFOAM dictionaries -----------------------------------------------------


H = of.header

CONTROL = """application     simpleFoam;
startFrom       startTime;
startTime       0;
stopAt          endTime;
endTime         {end_time};
deltaT          1;
writeControl    timeStep;
writeInterval   {interval};
purgeWrite      {purge};
writeFormat     ascii;
writePrecision  12;
timeFormat      general;
runTimeModifiable false;
"""

SCHEMES = """ddtSchemes      { default steadyState; }
gradSchemes     { default cellLimited Gauss linear 1; }
divSchemes
{
    default         none;
    div(phi,U)      bounded Gauss linearUpwind grad(U);
    div(phi,k)      bounded Gauss upwind;
    div(phi,omega)  bounded Gauss upwind;
    div(phi,epsilon) bounded Gauss upwind;
    div((nuEff*dev2(T(grad(U))))) Gauss linear;
}
laplacianSchemes { default Gauss linear limited corrected 0.5; }
interpolationSchemes { default linear; }
snGradSchemes   { default limited corrected 0.5; }
wallDist        { method meshWave; }
"""

SOLUTION = """solvers
{
    p
    {
        solver          GAMG;
        smoother        GaussSeidel;
        tolerance       1e-9;
        relTol          0.05;
    }
    "(U|k|omega|epsilon)"
    {
        solver          smoothSolver;
        smoother        symGaussSeidel;
        tolerance       1e-10;
        relTol          0.1;
    }
}
SIMPLE
{
    nNonOrthogonalCorrectors 1;
    consistent      yes;
    residualControl
    {
        p               1e-5;
        U               1e-6;
        "(k|omega|epsilon)" 1e-6;
    }
}
relaxationFactors
{
    fields          { p 1; }
    equations       { U 0.8; "(k|omega|epsilon)" 0.6; }
}
"""

#: the gated model, and realizable k-ε for comparison with Štigler et al.'s
#: CFD (task 0162 step 4); the turbulence fields each solves for
MODELS = {"sst": ("kOmegaSST", "omega"), "rke": ("realizableKE", "epsilon")}

# --- the transient run, set up as the paper's CFD (task 0162 Q3, part 2) ----------
# pimpleFoam from rest.  The slowest branch (b at Div a, q = 0.6: 0.4 m/s)
# takes 6.25 s to flush, so: settle for three of its flow-throughs (20 s),
# then average p over 12 s, about two more (``fieldAverage``), with 12
# samples, one a second, for the spread.  Fixed before the run.
TRANSIENT_END, TRANSIENT_WINDOW, TRANSIENT_SAMPLES = 32.0, 12.0, 12

CONTROL_TRANSIENT = """application     pimpleFoam;
startFrom       startTime;
startTime       0;
stopAt          endTime;
endTime         {end_time};
deltaT          1e-4;
adjustTimeStep  yes;
maxCo           1;
maxDeltaT       0.01;
writeControl    adjustableRunTime;
writeInterval   {interval};
purgeWrite      {purge};
writeFormat     ascii;
writePrecision  12;
timeFormat      general;
timePrecision   8;
runTimeModifiable false;
functions
{{
    pAverage
    {{
        type            fieldAverage;
        libs            (fieldFunctionObjects);
        timeStart       {window_start};
        writeControl    writeTime;
        fields          ( p {{ mean on; prime2Mean off; base time; }} );
    }}
}}
"""

SOLUTION_TRANSIENT = """solvers
{
    p
    {
        solver          GAMG;
        smoother        GaussSeidel;
        tolerance       1e-6;
        relTol          0.01;
    }
    pFinal
    {
        $p;
        relTol          0.01;          // relTol 0 stalls at 1.3e-6 for 1000 iterations
    }
    "(U|k|epsilon)Final"
    {
        solver          smoothSolver;
        smoother        symGaussSeidel;
        tolerance       1e-8;
        relTol          0;
    }
}
PIMPLE
{
    nOuterCorrectors 1;
    nCorrectors     2;
    nNonOrthogonalCorrectors 1;
}
"""

TURBULENCE = """simulationType  RAS;
RAS
{{
    RASModel        {ras};
    turbulence      on;
    printCoeffs     on;
}}
"""

DIMS = {"U": "[0 1 -1 0 0 0 0]", "p": "[0 2 -2 0 0 0 0]", "k": "[0 2 -2 0 0 0 0]",
        "omega": "[0 0 -1 0 0 0 0]", "epsilon": "[0 2 -3 0 0 0 0]",
        "nut": "[0 2 -1 0 0 0 0]"}


# --- the time-accurate run, read as its time mean (task 0186) ----------------------
# A steady solve that plateaus (tasks 0050, 0186): simpleFoam from rest for
# TA_STEADY iterations, then pimpleFoam from its fields, SST with
# Spalding's wall as the steady levels, in resumable chunks of half a
# flow-through.  Level 1 doesn't settle: it cycles (task 0186 Q1), so
# p is averaged (``fieldAverage``) from TA_SETTLE flow-throughs and the
# coefficients read from pMean.  The run stops when both running means
# change by under TA_MEAN_TOL relative over the last flow-through, else
# at TA_MAX flow-throughs.  Both coefficients are also rebuilt at every
# step from the station layers' p (:func:`station_zones`), for the
# cycle's frequency and the mean's uncertainty (batch means over whole
# flow-throughs).
TA_STEADY = 2000          # the fixed-wall k = 1 plateau sets in by iteration ~800
# TA_CHUNK, TA_SETTLE, TA_MEAN_TOL, TA_MAX and TA_CO: quantities.py's
#: simulated seconds between saves inside a chunk, so a stopped chunk
#: resumes from its last save, not its start; the last two are kept
#: (level 2's first attempt lost 6 h, task 0186)
TA_SAVE = 0.5
TA_SCHEMES = (SCHEMES.replace("default steadyState;", "default backward;")
              .replace("bounded Gauss", "Gauss"))
#: the bend's (task 0050) with the tee's non-orthogonal corrector; ddtCorr
#: at v2406's default (on)
TA_SOLUTION = """solvers
{
    p
    {
        solver          GAMG;
        smoother        GaussSeidel;
        tolerance       1e-7;
        relTol          0.01;
    }
    pFinal
    {
        solver          GAMG;
        smoother        GaussSeidel;
        tolerance       1e-7;
        relTol          0;
    }
    "(U|k|omega)"
    {
        solver          smoothSolver;
        smoother        symGaussSeidel;
        tolerance       1e-9;
        relTol          0.1;
    }
    "(U|k|omega)Final"
    {
        solver          smoothSolver;
        smoother        symGaussSeidel;
        tolerance       1e-9;
        relTol          0;
    }
}
PIMPLE
{
    momentumPredictor yes;
    nOuterCorrectors 2;
    nCorrectors     2;
    nNonOrthogonalCorrectors 1;
}
relaxationFactors
{
    equations       { ".*" 1; }
}
"""
TA_CONTROL = """application     pimpleFoam;
startFrom       latestTime;
startTime       0;
stopAt          endTime;
endTime         {end_time};
deltaT          1e-4;
adjustTimeStep  yes;
maxCo           {co};
maxDeltaT       1;
writeControl    adjustableRunTime;
writeInterval   {interval};
purgeWrite      2;
writeFormat     ascii;
writePrecision  12;
timeFormat      general;
timePrecision   12;
runTimeModifiable false;
functions
{{
{monitors}    pAverage
    {{
        type            fieldAverage;
        libs            (fieldFunctionObjects);
        timeStart       {avg_start};
        writeControl    writeTime;
        fields          ( p {{ mean on; prime2Mean off; base time; }} );
    }}
}}
"""


#: the steady levels' run, as the stored levels ran it (README): 8000
#: iterations, the coefficients the mean over the last 2400 (12 fields), as
#: the steady solve oscillates with a period of about 1200
STEADY_END, STEADY_WINDOW, STEADY_SAMPLES = 8000, 2400, 12


def turbulence(v: float) -> tuple[float, float, float]:
    """k, ω and ε for 5 % intensity and a 0.07 D mixing length at speed *v*."""
    k = max(1.5 * (0.05 * v) ** 2, 1e-10)
    omega = math.sqrt(k) / (0.09 ** 0.25 * 0.07 * D)
    return k, omega, 0.09 * k * omega


def boundary(field: str, branch: str, flow: float, pressure: bool, area: float) -> str:
    """One branch's condition for *field*: flow *flow* (out +, m³/s)."""
    k, omega, epsilon = turbulence(abs(flow) / area)
    inlet = flow < 0 or (flow == 0 and not pressure)
    if field == "U":
        if pressure:
            return "type pressureInletOutletVelocity; value uniform (0 0 0);"
        if inlet:
            return f"type flowRateInletVelocity; volumetricFlowRate constant {of.num(-flow)}; " \
                   "value uniform (0 0 0);"
        return f"type flowRateOutletVelocity; volumetricFlowRate constant {of.num(flow)}; " \
               "value uniform (0 0 0);"
    if field == "p":
        return "type fixedValue; value uniform 0;" if pressure else "type zeroGradient;"
    if field == "nut":
        return "type calculated; value uniform 0;"
    value = {"k": k, "omega": omega, "epsilon": epsilon}[field]
    if inlet:
        return f"type fixedValue; value uniform {of.num(value)};"
    return f"type inletOutlet; inletValue uniform {of.num(value)}; value uniform {of.num(value)};"


WALL = {"U": "type noSlip;", "p": "type zeroGradient;",
        "k": "type kqRWallFunction; value uniform {k};",
        "omega": "type omegaWallFunction; value uniform {omega};",
        "epsilon": "type epsilonWallFunction; value uniform {epsilon};",
        "nut": "type nutUSpaldingWallFunction; value uniform 0;"}
#: the transient run's wall: nearest v2406 has to Fluent's non-equilibrium
#: wall functions (the paper's), the log law with the velocity scale
#: C_μ^¼ k^½ and ε and G set in the wall cell; it lacks their
#: pressure-gradient term.  Both switch to the laminar law below y⁺ ≈ 11;
#: the wall cell sits near y⁺ 14 at k = 2.
NUT_TRANSIENT = "type nutkWallFunction; value uniform 0;"
#: --wall: nut's wall function; ``nutk`` is the transient set-up's, run steady
#: to separate the wall treatment from the solver (task 0162 Q4)
NUT_WALL = {"spalding": WALL["nut"], "nutk": NUT_TRANSIENT}


def write_case(case: Path, flows: dict, pressure_branch: str, area: float, end_time: float,
               interval: float, purge: int, re: float, model: str = "sst",
               transient: bool = False, window: float = 0.0, wall: str | None = None) -> None:
    ras, extra = MODELS[model]
    wall = wall or ("nutk" if transient else "spalding")
    for d in ("0", "constant", "system"):
        (case / d).mkdir(parents=True, exist_ok=True)
    if transient:
        control = CONTROL_TRANSIENT.format(end_time=f"{end_time:g}", interval=f"{interval:g}",
                                           purge=purge, window_start=f"{end_time - window:g}")
        schemes = SCHEMES.replace("default steadyState;", "default backward;")
        solution = SOLUTION_TRANSIENT
    else:
        control = CONTROL.format(end_time=int(end_time), interval=int(interval), purge=purge)
        schemes, solution = SCHEMES, SOLUTION
    files = {
        "system/controlDict": H("dictionary", "controlDict", "system") + control,
        "system/fvSchemes": H("dictionary", "fvSchemes", "system") + schemes,
        "system/fvSolution": H("dictionary", "fvSolution", "system") + solution,
        "constant/transportProperties": H("dictionary", "transportProperties", "constant")
        + f"transportModel  Newtonian;\nnu              {of.num(nu(re))};\n",
        "constant/turbulenceProperties": H("dictionary", "turbulenceProperties", "constant")
        + TURBULENCE.format(ras=ras),
    }
    for name, text in files.items():
        (case / name).write_text(text, encoding="utf-8", newline="\n")
    k0, omega0, epsilon0 = turbulence(U_TOTAL)
    internal = {"U": "uniform (0 0 0)", "p": "uniform 0", "k": f"uniform {of.num(k0)}",
                "omega": f"uniform {of.num(omega0)}", "epsilon": f"uniform {of.num(epsilon0)}",
                "nut": "uniform 0"}
    for f, dims in DIMS.items():
        if f in ("omega", "epsilon") and f != extra:
            continue
        cls = "volVectorField" if f == "U" else "volScalarField"
        rows = [f"    {PATCH[b]:12s} {{ {boundary(f, b, flows[b], b == pressure_branch, area)} }}"
                for b in ("a", "b", "c")]
        cond = NUT_WALL[wall] if f == "nut" else WALL[f]
        rows.append(f'    "fluid_wall.*" {{ {cond.format(k=of.num(k0), omega=of.num(omega0), epsilon=of.num(epsilon0))} }}')
        text = (H(cls, f, "0") + f"dimensions      {dims};\ninternalField   {internal[f]};\n"
                "boundaryField\n{\n" + "\n".join(rows) + "\n}\n")
        (case / "0" / f).write_text(text, encoding="utf-8", newline="\n")


def write_precursor(case: Path, end_time: int, re: float = RE) -> None:
    """The periodic pipe at the total branch's U and Re, with the tee's
    schemes, solver settings and wall (task 0186): it checks the wall
    function on the level's section against McKeon's f (task 0049)."""
    for d in ("0", "constant", "system"):
        (case / d).mkdir(parents=True, exist_ok=True)
    solution = SOLUTION.replace("    consistent      yes;\n",
                                "    consistent      yes;\n    pRefCell        0;\n"
                                "    pRefValue       0;\n", 1)
    files = {
        "system/controlDict": H("dictionary", "controlDict", "system")
        + CONTROL.format(end_time=end_time, interval=end_time, purge=0),
        "system/fvSchemes": H("dictionary", "fvSchemes", "system") + SCHEMES,
        "system/fvSolution": H("dictionary", "fvSolution", "system") + solution,
        "system/createPatchDict": H("dictionary", "createPatchDict", "system")
        + tpf.CREATE_PATCH.format(L=of.num(PRECURSOR)),
        "constant/fvOptions": H("dictionary", "fvOptions", "constant")
        + tpf.FVOPTIONS.format(u=of.num(U_TOTAL)),
        "constant/transportProperties": H("dictionary", "transportProperties", "constant")
        + f"transportModel  Newtonian;\nnu              {of.num(nu(re))};\n",
        "constant/turbulenceProperties": H("dictionary", "turbulenceProperties", "constant")
        + TURBULENCE.format(ras=MODELS["sst"][0]),
    }
    for name, text in files.items():
        (case / name).write_text(text, encoding="utf-8", newline="\n")
    k0, omega0, _ = turbulence(U_TOTAL)
    internal = {"U": f"uniform ({of.num(U_TOTAL)} 0 0)", "p": "uniform 0",
                "k": f"uniform {of.num(k0)}", "omega": f"uniform {of.num(omega0)}",
                "nut": "uniform 0"}
    for f in ("U", "p", "k", "omega", "nut"):
        cls = "volVectorField" if f == "U" else "volScalarField"
        w = WALL[f].format(k=of.num(k0), omega=of.num(omega0))
        (case / "0" / f).write_text(
            H(cls, f, "0") + f"dimensions      {DIMS[f]};\ninternalField   {internal[f]};\n"
            "boundaryField\n{\n    cyc_in      { type cyclic; }\n"
            f"    cyc_out     {{ type cyclic; }}\n    fluid_wall  {{ {w} }}\n}}\n",
            encoding="utf-8", newline="\n")



# --- post-processing -------------------------------------------------------------

def _wall_faces(case: Path) -> tuple[dict, np.ndarray, np.ndarray, np.ndarray]:
    """Per wall patch (``fluid_wall*``) its face labels; and the mesh's face
    centres, area vectors and owners."""
    mesh = case / "constant/polyMesh"
    pts, faces = of.read_points(mesh / "points"), of.read_faces(mesh / "faces")
    fc, sf = of.face_geometry(pts, faces)
    text = (mesh / "boundary").read_text(encoding="utf-8")
    names = re.findall(r"^\s*(fluid_wall\w*)\s*\n\s*\{", text, re.M)
    return ({n: of.read_patch_faces(mesh / "boundary", n) for n in names},
            fc, sf, of.read_labels(mesh / "owner"))


def wall_yplus(case: Path, cc: np.ndarray, re: float = RE) -> dict:
    """The wall cells' y⁺ at the last time: d √(ν_eff |U| / d) / ν per wall
    face, d the cell centre's distance from the face (as OpenFOAM's yPlus,
    ν_eff with the wall function's ν_t); area-weighted mean, and range,
    over every wall and per branch's straight (task 0186)."""
    walls, fc, sf, owner = _wall_faces(case)
    t = of.latest_time(case)
    U = of.read_internal(t / "U", 3)
    v = nu(re)
    out = {}
    for name, idx in walls.items():
        area = np.linalg.norm(sf[idx], axis=1)
        n = sf[idx] / area[:, None]
        c = owner[idx]
        d = np.abs(np.einsum("ij,ij->i", cc[c] - fc[idx], n))
        nut = of.read_patch_values(t / "nut", name, len(idx))
        yp = d * np.sqrt((v + nut) * np.linalg.norm(U[c], axis=1) / d) / v
        out[name] = (yp, area)
    yp = np.concatenate([y for y, _ in out.values()])
    area = np.concatenate([a for _, a in out.values()])
    per = {name: {"mean": float(np.average(y, weights=a)), "min": float(y.min()),
                  "max": float(y.max())} for name, (y, a) in out.items()}
    return {"mean": float(np.average(yp, weights=area)), "min": float(yp.min()),
            "max": float(yp.max()), "patches": per}


def precursor_results(case: Path, log: str, reynolds: float = RE) -> dict:
    """f from the periodic pipe's momentum balance, against McKeon (task
    0049's gate F_GATE), and its wall cells' y⁺."""
    walls, fc, sf, owner = _wall_faces(case)
    wall = walls["fluid_wall"]
    mesh = case / "constant/polyMesh"
    neigh = of.read_labels(mesh / "neighbour")
    cc, vol = of.cell_geometry(fc, sf, owner, neigh, int(max(owner.max(), neigh.max())) + 1)
    a_wall = float(np.linalg.norm(sf[wall], axis=1).sum())
    grads = [float(v) for v in re.findall(r"pressure gradient = ([-\d.eE+]+)", log)]
    tau = grads[-1] * vol.sum() / a_wall
    U = of.read_internal(of.latest_time(case) / "U", 3)
    ub = float(np.sum(vol * U[:, 0]) / vol.sum())
    f = 8 * tau / ub ** 2
    n = sf[wall] / np.linalg.norm(sf[wall], axis=1)[:, None]
    d = np.abs(np.einsum("ij,ij->i", cc[owner[wall]] - fc[wall], n))
    yplus = math.sqrt(tau) * d / nu(reynolds)
    f_ref = tpm.mckeon(reynolds)
    steps = re.findall(r"^Time = (\d+)", log, re.M)
    return {"f": f, "f_mckeon": f_ref, "f_err_mckeon": f / f_ref - 1,
            "f_ok": bool(abs(f / f_ref - 1) <= F_GATE), "u_b": ub,
            "yplus_first_mean": float(yplus.mean()), "yplus_first_max": float(yplus.max()),
            "steps": int(steps[-1]) if steps else 0,
            "converged": "solution converged in" in log}




def geometry(case: Path) -> dict:
    """The mesh, its cell centres and volumes, the junction centre, and
    each branch's outward axis and port area."""
    mesh = case / "constant/polyMesh"
    pts, faces = of.read_points(mesh / "points"), of.read_faces(mesh / "faces")
    owner, neigh = of.read_labels(mesh / "owner"), of.read_labels(mesh / "neighbour")
    fc, sf = of.face_geometry(pts, faces)
    n_cells = int(max(owner.max(), neigh.max())) + 1
    cc, vol = of.cell_geometry(fc, sf, owner, neigh, n_cells)
    port = {}
    for b, patch in PATCH.items():
        idx = of.read_patch_faces(mesh / "boundary", patch)
        area = np.linalg.norm(sf[idx], axis=1)
        port[b] = {"centre": (fc[idx] * area[:, None]).sum(0) / area.sum(),
                   "area": float(area.sum())}
    # a and b lie on the x axis, c on the z axis through the centre
    centre = np.array([port["c"]["centre"][0], 0.0, port["a"]["centre"][2]])
    axes = {b: (port[b]["centre"] - centre) / np.linalg.norm(port[b]["centre"] - centre)
            for b in PATCH}
    return {"cc": cc, "vol": vol, "centre": centre, "axes": axes, "port": port}


def layer_pressure(g: dict, p: np.ndarray, branch: str) -> tuple[np.ndarray, np.ndarray]:
    """(distance from the centre, volume-averaged p) per axial cell layer
    of *branch* beyond 2 D from the centre: the area average of the layer."""
    rel = g["cc"] - g["centre"]
    s = rel @ g["axes"][branch]
    radial = np.linalg.norm(rel - np.outer(s, g["axes"][branch]), axis=1)
    sel = (s > 2 * D) & (radial < 1.01 * R)
    key = np.round(s[sel] / (1e-4 * D)).astype(np.int64)      # one key per layer
    layers, inv = np.unique(key, return_inverse=True)
    vol = np.bincount(inv, weights=g["vol"][sel])
    pv = np.bincount(inv, weights=g["vol"][sel] * p[sel])
    sv = np.bincount(inv, weights=g["vol"][sel] * s[sel])
    return sv / vol, pv / vol


def station_zones(g: dict) -> dict:
    """The axial layers either side of each station, per branch: zone name
    → (branch, the layer's distance from the centre, its cell labels)."""
    zones = {}
    for b in PATCH:
        rel = g["cc"] - g["centre"]
        s = rel @ g["axes"][b]
        radial = np.linalg.norm(rel - np.outer(s, g["axes"][b]), axis=1)
        sel = np.flatnonzero((s > 2 * D) & (radial < 1.01 * R))
        key = np.round(s[sel] / (1e-4 * D)).astype(np.int64)
        layers, inv = np.unique(key, return_inverse=True)
        centre = (np.bincount(inv, weights=g["vol"][sel] * s[sel])
                  / np.bincount(inv, weights=g["vol"][sel]))
        need = set()
        for x in STATIONS:
            i = int(np.searchsorted(centre, x))
            need |= {max(i - 1, 0), min(i, len(centre) - 1)}
        for i in sorted(need):
            zones[f"st_{b}_{i}"] = (b, float(centre[i]), sel[inv == i])
    return zones


def write_station_zones(case: Path, zones: dict) -> None:
    body = f"{len(zones)}\n(\n"
    for name, (_, _, idx) in zones.items():
        body += (f"{name}\n{{\n    type cellZone;\ncellLabels      List<label> {len(idx)}\n(\n"
                 + "\n".join(map(str, idx)) + "\n)\n;\n}\n")
    (case / "constant/polyMesh/cellZones").write_text(
        H("regIOobject", "cellZones", "constant/polyMesh") + body + ")\n", encoding="utf-8", newline="\n")


def _monitor(name: str) -> str:
    return f"""    {name}
    {{
        type            volFieldValue;
        libs            (fieldFunctionObjects);
        writeControl    timeStep;
        writeInterval   1;
        log             false;
        writeFields     false;
        regionType      cellZone;
        name            {name};
        operation       volAverage;
        fields          (p);
    }}
"""


def _series(case: Path, name: str) -> dict:
    """A volFieldValue's {time: value} over every restart, later restarts
    overriding the times they repeat (``volFieldValue_<t>.dat`` beside the
    first file when a restart's time already has a directory)."""
    root = case / "postProcessing" / name
    files = sorted(set(root.glob("*/volFieldValue.dat")) | set(root.glob("*/volFieldValue_*.dat")),
                   key=lambda f: f.stat().st_mtime)
    rows = {}
    for f in files:
        for line in f.read_text(encoding="utf-8").splitlines():
            parts = line.split()
            if parts and not parts[0].startswith("#"):
                rows[float(parts[0])] = float(parts[1])
    return rows


def _areas(g: dict) -> dict:
    return {b: g["port"][b]["area"] for b in PATCH}


def monitored(case: Path, g: dict, zones: dict, flows: dict, total: str,
              reynolds: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(t, ξ_PG, ξ_MGb) at every time step, from the station zones' p."""
    return qty.series({n: (b, x) for n, (b, x, _) in zones.items()},
                      {name: _series(case, name) for name in zones}, _areas(g), flows, total,
                      reynolds)


def coefficients(g: dict, p: np.ndarray, flows: dict, total: str, re: float) -> dict:
    """ξ_PG and ξ_MGb from the centre pressures (eqs. 5, 8, 15, 16)."""
    return qty.layer_coefficients(_areas(g), {b: layer_pressure(g, p, b) for b in PATCH}, flows,
                                  total, re)


def _ta_case(steady: Path, case: Path) -> None:
    """The pimpleFoam case: the steady start's mesh and last fields as its
    time 0, the time-accurate schemes and solution."""
    (case / "0").mkdir(parents=True)
    shutil.copytree(steady / "constant", case / "constant")
    (case / "system").mkdir()
    t = of.latest_time(steady)
    for f in ("U", "p", "k", "omega", "nut"):
        text = (t / f).read_text(encoding="utf-8")
        (case / "0" / f).write_text(re.sub(r'location\s+"[^"]*";', 'location    "0";', text),
                                    encoding="utf-8", newline="\n")
    for name, text in (("fvSchemes", TA_SCHEMES), ("fvSolution", TA_SOLUTION)):
        (case / "system" / name).write_text(H("dictionary", name, "system") + text,
                                            encoding="utf-8", newline="\n")





def _times(case: Path) -> list[Path]:
    return sorted((d for d in case.iterdir() if d.is_dir() and re.fullmatch(r"[\d.e+-]+", d.name)),
                  key=lambda d: float(d.name))


def _flux_monitor(patch: str) -> str:
    """The flow out through *patch* at every step (Q3's check measures q)."""
    return f"""    flux_{patch}
    {{
        type            surfaceFieldValue;
        libs            (fieldFunctionObjects);
        writeControl    timeStep;
        writeInterval   1;
        log             false;
        writeFields     false;
        regionType      patch;
        name            {patch};
        operation       sum;
        fields          (phi);
    }}
"""


def _flux_series(case: Path, patch: str) -> dict:
    root = case / "postProcessing" / f"flux_{patch}"
    files = sorted(set(root.glob("*/surfaceFieldValue.dat"))
                   | set(root.glob("*/surfaceFieldValue_*.dat")), key=lambda f: f.stat().st_mtime)
    rows = {}
    for f in files:
        for line in f.read_text(encoding="utf-8").splitlines():
            parts = line.split()
            if parts and not parts[0].startswith("#"):
                rows[float(parts[0])] = float(parts[1])
    return rows


def _set_patch(path: Path, patch: str, condition: str) -> None:
    """Replace *patch*'s entry in the field file *path* by *condition*."""
    text = path.read_text(encoding="utf-8")
    new, n = re.subn(rf"(\n\s*{patch}\s*\n\s*\{{)[^{{}}]*(\}})",
                     lambda m: f"{m.group(1)}\n        {condition}\n    {m.group(2)}", text, count=1)
    if n != 1:
        raise ValueError(f"{path}: no entry {patch}")
    path.write_text(new, encoding="utf-8", newline="\n")


def save_interval(chunk: float) -> float:
    """The write interval: *chunk* split evenly into steps of at most
    :data:`TA_SAVE`, so the chunk's end is a write time."""
    return chunk / max(math.ceil(chunk / TA_SAVE - 1e-9), 1)


def _recover(case: Path) -> None:
    """Saves a stopped parallel run left in ``processor*/`` (the solver
    reconstructs only when it finishes): reconstruct them, then remove
    the processor folders, so the chunk resumes from the last save."""
    procs = sorted(case.glob("processor*"))
    if not procs:
        return
    t = float(_times(case)[-1].name)
    if any(float(d.name) > t + 1e-9 for d in _times(procs[0])):
        of.foam("reconstructPar -newTimes", case, log="log.reconstructPar.recover")
        print(f"[{case.parent.name}] recovered the saves of a stopped run, to "
              f"t = {float(_times(case)[-1].name):g} s", flush=True)
    of.foam("rm -rf processor*", case, log="log.recover.clean")


def _chunk_logs(case: Path, n: int) -> list[Path]:
    """Chunk *n*'s solver logs, the first attempt's and each resumed one's."""
    return sorted((f for f in case.glob(f"log.pimpleFoam.{n}*")
                   if re.fullmatch(rf"log\.pimpleFoam\.{n}(r\d+)?", f.name)),
                  key=lambda f: (len(f.name), f.name))


def _ta_chunk(case: Path, zones: dict, end: float, ft: float, co: float, n_proc: int,
              n: int, extra: str = "") -> tuple[Path, str]:
    """One pimpleFoam run to *end*: its latest time and log.  A chunk that
    was stopped resumes from its last save (:data:`TA_SAVE`), its log
    beside the first (``log.pimpleFoam.<n>r<k>``)."""
    (case / "system/controlDict").write_text(
        H("dictionary", "controlDict", "system")
        + TA_CONTROL.format(end_time=of.num(end), interval=of.num(save_interval(TA_CHUNK * ft)),
                            co=of.num(co), avg_start=of.num(TA_SETTLE * ft),
                            monitors="".join(_monitor(z) for z in zones) + extra),
        encoding="utf-8", newline="\n")
    _recover(case)
    t_before = float(_times(case)[-1].name)
    tries = len(_chunk_logs(case, n))
    name = f"log.pimpleFoam.{n}" + (f"r{tries}" if tries else "")
    if tries:
        print(f"[{case.parent.name}] chunk {n} resumes at t = {t_before:g} s", flush=True)
    log = of.run_solver(case, "pimpleFoam", n_proc=n_proc, log=name)
    last = _times(case)[-1]
    if float(last.name) <= t_before + 1e-9:
        raise SystemExit(f"[{case.parent.name}] the chunk from t = {t_before:g} wrote no time; "
                         f"see {case.name}/{name}")
    return last, log


def _chunk_cost(case: Path, n: int) -> tuple[int, float]:
    """Chunk *n*'s steps and clock seconds over every attempt so far."""
    steps, clock = 0, 0.0
    for f in _chunk_logs(case, n):
        text = f.read_text(encoding="utf-8", errors="replace")
        steps += len(re.findall(r"^Time = ", text, re.M))
        c = re.findall(r"ClockTime = ([\d.e+-]+) s", text)
        clock += float(c[-1]) if c else 0.0
    return steps, clock


def chunk_record(case: Path, n: int, last: Path) -> dict:
    """Chunk *n*'s steps and clock time over every attempt."""
    steps, clock = _chunk_cost(case, n)
    return {"end": float(last.name), "steps": steps, "clock_s": clock,
            "attempts": len(_chunk_logs(case, n))}


def _tidy_times(case: Path) -> None:
    """A restart needs the latest time only; after the chunk's record."""
    for d in _times(case)[:-1]:
        house.tidy(d)





def clock_used(case: Path, h: dict) -> float:
    """The solver's clock seconds so far: every recorded chunk, and the
    attempts of the chunk under way (stopped runs count too)."""
    return sum(c["clock_s"] or 0.0 for c in h["chunks"]) + _chunk_cost(case, len(h["chunks"]))[1]


def chunk_rate(h: dict) -> float | None:
    """Simulated seconds per clock second over the last recorded chunk."""
    if not h["chunks"] or not h["chunks"][-1]["clock_s"]:
        return None
    start = h["chunks"][-2]["end"] if len(h["chunks"]) > 1 else 0.0
    return (h["chunks"][-1]["end"] - start) / h["chunks"][-1]["clock_s"]


def capped_end(t_now: float, end: float, start: float, interval: float, left_s: float,
               rate: float | None) -> float:
    """The chunk's end shortened to what *left_s* clock seconds reach at
    *rate* simulated seconds per clock second (with a 5 % margin), on a
    save time counted from the chunk's *start*; *end* when it fits or
    there is no rate yet.  At most *t_now* (nothing left)."""
    if rate is None:
        return end
    reach = t_now + 0.95 * left_s * rate
    if reach >= end:
        return end
    return max(round(start + math.floor((reach - start) / interval + 1e-9) * interval, 9), t_now)




SLICE = """functions
{
    slice
    {
        type            surfaces;
        libs            (sampling);
        surfaceFormat   vtk;
        fields          (U p pMean);
        interpolate     false;
        surfaces
        {
            midplane
            {
                type            cuttingPlane;
                point           (0 0 0);
                normal          (0 1 0);
                interpolate     false;
            }
        }
    }
}
"""


def write_slice(case: Path, out: Path) -> Path:
    """The mid-plane y = 0 (the three branch axes lie in it), U, p and pMean
    at the last time, as VTK at *out*: 0199's flow picture (decision 0060)."""
    (case / "system/slice").write_text(H("dictionary", "slice", "system") + SLICE,
                                       encoding="utf-8", newline="\n")
    # -fields: postProcess loads no field by itself, and the slice would be geometry only
    of.foam("postProcess -latestTime -fields '(U p pMean)' -dict system/slice", case,
            log="log.slice")
    got = sorted((case / "postProcessing/slice").glob("*/midplane.vtp"))
    if not got:
        raise SystemExit(f"{case}: no slice written; see log.slice")
    out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(got[-1], out)
    return out


def cycle_check(config: str, q: float, k: int, work: Path, n_proc: int,
                reynolds: float = RE, co: float = TA_CO / 2, ddt_corr: bool = True,
                pressure_outlet: str | None = None) -> dict:
    """Design answer Q1, step 1: is the cycle physical (in the URANS sense)?
    From the kept time-accurate run's last state, *co* (Δt halved) for 1.5
    flow-throughs; its last flow-through's cycle against the run's own
    flow-through after the settling (TA_SETTLE to TA_SETTLE + 1).  Changes
    of frequency or band above ~10 % would make it numerical.  With
    *ddt_corr* False, PIMPLE's ``ddtCorr`` is off (Q2's test).  With
    *pressure_outlet* a branch (Q3's test), that outlet's flow-rate
    condition becomes a pressure outlet at the run's time-mean pressure
    there (pMean of its wall-adjacent cells, area-weighted), as the other
    pressure outlet; its flow is then measured every step, not set."""
    total, _, flows_of = CONFIGS[config]
    flows = flows_of(q)
    root = work / mesh_.point_name(config, q, k, reynolds, family=mesh_.FIXED, accurate=True)
    case = root / "transient"
    check = root / (f"check_co{co:g}" + ("" if ddt_corr else "_noddtcorr")
                    + (f"_p{pressure_outlet}" if pressure_outlet else ""))
    h = json.loads((case / "start.json").read_text(encoding="utf-8"))
    ft = h["flow_through"]
    g = geometry(case)
    zones = station_zones(g)
    if check.exists():
        shutil.rmtree(check)
    shutil.copytree(case, check, ignore=shutil.ignore_patterns("postProcessing", "log.*"))
    if not ddt_corr:                # v2406's default: on
        sol = check / "system/fvSolution"
        sol.write_text(sol.read_text(encoding="utf-8").replace(
            "PIMPLE\n{\n", "PIMPLE\n{\n    ddtCorr         false;\n", 1), encoding="utf-8", newline="\n")
    extra, out = "", {"co": co, "ddt_corr": ddt_corr, "reference_co": h["co"]}
    if pressure_outlet:
        patch = PATCH[pressure_outlet]
        mesh = check / "constant/polyMesh"
        idx = of.read_patch_faces(mesh / "boundary", patch)
        _, sf = of.face_geometry(of.read_points(mesh / "points"), of.read_faces(mesh / "faces"))
        area = np.linalg.norm(sf[idx], axis=1)
        last = _times(check)[-1]
        p_mean = of.read_internal(last / "pMean", 1).ravel()
        p_out = float(np.sum(area * p_mean[of.read_labels(mesh / "owner")[idx]]) / area.sum())
        _set_patch(last / "p", patch, f"type fixedValue; value uniform {of.num(p_out)};")
        _set_patch(last / "U", patch,
                   "type pressureInletOutletVelocity; value uniform (0 0 0);")
        extra = _flux_monitor(patch)
        out.update(pressure_outlet=pressure_outlet, p_outlet=p_out)
    t0 = float(_times(check)[-1].name)
    end = t0
    for n in range(3):
        end = round(end + TA_CHUNK * ft, 9)
        _ta_chunk(check, zones, end, ft, co, n_proc, n, extra)
        _tidy_times(check)
        print(f"[{check.name}] t = {end:g} s", flush=True)
    if pressure_outlet:
        q_set = abs(flows[pressure_outlet]) * U_TOTAL * math.pi * R ** 2
        fx = _flux_series(check, PATCH[pressure_outlet])
        tf = np.array(sorted(fx))
        m = tf >= t0 + TA_CHUNK * ft - 1e-9
        flux = np.array([fx[x] for x in tf])[m]
        out["flow"] = {"mean_over_set": qty._time_weighted(tf[m], flux) / q_set,
                       "band_over_set": float(np.ptp(flux) / q_set)}
    for name, c, lo in (("reference", case, TA_SETTLE * ft), ("run", check, t0 + TA_CHUNK * ft)):
        t, pg, mgb = monitored(c, g, zones, flows, total, reynolds)
        m = (t >= lo - 1e-9) & (t <= lo + ft + 1e-9)
        out[name] = {"window": [lo, lo + ft], "steps": int(m.sum()),
                     **{x: qty.ta_cycle(t[m], v[m]) for x, v in (("xi_PG", pg), ("xi_MGb", mgb))}}
    for x in ("xi_PG", "xi_MGb"):
        a, b = out["reference"][x], out["run"][x]
        out[f"{x}_change"] = {key: b[key] / a[key] - 1 for key in ("f_peak", "band", "mean")}
    return out




# --- the stages ---------------------------------------------------------------------

def _run_settings(args: dict) -> tuple[float, float, int, bool]:
    """(end time, averaging window, fields written over it, pimpleFoam) of
    the tee's solve: a time-accurate level's steady start, the from-rest
    transient study, or a steady level."""
    if args["accurate"]:
        return TA_STEADY, TA_STEADY, 1, False
    if args["transient"]:
        return TRANSIENT_END, TRANSIENT_WINDOW, TRANSIENT_SAMPLES, True
    return STEADY_END, STEADY_WINDOW, STEADY_SAMPLES, False


def setup(d: Path, args: dict) -> None:
    """The tee's case in ``d/tee`` from the mesh stage's ``mesh/tee.msh``
    (checkMesh), and on a fixed-wall level the precursor's in
    ``d/precursor``; ``d/setup.json``: checkMesh's facts (also at the top,
    as the volunteer tool reads them) and the averaging window."""
    d = Path(d)
    meshes = json.loads((d / mesh_.MESHES).read_text(encoding="utf-8"))
    _, pressure, flows_of = CONFIGS[args["config"]]
    end, window, samples, transient = _run_settings(args)
    case = d / "tee"
    house.remove(case)
    case.mkdir(parents=True)
    area = math.pi * R ** 2
    # the last samples + 1 writes span the last *window* iterations
    interval = window / samples if transient else max(window // samples, 1)
    write_case(case, {b: f * U_TOTAL * area for b, f in flows_of(args["q"]).items()}, pressure,
               area, end, interval, samples + 1, args["re"], args["model"], transient, window,
               args["wall"])
    tee = meshes["tee"]
    of.convert(case, d / tee["msh"], keep_orientation=tee["worst_sj"] > 0)    # task 0108
    check = of.check_mesh(case)
    if "precursor" in meshes:
        pc, pre = d / "precursor", meshes["precursor"]
        house.remove(pc)
        pc.mkdir(parents=True)
        write_precursor(pc, 4000, args["re"])
        of.convert(pc, d / pre["msh"], keep_orientation=pre["worst_sj"] > 0)
        of.foam("createPatch -overwrite", pc, log="log.createPatch")
    (d / "setup.json").write_text(json.dumps({"check": check, **check, "window": window},
                                             indent=1), encoding="utf-8", newline="\n")


def _precursor(d: Path, re_: float) -> dict | None:
    """The fixed-wall level's precursor solved (one process: decomposed,
    its cross-flow residuals floor above residualControl, task 0050), and
    its f against McKeon; None on a level without one."""
    pc = d / "precursor"
    if not pc.is_dir():
        return None
    cells = json.loads((d / mesh_.MESHES).read_text(encoding="utf-8"))["precursor"]["cells"]
    log = of.run_solver(pc, "simpleFoam", n_proc=1)
    pre = {"cells": cells, **precursor_results(pc, log, re_)}
    print(f"[{d.name}] precursor f {pre['f']:.5f}, McKeon {pre['f_mckeon']:.5f} "
          f"({pre['f_err_mckeon']:+.2%}), wall y+ {pre['yplus_first_mean']:.1f}, "
          f"converged {pre['converged']} in {pre['steps']}", flush=True)
    return pre


def _from_start(case: Path) -> None:
    """A solve that starts again: an earlier attempt's later times go."""
    for t in _times(case):
        if float(t.name) > 0:
            house.remove(t)
    for p in case.glob("processor*"):
        house.remove(p)


def _run_steady(d: Path, args: dict, n_proc: int) -> dict:
    """The precursor (fixed wall), then the tee: its record."""
    pre = _precursor(d, args["re"])
    case = d / "tee"
    _from_start(case)
    solver = "pimpleFoam" if args["transient"] else "simpleFoam"
    of.run_solver(case, solver, n_proc=n_proc)
    log = (case / f"log.{solver}").read_text(encoding="utf-8", errors="replace")
    steps = re.findall(r"^Time = ([\d.e+-]+)", log, re.M)
    steady = solver == "simpleFoam"
    return {"solver": solver, "steps": (int(steps[-1]) if steady else len(steps)) if steps else 0,
            **({} if steady else {"end_time": float(steps[-1]) if steps else 0.0}),
            "converged": "solution converged in" in log, "precursor": pre}


def _run_accurate(d: Path, args: dict, n_proc: int, max_hours: float | None) -> dict:
    """A time-accurate level (task 0186; see TA_STEADY): the precursor's
    check and the steady start, then pimpleFoam chunks in ``d/transient``
    until :func:`ta_stop` passes, or at TA_MAX flow-throughs.  Resumable:
    ``transient/start.json`` holds the start, ``transient/chunks.json``
    the chunks (the shared march).  *max_hours* caps the solver's clock
    time over every chunk and attempt: the last chunk is shortened to fit,
    and the record says ``stopped: "max_hours"``.  Writes the midplane
    slice beside ``d`` (``<level>_midplane.vtp``, 0199's flow picture)."""
    total, _, flows_of = CONFIGS[args["config"]]
    flows = flows_of(args["q"])
    steady, case = d / "tee", d / "transient"
    start_path = case / "start.json"
    if start_path.exists():
        h0 = json.loads(start_path.read_text(encoding="utf-8"))
        print(f"[{d.name}] resuming", flush=True)
    else:
        house.remove(case)
        pre = _precursor(d, args["re"])
        _from_start(steady)
        log = of.run_solver(steady, "simpleFoam", n_proc=n_proc)
        h0 = {"precursor": pre, "flow_through": flow_through(flows), "co": TA_CO,
              "steady_start": {"steps": len(re.findall(r"^Time = ", log, re.M)),
                               "converged": "solution converged in" in log}}
        _ta_case(steady, case)
        house.tidy(steady)
        write_station_zones(case, station_zones(geometry(case)))
        start_path.write_text(json.dumps(h0, indent=1), encoding="utf-8", newline="\n")
    ft = h0["flow_through"]
    g = geometry(case)
    zones = station_zones(g)
    plan: dict = {}

    def view(rows: list) -> dict:
        """The chunks so far as the stop rule and the cap read them."""
        return {"flow_through": ft, "chunks": [r["chunk"] for r in rows],
                "means": [r["mean"] for r in rows if r["mean"]]}

    def t_end(h: dict) -> float:
        return h["chunks"][-1]["end"] if h["chunks"] else 0.0

    def settled(rows: list) -> bool:
        h = view(rows)
        return ta_stop(h)["converged"] or t_end(h) >= TA_MAX * ft - 1e-9

    def capped(rows: list) -> bool:
        """The next chunk's end, shortened to the cap; True when nothing fits."""
        h = view(rows)
        end = round(t_end(h) + TA_CHUNK * ft, 9)
        if max_hours is not None:
            _recover(case)
            used, t_now = clock_used(case, h), float(_times(case)[-1].name)
            end = capped_end(t_now, end, t_end(h), save_interval(TA_CHUNK * ft),
                             max_hours * 3600 - used, chunk_rate(h))
            if end <= t_now + 1e-9:
                print(f"[{d.name}] stopped at the cap: {used / 3600:.1f} h of {max_hours:g} h "
                      f"used, t = {t_now:g} s", flush=True)
                return True
        plan["end"] = end
        return False

    def chunk(rows: list) -> dict:
        last, _ = _ta_chunk(case, zones, plan["end"], ft, h0["co"], n_proc, len(rows))
        mean = None
        if (last / "pMean").exists():
            c = coefficients(g, of.read_internal(last / "pMean", 1).ravel(), flows, total,
                             args["re"])
            mean = {"t": float(last.name), "xi_PG": c["xi_PG"], "xi_MGb": c["xi_MGb"]}
        return {"chunk": chunk_record(case, len(rows), last), "mean": mean}

    def after(rows: list, done: bool) -> None:
        _tidy_times(case)                           # a restart needs the latest time only
        h = view(rows)
        st, m, c = ta_stop(h), rows[-1]["mean"], h["chunks"][-1]
        print(f"[{d.name}] t = {c['end']:g} s ({c['end'] / ft:.2f} flow-throughs), "
              f"{c['steps']} steps in {c['clock_s']} s"
              + (f"; mean ξ_PG {m['xi_PG']:.6f}, ξ_MGb {m['xi_MGb']:.6f}, changes "
                 f"{st['xi_PG_change']}, {st['xi_MGb_change']}" if m else ""), flush=True)

    rows = march_.march(chunk, stop=settled, limit=capped, record=case / "chunks.json",
                        after=after)
    h = view(rows)
    st = ta_stop(h)
    stopped = ("converged" if st["converged"] else "max_flow_throughs"
               if t_end(h) >= TA_MAX * ft - 1e-9 else "max_hours")
    last = _times(case)[-1]
    vtp = write_slice(case, d.parent / f"{d.name}_midplane.vtp")
    print(f"[{d.name}] slice {vtp.name}: {vtp.stat().st_size / 1e6:.1f} MB", flush=True)
    return {"solver": "pimpleFoam", "co": h0["co"], "steps": sum(c["steps"] for c in h["chunks"]),
            "end_time": float(last.name), "flow_through_s": ft,
            "flow_throughs": float(last.name) / ft, **st, "stopped": stopped,
            "clock_h": clock_used(case, h) / 3600, "max_hours": max_hours,
            "steady_start": h0["steady_start"], "chunks": h["chunks"], "means": h["means"],
            "precursor": h0["precursor"]}


def run(d: Path, args: dict, n_proc: int, max_hours: float | None = None) -> None:
    """The level's solve; ``d/run.json``, its record."""
    d = Path(d)
    rec = (_run_accurate(d, args, n_proc, max_hours) if args["accurate"]
           else _run_steady(d, args, n_proc))
    (d / "run.json").write_text(json.dumps(rec, indent=1), encoding="utf-8", newline="\n")


def extract(d: Path, args: dict, write_samples) -> None:
    """The samples (``problem.json``'s): the ports' areas; each branch's
    layer pressures of the averaging window's fields and of their mean
    (a steady level), or of p's time mean (a time-accurate one, with its
    station layers at every step); the precursor's f.  ``solver.json``:
    checkMesh's facts, the run's record and the wall's y⁺."""
    d = Path(d)
    cols = {name: s["columns"] for name, s in qty.PROBLEM["samples"].items()}
    rec = json.loads((d / "run.json").read_text(encoding="utf-8"))
    setup_ = json.loads((d / "setup.json").read_text(encoding="utf-8"))
    case = d / ("transient" if args["accurate"] else "tee")
    g = geometry(case)
    # each port's volume flow, out positive (a boundary face's phi points out)
    last, bnd = of.latest_time(case), case / "constant/polyMesh/boundary"
    flux = {b: float(np.sum(of.read_patch_values(last / "phi", PATCH[b],
                                                 len(of.read_patch_faces(bnd, PATCH[b])))))
            for b in BRANCHES}
    write_samples(d / "samples/ports.csv", cols["ports"],
                  [(i, g["port"][b]["area"], flux[b]) for i, b in enumerate(BRANCHES)])
    window: list = []
    if args["accurate"]:
        p_mean = of.read_internal(_times(case)[-1] / "pMean", 1).ravel()
    else:
        span = setup_["window"]
        last = float(of.latest_time(case).name)
        times = sorted((t for t in case.iterdir() if t.name.replace(".", "").isdigit()
                        and t.name != "0" and float(t.name) >= last - span - 1e-9 * span),
                       key=lambda t: float(t.name))
        # A steady solve whose coefficients still wander (task 0162 step 4):
        # the mean over the window; the coefficients are linear in p, so
        # the mean field's are the samples' mean
        ps = [of.read_internal(t / "p", 1).ravel() for t in times]
        window = [(float(t.name), p) for t, p in zip(times, ps)]
        p_mean = np.mean(ps, axis=0)
        if rec["solver"] == "pimpleFoam":          # the time average over the window
            p_mean = of.read_internal(times[-1] / "pMean", 1).ravel()
    write_samples(d / "samples/layers.csv", cols["layers"],
                  [(j, t, i, s, p) for j, (t, pj) in enumerate(window)
                   for i, b in enumerate(BRANCHES) for s, p in zip(*layer_pressure(g, pj, b))])
    write_samples(d / "samples/layers_mean.csv", cols["layers_mean"],
                  [(i, s, p) for i, b in enumerate(BRANCHES)
                   for s, p in zip(*layer_pressure(g, p_mean, b))])
    zones = station_zones(g) if args["accurate"] else {}
    write_samples(d / "samples/zones.csv", cols["zones"],
                  [(z, BRANCHES.index(b), x) for z, (b, x, _) in enumerate(zones.values())])
    values = {name: _series(case, name) for name in zones}
    t = sorted(set.intersection(*(set(v) for v in values.values()))) if values else []
    write_samples(d / "samples/stations.csv", cols["stations"],
                  [(tj, z, values[name][tj]) for tj in t for z, name in enumerate(zones)])
    pre = rec.get("precursor")
    write_samples(d / "samples/precursor.csv", cols["precursor"], [(pre["f"],)] if pre else [])
    (d / "solver.json").write_text(json.dumps({"check": setup_["check"], "run": rec,
                                               "yplus": wall_yplus(case, g["cc"], args["re"])}),
                                   encoding="utf-8", newline="\n")
