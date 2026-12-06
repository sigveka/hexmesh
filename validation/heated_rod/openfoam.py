"""The heated rod's OpenFOAM stages: setup, run, extract (task 0213).

``setup``: gmshToFoam (no boundary roles: the groups keep gmsh's names),
checkMesh, and laplacianFoam's dictionaries with the source as an
``fvOptions`` ``scalarSemiImplicitSource``.  ``run``: laplacianFoam.
``extract``: every cell's temperature and volume, and the wall's heat
flow per face as laplacianFoam discretises it; ``solver.json``.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from hexmesh.study.openfoam import (                           # noqa: E402
    cell_geometry, face_geometry, foam, header as H, latest_time,
    read_faces, read_internal, read_labels, read_patch_faces, read_points,
)

CASE = "case"
LOG = "case/log.laplacianFoam"

CONTROL = """application     laplacianFoam;
startFrom       startTime;
startTime       0;
stopAt          endTime;
endTime         {end_time};
deltaT          1;
writeControl    timeStep;
writeInterval   {end_time};
writeFormat     ascii;
writePrecision  17;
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

# Each "time step" runs the non-orthogonal correctors again from the last
# T; residualControl stops at the first step that starts converged.
SOLUTION = """solvers
{{
    T {{ solver PCG; preconditioner DIC; tolerance 1e-14; relTol 0; }}
}}
SIMPLE
{{
    nNonOrthogonalCorrectors 10;
    residualControl {{ T {res:g}; }}
}}
"""

FVOPTIONS = """heat
{{
    type            scalarSemiImplicitSource;
    active          true;
    selectionMode   all;
    volumeMode      specific;
    injectionRateSuSp {{ T ({su} 0); }}
}}
"""

T0 = """dimensions      [0 0 0 1 0 0 0];
internalField   uniform {t0};
boundaryField
{{
{patches}
}}
"""

#: a physical condition (problem.json) → OpenFOAM's T entry
_BC = {"symmetry": "zeroGradient", "temperature": "fixedValue; value uniform {v}"}


def write_case(case: Path, problem: dict) -> None:
    """laplacianFoam's dictionaries for *problem* in *case*."""
    solid, stop = problem["solid"], problem["time"]["stop"]
    width = max(len(g) for g in problem["boundaries"])
    patches = "\n".join(f"    {g:<{width}} {{ type {_BC[bc['type']].format(v=bc.get('value'))}; }}"
                        for g, bc in problem["boundaries"].items())
    for d in ("0", "constant", "system"):
        (case / d).mkdir(parents=True, exist_ok=True)
    files = {
        "system/controlDict": H("dictionary", "controlDict", "system")
        + CONTROL.format(end_time=stop["max_iterations"]),
        "system/fvSchemes": H("dictionary", "fvSchemes", "system") + SCHEMES,
        "system/fvSolution": H("dictionary", "fvSolution", "system")
        + SOLUTION.format(res=stop["residuals"]["temperature"]),
        "constant/transportProperties": H("dictionary", "transportProperties", "constant")
        + f"DT              DT [0 2 -1 0 0 0 0] {solid['diffusivity']};\n",
        "constant/fvOptions": H("dictionary", "fvOptions", "constant")
        + FVOPTIONS.format(su=solid["source"]),
        "0/T": H("volScalarField", "T", "0")
        + T0.format(t0=problem["initial"]["temperature"], patches=patches),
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
    msh = (d / mesh["files"]["gmsh2"]).resolve()
    # every hex right-handed: skip gmshToFoam's orientation test (task 0108)
    keep = " -keepOrientation" if mesh["quality"]["min_scaled_jacobian"] > 0 else ""
    foam(f"gmshToFoam{keep} {msh}", case, log="log.gmshToFoam", mounts=[msh.parent])
    check = foam("checkMesh", case, log="log.checkMesh")
    (d / "setup.json").write_text(json.dumps({
        "cells_foam": int(re.search(r"cells:\s+(\d+)", check).group(1)),
        "mesh_ok": "Mesh OK." in check,
        "max_non_orthogonality": float(
            re.search(r"non-orthogonality Max: ([\d.e+-]+)", check).group(1)),
        "max_skewness": float(re.search(r"Max skewness = ([\d.e+-]+)", check).group(1)),
    }, indent=1), encoding="utf-8", newline="\n")


def run(d: Path) -> None:
    """laplacianFoam: seconds, so a stopped run starts again."""
    foam("laplacianFoam", Path(d) / CASE, log="log.laplacianFoam")


def extract(d: Path, problem: dict, write_samples) -> None:
    """``samples/cells.csv``, ``samples/wall.csv`` and ``solver.json``."""
    d = Path(d)
    case = d / CASE
    mesh = case / "constant/polyMesh"
    pts, faces = read_points(mesh / "points"), read_faces(mesh / "faces")
    owner, neigh = read_labels(mesh / "owner"), read_labels(mesh / "neighbour")
    T = read_internal(latest_time(case) / "T", 1)
    fc, sf = face_geometry(pts, faces)
    cc, vol = cell_geometry(fc, sf, owner, neigh, len(T))
    write_samples(d / "samples/cells.csv", problem["samples"]["cells"]["columns"],
                  zip(cc[:, 0], cc[:, 1], cc[:, 2], vol, T))
    # Wall heat flow, as laplacianFoam discretises it: fixedValue patch,
    # corrected snGrad with no boundary correction, delta coefficient
    # 1/max(n·d, 0.05|d|) (nonOrthDeltaCoeffs).
    s = problem["samples"]["wall"]
    t_w = problem["boundaries"][s["group"]]["value"]
    wall = read_patch_faces(mesh / "boundary", s["group"])
    P = owner[wall]
    dv = fc[wall] - cc[P]
    mag_sf = np.linalg.norm(sf[wall], axis=1)
    nd = np.einsum("ij,ij->i", sf[wall] / mag_sf[:, None], dv)
    dc = 1.0 / np.maximum(nd, 0.05 * np.linalg.norm(dv, axis=1))
    flow = problem["solid"]["diffusivity"] * mag_sf * dc * (T[P] - t_w)
    write_samples(d / "samples/wall.csv", s["columns"],
                  zip(fc[wall, 0], fc[wall, 1], fc[wall, 2], mag_sf, flow))
    solve = (d / LOG).read_text(encoding="utf-8", errors="replace")
    res = [float(v) for v in re.findall(r"Initial residual = ([\d.e+-]+)", solve)]
    facts = json.loads((d / "setup.json").read_text(encoding="utf-8"))
    (d / "solver.json").write_text(json.dumps({
        **facts,
        "fvoptions_read": "Selecting finite volume options type scalarSemiImplicitSource" in solve,
        "steps": len(re.findall(r"^Time = ", solve, re.M)),
        "last_initial_residual": res[-1],
        "converged": "reached convergence" in solve or res[-1] < 1e-10,
    }, indent=1), encoding="utf-8", newline="\n")
