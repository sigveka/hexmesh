"""The turbulent bend's OpenFOAM stages: setup, run, extract (task 0213).

``setup``: the precursor (task 0049's periodic pipe: gmshToFoam,
createPatch) and the bend (gmshToFoam, checkMesh), in ``precursor/`` and
``bend/``; a time-accurate level's in ``level/`` and, for a mapped start,
the level below's in ``source/`` (the layout volunteers' runs have had,
task 0190).  ``setup.json``: the meshes' facts and checkMesh's.

``run``: a steady level solves the precursor, maps its last U, k and ω
onto the bend's inlet, and solves the bend from rest (``run.json``).  A
time-accurate level runs :func:`transient_run`, resumably: the level
below first (``source/``, mapped onto this one and deleted), then this
one, pimpleFoam in chunks judged on K and the LDA points every step
(``run.json``, the run's record; ``source.json``).

``extract``: each LDA plane's slab of cells and K's two slabs, from the
final fields (``samples/planes.csv``, ``samples/k_slabs.csv``) and a
time-accurate level's averaged ones (``*_mean.csv``; no rows when there
are none).
"""
from __future__ import annotations

import importlib.util
import json
import math
import re
import shutil
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from hexmesh.study import openfoam as of                          # noqa: E402


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


stored = _load("stored", "validation/tools/results.py")            # clock_s, _finite (0093)
house = _load("housekeeping", "validation/tools/housekeeping.py")  # clean-up that never stops a run (0208)
march_ = _load("march", "validation/tools/march.py")               # the chunked run (0213)
tp = _load("turbulent_pipe_openfoam", "validation/turbulent_pipe/openfoam.py")  # task 0049's set-up
tpm = _load("turbulent_pipe_mesh", "validation/turbulent_pipe/mesh.py")         # mckeon, N_LAYERS
qty = _load("turbulent_bend_quantities", "validation/turbulent_bend/quantities.py")

D, R, U_B, RE, NU, R_K = qty.D, qty.R, qty.U_B, qty.RE, qty.NU, qty.R_K
PRECURSOR = qty.PROBLEM["geometry"]["precursor_length_D"] * D
FLOW_THROUGH, PLANES = qty.FLOW_THROUGH, qty.PLANES
CHECK = ("mesh_ok", "cells_foam", "max_non_orthogonality", "max_skewness", "max_aspect_ratio")

H = of.header

BEND_CONTROL = tp.CONTROL
#: task 0049's solution settings, with potentialFoam's (the bend's start)
BEND_SOLUTION = (tp.SOLUTION
                 .replace("solvers\n{", "solvers\n{\n    Phi\n    {\n        solver          GAMG;\n"
                          "        smoother        GaussSeidel;\n        tolerance       1e-8;\n"
                          "        relTol          0.01;\n    }", 1)
                 .replace("SIMPLE\n{", "potentialFlow\n{\n    nNonOrthogonalCorrectors 3;\n}\n"
                          "SIMPLE\n{", 1))
#: task 0049's schemes, with the scheme potentialFoam -writep needed (kept: harmless without it)
BEND_SCHEMES = tp.SCHEMES.replace("    div(phi,U) ", "    div(div(phi,U)) Gauss linear;\n    div(phi,U) ", 1)
FIELDS = ("U", "p", "k", "omega", "nut")
#: the steady solves' last iteration; they stop earlier on residualControl
END_TIME = qty.PROBLEM["time"]["stop"]["max_iterations"]


def _common(case: Path, end_time: int) -> None:
    for d in ("0", "constant", "system"):
        (case / d).mkdir(parents=True, exist_ok=True)
    files = {
        "system/controlDict": H("dictionary", "controlDict", "system")
        + BEND_CONTROL.format(end_time=end_time),
        "system/fvSchemes": H("dictionary", "fvSchemes", "system") + BEND_SCHEMES,
        "system/fvSolution": H("dictionary", "fvSolution", "system") + BEND_SOLUTION,
        "constant/transportProperties": H("dictionary", "transportProperties", "constant")
        + f"transportModel  Newtonian;\nnu              {of.num(NU)};\n",
        "constant/turbulenceProperties": H("dictionary", "turbulenceProperties", "constant")
        + tp.TURBULENCE,
    }
    for name, text in files.items():
        (case / name).write_text(text, encoding="utf-8", newline="\n")


def _start() -> tuple[float, float]:
    """k and ω to start from: 5 % intensity, a 0.07 D mixing length."""
    k = 1.5 * (0.05 * U_B) ** 2
    return k, math.sqrt(k) / (0.09 ** 0.25 * 0.07 * D)


def write_precursor(case: Path, end_time: int) -> None:
    _common(case, end_time)
    (case / "system/createPatchDict").write_text(
        H("dictionary", "createPatchDict", "system")
        + tp.CREATE_PATCH.format(L=of.num(PRECURSOR)), encoding="utf-8", newline="\n")
    (case / "constant/fvOptions").write_text(
        H("dictionary", "fvOptions", "constant") + tp.FVOPTIONS.format(u=of.num(U_B)),
        encoding="utf-8", newline="\n")
    k, omega = _start()
    internal = {"U": f"uniform ({of.num(U_B)} 0 0)", "p": "uniform 0", "k": f"uniform {of.num(k)}",
                "omega": f"uniform {of.num(omega)}", "nut": "uniform 0"}
    for f in FIELDS:
        cls = "volVectorField" if f == "U" else "volScalarField"
        w = tp.WALL["wfs"][f].format(k=of.num(k), omega=of.num(omega))
        (case / "0" / f).write_text(
            H(cls, f, "0") + f"dimensions      {tp.DIMS[f]};\ninternalField   {internal[f]};\n"
            "boundaryField\n{\n    cyc_in      { type cyclic; }\n"
            f"    cyc_out     {{ type cyclic; }}\n    fluid_wall  {{ {w} }}\n}}\n",
            encoding="utf-8", newline="\n")


def _nonuniform(values: np.ndarray) -> str:
    if values.ndim == 1:
        body = "\n".join(of.num(v) for v in values)
        return f"nonuniform List<scalar> {len(values)}\n(\n{body}\n)"
    body = "\n".join("(" + " ".join(of.num(c) for c in v) + ")" for v in values)
    return f"nonuniform List<vector> {len(values)}\n(\n{body}\n)"


def write_bend(case: Path, end_time: int, inlet: dict) -> None:
    """The bend's fields: the precursor's U, k and ω on the inlet; the
    outlet at p = 0 (inletOutlet for the rest); the walls as task 0049's
    Spalding set."""
    _common(case, end_time)
    k, omega = _start()
    internal = {"U": "uniform (0 0 0)", "p": "uniform 0", "k": f"uniform {of.num(k)}",
                "omega": f"uniform {of.num(omega)}", "nut": "uniform 0"}
    inl = {"U": f"type fixedValue; value {_nonuniform(inlet['U'])};",
           "p": "type zeroGradient;",
           "k": f"type fixedValue; value {_nonuniform(inlet['k'])};",
           "omega": f"type fixedValue; value {_nonuniform(inlet['omega'])};",
           "nut": "type calculated; value uniform 0;"}
    out = {"U": "type inletOutlet; inletValue uniform (0 0 0); value uniform (0 0 0);",
           "p": "type fixedValue; value uniform 0;",
           "k": f"type inletOutlet; inletValue uniform {of.num(k)}; value uniform {of.num(k)};",
           "omega": f"type inletOutlet; inletValue uniform {of.num(omega)}; value uniform {of.num(omega)};",
           "nut": "type calculated; value uniform 0;"}
    for f in FIELDS:
        cls = "volVectorField" if f == "U" else "volScalarField"
        w = tp.WALL["wfs"][f].format(k=of.num(k), omega=of.num(omega))
        (case / "0" / f).write_text(
            H(cls, f, "0") + f"dimensions      {tp.DIMS[f]};\ninternalField   {internal[f]};\n"
            f"boundaryField\n{{\n    fluid_inlet  {{ {inl[f]} }}\n"
            f"    fluid_outlet {{ {out[f]} }}\n    fluid_wall   {{ {w} }}\n}}\n",
            encoding="utf-8", newline="\n")


# --- the mesh's geometry, read back ---------------------------------------------------

def geometry(case: Path) -> dict:
    mesh = case / "constant/polyMesh"
    pts, faces = of.read_points(mesh / "points"), of.read_faces(mesh / "faces")
    owner, neigh = of.read_labels(mesh / "owner"), of.read_labels(mesh / "neighbour")
    fc, sf = of.face_geometry(pts, faces)
    n_cells = int(max(owner.max(), neigh.max())) + 1
    cc, vol = of.cell_geometry(fc, sf, owner, neigh, n_cells)
    return {"fc": fc, "sf": sf, "owner": owner, "cc": cc, "vol": vol, "boundary": mesh / "boundary"}


def inlet_values(pre: Path, bend: Path, k: int) -> dict:
    """The precursor's last U, k, ω at the bend's inlet faces: each face
    takes the precursor cell of the first layer whose centre, projected
    on x = 0, is nearest (identical sections: the distance is rounding)."""
    from scipy.spatial import cKDTree
    g, b = geometry(pre), geometry(bend)
    t = of.latest_time(pre)
    U = of.read_internal(t / "U", 3)
    kk = of.read_internal(t / "k", 1).ravel()
    om = of.read_internal(t / "omega", 1).ravel()
    dx = PRECURSOR / (tpm.N_LAYERS * k)                         # the axial cell
    first = g["cc"][:, 0] < g["cc"][:, 0].min() + 0.25 * dx     # the first layer's centres
    faces = of.read_patch_faces(b["boundary"], "fluid_inlet")
    dist, near = cKDTree(g["cc"][first][:, 1:]).query(b["fc"][faces][:, 1:])
    if len(np.unique(near)) != len(faces) or dist.max() > 1e-6 * D:
        raise RuntimeError(f"inlet mapping: {len(np.unique(near))} cells for {len(faces)} "
                           f"faces, worst distance {dist.max():.2e} m")
    idx = np.flatnonzero(first)[near]
    area = np.linalg.norm(b["sf"][faces], axis=1)
    return {"U": U[idx], "k": kk[idx], "omega": om[idx],
            "u_bulk": float(np.sum(U[idx, 0] * area) / area.sum()),
            "map_distance_max": float(dist.max())}


def sample(case: Path, k: int, u: str = "U", p: str = "p") -> tuple[dict, tuple]:
    """The latest time's fields *u* and *p* (the transient run's ``UMean``
    and ``pMean``) where the quantities read them: each LDA plane's cells
    (centres, w) and K's two slabs (volumes, p) (quantities' masks)."""
    g = geometry(case)
    cc, vol = g["cc"], g["vol"]
    t = of.latest_time(case)
    U = of.read_internal(t / u, 3)
    P = of.read_internal(t / p, 1).ravel()
    planes = {}
    for z in PLANES:
        near = qty.plane_cells(cc, k, z)
        planes[f"{z:g}"] = (cc[near], U[near, 1])
    before, later = qty.k_slabs(cc, k)
    return planes, ((vol[before], P[before]), (vol[later], P[later]))


def results(case: Path, k: int, pre: dict, u: str = "U", p: str = "p") -> dict:
    """The quantities from *case*'s latest fields, in memory (the run's
    own judging, and the ``--transient`` studies)."""
    return qty.results(*sample(case, k, u, p), pre["f"])


def precursor_results(case: Path, log: str) -> dict:
    """f from the momentum balance of the periodic pipe (task 0049)."""
    g = geometry(case)
    wall = of.read_patch_faces(g["boundary"], "fluid_wall")
    a_wall = float(np.linalg.norm(g["sf"][wall], axis=1).sum())
    grads = [float(v) for v in re.findall(r"pressure gradient = ([-\d.eE+]+)", log)]
    tau = grads[-1] * g["vol"].sum() / a_wall
    U = of.read_internal(of.latest_time(case) / "U", 3)
    ub = float(np.sum(g["vol"] * U[:, 0]) / g["vol"].sum())
    f = 8 * tau / ub ** 2
    n = g["sf"][wall] / np.linalg.norm(g["sf"][wall], axis=1)[:, None]
    d = np.abs(np.einsum("ij,ij->i", g["cc"][g["owner"][wall]] - g["fc"][wall], n))
    yplus = math.sqrt(tau) * d / NU
    return {"f": f, "f_mckeon": tpm.mckeon(RE), "f_err_mckeon": f / tpm.mckeon(RE) - 1,
            "u_b": ub, "yplus_first_mean": float(yplus.mean()),
            "yplus_first_max": float(yplus.max())}


# --- setup -----------------------------------------------------------------------------

def setup_case(d: Path, bend: dict, pre: dict, root: Path, end_time: int = END_TIME) -> dict:
    """The precursor (``d/precursor``) and the bend (``d/bend``) on the
    meshes *pre* and *bend* (``meshes.json`` records, files under
    *root*); ``d/setup.json``: their facts, and checkMesh's on the bend
    (also at the top, as the volunteer tool reads them)."""
    d = Path(d)
    pc, bc = d / "precursor", d / "bend"
    for c in (pc, bc):
        house.remove(c)
        c.mkdir(parents=True)
    write_precursor(pc, end_time)
    of.convert(pc, Path(root) / pre["msh"], keep_orientation=pre["min_sj"] > 0)   # task 0108
    of.foam("createPatch -overwrite", pc, log="log.createPatch")
    _common(bc, end_time)
    of.convert(bc, Path(root) / bend["msh"], keep_orientation=bend["min_sj"] > 0)
    check = of.check_mesh(bc)
    meta = {"k": bend["k"], "family": bend["family"], "cells": bend["cells"],
            "precursor_cells": pre["cells"], "min_sj": bend["min_sj"],
            "min_sicn": bend["min_sicn"], "check": check, "counts": bend["counts"],
            "first_cell": bend["first_cell"]}
    (d / "setup.json").write_text(json.dumps({**meta, **check}, indent=1), encoding="utf-8",
                                  newline="\n")
    return meta


def setup(d: Path, args: dict) -> None:
    """The level's cases from the mesh stage's ``mesh/meshes.json``: a
    steady level's in *d*, a time-accurate one's in ``d/level`` (and the
    level below's in ``d/source``); ``d/setup.json``."""
    d = Path(d)
    meshes = json.loads((d / "mesh/meshes.json").read_text(encoding="utf-8"))
    if not args["accurate"]:
        setup_case(d, meshes["bend"], meshes["precursor"], d)
        return
    setup_case(d / "level", meshes["bend"], meshes["precursor"], d)
    if "source_bend" in meshes:
        setup_case(d / "source", meshes["source_bend"], meshes["source_precursor"], d)
    shutil.copyfile(d / "level" / "setup.json", d / "setup.json")


# --- the steady run ---------------------------------------------------------------------

def run_precursor(d: Path, k: int) -> tuple[dict, dict, str]:
    """The periodic pipe in d/precursor, solved; (its results, the bend's
    inlet values, its log)."""
    pre = d / "precursor"
    # one process: decomposed, the cross-flow residuals (Uy, Uz, zero on
    # average) floor at 2-5e-7, above residualControl (fixed_k2, 2026-11-20)
    log = of.run_solver(pre, "simpleFoam", n_proc=1)
    pr = precursor_results(pre, log)
    pr["steps"] = int(re.findall(r"^Time = (\d+)", log, re.M)[-1])
    pr["converged"] = "solution converged in" in log
    return pr, inlet_values(pre, d / "bend", k), log


def _block(text: str, name: str) -> tuple[int, int]:
    """Where patch *name*'s ``{ … }`` entry is in a field file's text."""
    m = re.search(rf"^\s*{name}\s*\{{", text, re.M)
    if not m:
        raise ValueError(f"no {name} entry")
    depth, i = 0, m.end() - 1
    for j in range(i, len(text)):
        depth += {"{": 1, "}": -1}.get(text[j], 0)
        if depth == 0:
            return m.start(), j + 1
    raise ValueError(f"{name}'s entry isn't closed")


def mapped_start(d: Path, k: int, src: Path) -> dict:
    """Task 0190's start: this level's precursor and inlet, the bend at
    rest written, then the source case's latest fields mapped onto it
    (``mapFields -consistent``: the same geometry, another mesh).  The
    inlet keeps this level's precursor profile."""
    pr, inlet, _ = run_precursor(d, k)
    bend = d / "bend"
    write_bend(bend, END_TIME, inlet)
    own = {f: (bend / "0" / f).read_text(encoding="utf-8") for f in ("U", "k", "omega")}
    src = Path(src).resolve()
    of.foam(f"mapFields {src} -consistent -sourceTime latestTime", bend, log="log.mapFields",
            mounts=[src])
    for f, text in own.items():
        mapped = (bend / "0" / f).read_text(encoding="utf-8")
        a, b = _block(mapped, "fluid_inlet")
        c, e = _block(text, "fluid_inlet")
        (bend / "0" / f).write_text(mapped[:a] + text[c:e] + mapped[b:], encoding="utf-8", newline="\n")
    return {"precursor": pr, "steps": 0, "k_bend": None,
            "start": f"mapped from {src.parent.name}"}


def solve(d: Path, k: int, end_time: int, n_proc: int, bend_steps: int | None = None) -> dict:
    """The precursor, the mapping, then the bend (*bend_steps* iterations
    if given, else up to *end_time*); returns the run's record."""
    bend = d / "bend"
    meta = json.loads((d / "setup.json").read_text(encoding="utf-8"))
    t0 = time.monotonic()
    pr, inlet, pre_log = run_precursor(d, k)
    write_bend(bend, bend_steps or end_time, inlet)
    if meta.get("family") == SIMPLEC:                   # design answer Q5
        for name, text in (("fvSchemes", SIMPLEC_SCHEMES), ("fvSolution", SIMPLEC_SOLUTION)):
            (bend / "system" / name).write_text(H("dictionary", name, "system") + text,
                                                encoding="utf-8", newline="\n")
    # from rest (U = 0 inside, the precursor's profile at the inlet), no
    # potentialFoam: on fixed_k2 its first Phi solve stalled at 1000
    # iterations and its velocity reached 2.7e4 m/s in the thin wall cells,
    # blowing simpleFoam up at step 1 (2026-11-20)
    t1 = time.monotonic()
    log = of.run_solver(bend, "simpleFoam", n_proc=n_proc)
    steps = re.findall(r"^Time = (\d+)", log, re.M)
    return {"precursor": {**pr, "wall_s": t1 - t0},
            "inlet_u_bulk": inlet["u_bulk"], "inlet_map_distance_max": inlet["map_distance_max"],
            "steps": int(steps[-1]) if steps else 0,
            "converged": "solution converged in" in log, "bend_wall_s": time.monotonic() - t1,
            "solve_s": stored.clock_s(pre_log, log)}


# --- the transient run (design answers Q3, Q4) ---------------------------------------

#: the steady iterations from rest before the transient starts: Q4 starts it
#: from fixed_k2's state, which wasn't kept; from rest the plateau sets in
#: by about step 400 (fixed_k2, fixed25_k2)
STEADY_START = 2000
MAX_CO = 1.0
#: the running means' change over the last quarter of the average (Q4)
SETTLE = 0.01

PIMPLE_SCHEMES = (BEND_SCHEMES.replace("default steadyState;", "default backward;")
                  .replace("bounded Gauss", "Gauss"))
PIMPLE_SOLUTION = """solvers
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
    pRefCell        0;
    pRefValue       0;
}
relaxationFactors
{
    equations       { ".*" 1; }
}
"""


#: design answer Q5's steady test: the transient's spatial schemes (no
#: ``bounded``), steady in time; SIMPLEC (consistent) with p unrelaxed, the
#: equations at 0.9, and the p solve ten times tighter (relTol 0.005);
#: residualControl as task 0049's
SIMPLEC = "fixed_wall_simplec"
SIMPLEC_SCHEMES = PIMPLE_SCHEMES.replace("default backward;", "default steadyState;")
SIMPLEC_SOLUTION = (tp.SOLUTION
                    .replace("        relTol          0.05;", "        relTol          0.005;", 1)
                    .replace("SIMPLE\n{", "SIMPLE\n{\n    consistent      yes;", 1)
                    .replace("    fields          { p 0.3; }\n", "", 1)
                    .replace('equations       { U 0.7; "(k|omega)" 0.7; }',
                             'equations       { U 0.9; "(k|omega)" 0.9; }', 1))


def _pimple_control(chunk: int, avg_start: float, probes: np.ndarray, lts: bool = False) -> str:
    """pimpleFoam's controlDict: Courant-limited steps, a write every
    *chunk* steps and a stop at the next one (each run is one resumable
    chunk; task 0190), K's two slabs and the LDA points every step, U and
    p averaged from *avg_start*."""
    pts = "\n".join(f"            ({of.num(x)} {of.num(y)} {of.num(z)})" for x, y, z in probes)
    slab = """    {name}
    {{
        type            volFieldValue;
        libs            (fieldFunctionObjects);
        writeControl    timeStep;
        writeInterval   1;
        log             false;
        writeFields     false;
        regionType      cellZone;
        name            {zone};
        operation       volAverage;
        fields          (p);
    }}
"""
    return (f"""application     pimpleFoam;
startFrom       latestTime;
startTime       0;
stopAt          nextWrite;
endTime         1e9;
deltaT          {1 if lts else 1e-3};
adjustTimeStep  {"no" if lts else "yes"};
maxCo           {of.num(MAX_CO)};
maxDeltaT       1;
writeControl    timeStep;
writeInterval   {chunk};
purgeWrite      1;
writeFormat     ascii;
writePrecision  12;
timeFormat      general;
timePrecision   17;
runTimeModifiable false;
functions
{{
""" + slab.format(name="pBefore", zone="kBefore") + slab.format(name="pAfter", zone="kAfter")
            + f"""    lda
    {{
        type            probes;
        libs            (sampling);
        writeControl    timeStep;
        writeInterval   1;
        fields          (U);
        probeLocations
        (
{pts}
        );
    }}
    average
    {{
        type            fieldAverage;
        libs            (fieldFunctionObjects);
        timeStart       {of.num(avg_start)};
        writeControl    writeTime;
        fields
        (
            U {{ mean on; prime2Mean off; base time; }}
            p {{ mean on; prime2Mean off; base time; }}
        );
    }}
}}
""")


def _cell_zones(case: Path, k: int) -> dict:
    """K's slabs as the cell zones kBefore and kAfter (the masks the
    quantities use); returns their cell counts."""
    g = geometry(case)
    zones = dict(zip(("kBefore", "kAfter"), qty.k_slabs(g["cc"], k)))
    body = f"{len(zones)}\n(\n"
    for name, mask in zones.items():
        idx = np.flatnonzero(mask)
        body += (f"{name}\n{{\n    type cellZone;\ncellLabels      List<label> {len(idx)}\n(\n"
                 + "\n".join(map(str, idx)) + "\n)\n;\n}\n")
    (case / "constant/polyMesh/cellZones").write_text(
        H("regIOobject", "cellZones", "constant/polyMesh") + body + ")\n", encoding="utf-8", newline="\n")
    return {n: int(m.sum()) for n, m in zones.items()}


def _lda_points() -> tuple[np.ndarray, list[tuple[str, int]]]:
    """Every plane's LDA points, and (plane, count) in their order."""
    ref = qty.reference()
    pts, order = [], []
    for z in PLANES:
        xr = ref["planes"][f"{z:g}"]["x_over_R"]
        pts.append(qty.plane_points(z, xr))
        order.append((f"{z:g}", len(xr)))
    return np.vstack(pts), order


def write_transient(steady: Path, case: Path, k: int, avg_start: float, chunk: int,
                    lts: bool = False, ddt_corr: bool = True) -> dict:
    """The pimpleFoam case: the steady bend's mesh and last fields as its
    time 0, the transient schemes and solution, the zones and probes."""
    house.remove(case)
    (case / "0").mkdir(parents=True)
    shutil.copytree(steady / "constant", case / "constant")
    (case / "system").mkdir()
    t = of.latest_time(steady)
    for f in FIELDS:
        text = (t / f).read_text(encoding="utf-8")
        (case / "0" / f).write_text(re.sub(r'location\s+"[^"]*";', 'location    "0";', text),
                                    encoding="utf-8", newline="\n")
    zones = _cell_zones(case, k)
    files = {"controlDict": _pimple_control(chunk, avg_start, _lda_points()[0], lts),
             "fvSchemes": LTS_SCHEMES if lts else PIMPLE_SCHEMES,
             "fvSolution": LTS_SOLUTION if lts else PIMPLE_SOLUTION}
    if not ddt_corr:                # task 0190: PIMPLE's ddtCorr (v2406's default: true)
        files["fvSolution"] = files["fvSolution"].replace(
            "PIMPLE\n{\n", "PIMPLE\n{\n    ddtCorr         false;\n", 1)
    for name, text in files.items():
        (case / "system" / name).write_text(H("dictionary", name, "system") + text,
                                            encoding="utf-8", newline="\n")
    return {"steady_steps": int(float(t.name)), "zones": zones}


def _series_files(case: Path, name: str, file: str) -> list[Path]:
    """A function object's files, oldest first: a restart from a time that
    already has a directory writes ``<stem>_<time><ext>`` beside the first."""
    root = case / "postProcessing" / name
    stem, dot, ext = file.partition(".")
    pattern = f"*/{stem}_*{dot}{ext}" if dot else f"*/{stem}_*"
    return sorted(set(root.glob(f"*/{file}")) | set(root.glob(pattern)),
                  key=lambda q: q.stat().st_mtime)


def _history(case: Path, name: str, file: str) -> tuple[np.ndarray, np.ndarray]:
    """A function object's (time, values) over every restart, later
    restarts overriding the times they repeat.  The values are 2-D even
    with no rows, ``(0, 0)`` (task 0196)."""
    rows = {}
    for path in _series_files(case, name, file):
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            head, _, rest = line.strip().replace("\t", " ").partition(" ")
            vals = [float(v) for v in re.findall(r"[-+\d.eE]+", rest)]
            rows[float(head)] = vals
    t = np.array(sorted(rows))
    return t, (np.array([rows[x] for x in t]) if rows else np.empty((0, 0)))


#: the time series :func:`histories` reads: (function object, file)
HISTORIES = (("pBefore", "volFieldValue.dat"), ("pAfter", "volFieldValue.dat"), ("lda", "U"))


def empty_series(case: Path) -> list[str]:
    """The :data:`HISTORIES` with no rows yet: missing, empty or header only."""
    return [name for name, file in HISTORIES if not len(_history(case, name, file)[0])]


def histories(case: Path, f: float) -> dict | None:
    """K_bend(t) and w/U_b at the LDA points (time × points); None while
    any series has no rows (:func:`empty_series`): a crashed or
    interrupted chunk, or a resume before the first chunk wrote one."""
    (t1, p1), (t2, p2), (tu, u) = (_history(case, name, file) for name, file in HISTORIES)
    n = min(len(t1), len(t2), len(tu))
    if n == 0:
        return None
    _, kb = qty.k_of(p1[:n, 0], p2[:n, 0], f)
    w = u[:n].reshape(n, -1, 3)[:, :, 1] / U_B
    w[np.abs(w) > 1e3] = np.nan                     # a probe outside the mesh
    return {"t": t1[:n], "k_bend": kb, "w": w}


def settledness(h: dict, avg_start: float) -> dict:
    """The running means over [avg_start, end] against those over its
    first three quarters: K's and each plane's RMS (of the time-mean w at
    the LDA points, cell values), relative changes."""
    t = h["t"]
    on = t >= avg_start
    if on.sum() < 8:
        return {"window_s": 0.0, "change": None}
    end = t[-1]
    early = on & (t <= avg_start + 0.75 * (end - avg_start))
    dt = np.gradient(t)                                 # the steps vary (adjustTimeStep)

    def mean(x, m):
        return np.sum(x[m] * dt[m, None] if x.ndim > 1 else x[m] * dt[m], axis=0) / dt[m].sum()

    order = _lda_points()[1]
    k_all, k_early = mean(h["k_bend"], on), mean(h["k_bend"], early)
    r_all, r_early = qty.plane_rms(mean(h["w"], on), order), qty.plane_rms(mean(h["w"], early), order)
    change = {"k_bend": abs(k_all / k_early - 1),
              **{f"rms_{z}": abs(r_all[z] / r_early[z] - 1) for z in r_all}}
    return {"window_s": float(end - avg_start), "k_mean": float(k_all), "rms_probe": r_all,
            "change": change, "max_change": max(change.values())}


#: design answer Q6: pseudo-transient local time-stepping (localEuler), each
#: cell at its own Courant number; "time" is the iteration.  Chunks of
#: LTS_CHUNK iterations, the convergence stop over the last LTS_WINDOW,
#: at most LTS_MAX
LTS_CO = 5.0
LTS_CHUNK, LTS_WINDOW, LTS_MAX = 500, 1000, 20000
LTS_SCHEMES = PIMPLE_SCHEMES.replace("default backward;", "default localEuler;")
LTS_SOLUTION = PIMPLE_SOLUTION.replace(
    "    pRefValue       0;\n}",
    f"    pRefValue       0;\n    maxCo           {of.num(LTS_CO)};\n    rDeltaTSmoothingCoeff 0.02;\n"
    "    rDeltaTDampingCoeff 1;\n    maxDeltaT       1;\n}", 1)

#: Q5's convergence stop: over the last flow-through, K within this
#: relative band and w at every LDA point within this fraction of U_b
K_TOL, W_TOL = 1e-4, 1e-3


def steadiness(h: dict, window: float = FLOW_THROUGH) -> dict:
    """K's relative band and the widest band of w/U_b at the LDA points
    over the last flow-through; ``converged`` once both are inside
    :data:`K_TOL` and :data:`W_TOL` (none before a flow-through has run)."""
    t = h["t"]
    if len(t) == 0 or t[-1] < window:
        return {"k_band": None, "w_band": None, "converged": False}
    last = t >= t[-1] - window
    k = h["k_bend"][last]
    w = h["w"][last]
    k_band = float((k.max() - k.min()) / abs(k[-1]))
    w_band = float(np.nanmax(np.nanmax(w, axis=0) - np.nanmin(w, axis=0)))
    return {"k_band": k_band, "w_band": w_band,
            "converged": k_band < K_TOL and w_band < W_TOL}


def spectrum(h: dict, avg_start: float) -> dict:
    """K's range over the average, and its spectrum's strongest peak:
    frequency, Strouhal number f D / U_b, and its power over the median."""
    on = h["t"] >= avg_start
    t, kb = h["t"][on], h["k_bend"][on]
    n = len(t)
    if n < 8:                                       # stopped before the average began
        return {"k_min": None, "k_max": None, "k_std": None, "peak_hz": None,
                "peak_strouhal": None, "peak_over_median": None, "resolution_hz": None}
    grid = np.linspace(t[0], t[-1], n)
    x = np.interp(grid, t, kb)
    x = x - x.mean()
    power = np.abs(np.fft.rfft(x * np.hanning(n))) ** 2
    freq = np.fft.rfftfreq(n, grid[1] - grid[0])
    i = 1 + int(np.argmax(power[1:]))
    out = {"k_min": float(kb.min()), "k_max": float(kb.max()), "k_std": float(kb.std()),
           "peak_hz": None, "peak_strouhal": None, "peak_over_median": None,
           "resolution_hz": float(freq[1])}
    if kb.std() > 1e-4 * abs(kb.mean()):                # steady: no spectrum to read
        out.update(peak_hz=float(freq[i]), peak_strouhal=float(freq[i] * D / U_B),
                   peak_over_median=float(power[i] / np.median(power[1:])))
    return out


def _json(path: Path, make):
    """*path*'s JSON, or *make()*'s value, written there first: one
    resumable phase."""
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    value = make()
    path.write_text(json.dumps(value), encoding="utf-8", newline="\n")
    return value


#: steps per resumable chunk: here, and on a volunteer's machine (task 0190)
CHUNK_STEPS, VOLUNTEER_CHUNK = 500, 50


def transient_run(d: Path, k: int, fam: str, n_proc: int, *, chunk_steps: int = CHUNK_STEPS,
                  washout_ft: float = 1.0, min_window_ft: float = 1.0, max_ft: float = 12.0,
                  max_hours: float = 12.0, stop: str = "converged", lts: bool = False,
                  ddt_corr: bool = True, init_from: Path | None = None, final: bool = True,
                  make_setup=None) -> dict:
    """One level in *d*, resumably (task 0190): run it again after a stop
    and it continues from the last chunk.
    - the start: the steady bend from rest for :data:`STEADY_START`
      iterations, or with *init_from* a finished case mapped onto this
      mesh (:func:`mapped_start`); ``start.json``;
    - pimpleFoam from it in chunks of *chunk_steps* steps (``chunks.json``;
      K and the LDA points every step under ``postProcessing``), U and p
      averaged after *washout_ft* flow-throughs;
    - the stop: by default (*stop* ``"converged"``, Q5) K and the LDA
      points still over the last flow-through (:func:`steadiness`); with
      ``"window"`` (Q4) the running means settle over the last quarter
      (at least *min_window_ft* averaged); or *max_ft* flow-throughs, or
      *max_hours* of chunks;
    - with *lts* (Q6) the pseudo-transient: localEuler, the stop over the
      last :data:`LTS_WINDOW` iterations, at most :data:`LTS_MAX`.
    With *final* the record has the quantities from the final fields
    (``final``) and the time mean beside them (``time_mean``); without, the
    extract and evaluate stages take them.  *make_setup(d)* sets up the
    level's cases when ``d/setup.json`` is missing (the ``--transient``
    studies; the stages' setup made them otherwise).  The chunks run in
    the shared loop (``validation/tools/march.py``), ``chunks.json`` its
    record.  Returns the record, also written to ``result.json``."""
    if (d / "result.json").exists():
        return json.loads((d / "result.json").read_text(encoding="utf-8"))
    d.mkdir(parents=True, exist_ok=True)
    if not (d / "setup.json").exists():
        make_setup(d)
    meta = json.loads((d / "setup.json").read_text(encoding="utf-8"))

    def start():
        s0 = time.monotonic()
        if init_from is None:
            st = solve(d, k, END_TIME, n_proc, bend_steps=STEADY_START)
            out = {"precursor": st["precursor"], "steps": st["steps"],
                   "k_bend": results(d / "bend", k, st["precursor"])["k_bend"],
                   "start": "steady from rest"}
        else:
            out = mapped_start(d, k, init_from)
        return {**out, "wall_s": time.monotonic() - s0}

    first = _json(d / "start.json", start)
    f = first["precursor"]["f"]
    print(f"[{d.name}] start ({first['start']}): {first['steps']} steps, K "
          f"{first['k_bend']}, f {first['precursor']['f_err_mckeon']:+.4f}; "
          f"{first['wall_s'] / 3600:.2f} h", flush=True)
    case = d / "transient"
    avg_start = LTS_CHUNK if lts else washout_ft * FLOW_THROUGH
    window = LTS_WINDOW if lts else FLOW_THROUGH
    limit = LTS_MAX if lts else max_ft * FLOW_THROUGH
    info = _json(d / "zones.json", lambda: write_transient(d / "bend", case, k, avg_start,
                                                           chunk_steps, lts, ddt_corr))
    # the same for every chunk, so rewritten on every start: a directory left
    # by a broken one (NumPy 2's probes, task 0196) resumes on the fix
    (case / "system" / "controlDict").write_text(
        H("dictionary", "controlDict", "system")
        + _pimple_control(chunk_steps, avg_start, _lda_points()[0], lts), encoding="utf-8", newline="\n")
    now: dict = {}                       # the last judgement, and the last chunk's end

    def settled(chunks: list) -> bool:
        h = histories(case, f) if (case / "postProcessing").exists() else None
        state = settledness(h, avg_start) if h is not None else {"max_change": None}
        conv = steadiness(h, window) if h is not None else {"converged": False}
        if stop == "converged":                          # design answer Q5
            done = conv["converged"]
        else:                                            # Q4: the running means settle
            done = (state.get("window_s", 0) >= min_window_ft * FLOW_THROUGH
                    and state["max_change"] is not None and state["max_change"] < SETTLE)
        now.update(state=state, done=done, end=float(of.latest_time(case).name))
        return done

    def spent(chunks: list) -> bool:
        return (now["end"] >= limit - 1e-9
                or sum(c["wall_s"] for c in chunks) >= max_hours * 3600)

    def one(chunks: list) -> dict:
        c0 = time.monotonic()
        begin = of.latest_time(case).name
        log = of.run_solver(case, "pimpleFoam", n_proc=n_proc,     # named by its start: unique
                            log=f"log.pimpleFoam.{begin}")
        steps = len(re.findall(r"^Time = ", log, re.M))
        cos = [float(v) for v in re.findall(r"^Courant Number mean: \S+ max: (\S+)", log, re.M)]
        last = of.latest_time(case)
        h = histories(case, f)
        if h is None:                                   # it ran, yet wrote nothing to judge
            raise SystemExit(f"[{d.name}] the chunk from t = {begin} wrote no "
                             f"{'/'.join(empty_series(case))} rows; see "
                             f"{case.name}/log.pimpleFoam.{begin}")
        conv = steadiness(h, window)
        now.update(last=last, k_now=h["k_bend"][-1])
        return {"end_s": float(last.name), "steps": steps,
                "wall_s": time.monotonic() - c0, "co_max": max(cos) if cos else None,
                "k_band": conv["k_band"], "w_band": conv["w_band"]}

    def after(chunks: list, done: bool) -> None:
        last, c = now["last"], chunks[-1]
        for t in case.iterdir():         # each chunk's state, about 120 MB at k = 2; after the record
            if t != last and t.name != "0" and re.fullmatch(r"[\d.e+-]+", t.name):
                house.tidy(t)
        print(f"[{d.name}] t {float(last.name):.4g} ({float(last.name) / FLOW_THROUGH:.2f} FT): "
              f"{c['steps']} steps, {c['wall_s'] / 60:.1f} min, K now {now['k_now']:.4f}; "
              f"last window: K band {c['k_band']}, w band {c['w_band']}", flush=True)

    chunks = march_.march(one, stop=settled, limit=spent, record=d / "chunks.json", after=after)
    state, done, end = now["state"], now["done"], now["end"]
    h = histories(case, f)
    if h is None:
        raise SystemExit(f"[{d.name}] no {'/'.join(empty_series(case))} rows to judge the "
                         f"level by; see the last {case.name}/log.pimpleFoam.*")
    wall = sum(c["wall_s"] for c in chunks)
    out = {"k": k, "family": fam, "cells": meta["cells"], "start": first["start"],
           "steady_steps": first["steps"], "steady_k_bend": first["k_bend"],
           "steady_wall_s": first["wall_s"], "precursor": first["precursor"],
           "zones": info["zones"], "flow_through_s": FLOW_THROUGH, "max_co": MAX_CO,
           "avg_start_s": avg_start, "end_s": end, "settled": bool(done),
           "stop": stop, "steadiness": steadiness(h, window),
           "scheme": "localEuler" if lts else "backward",
           "ddt_corr": "on (OpenFOAM's default)" if ddt_corr else "off (PIMPLE ddtCorr false)",
           "settle": state, "spectrum": spectrum(h, avg_start), "chunks": chunks,
           "chunk_steps": chunk_steps,
           "transient_steps": sum(c["steps"] for c in chunks), "transient_wall_s": wall,
           "wall_s_per_flow_through": wall / max(end / FLOW_THROUGH, 1e-12),
           "n_proc": n_proc,
           "k_bend_series": {"t": h["t"][::max(1, len(h["t"]) // 2000)].tolist(),
                             "k": h["k_bend"][::max(1, len(h["t"]) // 2000)].tolist()}}
    if final:
        out["final"] = results(case, k, first["precursor"])
        out["time_mean"] = (results(case, k, first["precursor"], u="UMean", p="pMean")
                            if (of.latest_time(case) / "UMean").exists() else None)
    (d / "result.json").write_text(json.dumps(stored._finite(out)), encoding="utf-8", newline="\n")
    return out


# --- the stages' run and extract -------------------------------------------------------

def run(d: Path, args: dict, n_proc: int) -> None:
    """A steady level: :func:`solve` (``run.json``).  A time-accurate one
    (task 0190), resumably: the level below first (``source/``), mapped
    onto this one, then this one, each in chunks of
    :data:`VOLUNTEER_CHUNK` steps; the source is deleted once mapped;
    ``run.json`` is the level's record."""
    d = Path(d)
    k = args["k"]
    if not args["accurate"]:
        rec = solve(d, k, END_TIME, n_proc)
    else:
        kw = {"chunk_steps": VOLUNTEER_CHUNK, "max_hours": float("inf")}
        src = None
        if k > 1 and not (d / "level" / "start.json").exists():
            r = transient_run(d / "source", k - 1, args["family"], n_proc, **kw)
            (d / "source.json").write_text(json.dumps(stored._finite({
                "k": k - 1, "k_bend": r["final"]["k_bend"], "settled": r["settled"],
                "end_s": r["end_s"], "steps": r["transient_steps"],
                "wall_s": r["steady_wall_s"] + r["transient_wall_s"]})), encoding="utf-8", newline="\n")
            src = d / "source" / "transient"
        rec = transient_run(d / "level", k, args["family"], n_proc, init_from=src, final=False,
                            **kw)
        house.tidy(d / "source")
    (d / "run.json").write_text(json.dumps(stored._finite(rec)), encoding="utf-8", newline="\n")


def extract(d: Path, args: dict, problem: dict, write_samples) -> None:
    """``samples/planes.csv`` and ``samples/k_slabs.csv`` from the final
    fields; the ``_mean`` twins from a time-accurate level's averaged ones
    (no rows when there are none); ``samples/precursor.csv``, the
    precursor's f; ``solver.json``, checkMesh's facts and the run's
    record (task 0200: evaluate needs no OpenFOAM file)."""
    d = Path(d)
    rec = json.loads((d / "run.json").read_text(encoding="utf-8"))
    check = json.loads((d / "setup.json").read_text(encoding="utf-8"))["check"]
    write_samples(d / "samples/precursor.csv", problem["samples"]["precursor"]["columns"],
                  [(rec["precursor"]["f"],)])
    (d / "solver.json").write_text(json.dumps({"check": check, "run": rec}), encoding="utf-8",
                                   newline="\n")
    case = d / "level" / "transient" if args["accurate"] else d / "bend"
    s = problem["samples"]
    g = geometry(case)
    ids = of.read_patch_faces(g["boundary"], "fluid_inlet")
    phi = of.read_patch_values(of.latest_time(case) / "phi", "fluid_inlet")
    sf = g["sf"][ids]
    write_samples(d / "samples/inlet.csv", s["inlet"]["columns"],
                  [(*c, a, f) for c, a, f in zip(g["fc"][ids], np.linalg.norm(sf, axis=1),
                                                 phi * np.sign(sf[:, 0]))])
    mean = args["accurate"] and (of.latest_time(case) / "UMean").exists()
    for tail, fields in (("", ("U", "p")), ("_mean", ("UMean", "pMean"))):
        planes, slabs = sample(case, args["k"], *fields) if tail == "" or mean else ({}, ())
        write_samples(d / f"samples/planes{tail}.csv", s["planes"]["columns"],
                      [(i, *c, w) for i, z in enumerate(PLANES)
                       for c, w in zip(*planes[f"{z:g}"])] if planes else [])
        write_samples(d / f"samples/k_slabs{tail}.csv", s["k_slabs"]["columns"],
                      [(j, v, p) for j, (vol, pp) in enumerate(slabs) for v, p in zip(vol, pp)])
