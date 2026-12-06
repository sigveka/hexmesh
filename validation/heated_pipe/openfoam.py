"""The heated pipe's OpenFOAM stages: setup, run, extract (task 0213).

``setup``: gmshToFoam, ``splitMeshRegions -cellZones``, the boundary roles
per region, checkMesh per region, chtMultiRegionSimpleFoam's dictionaries
and fields, topoSet's face zones at the sampled planes, and the developed
inlet profile (also the initial field).  ``run``: the solver in chunks
until the judged quantities settle (``problem.json``'s ``time.stop``).
``extract``: the planes' and the groups' faces, and ``solver.json``.

OpenFOAM v2406: v1912's buoyant and CHT solvers diverge on
non-orthogonal meshes, which every hexmesh mesh is
(docs/integrations/openfoam.md).
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent

import sys                                                     # noqa: E402
sys.path.insert(0, str(HERE.parents[1]))

from hexmesh.study import openfoam as of                       # noqa: E402

H = of.header
CASE = "case"
SOLVER = "chtMultiRegionSimpleFoam"
#: the run stage's probe: each chunk's samples, deleted once the run ends
PROBE = "probe"

CONTROL = """application     chtMultiRegionSimpleFoam;
startFrom       latestTime;
startTime       0;
stopAt          endTime;
endTime         {end_time};
deltaT          1;
writeControl    timeStep;
writeInterval   {chunk};
purgeWrite      2;
writeFormat     ascii;
writePrecision  17;
writeCompression off;
timeFormat      general;
runTimeModifiable false;
"""

SOLID_SCHEMES = """ddtSchemes      { default steadyState; }
gradSchemes     { default Gauss linear; }
divSchemes      { default none; }
laplacianSchemes { default Gauss linear corrected; }
interpolationSchemes { default linear; }
snGradSchemes   { default corrected; }
"""

FLUID_SCHEMES = """ddtSchemes      { default steadyState; }
gradSchemes     { default Gauss linear; }
divSchemes
{
    default         none;
    div(phi,U)      bounded Gauss limitedLinearV 1;
    div(phi,h)      bounded Gauss limitedLinear 1;
    div(phi,K)      bounded Gauss linear;
    div(((rho*nuEff)*dev2(T(grad(U))))) Gauss linear;
}
laplacianSchemes { default Gauss linear corrected; }
interpolationSchemes { default linear; }
snGradSchemes   { default corrected; }
"""

SOLID_SOLUTION = """solvers
{
    h { solver PCG; preconditioner DIC; tolerance 1e-14; relTol 0; }
}
SIMPLE
{
    nNonOrthogonalCorrectors 2;
}
relaxationFactors { equations { h 1; } }
"""

FLUID_SOLUTION = """solvers
{
    p_rgh { solver GAMG; smoother GaussSeidel; tolerance 1e-12; relTol 0.01; }
    "(U|h)" { solver PBiCGStab; preconditioner DILU; tolerance 1e-14; relTol 0.01; }
}
SIMPLE
{
    nNonOrthogonalCorrectors 0;
}
relaxationFactors
{
    fields          { rho 1; p_rgh 0.3; }
    equations       { U 0.3; h 0.3; }
}
"""

SOLID_THERMO = """thermoType
{{
    type            heSolidThermo;
    mixture         pureMixture;
    transport       constIso;
    thermo          hConst;
    equationOfState rhoConst;
    specie          specie;
    energy          sensibleEnthalpy;
}}
mixture
{{
    specie          {{ molWeight 50; }}
    transport       {{ kappa {k}; }}
    thermodynamics  {{ Hf 0; Cp {cp}; }}
    equationOfState {{ rho {rho}; }}
}}
"""

FLUID_THERMO = """thermoType
{{
    type            heRhoThermo;
    mixture         pureMixture;
    transport       const;
    thermo          hConst;
    equationOfState rhoConst;
    specie          specie;
    energy          sensibleEnthalpy;
}}
mixture
{{
    specie          {{ molWeight 18; }}
    equationOfState {{ rho {rho}; }}
    thermodynamics  {{ Hf 0; Cp {cp}; }}
    transport       {{ mu {mu}; Pr {pr}; }}
}}
"""

TOPOSET = """actions
(
{actions}
);
"""

ZONE = """    {{ name {n}Set; type faceSet; action new; source boxToFace;
      box ({x0} -1 -1) ({x1} 1 1); }}
    {{ name {n}; type faceZoneSet; action new; source setToFaceZone;
      faceSet {n}Set; }}"""



def _regions(problem: dict) -> tuple[str, ...]:
    return ("fluid",) + tuple(problem["solid"]["regions"])


def _planes(problem: dict) -> dict:
    return {n: s["point"][0] for n, s in problem["samples"].items() if s["kind"] == "plane"}


def write_dicts(case: Path, problem: dict) -> None:
    """The dictionaries splitMeshRegions and the solver need (no fields)."""
    fluid, solid = problem["fluid"], problem["solid"]
    chunk = problem["time"]["stop"]["chunk"]
    d = 2 * problem["geometry"]["radii"]["fluid"]
    rho = fluid["density"]
    mu = fluid["kinematic_viscosity"] * rho
    files = {
        "system/controlDict": H("dictionary", "controlDict", "system")
        + CONTROL.format(end_time=chunk, chunk=chunk),
        "system/fvSchemes": H("dictionary", "fvSchemes", "system") + SOLID_SCHEMES,
        "system/fvSolution": H("dictionary", "fvSolution", "system") + "SIMPLE {}\n",
        "constant/g": H("uniformDimensionedVectorField", "g", "constant")
        + "dimensions [0 1 -2 0 0 0 0];\nvalue (0 0 0);\n",
        "constant/regionProperties": H("dictionary", "regionProperties", "constant")
        + f"regions\n(\n    fluid (fluid)\n    solid ({' '.join(solid['regions'])})\n);\n",
        "system/fluid/fvSchemes": H("dictionary", "fvSchemes", "system/fluid") + FLUID_SCHEMES,
        "system/fluid/fvSolution": H("dictionary", "fvSolution", "system/fluid")
        + FLUID_SOLUTION,
        "system/fluid/topoSetDict": H("dictionary", "topoSetDict", "system/fluid")
        + TOPOSET.format(actions="\n".join(
            ZONE.format(n=n, x0=x - 1e-3 * d, x1=x + 1e-3 * d)
            for n, x in _planes(problem).items())),
        "constant/fluid/thermophysicalProperties": H(
            "dictionary", "thermophysicalProperties", "constant/fluid")
        + FLUID_THERMO.format(rho=rho, cp=fluid["specific_heat"], mu=mu,
                              pr=mu * fluid["specific_heat"] / fluid["conductivity"]),
        "constant/fluid/turbulenceProperties": H(
            "dictionary", "turbulenceProperties", "constant/fluid") + "simulationType laminar;\n",
    }
    for r in solid["regions"]:
        files[f"system/{r}/fvSchemes"] = H("dictionary", "fvSchemes", f"system/{r}") + SOLID_SCHEMES
        files[f"system/{r}/fvSolution"] = (H("dictionary", "fvSolution", f"system/{r}")
                                           + SOLID_SOLUTION)
        files[f"constant/{r}/thermophysicalProperties"] = (
            H("dictionary", "thermophysicalProperties", f"constant/{r}")
            + SOLID_THERMO.format(k=solid["conductivity"][r], cp=solid["specific_heat"],
                                  rho=solid["density"]))
    for name, text in files.items():
        (case / name).parent.mkdir(parents=True, exist_ok=True)
        (case / name).write_text(text, encoding="utf-8", newline="\n")


def patches(case: Path, region: str) -> list[str]:
    text = (case / f"constant/{region}/polyMesh/boundary").read_text(encoding="utf-8")
    return re.findall(r"^\s{4}(\w+)\s*\n\s*\{", text, re.M)


COUPLED = ("type compressible::turbulentTemperatureCoupledBaffleMixed; Tnbr T; "
           "kappaMethod {m}; value uniform {t};")


def write_fields(case: Path, problem: dict) -> None:
    """The fields from ``problem.json``'s conditions (the inlet velocity
    is zero here; :func:`parabolic_inlet` sets it)."""
    bcs = problem["boundaries"]
    t0, p0 = problem["initial"]["temperature"], problem["initial"]["pressure"]

    def field(region, name, cls, dims, internal, bc):
        body = "\n".join(f"    {p} {{ {b} }}" for p, b in bc.items())
        (case / f"0/{region}").mkdir(parents=True, exist_ok=True)
        (case / f"0/{region}/{name}").write_text(
            H(cls, name, f"0/{region}") + f"dimensions {dims};\ninternalField {internal};\n"
            f"boundaryField\n{{\n{body}\n}}\n", encoding="utf-8", newline="\n")

    def kind(p):
        return bcs[p]["type"]

    fp = patches(case, "fluid")
    t_in = {p: bcs[p]["with"]["temperature"] for p in fp if kind(p) == "velocity"}
    t_bc = {}
    for p in fp:
        if kind(p) == "velocity":
            t_bc[p] = f"type fixedValue; value uniform {t_in[p]};"
        elif kind(p) == "pressure":
            t = next(iter(t_in.values()))
            t_bc[p] = f"type inletOutlet; inletValue uniform {t}; value uniform {t};"
        elif kind(p) == "coupled":
            t_bc[p] = COUPLED.format(m="fluidThermo", t=t0)
        else:
            raise ValueError(f"this adapter has no fluid {kind(p)!r} condition ({p})")
    field("fluid", "T", "volScalarField", "[0 0 0 1 0 0 0]", f"uniform {t0}", t_bc)
    field("fluid", "U", "volVectorField", "[0 1 -1 0 0 0 0]", "uniform (0 0 0)",
          {p: ("type fixedValue; value uniform (0 0 0);" if kind(p) == "velocity" else
               "type zeroGradient;" if kind(p) == "pressure" else "type noSlip;") for p in fp})
    field("fluid", "p_rgh", "volScalarField", "[1 -1 -2 0 0 0 0]", f"uniform {p0:g}",
          {p: (f"type fixedValue; value uniform {bcs[p]['value']:g};" if kind(p) == "pressure"
               else f"type fixedFluxPressure; value uniform {p0:g};") for p in fp})
    field("fluid", "p", "volScalarField", "[1 -1 -2 0 0 0 0]", f"uniform {p0:g}",
          {p: f"type calculated; value uniform {p0:g};" for p in fp})
    for r in problem["solid"]["regions"]:
        bc = {}
        for p in patches(case, r):
            if kind(p) == "coupled":
                bc[p] = COUPLED.format(m="solidThermo", t=t0)
            elif kind(p) == "heat-flux" and bcs[p]["value"]:
                # flux mode: q″ into the region (positive heats it)
                bc[p] = (f"type externalWallHeatFluxTemperature; mode flux; "
                         f"q uniform {bcs[p]['value']}; kappaMethod solidThermo; "
                         f"value uniform {t0};")
            elif kind(p) == "heat-flux":
                bc[p] = "type zeroGradient;"           # adiabatic
            else:
                raise ValueError(f"this adapter has no solid {kind(p)!r} condition ({p})")
        field(r, "T", "volScalarField", "[0 0 0 1 0 0 0]", f"uniform {t0}", bc)
        field(r, "p", "volScalarField", "[1 -1 -2 0 0 0 0]", f"uniform {p0:g}",
              {'".*"': f"type calculated; value uniform {p0:g};"})


def parabolic_inlet(case: Path, problem: dict) -> float:
    """The developed profile u = 2Ū(1 − r²/R1²): at the inlet face centres,
    scaled so the discrete flow rate is Ū · A_mesh, and, with the same
    scale, as the initial field in every cell (the flow is developed
    throughout, so the coupling starts from the exact flow).  Returns the
    scale."""
    r1 = problem["geometry"]["radii"]["fluid"]
    inlet = next(g for g, bc in problem["boundaries"].items() if bc["type"] == "velocity")
    u_mean = problem["boundaries"][inlet]["value"]
    mesh = case / "constant/fluid/polyMesh"
    pts, faces = of.read_points(mesh / "points"), of.read_faces(mesh / "faces")
    owner, neigh = of.read_labels(mesh / "owner"), of.read_labels(mesh / "neighbour")
    ids = of.read_patch_faces(mesh / "boundary", inlet)
    c, sf = of.face_geometry(pts, [faces[i] for i in ids])
    a = np.linalg.norm(sf, axis=1)

    def profile(x):
        return 2 * u_mean * np.clip(1 - (np.hypot(x[:, 1], x[:, 2]) / r1) ** 2, 0, None)
    u = profile(c)
    scale = u_mean * a.sum() / float((u * a).sum())
    u *= scale
    fc, fsf = of.face_geometry(pts, faces)
    cc, _ = of.cell_geometry(fc, fsf, owner, neigh, int(owner.max()) + 1)
    uc = scale * profile(cc)

    def vectors(v):
        return f"nonuniform List<vector>\n{len(v)}\n(\n" + "\n".join(
            f"({x:.15g} 0 0)" for x in v) + "\n)"
    path = case / "0/fluid/U"
    text = re.sub(rf"{inlet}\s*\{{[^}}]*\}}",
                  f"{inlet} {{ type fixedValue; value {vectors(u)}; }}",
                  path.read_text(encoding="utf-8"))
    text = text.replace("internalField uniform (0 0 0);", f"internalField {vectors(uc)};")
    path.write_text(text, encoding="utf-8", newline="\n")
    return float(scale)


def setup(d: Path, problem: dict, remove) -> None:
    """The case in ``d/case``; ``d/setup.json`` holds the mesh checks."""
    d = Path(d)
    case = d / CASE
    remove(case)
    case.mkdir(parents=True)
    mesh = json.loads((d / "mesh.json").read_text(encoding="utf-8"))
    write_dicts(case, problem)
    # every hex right-handed: skip gmshToFoam's orientation test (task 0108)
    retyped = of.convert(case, d / mesh["files"]["gmsh2"], split_regions=True,
                         keep_orientation=mesh["quality"]["min_scaled_jacobian"] > 0)
    regions = _regions(problem)
    checks = {r: of.check_mesh(case, r) for r in regions}
    write_fields(case, problem)
    of.foam("topoSet -region fluid", case, log="log.topoSet")
    scale = parabolic_inlet(case, problem)
    (d / "setup.json").write_text(json.dumps({
        "cells_foam": sum(c["cells_foam"] for c in checks.values()),
        "mesh_ok": all(c["mesh_ok"] for c in checks.values()), "checks": checks,
        "patches": {r: patches(case, r) for r in regions},
        "retyped": retyped, "inlet_scale": scale}, indent=1), encoding="utf-8", newline="\n")


def _chunk_logs(case: Path) -> list[Path]:
    return sorted(case.glob(f"log.{SOLVER}.*[0-9]"), key=lambda p: int(p.name.rsplit(".", 1)[1]))


def run(d: Path, problem: dict, n_proc: int, measure, remove, march) -> None:
    """The solver in chunks from the set-up state (*march*, the shared
    loop: ``validation/tools/march.py``), each chunk's quantities measured
    by ``measure(probe_dir)`` (the extract stage's samples, then the
    quantities, into ``d/probe``) until every judged one changes by less
    than ``converged_change``; ``d/run.json`` records the march."""
    d = Path(d)
    case = d / CASE
    stop = problem["time"]["stop"]
    regions = _regions(problem)
    # a stopped march starts again: drop its times and logs
    for t in case.iterdir():
        if t.is_dir() and re.fullmatch(r"[\d.e+-]+", t.name) and float(t.name) > 0:
            remove(t)
    for log in _chunk_logs(case):
        log.unlink()
    control = case / "system/controlDict"

    def chunk(rows: list) -> dict:
        end = (rows[-1]["end"] if rows else 0) + stop["chunk"]
        control.write_text(re.sub(r"^endTime\s+\S+;", f"endTime         {end};",
                                  control.read_text(encoding="utf-8"), flags=re.M),
                           encoding="utf-8", newline="\n")
        of.run_solver(case, SOLVER, n_proc=n_proc, log=f"log.{SOLVER}.{end}", regions=regions)
        cur = measure(d / PROBE)
        row = {"end": end, "state": cur, "change": None}
        if rows:
            prev = rows[-1]["state"]
            row["change"] = max(abs(cur[q] - prev[q]) / abs(cur[q]) for q in stop["judged_on"])
            print(f"[{d.name}] iteration {end}: change {row['change']:.2e}", flush=True)
        return row

    rows = march(chunk, stop=lambda r: bool(r) and r[-1]["change"] is not None
                 and r[-1]["change"] < stop["converged_change"],
                 limit=lambda r: bool(r) and r[-1]["end"] >= stop["max_iterations"])
    changes = [(r["end"], r["change"]) for r in rows if r["change"] is not None]
    remove(d / PROBE)
    (d / "run.json").write_text(json.dumps({
        "n_proc": n_proc, "changes": changes,
        "converged": bool(changes) and changes[-1][1] < stop["converged_change"]}, indent=1),
        encoding="utf-8", newline="\n")


def residual_history(log: str) -> list[tuple[int, dict]]:
    """(step, {field: largest initial residual over the regions' solves})."""
    parts = re.split(r"\nTime = (\d+)\n", log)
    out = []
    for i in range(1, len(parts), 2):
        res: dict[str, float] = {}
        for f, v in re.findall(r"Solving for (\w+), Initial residual = ([\d.e+-]+)",
                               parts[i + 1]):
            res[f] = max(res.get(f, 0.0), float(v))
        if res:
            out.append((int(parts[i]), res))
    return out


def _region(case: Path, name: str) -> dict:
    mesh = case / f"constant/{name}/polyMesh"
    pts, faces = of.read_points(mesh / "points"), of.read_faces(mesh / "faces")
    owner, neigh = of.read_labels(mesh / "owner"), of.read_labels(mesh / "neighbour")
    t = of.latest_time(case)
    T = of.read_internal(t / name / "T", 1)
    fc, sf = of.face_geometry(pts, faces)
    cc, vol = of.cell_geometry(fc, sf, owner, neigh, len(T))
    return dict(mesh=mesh, t=t, T=T, fc=fc, sf=sf, cc=cc, vol=vol, owner=owner,
                neigh=neigh, name=name)


def samples(d: Path, problem: dict, write_samples, out: Path) -> None:
    """Each sample set ``problem.json`` names, into ``out/samples``: the
    planes' faces with the two cells' mean, and each group's faces with
    the conducted heat leaving the region (from the wall cells) and, in
    the fluid, the mass flow out."""
    case = Path(d) / CASE
    kappa = {"fluid": problem["fluid"]["conductivity"], **problem["solid"]["conductivity"]}
    f = {r: _region(case, r) for r in _regions(problem)}
    fl = f["fluid"]
    U = of.read_internal(fl["t"] / "fluid/U", 3)
    for name, s in problem["samples"].items():
        g = f[s["region"]]
        if s["kind"] == "plane":
            ids = of.read_zone(g["mesh"] / "faceZones", name)
            o, nb = g["owner"][ids], g["neigh"][ids]
            col = {"area": np.linalg.norm(g["sf"][ids], axis=1),
                   "Ux": 0.5 * (U[o, 0] + U[nb, 0]), "T": 0.5 * (g["T"][o] + g["T"][nb])}
        else:
            ids = of.read_patch_faces(g["mesh"] / "boundary", s["group"])
            tf = of.read_patch_values(g["t"] / g["name"] / "T", s["group"], n=len(ids))
            a = np.linalg.norm(g["sf"][ids], axis=1)
            n = g["sf"][ids] / a[:, None]
            cell = g["owner"][ids]
            dist = np.einsum("ij,ij->i", g["fc"][ids] - g["cc"][cell], n)
            col = {"area": a, "T": tf,
                   "heat_flow": kappa[s["region"]] * (g["T"][cell] - tf) / dist * a}
            if "mass_flow" in s["columns"]:
                col["mass_flow"] = of.read_patch_values(g["t"] / "fluid/phi", s["group"])
        col.update(x=g["fc"][ids, 0], y=g["fc"][ids, 1], z=g["fc"][ids, 2])
        write_samples(Path(out) / "samples" / f"{name}.csv", s["columns"],
                      zip(*(col[c] for c in s["columns"])))


def extract(d: Path, problem: dict, write_samples) -> None:
    """The sample sets, and ``solver.json`` (the set-up checks, the march,
    and the logs' residuals and run time)."""
    d = Path(d)
    samples(d, problem, write_samples, d)
    logs = [p.read_text(encoding="utf-8", errors="replace") for p in _chunk_logs(d / CASE)]
    history = residual_history("".join(logs))
    facts = json.loads((d / "setup.json").read_text(encoding="utf-8"))
    march = json.loads((d / "run.json").read_text(encoding="utf-8"))
    (d / "solver.json").write_text(json.dumps({
        **facts, **march,
        "iterations": history[-1][0], "last_residuals": history[-1][1],
        "residual_history": history[::max(1, len(history) // 200)],
        "exec_time": sum(float(re.findall(r"ExecutionTime = ([\d.e+-]+) s", lg)[-1])
                         for lg in logs)}, indent=1), encoding="utf-8", newline="\n")
