"""Poiseuille's OpenFOAM stages: setup, run, extract (task 0198).

``setup`` turns ``problem.json`` and the mesh into a simpleFoam case in
``case/``: gmshToFoam, the boundary roles, checkMesh, and a face zone at
each sampled plane.  ``run`` solves it.  ``extract`` reads the solved
case and writes the samples ``problem.json`` names, plus ``solver.json``:
the solver's own facts (convergence, checkMesh).  Nothing after that
reads OpenFOAM's files.

The numerics (schemes, solvers, relaxation) are pipeCyclic's tutorial
settings without turbulence, with the residual control tightened (task
0020).  Other drivers reuse these texts (``CONTROL``, ``SCHEMES``, …).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from hexmesh.study.openfoam import (                           # noqa: E402
    convert, foam, header as _header, latest_time as _latest_time,
    read_faces, read_internal, read_labels, read_patch_faces, read_patch_values,
    read_points, read_zone, run_solver,
)

CASE = "case"
LOG = "case/log.simpleFoam"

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
writeCompression off;
timeFormat      general;
timePrecision   6;
runTimeModifiable false;
"""

# pipeCyclic's schemes without the turbulence entries
SCHEMES = """ddtSchemes      { default steadyState; }
gradSchemes     { default Gauss linear; }
divSchemes
{
    default         none;
    div(phi,U)      bounded Gauss limitedLinearV 1;
    div((nuEff*dev2(T(grad(U))))) Gauss linear;
}
laplacianSchemes { default Gauss linear corrected; }
interpolationSchemes { default linear; }
snGradSchemes   { default corrected; }
"""

# pipeCyclic's solvers and relaxation; residual control tightened (task 0020)
SOLUTION = """solvers
{
    p
    {
        solver          GAMG;
        smoother        GaussSeidel;
        tolerance       1e-09;
        relTol          0.05;
    }
    U
    {
        solver          smoothSolver;
        smoother        symGaussSeidel;
        tolerance       1e-10;
        relTol          0.1;
    }
}
SIMPLE
{
    nNonOrthogonalCorrectors 0;
    residualControl
    {
        p               1e-6;
        U               1e-7;
    }
}
relaxationFactors
{
    fields          { p 0.3; }
    equations       { U 0.7; }
}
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

#: a physical condition (problem.json) → OpenFOAM's U and p entries
_BC = {"velocity": ("fixedValue; value uniform ({v[0]} {v[1]} {v[2]})", "zeroGradient"),
       "pressure": ("zeroGradient", "fixedValue; value uniform {v}"),
       "no-slip": ("noSlip", "zeroGradient")}


def _field(name: str, dims: str, internal: str, problem: dict, which: int) -> str:
    lines = []
    width = max(len(g) for g in problem["boundaries"])
    for group, bc in problem["boundaries"].items():
        if bc["type"] not in _BC:
            raise ValueError(f"{group}: this adapter has no {bc['type']!r} condition")
        if bc.get("profile", "uniform") != "uniform":
            raise ValueError(f"{group}: this adapter has no {bc['profile']!r} profile")
        entry = _BC[bc["type"]][which].format(v=bc.get("value"))
        lines.append(f"    {group:<{width}} {{ type {entry}; }}")
    return (_header("volVectorField" if which == 0 else "volScalarField", name, "0")
            + f"dimensions      {dims};\ninternalField   uniform {internal};\n"
            + "boundaryField\n{\n" + "\n".join(lines) + "\n}\n")


def _residuals(res: dict) -> str:
    """:data:`SOLUTION` with *res*'s pressure and velocity residuals."""
    text = re.sub(r"(\n        p {15})\S+;", rf"\g<1>{res['pressure']:g};", SOLUTION)
    return re.sub(r"(\n        U {15})\S+;", rf"\g<1>{res['velocity']:g};", text)


# Other drivers' fields (heated rod, layered conduction, …) start from these.
U0 = """dimensions      [0 1 -1 0 0 0 0];
internalField   uniform (0 0 0);
boundaryField
{{
    fluid_inlet  {{ type fixedValue; value uniform ({u} 0 0); }}
    fluid_outlet {{ type zeroGradient; }}
    fluid_wall   {{ type noSlip; }}
}}
"""

P0 = """dimensions      [0 2 -2 0 0 0 0];
internalField   uniform 0;
boundaryField
{
    fluid_inlet  { type zeroGradient; }
    fluid_outlet { type fixedValue; value uniform 0; }
    fluid_wall   { type zeroGradient; }
}
"""


def write_case(case: Path, problem: dict, end_time: int | None = None) -> None:
    """The dictionaries of *problem*'s case in *case* (the mesh comes from
    :func:`setup`).  *end_time*: the iteration cap (default the
    problem's)."""
    stop = problem["time"]["stop"]
    end_time = end_time or stop["max_iterations"]
    u0 = problem["initial"]["velocity"]
    planes = {n: s for n, s in problem["samples"].items() if s["kind"] == "plane"}
    d = problem["geometry"]["diameter"]
    for sub in ("0", "constant", "system"):
        (case / sub).mkdir(parents=True, exist_ok=True)
    files = {
        "system/controlDict": _header("dictionary", "controlDict", "system")
        + CONTROL.format(end_time=end_time),
        "system/fvSchemes": _header("dictionary", "fvSchemes", "system") + SCHEMES,
        "system/fvSolution": _header("dictionary", "fvSolution", "system")
        + _residuals(stop["residuals"]),
        "system/topoSetDict": _header("dictionary", "topoSetDict", "system")
        + TOPOSET.format(actions="\n".join(
            ZONE.format(n=n, x0=s["point"][0] - 1e-3 * d, x1=s["point"][0] + 1e-3 * d)
            for n, s in planes.items())),
        "constant/transportProperties": _header("dictionary", "transportProperties",
                                                "constant")
        + f"transportModel  Newtonian;\nnu              {problem['fluid']['kinematic_viscosity']};\n",
        "constant/turbulenceProperties": _header("dictionary", "turbulenceProperties",
                                                 "constant")
        + "simulationType  laminar;\n",
        "0/U": _field("U", "[0 1 -1 0 0 0 0]", f"({u0[0]} {u0[1]} {u0[2]})", problem, 0),
        "0/p": _field("p", "[0 2 -2 0 0 0 0]", f"{problem['initial']['pressure']}", problem, 1),
    }
    for name, text in files.items():
        (case / name).write_text(text, encoding="utf-8", newline="\n")


def _check_value(pattern: str, text: str) -> float:
    return float(re.search(pattern, text).group(1))


def setup(d: Path, problem: dict, remove) -> dict:
    """The case in ``d/case`` from the mesh stage's files and *problem*;
    ``d/setup.json`` holds checkMesh's facts.  *remove(path)* deletes a
    directory (housekeeping's, which survives a locked file)."""
    d = Path(d)
    case = d / CASE
    remove(case)
    case.mkdir(parents=True)
    mesh = json.loads((d / "mesh.json").read_text(encoding="utf-8"))
    write_case(case, problem)
    # every hex right-handed: skip gmshToFoam's orientation test (task 0108)
    retyped = convert(case, d / mesh["files"]["gmsh2"],
                      keep_orientation=mesh["quality"]["min_scaled_jacobian"] > 0)
    check = foam("checkMesh", case, log="log.checkMesh")
    foam("topoSet", case, log="log.topoSet")
    facts = {
        "cells_foam": int(re.search(r"cells:\s+(\d+)", check).group(1)),
        "mesh_ok": "Mesh OK." in check, "retyped": retyped,
        "patches": sorted(re.findall(r"^\s+(fluid_\w+)\s*$",
                                     (case / "constant/polyMesh/boundary").read_text(
                                         encoding="utf-8"), re.M)),
        "max_non_orthogonality": _check_value(r"non-orthogonality Max: ([\d.e+-]+)", check),
        "max_skewness": _check_value(r"Max skewness = ([\d.e+-]+)", check)}
    (d / "setup.json").write_text(json.dumps(facts, indent=1), encoding="utf-8", newline="\n")
    return facts


def converged(log: str) -> bool:
    return "SIMPLE solution converged" in log


def run(d: Path, n_proc: int, remove) -> None:
    """Solve ``d/case`` on *n_proc* processes.  A run cut short starts
    again from the initial fields (it takes seconds to minutes)."""
    case = Path(d) / CASE
    log = Path(d) / LOG
    if log.exists() and converged(log.read_text(encoding="utf-8", errors="replace")):
        return
    for t in case.iterdir():                   # an earlier attempt's times and processors
        if t.is_dir() and (t.name.startswith("processor")
                           or (t.name != "0" and re.fullmatch(r"[\d.e+-]+", t.name))):
            remove(t)                          # leftovers would change where it starts
    run_solver(case, "simpleFoam", n_proc=n_proc, log="log.simpleFoam")


def _faces(pts, faces, ids):
    """Centres, areas (half the diagonals' cross product, as OpenFOAM's
    quads) and unit area vectors of faces *ids*."""
    import numpy as np
    q = pts[np.asarray([faces[f] for f in ids])]
    cross = 0.5 * np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1])
    area = np.linalg.norm(cross, axis=1)
    return q.mean(axis=1), area, cross / area[:, None]


def extract(d: Path, problem: dict, write_samples) -> None:
    """The samples ``problem.json`` names, from the solved case, into
    ``d/samples/<set>.csv`` (*write_samples(path, columns, rows)*), and
    ``d/solver.json``."""
    import numpy as np
    d = Path(d)
    case = d / CASE
    mesh = case / "constant/polyMesh"
    pts, faces = read_points(mesh / "points"), read_faces(mesh / "faces")
    owner, neigh = read_labels(mesh / "owner"), read_labels(mesh / "neighbour")
    t = _latest_time(case)
    fields = {"p": read_internal(t / "p", 1), "U": read_internal(t / "U", 3)}
    axis = np.asarray(problem["geometry"]["axis"], float)
    for name, s in problem["samples"].items():
        cols = s["columns"]
        if s["kind"] == "plane":
            ids = read_zone(mesh / "faceZones", name)
            centre, area, _ = _faces(pts, faces, ids)
            # linear interpolation to the face: the axial spacing is uniform
            # (one cell length in every fitting), so the weights are 1/2
            at = {k: 0.5 * (v[owner[ids]] + v[neigh[ids]]) for k, v in fields.items()}
            values = {"p": at["p"], "Ux": at["U"][:, 0], "Uy": at["U"][:, 1],
                      "Uz": at["U"][:, 2]}
        elif s["kind"] == "boundary":
            ids = read_patch_faces(mesh / "boundary", s["group"])
            centre, area, normal = _faces(pts, faces, ids)
            phi = read_patch_values(t / "phi", s["group"])
            values = {"flux": phi * np.sign(normal @ axis)}     # along the axis, not outward
        else:
            raise ValueError(f"{name}: this adapter has no {s['kind']!r} samples")
        values.update(x=centre[:, 0], y=centre[:, 1], z=centre[:, 2], area=area)
        write_samples(d / "samples" / f"{name}.csv", cols,
                      zip(*(np.asarray(values[c], float) for c in cols)))
    log = (d / LOG).read_text(encoding="utf-8", errors="replace")
    m = re.search(r"SIMPLE solution converged in (\d+) iterations", log)
    times = re.findall(r"^Time = (\d+)$", log, re.M)
    facts = json.loads((d / "setup.json").read_text(encoding="utf-8"))
    (d / "solver.json").write_text(json.dumps({
        **facts, "converged": m is not None,
        "iterations": int(m.group(1)) if m else int(times[-1])}, indent=1),
        encoding="utf-8", newline="\n")

