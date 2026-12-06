"""Layered conduction's OpenFOAM stages: setup, run, extract (task 0213).

``setup``: gmshToFoam, ``splitMeshRegions -cellZones``, the boundary roles
per region, checkMesh per region, and chtMultiRegionSimpleFoam's
dictionaries and fields (the outer wall's condition is the level's
variant).  ``run``: the solver.  ``extract``: each region's cells, and
each interface's and the outer wall's faces with their temperature and
the heat leaving through them; ``solver.json``, with convergence judged
from the residuals (v1912 ignores residualControl for solid regions;
docs/integrations/openfoam.md).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from hexmesh.study import openfoam as of                       # noqa: E402

H = of.header
CASE = "case"
LOG = "case/log.chtMultiRegionSimpleFoam"

CONTROL = """application     chtMultiRegionSimpleFoam;
startFrom       startTime;
startTime       0;
stopAt          endTime;
endTime         {end_time};
deltaT          1;
writeControl    timeStep;
writeInterval   {end_time};
writeFormat     ascii;
writePrecision  17;
writeCompression off;
timeFormat      general;
runTimeModifiable false;
"""

SCHEMES = """ddtSchemes      { default steadyState; }
gradSchemes     { default Gauss linear; }
divSchemes      { default none; }
laplacianSchemes { default Gauss linear corrected; }
interpolationSchemes { default linear; }
snGradSchemes   { default corrected; }
"""

REGION_SOLUTION = """solvers
{
    h { solver PCG; preconditioner DIC; tolerance 1e-14; relTol 0; }
}
SIMPLE
{
    nNonOrthogonalCorrectors 2;
    residualControl { h 1e-11; }
}
relaxationFactors { equations { h 1; } }
"""

THERMO = """thermoType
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

FVOPTIONS = """heat
{{
    type            scalarSemiImplicitSource;
    active          true;
    selectionMode   all;
    volumeMode      specific;
    injectionRateSuSp {{ h ({q3} 0); }}
}}
"""



def boundaries(problem: dict, variant: str) -> dict:
    """The conditions per group, the variant's replacing the defaults."""
    return {**problem["boundaries"], **problem["variants"][variant]["boundaries"]}


def write_dicts(case: Path, problem: dict, end_time: int) -> None:
    """The dictionaries splitMeshRegions and the solver need (no fields)."""
    solid = problem["solid"]
    regions = solid["regions"]
    files = {
        "system/controlDict": H("dictionary", "controlDict", "system")
        + CONTROL.format(end_time=end_time),
        "system/fvSchemes": H("dictionary", "fvSchemes", "system") + SCHEMES,
        "system/fvSolution": H("dictionary", "fvSolution", "system") + "SIMPLE {}\n",
        # read even with no fluid region (v1912)
        "constant/g": H("uniformDimensionedVectorField", "g", "constant")
        + "dimensions [0 1 -2 0 0 0 0];\nvalue (0 0 0);\n",
        "constant/regionProperties": H("dictionary", "regionProperties", "constant")
        + f"regions\n(\n    fluid ()\n    solid ({' '.join(regions)})\n);\n",
    }
    for r in regions:
        files[f"system/{r}/fvSchemes"] = H("dictionary", "fvSchemes", f"system/{r}") + SCHEMES
        files[f"system/{r}/fvSolution"] = (H("dictionary", "fvSolution", f"system/{r}")
                                           + REGION_SOLUTION)
        files[f"constant/{r}/thermophysicalProperties"] = (
            H("dictionary", "thermophysicalProperties", f"constant/{r}")
            + THERMO.format(k=solid["conductivity"][r], cp=solid["specific_heat"],
                            rho=solid["density"]))
    for r, q3 in solid["source"].items():
        files[f"system/{r}/fvOptions"] = (H("dictionary", "fvOptions", f"system/{r}")
                                          + FVOPTIONS.format(q3=q3))
    for name, text in files.items():
        (case / name).parent.mkdir(parents=True, exist_ok=True)
        (case / name).write_text(text, encoding="utf-8", newline="\n")


def patches(case: Path, region: str) -> list[str]:
    text = (case / f"constant/{region}/polyMesh/boundary").read_text(encoding="utf-8")
    return re.findall(r"^\s{4}(\w+)\s*\n\s*\{", text, re.M)


def _entry(bc: dict | None) -> str:
    """OpenFOAM's T entry for a condition (problem.json)."""
    kind = (bc or {"type": "symmetry"})["type"]
    if kind == "coupled":
        return ("type compressible::turbulentTemperatureCoupledBaffleMixed; Tnbr T; "
                "kappaMethod solidThermo; value uniform {t0};")
    if kind == "temperature":
        return f"type fixedValue; value uniform {bc['value']};"
    if kind == "convection":
        return (f"type externalWallHeatFluxTemperature; mode coefficient; "
                f"Ta constant {bc['value']}; h uniform {bc['with']['coefficient']}; "
                f"kappaMethod solidThermo; value uniform {{t0}};")
    if kind == "symmetry":
        return "type zeroGradient;"
    raise ValueError(f"this adapter has no {kind!r} condition")


def write_fields(case: Path, problem: dict, variant: str) -> None:
    bcs = boundaries(problem, variant)
    t0 = problem["initial"]["temperature"]
    for r in problem["solid"]["regions"]:
        body = "\n".join(f"    {p} {{ {_entry(bcs.get(p)).format(t0=t0)} }}"
                         for p in patches(case, r))
        (case / f"0/{r}").mkdir(parents=True, exist_ok=True)
        (case / f"0/{r}/T").write_text(
            H("volScalarField", "T", f"0/{r}")
            + f"dimensions [0 0 0 1 0 0 0];\ninternalField uniform {t0};\n"
              f"boundaryField\n{{\n{body}\n}}\n", encoding="utf-8", newline="\n")
        (case / f"0/{r}/p").write_text(
            H("volScalarField", "p", f"0/{r}")
            + "dimensions [1 -1 -2 0 0 0 0];\ninternalField uniform 1e5;\n"
              "boundaryField\n{\n    \".*\" { type calculated; value uniform 1e5; }\n}\n",
            encoding="utf-8", newline="\n")


def setup(d: Path, problem: dict, variant: str, k: int, remove) -> None:
    """The case in ``d/case``; ``d/setup.json`` holds the mesh checks."""
    d = Path(d)
    case = d / CASE
    remove(case)
    case.mkdir(parents=True)
    mesh = json.loads((d / "mesh.json").read_text(encoding="utf-8"))
    write_dicts(case, problem, problem["time"]["stop"]["max_iterations"] * k)
    # every hex right-handed: skip gmshToFoam's orientation test (task 0108)
    retyped = of.convert(case, d / mesh["files"]["gmsh2"], split_regions=True,
                         keep_orientation=mesh["quality"]["min_scaled_jacobian"] > 0)
    checks = {r: of.check_mesh(case, r) for r in problem["solid"]["regions"]}
    write_fields(case, problem, variant)
    (d / "setup.json").write_text(json.dumps({
        "cells_foam": sum(c["cells_foam"] for c in checks.values()),
        "mesh_ok": all(c["mesh_ok"] for c in checks.values()), "checks": checks,
        "retyped": retyped}, indent=1), encoding="utf-8", newline="\n")


def run(d: Path) -> None:
    """chtMultiRegionSimpleFoam to the end time: minutes, so a stopped run
    starts again."""
    of.foam("chtMultiRegionSimpleFoam", Path(d) / CASE, log="log.chtMultiRegionSimpleFoam")


def residual_history(log: str) -> list[tuple[int, float]]:
    """(step, largest initial residual of h over the regions' solves)."""
    parts = re.split(r"\nTime = (\d+)\n", log)
    out = []
    for i in range(1, len(parts), 2):
        res = re.findall(r"Solving for h, Initial residual = ([\d.e+-]+)", parts[i + 1])
        if res:
            out.append((int(parts[i]), max(map(float, res))))
    return out


def _region(case: Path, region: str) -> dict:
    mesh = case / f"constant/{region}/polyMesh"
    pts, faces = of.read_points(mesh / "points"), of.read_faces(mesh / "faces")
    owner, neigh = of.read_labels(mesh / "owner"), of.read_labels(mesh / "neighbour")
    t = of.latest_time(case)
    T = of.read_internal(t / region / "T", 1)
    fc, sf = of.face_geometry(pts, faces)
    cc, vol = of.cell_geometry(fc, sf, owner, neigh, len(T))
    return dict(mesh=mesh, t=t, T=T, fc=fc, sf=sf, cc=cc, vol=vol, owner=owner)


def extract(d: Path, problem: dict, write_samples) -> None:
    """Each sample set ``problem.json`` names, and ``solver.json``."""
    d = Path(d)
    case = d / CASE
    kappa = problem["solid"]["conductivity"]
    f = {r: _region(case, r) for r in problem["solid"]["regions"]}
    for name, s in problem["samples"].items():
        g = f[s["region"]]
        if s["kind"] == "volume":
            write_samples(d / "samples" / f"{name}.csv", s["columns"],
                          zip(g["cc"][:, 0], g["cc"][:, 1], g["cc"][:, 2], g["vol"], g["T"]))
            continue
        # face T, and the heat leaving the region from the face and wall-cell values
        ids = of.read_patch_faces(g["mesh"] / "boundary", s["group"])
        tf = of.read_patch_values(g["t"] / s["region"] / "T", s["group"], n=len(ids))
        a = np.linalg.norm(g["sf"][ids], axis=1)
        n = g["sf"][ids] / a[:, None]
        cell = g["owner"][ids]
        dist = np.einsum("ij,ij->i", g["fc"][ids] - g["cc"][cell], n)
        q = kappa[s["region"]] * (g["T"][cell] - tf) / dist * a
        fc = g["fc"][ids]
        write_samples(d / "samples" / f"{name}.csv", s["columns"],
                      zip(fc[:, 0], fc[:, 1], fc[:, 2], a, tf, q))
    solve = (d / LOG).read_text(encoding="utf-8", errors="replace")
    times = re.findall(r"^Time = (\d+)$", solve, re.M)
    tol = problem["time"]["stop"]["converged_below"]
    history = residual_history(solve)
    first = next((t for t, r in history if r < tol), None)
    facts = json.loads((d / "setup.json").read_text(encoding="utf-8"))
    (d / "solver.json").write_text(json.dumps({
        **facts, "converged": history[-1][1] < tol, "iterations": int(times[-1]),
        "converged_at": first, "last_residual": history[-1][1]}, indent=1),
        encoding="utf-8", newline="\n")
