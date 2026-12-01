"""The MMS cases' OpenFOAM stages: setup, run, extract (task 0213).

``setup``: laplacianFoam's dictionaries (the source and the boundary
values as OpenFOAM expressions of the wave numbers in
``mesh/fittings.json``; the level's ``fvSchemes`` edits and wall
condition), gmshToFoam with the roles, checkMesh.  ``run``:
laplacianFoam (``--np``).  ``extract``: every cell's centre, volume,
temperature and whether it touches a patch or a ``*_wall`` patch; every
interior face's two cells; every wall face's cell and non-orthogonality;
``solver.json``.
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

CASE = "case"
LOG = "case/log.laplacianFoam"
PHASES = tuple(json.loads((HERE / "problem.json").read_text(encoding="utf-8"))
               ["references"]["exact"]["phases"])


def _expr(w: np.ndarray, scale: float = 1.0) -> str:
    """T_m (times *scale*) as an OpenFOAM expression of ``pos()``."""
    parts = [f"sin({of.num(w[i])}*pos().{c}()+{of.num(PHASES[i])})" for i, c in enumerate("xyz")]
    return "*".join([of.num(scale)] + parts)


def _grad_expr(w: np.ndarray) -> str:
    """n·∇T_m on a patch, as an OpenFOAM expression of ``pos()`` and
    ``normal()``."""
    s = [f"sin({of.num(w[i])}*pos().{c}()+{of.num(PHASES[i])})" for i, c in enumerate("xyz")]
    c = [f"cos({of.num(w[i])}*pos().{x}()+{of.num(PHASES[i])})" for i, x in enumerate("xyz")]
    parts = [f"{of.num(w[0])}*{c[0]}*{s[1]}*{s[2]}", f"{of.num(w[1])}*{s[0]}*{c[1]}*{s[2]}",
             f"{of.num(w[2])}*{s[0]}*{s[1]}*{c[2]}"]
    return f"normal() & vector({', '.join(parts)})"


# --- OpenFOAM dictionaries ---------------------------------------------------

H = of.header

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
{
    T { solver PCG; preconditioner DIC; tolerance 1e-14; relTol 0; }
}
SIMPLE
{
    nNonOrthogonalCorrectors 10;
    residualControl { T 1e-11; }
}
"""


# the later pattern wins for a patch both match (OpenFOAM's wildcard order)
_WALL_FLUX = """
    ".*_wall"
    {{
        type        uniformFixedGradient;
        uniformGradient
        {{
            type        expression;
            expression  "{expr}";
        }}
    }}"""


def schemes(edits=()) -> str:
    """``fvSchemes``' body with *edits* (old, new) applied."""
    text = SCHEMES
    for old, new in edits:
        if text.count(old) != 1:
            raise ValueError(f"fvSchemes edit: {old!r} not found once")
        text = text.replace(old, new)
    return text


def write_case(case: Path, end_time: int, w: np.ndarray, edits=(), wall_flux=False) -> None:
    for d in ("0", "constant", "system"):
        (case / d).mkdir(parents=True, exist_ok=True)
    source = f"""mms
{{
    type            scalarSemiImplicitSource;
    active          true;
    selectionMode   all;
    volumeMode      specific;
    sources
    {{
        T
        {{
            explicit
            {{
                type        exprField;
                expression  "{_expr(w, float(np.sum(w ** 2)))}";
            }}
            implicit none;
        }}
    }}
}}
"""
    t0 = f"""dimensions      [0 0 0 1 0 0 0];
internalField   uniform 0;
boundaryField
{{
    ".*"
    {{
        type        uniformFixedValue;
        uniformValue
        {{
            type        expression;
            expression  "{_expr(w)}";
        }}
    }}{_WALL_FLUX.format(expr=_grad_expr(w)) if wall_flux else ""}
}}
"""
    files = {
        "system/controlDict": H("dictionary", "controlDict", "system")
        + CONTROL.format(end_time=end_time),
        "system/fvSchemes": H("dictionary", "fvSchemes", "system")
        + schemes(edits),
        "system/fvSolution": H("dictionary", "fvSolution", "system") + SOLUTION,
        "constant/transportProperties": H("dictionary", "transportProperties", "constant")
        + "DT              DT [0 2 -1 0 0 0 0] 1;\n",
        "constant/fvOptions": H("dictionary", "fvOptions", "constant") + source,
        "0/T": H("volScalarField", "T", "0") + t0,
    }
    for name, text in files.items():
        (case / name).write_text(text, encoding="utf-8", newline="\n")




def setup(d: Path, problem: dict, args: dict, remove) -> None:
    """The case in ``d/case`` for level *args* (its ``scheme_edits`` and
    ``wall_flux``); ``d/setup.json`` holds checkMesh's facts, the retyped
    patches and whether gmshToFoam kept the orientation."""
    d = Path(d)
    case = d / CASE
    remove(case)
    case.mkdir(parents=True)
    mesh = json.loads((d / "mesh.json").read_text(encoding="utf-8"))
    fit = json.loads((d / mesh["files"]["fittings"]).read_text(encoding="utf-8"))
    w = np.array(fit["wave_numbers"])
    write_case(case, problem["time"]["stop"]["max_iterations"], w,
               [tuple(e) for e in args["scheme_edits"]], wall_flux=args["wall_flux"])
    # every hex right-handed (gmsh's corner Jacobians), so gmshToFoam's
    # orientation test, which flips warped junction hexes, is skipped
    keep = mesh["quality"]["min_scaled_jacobian"] > 0
    retyped = of.convert(case, d / mesh["files"]["gmsh2"], keep_orientation=keep)
    (d / "setup.json").write_text(json.dumps({
        **of.check_mesh(case), "retyped": retyped, "keep_orientation": keep}, indent=1),
        encoding="utf-8", newline="\n")


def run(d: Path, n_proc: int) -> None:
    """laplacianFoam on *n_proc* processes."""
    of.run_solver(Path(d) / CASE, "laplacianFoam", n_proc=n_proc)


def _patches(mesh: Path) -> list[str]:
    """The patch names in ``polyMesh/boundary``."""
    text = (mesh / "boundary").read_text(encoding="utf-8")
    return [p for p in re.findall(r"^\s*(\w+)\s*\n\s*\{", text, re.M) if p != "FoamFile"]


def _wall_types(case: Path) -> dict:
    """The condition each ``*_wall`` patch of ``0/T`` was given, as OpenFOAM
    read it (its regex keys expanded in the solved time's T)."""
    text = (of.latest_time(case) / "T").read_text(encoding="utf-8")
    return dict(re.findall(r"^\s*(\w+_wall)\s*\n\s*\{\s*type\s+(\w+);", text, re.M))


def extract(d: Path, problem: dict, write_samples) -> None:
    """``samples/{cells,faces,walls}.csv`` and ``solver.json``."""
    d = Path(d)
    case = d / CASE
    mesh = case / "constant/polyMesh"
    pts, faces = of.read_points(mesh / "points"), of.read_faces(mesh / "faces")
    owner, neigh = of.read_labels(mesh / "owner"), of.read_labels(mesh / "neighbour")
    T = of.read_internal(of.latest_time(case) / "T", 1)
    fc, sf = of.face_geometry(pts, faces)
    cc, vol = of.cell_geometry(fc, sf, owner, neigh, len(T))
    boundary = np.zeros(len(T), bool)
    boundary[owner[len(neigh):]] = True
    walls = np.concatenate([of.read_patch_faces(mesh / "boundary", p)
                            for p in _patches(mesh) if p.endswith("_wall")])
    at_wall = np.zeros(len(T), bool)
    at_wall[owner[walls]] = True
    # non-orthogonality as OpenFOAM sees it at a boundary: the angle between
    # the face normal and the vector from the cell centre to the face centre
    dv = fc[walls] - cc[owner[walls]]
    cos = np.einsum("ij,ij->i", sf[walls], dv) / (np.linalg.norm(sf[walls], axis=1)
                                                  * np.linalg.norm(dv, axis=1))
    angle = np.degrees(np.arccos(np.clip(cos, -1, 1)))
    s = problem["samples"]
    write_samples(d / "samples/cells.csv", s["cells"]["columns"],
                  zip(cc[:, 0], cc[:, 1], cc[:, 2], vol, T, boundary, at_wall))
    write_samples(d / "samples/faces.csv", s["faces"]["columns"],
                  zip(owner[:len(neigh)], neigh))
    write_samples(d / "samples/walls.csv", s["walls"]["columns"], zip(owner[walls], angle))
    solve = (d / LOG).read_text(encoding="utf-8", errors="replace")
    res = [float(v) for v in re.findall(r"Initial residual = ([\d.e+-]+)", solve)]
    setup = json.loads((d / "setup.json").read_text(encoding="utf-8"))
    (d / "solver.json").write_text(json.dumps({
        "retyped": setup.pop("retyped"), "keep_orientation": setup.pop("keep_orientation"),
        **{f"check_{k}": v for k, v in setup.items()},
        "wall_bc_applied": _wall_types(case),
        "fvoptions_read": "Selecting finite volume options type scalarSemiImplicitSource"
                          in solve,
        "steps": len(re.findall(r"^Time = ", solve, re.M)),
        "last_initial_residual": res[-1] if res else None,
        "converged": "reached convergence" in solve or (bool(res) and res[-1] < 1e-10)},
        indent=1), encoding="utf-8", newline="\n")
