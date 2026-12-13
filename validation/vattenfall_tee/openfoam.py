"""The Vattenfall T-junction's OpenFOAM stages: setup and run (task 0120).

``setup``: gmshToFoam, the boundary roles, checkMesh, buoyantPimpleFoam's
dictionaries and fields, and the measured inlet profiles.  ``run``: the
solver to an end time on N processes.

- **Temperature: Boussinesq, not passive.**  The report reads the top
  thermocouples' slow approach to the mixed T* as stratification that
  the turbulence gradually overcomes (NEA/CSNI/R(2011)5, §5.5).  The
  density difference is 0.5 % and the bulk Richardson number 0.007, so
  the buoyancy is weak but acts over 20 D of pipe.  v2406 has no
  transient incompressible Boussinesq solver, so this is
  ``buoyantPimpleFoam`` with the ``Boussinesq`` equation of state.
  Transport properties are constant, at the fully mixed 25.8 °C.
- **LES:** WALE, ``cubeRootVol`` filter.  The walls use Spalding's wall
  function and are adiabatic, as in Kuczaj & Komen (2008) and the
  specification (the Plexiglas conducts little).
- **Inlets:** the measured LDV profiles at the inlets' planes, made
  axisymmetric (the mean of the two lines at each |r|/R), linear to zero
  at the wall, and scaled so the discrete flow is the benchmark's (9.0
  and 6.0 l/s).  They are not perturbed: Kuczaj & Komen found the mixing,
  not the inflow, makes the turbulence.
- **v2406**, not v1912: v1912's buoyant solvers diverge on
  non-orthogonal meshes (docs/integrations/openfoam.md).
- **Restarts:** the fields are written every ``WRITE`` s and the latest
  two kept (``purgeWrite``), and a run starts from ``latestTime``, so a
  stopped run resumes.
"""
from __future__ import annotations

import csv
import json
import math
import re
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent

import sys                                                     # noqa: E402
sys.path.insert(0, str(HERE.parents[1]))

from hexmesh.study import openfoam as of                       # noqa: E402

H = of.header
PROBLEM = json.loads((HERE / "problem.json").read_text(encoding="utf-8"))
SOLVER = "buoyantPimpleFoam"
CASE = "case"
WRITE = 0.1               # s between written fields (restart points)
COLD, HOT, OUT, WALL = "water_inlet", "water_hot", "water_out", "water_wall"
K0 = 273.15


def _rows(path: Path):
    lines = [ln for ln in path.read_text(encoding="utf-8").splitlines() if not ln.startswith("#")]
    return list(csv.DictReader(lines))


def axial_profile(name: str, lines: tuple[str, ...]):
    """|r|/R and U/Ubulk of the inlet *name*'s profile: its *lines*' points
    folded onto |r|, binned 0.05 R wide (the lines and both sides
    averaged), and U = 0 at the wall."""
    rows = [r for r in _rows(HERE / "data" / name) if r["profile"] in lines and r["U_Ubulk"]]
    r = np.abs([float(x["r_R"]) for x in rows])
    u = np.array([float(x["U_Ubulk"]) for x in rows])
    edges = np.arange(0.0, 1.0 + 1e-9, 0.05)
    rb, ub = [], []
    for a, b in zip(edges, edges[1:]):
        m = (r >= a) & (r < b)
        if m.any():
            rb.append(float(r[m].mean())); ub.append(float(u[m].mean()))
    rb, ub = [0.0] + rb + [1.0], [ub[0]] + ub + [0.0]
    return np.array(rb), np.array(ub)


PROFILES = {"cold": ("inco_ldv.csv", ("zcl", "ycl")),
            "hot": ("inho_ldv_u.csv", ("ycl-hot", "xcl-hot"))}


def inlet_velocity(case: Path, patch: str, which: str) -> np.ndarray:
    """The measured profile on *patch*'s face centres, along the inward
    normal, scaled to the flow rate."""
    g, inl = PROBLEM["geometry"], PROBLEM["inlets"][which]
    radius = (g["main_D"] if which == "cold" else g["branch_D"]) / 2
    axis = np.array([1.0, 0, 0]) if which == "cold" else np.array([0, 0, -1.0])
    mesh = case / "constant/polyMesh"
    pts, faces = of.read_points(mesh / "points"), of.read_faces(mesh / "faces")
    ids = of.read_patch_faces(mesh / "boundary", patch)
    c, sf = of.face_geometry(pts, [faces[i] for i in ids])
    a = np.linalg.norm(sf, axis=1)
    radial = c - np.outer(c @ axis, axis)
    rr = np.linalg.norm(radial - (radial.mean(axis=0)), axis=1) / radius
    rp, up = axial_profile(*PROFILES[which])
    order = np.argsort(rp, kind="stable")
    rp, up = rp[order], up[order]
    u = np.interp(np.clip(rr, 0, 1), rp, up)
    q = inl["flow_l_s"] * 1e-3
    u *= q / float((u * a).sum())
    return np.outer(u, axis)


def initial_velocity(case: Path) -> np.ndarray:
    """Each cell's bulk velocity: the cold inlet's along +x upstream of
    the branch's axis, the outlet's downstream, the hot inlet's along −z
    in the branch (above the main pipe's top).  The start is then near
    the flow's own continuity, not an impulse into still water."""
    g, inl = PROBLEM["geometry"], PROBLEM["inlets"]
    rm, rb = g["main_D"] / 2, g["branch_D"] / 2
    q_c, q_h = inl["cold"]["flow_l_s"] * 1e-3, inl["hot"]["flow_l_s"] * 1e-3
    mesh = case / "constant/polyMesh"
    pts, faces = of.read_points(mesh / "points"), of.read_faces(mesh / "faces")
    owner, neigh = of.read_labels(mesh / "owner"), of.read_labels(mesh / "neighbour")
    fc, fsf = of.face_geometry(pts, faces)
    cc, _ = of.cell_geometry(fc, fsf, owner, neigh, int(owner.max()) + 1)
    u = np.zeros_like(cc)
    u[:, 0] = np.where(cc[:, 0] < 0, q_c, q_c + q_h) / (math.pi * rm * rm)
    up = cc[:, 2] > rm
    u[up] = (0, 0, -q_h / (math.pi * rb * rb))
    return u


def _vectors(v: np.ndarray) -> str:
    return (f"nonuniform List<vector>\n{len(v)}\n(\n"
            + "\n".join(f"({x:.9g} {y:.9g} {z:.9g})" for x, y, z in v) + "\n)")


def _field(cls: str, name: str, dims: str, internal: str, patches: dict) -> str:
    body = "\n".join(f"    {p}\n    {{\n        {bc}\n    }}" for p, bc in patches.items())
    return (H(cls, name, "0") + f"dimensions      {dims};\ninternalField   {internal};\n"
            f"boundaryField\n{{\n{body}\n}}\n")


def thermo() -> str:
    w = PROBLEM["water"]
    pr = w["mu"] * w["cp"] / w["k"]
    # dpdt off: a Boussinesq liquid has no pressure work, and with it on
    # (the default) the start's pressure transients at dt ~ 1e-5 s feed h
    # and the run diverges in 3 steps, gravity or not (task 0120)
    return H("dictionary", "thermophysicalProperties", "constant") + f"""dpdt            no;
thermoType
{{
    type            heRhoThermo;
    mixture         pureMixture;
    transport       const;
    thermo          hConst;
    equationOfState Boussinesq;
    specie          specie;
    energy          sensibleEnthalpy;
}}
mixture
{{
    specie          {{ molWeight 18.0; }}
    equationOfState {{ rho0 {w['rho']}; T0 {w['T_ref_C'] + K0:.2f}; beta {w['beta']}; }}
    thermodynamics  {{ Cp {w['cp']}; Hf 0; }}
    transport       {{ mu {w['mu']}; Pr {pr:.4f}; }}
}}
"""


CONTROL = """application     buoyantPimpleFoam;
startFrom       latestTime;
startTime       0;
stopAt          endTime;
endTime         {end};
deltaT          1e-5;
writeControl    adjustable;
writeInterval   {write};
purgeWrite      2;
writeFormat     {fmt};
writePrecision  8;
writeCompression off;
timeFormat      general;
timePrecision   8;
runTimeModifiable no;
adjustTimeStep  yes;
maxCo           {co};
maxDeltaT       1e-2;
functions
{{
    average
    {{
        type            fieldAverage;
        libs            (fieldFunctionObjects);
        timeStart       {settle};
        writeControl    writeTime;
        restartOnRestart false;
        fields
        (
            U {{ mean on; prime2Mean on; base time; }}
            T {{ mean on; prime2Mean on; base time; }}
        );
    }}
}}
"""

SCHEMES = """ddtSchemes      { default backward; }
gradSchemes     { default Gauss linear; }
divSchemes
{
    default         none;
    div(phi,U)      Gauss LUST grad(U);
    div(phi,h)      Gauss limitedLinear 1;
    div(phi,K)      Gauss linear;
    div(((rho*nuEff)*dev2(T(grad(U))))) Gauss linear;
}
laplacianSchemes { default Gauss linear limited corrected 0.5; }
interpolationSchemes { default linear; }
snGradSchemes   { default limited corrected 0.5; }
"""

SOLUTION = """solvers
{
    "rho.*"         { solver diagonal; }
    p_rgh           { solver GAMG; smoother DIC; tolerance 1e-6; relTol 0.01; }
    p_rghFinal      { $p_rgh; relTol 0; }
    "(U|h)"         { solver smoothSolver; smoother symGaussSeidel; tolerance 1e-7; relTol 0.1; }
    "(U|h)Final"    { $U; relTol 0; }
}
PIMPLE
{
    momentumPredictor   yes;
    nOuterCorrectors    1;
    nCorrectors         2;
    nNonOrthogonalCorrectors 1;
}
relaxationFactors { equations { ".*" 1; } }
"""

TURBULENCE = """simulationType  LES;
LES
{
    LESModel        WALE;
    turbulence      on;
    printCoeffs     on;
    delta           cubeRootVol;
    cubeRootVolCoeffs { deltaCoeff 1; }
}
"""


def setup(d: Path, end: float, settle: float) -> dict:
    """The case in ``d/case`` from ``d/mesh``, to *end* s, averaging
    from *settle* s; returns checkMesh's facts and the inlets' flows."""
    d = Path(d)
    c = d / CASE
    for sub in ("system", "constant", "0"):
        (c / sub).mkdir(parents=True, exist_ok=True)
    co = PROBLEM["time"]["courant"]
    files = {
        "system/controlDict": H("dictionary", "controlDict", "system")
        + CONTROL.format(end=of.num(end), write=of.num(WRITE), co=of.num(co), fmt="ascii",
                         settle=of.num(settle)),
        "system/sampleDict": H("dictionary", "sampleDict", "system") + sample_dict(),
        "system/fvSchemes": H("dictionary", "fvSchemes", "system") + SCHEMES,
        "system/fvSolution": H("dictionary", "fvSolution", "system") + SOLUTION,
        "constant/thermophysicalProperties": thermo(),
        "constant/turbulenceProperties": H("dictionary", "turbulenceProperties", "constant")
        + TURBULENCE,
        "constant/g": H("uniformDimensionedVectorField", "g", "constant")
        + "dimensions      [0 1 -2 0 0 0 0];\nvalue           (0 0 -9.81);\n",
    }
    for name, text in files.items():
        (c / name).write_text(text, encoding="utf-8", newline="\n")
    mesh = json.loads((d / "mesh.json").read_text(encoding="utf-8"))
    of.convert(c, d / mesh["files"]["gmsh2"],
               keep_orientation=mesh["quality"]["min_scaled_jacobian"] > 0)
    check = of.check_mesh(c)
    inl = PROBLEM["inlets"]
    t_cold, t_hot = inl["cold"]["T_C"] + K0, inl["hot"]["T_C"] + K0
    u_cold, u_hot = inlet_velocity(c, COLD, "cold"), inlet_velocity(c, HOT, "hot")
    fields = {
        "U": ("volVectorField", "[0 1 -1 0 0 0 0]", _vectors(initial_velocity(c)), {
            COLD: f"type fixedValue; value {_vectors(u_cold)};",
            HOT: f"type fixedValue; value {_vectors(u_hot)};",
            OUT: "type inletOutlet; inletValue uniform (0 0 0); value uniform (0 0 0);",
            WALL: "type noSlip;"}),
        "T": ("volScalarField", "[0 0 0 1 0 0 0]", f"uniform {t_cold:.2f}", {
            COLD: f"type fixedValue; value uniform {t_cold:.2f};",
            HOT: f"type fixedValue; value uniform {t_hot:.2f};",
            OUT: f"type inletOutlet; inletValue uniform {t_cold:.2f}; value uniform {t_cold:.2f};",
            WALL: "type zeroGradient;"}),
        "p_rgh": ("volScalarField", "[1 -1 -2 0 0 0 0]", "uniform 1e5", {
            COLD: "type fixedFluxPressure; value uniform 1e5;",
            HOT: "type fixedFluxPressure; value uniform 1e5;",
            OUT: "type fixedValue; value uniform 1e5;",
            WALL: "type fixedFluxPressure; value uniform 1e5;"}),
        "p": ("volScalarField", "[1 -1 -2 0 0 0 0]", "uniform 1e5", {
            p: "type calculated; value uniform 1e5;" for p in (COLD, HOT, OUT, WALL)}),
        "nut": ("volScalarField", "[0 2 -1 0 0 0 0]", "uniform 0", {
            COLD: "type calculated; value uniform 0;", HOT: "type calculated; value uniform 0;",
            OUT: "type calculated; value uniform 0;",
            WALL: "type nutUSpaldingWallFunction; value uniform 0;"}),
        "alphat": ("volScalarField", "[1 -1 -1 0 0 0 0]", "uniform 0", {
            COLD: "type calculated; value uniform 0;", HOT: "type calculated; value uniform 0;",
            OUT: "type calculated; value uniform 0;",
            WALL: "type compressible::alphatWallFunction; Prt 0.85; value uniform 0;"}),
    }
    for name, (cls, dims, internal, patches) in fields.items():
        (c / "0" / name).write_text(_field(cls, name, dims, internal, patches),
                                    encoding="utf-8", newline="\n")
    mesh_dir = c / "constant/polyMesh"
    pts, faces = of.read_points(mesh_dir / "points"), of.read_faces(mesh_dir / "faces")
    flows = {}
    for patch, u in ((COLD, u_cold), (HOT, u_hot)):
        _, sf = of.face_geometry(pts, [faces[i] for i in of.read_patch_faces(mesh_dir / "boundary", patch)])
        flows[patch] = float(-(u * sf).sum())      # sf points out of the domain
    # the mesh and the fields in ASCII for the readers above; the solver's
    # writes in binary (a quarter of the disk)
    ctl = c / "system/controlDict"
    ctl.write_text(ctl.read_text(encoding="utf-8").replace("writeFormat     ascii;",
                                                           "writeFormat     binary;"),
                   encoding="utf-8", newline="\n")
    facts = {**check, "inflow_m3_s": flows, "end": end, "settle": settle}
    (d / "setup.json").write_text(json.dumps(facts, indent=1), encoding="utf-8", newline="\n")
    return facts


SAMPLED = ("UMean", "UPrime2Mean", "TMean", "TPrime2Mean")
N_LINE = 101                # points across each line


def thermocouples() -> list[tuple[str, tuple[float, float, float]]]:
    """(name, point) per thermocouple: ``tc_<x/D>_<angle>``, 1 mm from the
    wall; 0° the top (+z), 90° +y (counter-clockwise looking along +x,
    specification A4.3)."""
    g, st = PROBLEM["geometry"], PROBLEM["stations"]
    r = g["main_D"] / 2 - st["thermocouple_from_wall"]
    out = []
    for x_d, angles in st["thermocouples"].items():
        for a in angles:
            t = math.radians(a)
            out.append((f"tc_{x_d}_{a}", (float(x_d) * g["main_D"], r * math.sin(t),
                                          r * math.cos(t))))
    return out


def lines() -> list[tuple[str, tuple, tuple]]:
    """(name, start, end) per velocity line: ``h_<x/D>`` along y at z = 0,
    ``v_<x/D>`` along z at y = 0, wall to wall less 0.1 mm."""
    g = PROBLEM["geometry"]
    r = g["main_D"] / 2 - 1e-4
    out = []
    for x_d in PROBLEM["stations"]["velocity_x_D"]:
        x = x_d * g["main_D"]
        out += [(f"h_{x_d}", (x, -r, 0.0), (x, r, 0.0)), (f"v_{x_d}", (x, 0.0, -r), (x, 0.0, r))]
    return out


def sample_dict() -> str:
    """``postProcess -dict system/sampleDict``: the averaged fields on the
    lines and at the thermocouples."""
    def v(p):
        return "(" + " ".join(f"{c:.6g}" for c in p) + ")"
    sets = [f"            {n} {{ type uniform; axis xyz; start {v(a)}; end {v(b)}; nPoints {N_LINE}; }}"
            for n, a, b in lines()]
    pts = " ".join(v(p) for _, p in thermocouples())
    sets.append(f"            thermocouples {{ type cloud; axis xyz; points ({pts}); }}")
    body = "\n".join(sets)
    return f"""functions
{{
    sample
    {{
        type            sets;
        libs            (sampling);
        interpolationScheme cellPoint;
        setFormat       csv;
        fields          ({' '.join(SAMPLED)});
        sets
        {{
{body}
        }}
    }}
}}
"""


CHUNK = 0.5                 # s of flow per solver call: a stop loses at most this


def _times(case: Path) -> list[Path]:
    return sorted((p for p in case.iterdir() if p.is_dir() and re.fullmatch(r"[\d.e+-]+", p.name)),
                  key=lambda p: float(p.name))


def _set_end(case: Path, end: float) -> None:
    ctl = case / "system/controlDict"
    text = re.sub(r"^endTime\s+[^;]*;", f"endTime         {of.num(end)};",
                  ctl.read_text(encoding="utf-8"), flags=re.M)
    ctl.write_text(text, encoding="utf-8", newline="\n")


def run(d: Path, n_proc: int, end: float, remove=None) -> dict:
    """The solver from the latest written time to *end* s, CHUNK s per
    call (decomposed, solved, reconstructed); the root keeps ``0`` and the
    latest time.  Running it again resumes.  ``run.json``: per chunk, the
    flow time reached, the steps, the wall and solver seconds and the
    mean time step.

    *end* must be a whole number of WRITE intervals: the solver writes
    only at those (``adjustable`` lands the time step on them), so a
    chunk that ended between them would write nothing and could never
    be resumed past."""
    import shutil
    import time as clock
    d = Path(d)
    case = d / CASE
    remove = remove or shutil.rmtree
    if abs(end / WRITE - round(end / WRITE)) > 1e-9:
        raise ValueError(f"end = {end} s isn't a multiple of the write interval {WRITE} s")
    rec_path = d / "run.json"
    rec = (json.loads(rec_path.read_text(encoding="utf-8")) if rec_path.exists()
           else {"chunks": [], "n_proc": n_proc})
    while float(_times(case)[-1].name) < end - 1e-9:
        t0 = float(_times(case)[-1].name)
        stop = min(end, t0 + CHUNK)
        _set_end(case, stop)
        wall = clock.time()
        log = of.run_solver(case, SOLVER, n_proc=n_proc, axis=0,
                            log=f"log.{SOLVER}.{len(rec['chunks'])}")
        t = timing(log)
        rec["chunks"].append({"from": t0, "to": t["t_end"], "steps": t["steps"],
                              "wall_s": round(clock.time() - wall, 1),
                              "exec_s": t["exec_s"], "dt_mean": t["dt_mean"],
                              "n_proc": n_proc})
        for old in _times(case)[1:-1]:                 # keep 0 and the latest
            remove(old)
        rec_path.write_text(json.dumps(rec, indent=1), encoding="utf-8", newline="\n")
        if float(_times(case)[-1].name) <= t0 + 1e-9:
            raise RuntimeError(f"the chunk from t = {t0} wrote no later time "
                               f"(the solver reached {t['t_end']})")
    return rec


def extract(d: Path, write_samples) -> dict:
    """The averaged fields at the latest time on the lines and at the
    thermocouples (``postProcess``), into ``samples/lines.csv`` and
    ``samples/thermocouples.csv``; ``solver.json``: the run's totals and
    the averaging window."""
    d = Path(d)
    case = d / CASE
    latest = _times(case)[-1]
    of.foam(f"postProcess -dict system/sampleDict -time {latest.name} "
            f"-fields '({' '.join(SAMPLED)})'", case, log="log.sample")
    out = case / "postProcessing/sample" / latest.name
    t_c = PROBLEM["inlets"]["cold"]["T_C"] + K0
    d_t = PROBLEM["inlets"]["hot"]["T_C"] - PROBLEM["inlets"]["cold"]["T_C"]
    radius = PROBLEM["geometry"]["main_D"] / 2

    def table(name: str) -> dict[str, np.ndarray]:
        files = sorted(out.glob(f"{name}_*.csv"))
        if not files:
            raise RuntimeError(f"postProcess wrote no samples for {name} in {out}")
        cols: dict[str, np.ndarray] = {}
        for f in files:
            rows = list(csv.DictReader(f.read_text(encoding="utf-8").splitlines()))
            for k in rows[0]:
                cols[k] = np.array([float(r[k]) for r in rows])
        return cols

    def derived(c):
        # UPrime2Mean: xx xy xz yy yz zz
        return {"U": c["UMean_0"], "V": c["UMean_1"], "W": c["UMean_2"],
                "urms": np.sqrt(np.maximum(c["UPrime2Mean_0"], 0)),
                "vrms": np.sqrt(np.maximum(c["UPrime2Mean_3"], 0)),
                "wrms": np.sqrt(np.maximum(c["UPrime2Mean_5"], 0)),
                "Tstar": (c["TMean"] - t_c) / d_t,
                "Tstar_rms": np.sqrt(np.maximum(c["TPrime2Mean"], 0)) / d_t}
    cols = ["line", "x_D", "s_R", "U", "V", "W", "urms", "vrms", "wrms", "Tstar", "Tstar_rms"]
    rows = []
    for name, _, _ in lines():
        c = table(name)
        q = derived(c)
        kind, x_d = name.split("_")
        s = (c["y"] if kind == "h" else c["z"]) / radius
        for i in range(len(s)):
            rows.append([0.0 if kind == "h" else 1.0, float(x_d), s[i],
                         *(q[k][i] for k in cols[3:])])
    write_samples(d / "samples/lines.csv", cols, rows)
    c = table("thermocouples")
    q = derived(c)
    names = {p: n for n, p in thermocouples()}
    trows = []
    for i in range(len(c["x"])):
        key = min(names, key=lambda p: math.dist(p, (c["x"][i], c["y"][i], c["z"][i])))
        _, x_d, ang = names[key].split("_")
        trows.append([float(x_d), float(ang), q["Tstar"][i], q["Tstar_rms"][i]])
    if len(trows) != len(names):
        raise RuntimeError(f"{len(trows)} of {len(names)} thermocouples sampled")
    write_samples(d / "samples/thermocouples.csv", ["x_D", "angle_deg", "Tstar", "Tstar_rms"],
                  trows)
    rec = json.loads((d / "run.json").read_text(encoding="utf-8"))
    setup_ = json.loads((d / "setup.json").read_text(encoding="utf-8"))
    ch = rec["chunks"]
    solver = {**setup_, "t_end": float(latest.name),
              "average_from": setup_["settle"],
              "steps": sum(c_["steps"] for c_ in ch), "exec_s": sum(c_["exec_s"] for c_ in ch),
              "wall_s": sum(c_["wall_s"] for c_ in ch), "n_proc": rec["n_proc"]}
    (d / "solver.json").write_text(json.dumps(solver, indent=1), encoding="utf-8", newline="\n")
    return solver


def timing(log: str) -> dict:
    """Seconds per step and the time step, from a solver log: the steps
    after the first ``skip``, so the start-up's slow steps don't count."""
    clock = [float(x) for x in re.findall(r"ExecutionTime = ([\d.eE+-]+) s", log)]
    dts = [float(x) for x in re.findall(r"^deltaT = ([\d.eE+-]+)", log, re.M)]
    times = [float(x) for x in re.findall(r"^Time = ([\d.eE+-]+)", log, re.M)]
    skip = min(50, len(clock) // 4)
    per = (clock[-1] - clock[skip]) / (len(clock) - 1 - skip) if len(clock) > skip + 1 else math.nan
    return {"steps": len(clock), "s_per_step": per, "exec_s": clock[-1] if clock else 0.0, "dt_last": dts[-1] if dts else math.nan,
            "dt_mean": float(np.mean(dts[skip:])) if dts[skip:] else math.nan,
            "t_end": times[-1] if times else math.nan}
