"""The rectangular duct's OpenFOAM stages: setup, run, extract (task 0213).

``setup``: gmshToFoam with the boundary roles (a hexmesh level) or
blockMesh (the Cartesian control), checkMesh, topoSet's face zones at the
sampled planes, simpleFoam's dictionaries (Poiseuille's), and the exact
developed inlet profile, also the initial field.  ``run``: simpleFoam
(Poiseuille's stage).  ``extract``: the planes' and the ends' faces, and
``solver.json``.  Face centres and areas are OpenFOAM's
(``face_geometry``), as the stored levels were measured.
"""
from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from hexmesh.study import openfoam as of                       # noqa: E402

_spec = importlib.util.spec_from_file_location("poiseuille_openfoam",
                                               ROOT / "validation/poiseuille/openfoam.py")
pois = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pois)                  # the dictionaries, and the run stage

H = of.header
CASE = pois.CASE
LOG = pois.LOG
#: the run stage: simpleFoam on *n_proc* processes, as Poiseuille's
run = pois.run


def write_case(case: Path, problem: dict) -> None:
    dh = problem["geometry"]["hydraulic_diameter"]
    planes = {n: s["point"][0] for n, s in problem["samples"].items() if s["kind"] == "plane"}
    for d in ("0", "constant", "system"):
        (case / d).mkdir(parents=True, exist_ok=True)
    files = {
        "system/controlDict": H("dictionary", "controlDict", "system")
        + pois.CONTROL.format(end_time=problem["time"]["stop"]["max_iterations"]),
        "system/fvSchemes": H("dictionary", "fvSchemes", "system") + pois.SCHEMES,
        "system/fvSolution": H("dictionary", "fvSolution", "system") + pois.SOLUTION,
        "system/topoSetDict": H("dictionary", "topoSetDict", "system")
        + pois.TOPOSET.format(actions="\n".join(
            pois.ZONE.format(n=n, x0=x - 1e-3 * dh, x1=x + 1e-3 * dh)
            for n, x in planes.items())),
        "constant/transportProperties": H("dictionary", "transportProperties", "constant")
        + f"transportModel  Newtonian;\nnu              {problem['fluid']['kinematic_viscosity']};\n",
        "constant/turbulenceProperties": H("dictionary", "turbulenceProperties", "constant")
        + "simulationType  laminar;\n",
        "0/U": H("volVectorField", "U", "0")
        + pois.U0.format(u=problem["boundaries"]["fluid_inlet"]["value"]),
        "0/p": H("volScalarField", "p", "0") + pois.P0,
    }
    for name, text in files.items():
        (case / name).write_text(text, encoding="utf-8", newline="\n")


def exact_inlet(case: Path, u_mean: float, exact_u) -> float:
    """The exact profile *exact_u(y, z)* at the inlet face centres, scaled
    so the discrete flow rate is Ū · A_mesh, and with the same scale in
    every cell as the initial field.  Returns the scale."""
    mesh = case / "constant/polyMesh"
    pts, faces = of.read_points(mesh / "points"), of.read_faces(mesh / "faces")
    owner, neigh = of.read_labels(mesh / "owner"), of.read_labels(mesh / "neighbour")
    ids = of.read_patch_faces(mesh / "boundary", "fluid_inlet")
    c, sf = of.face_geometry(pts, [faces[i] for i in ids])
    area = np.linalg.norm(sf, axis=1)

    def profile(x):
        return exact_u(x[:, 1], x[:, 2])
    u = profile(c)
    scale = u_mean * area.sum() / float((u * area).sum())
    u *= scale
    fc, fsf = of.face_geometry(pts, faces)
    cc, _ = of.cell_geometry(fc, fsf, owner, neigh, int(owner.max()) + 1)
    uc = scale * profile(cc)

    def vectors(v):
        return f"nonuniform List<vector>\n{len(v)}\n(\n" + "\n".join(
            f"({x:.15g} 0 0)" for x in v) + "\n)"
    path = case / "0/U"
    text = re.sub(r"fluid_inlet\s*\{[^}]*\}",
                  f"fluid_inlet {{ type fixedValue; value {vectors(u)}; }}", path.read_text(encoding="utf-8"))
    text = text.replace("internalField   uniform (0 0 0);", f"internalField   {vectors(uc)};")
    assert "nonuniform" in text.split("boundaryField")[0], "initial field not written"
    path.write_text(text, encoding="utf-8", newline="\n")
    return scale


def setup(d: Path, problem: dict, exact_u, remove) -> None:
    """The case in ``d/case``; ``d/setup.json`` holds checkMesh's facts and
    the inlet's scale."""
    d = Path(d)
    case = d / CASE
    remove(case)
    case.mkdir(parents=True)
    mesh = json.loads((d / "mesh.json").read_text(encoding="utf-8"))
    write_case(case, problem)
    facts: dict = {}
    if "gmsh2" in mesh["files"]:
        # every hex right-handed: skip gmshToFoam's orientation test (task 0108)
        facts["retyped"] = of.convert(case, d / mesh["files"]["gmsh2"],
                                      keep_orientation=mesh["quality"]["min_scaled_jacobian"] > 0)
    else:
        (case / "system/blockMeshDict").write_text(
            H("dictionary", "blockMeshDict", "system")
            + (d / mesh["files"]["blockMeshDict"]).read_text(encoding="utf-8"),
            encoding="utf-8", newline="\n")
        of.foam("blockMesh", case, log="log.blockMesh")
    check = of.check_mesh(case)
    of.foam("topoSet", case, log="log.topoSet")
    facts["inlet_scale"] = exact_inlet(case, problem["boundaries"]["fluid_inlet"]["value"],
                                       exact_u)
    facts.update({f"check_{key}": v for key, v in check.items()})
    (d / "setup.json").write_text(json.dumps(facts, indent=1), encoding="utf-8", newline="\n")


def extract(d: Path, problem: dict, write_samples) -> None:
    """The sample sets into ``d/samples``, and ``d/solver.json``."""
    d = Path(d)
    case = d / CASE
    mesh = case / "constant/polyMesh"
    pts, faces = of.read_points(mesh / "points"), of.read_faces(mesh / "faces")
    owner, neigh = of.read_labels(mesh / "owner"), of.read_labels(mesh / "neighbour")
    t = of.latest_time(case)
    p, U = of.read_internal(t / "p", 1), of.read_internal(t / "U", 3)
    axis = np.asarray(problem["geometry"]["axis"], float)
    for name, s in problem["samples"].items():
        if s["kind"] == "plane":
            ids = of.read_zone(mesh / "faceZones", name)
            c, sf = of.face_geometry(pts, [faces[i] for i in ids])
            # the axial spacing is uniform (D_h/2 per cell at every level),
            # so the face value is the mean of its two cells
            col = {"p": 0.5 * (p[owner[ids]] + p[neigh[ids]]),
                   "Ux": 0.5 * (U[owner[ids], 0] + U[neigh[ids], 0])}
        else:
            ids = of.read_patch_faces(mesh / "boundary", s["group"])
            c, sf = of.face_geometry(pts, [faces[i] for i in ids])
            phi = of.read_patch_values(t / "phi", s["group"])
            col = {"flux": phi * np.sign(sf @ axis)}          # along the axis, not outward
        col.update(x=c[:, 0], y=c[:, 1], z=c[:, 2], area=np.linalg.norm(sf, axis=1))
        write_samples(d / "samples" / f"{name}.csv", s["columns"],
                      zip(*(col[k] for k in s["columns"])))
    solve = (d / LOG).read_text(encoding="utf-8", errors="replace")
    m = re.search(r"SIMPLE solution converged in (\d+) iterations", solve)
    times = re.findall(r"^Time = (\d+)$", solve, re.M)
    facts = json.loads((d / "setup.json").read_text(encoding="utf-8"))
    (d / "solver.json").write_text(json.dumps({
        **facts, "converged": m is not None,
        "iterations": int(m.group(1)) if m else int(times[-1]),
        "exec_time": float(re.findall(r"ExecutionTime = ([\d.e+-]+) s", solve)[-1])},
        indent=1), encoding="utf-8", newline="\n")
