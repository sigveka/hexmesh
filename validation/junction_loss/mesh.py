"""The tee's mesh stage (task 0213, on 0198's stages).

The network (``problem.json``'s geometry): an equal ``Tee`` (D = 0.1 m),
each branch a ``Straight`` 25 D long from the tee, as in the paper's CFD.
The section: n_arc 8, a wall ring whose radial growth is at most
GROWTH_MAX, the wall cell WALL_YPLUS viscous units high in the total
branch at McKeon's u_τ; 50 axial layers per branch (cells 0.5 D long).
Two families: ``refined(k)`` of k = 1 (task 0162, the wall cell split k
ways), and the fixed-wall family (task 0186: the wall cell FIXED_YPLUS
viscous units high at every level, n_arc and the radial cells outside it
× k), whose levels also mesh the precursor, task 0049's periodic pipe on
the same section.

``mesh/tee.msh`` (and ``mesh/precursor.msh``), ``mesh/meshes.json`` (each
mesh's cells, quality and counts) and ``mesh.json``.
"""
from __future__ import annotations

import importlib.util
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from hexmesh import Assembly, PipeSpec, Session, Straight, Tee   # noqa: E402


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


stored = _load("stored", "validation/tools/results.py")                 # counts() (task 0098)
tpm = _load("turbulent_pipe_mesh", "validation/turbulent_pipe/mesh.py")   # task 0049's precursor
qty = _load("junction_loss_quantities", "validation/junction_loss/quantities.py")   # the physics

# --- physics (problem.json) ----------------------------------------------------
D, R, U_TOTAL, RE, GAMMA = qty.D, qty.R, qty.U_TOTAL, qty.RE, qty.GAMMA
BRANCH = qty.PROBLEM["geometry"]["branch_D"] * D   # each branch's straight, from the tee
PRECURSOR = R             # the periodic pipe's length, task 0049's
nu, mckeon = qty.nu, qty.mckeon

# --- the mesh, at k = 1 ----------------------------------------------------------
N_ARC, N_LAYERS = 8, 50    # 50 layers: 0.5 D long cells along each branch
WALL_YPLUS = 30           # the wall cell's height at k = 1 [viscous units, total branch]
GROWTH_MAX = 1.3          # the radial growth ratio at k = 1
LEVELS = (1, 2, 3)        # refined(k)
DEFAULT_LEVEL = 2

# --- the fixed-wall family (task 0186) ----------------------------------------
#: refined(k) splits the wall cell k ways, so y⁺ falls with k (task 0050).
#: The family keeps it FIXED_YPLUS viscous units high at every level, its
#: centre at y⁺ 25 (0050 Q4 asks ≳ 20; WALL_YPLUS's 30 puts it at 15), as
#: the bend does.  Both in the total branch, at McKeon's u_τ.
REFINED, FIXED = "refined", "fixed_wall"
FIXED_YPLUS = 50

#: the files the stage writes, in the level's directory
FILES = {"tee": "mesh/tee.msh", "precursor": "mesh/precursor.msh"}
MSH = FILES["tee"]
MESHES = "mesh/meshes.json"


def first_cell(re: float = RE, yplus: float = WALL_YPLUS) -> float:
    u_tau = U_TOTAL * math.sqrt(mckeon(re) / 8)
    return yplus * nu(re) / u_tau


def wall_ring(first: float) -> int:
    """The smallest n_radial whose growth toward the centre is at most GROWTH_MAX."""
    for n in range(2, 100):
        try:
            spec = PipeSpec(n_arc=N_ARC).core("fluid", radius=R, n_radial=n, first_cell=first)
        except Exception:                          # first cell too large for n cells
            continue
        if 1 / spec.to_dict()["core"]["radial_grading"] <= GROWTH_MAX:
            return n
    raise ValueError(f"no ring for a first cell of {first}")


def fixed_spec(k: int = 1, re: float = RE) -> PipeSpec:
    """The section of the fixed-wall family at level *k* (task 0186, the
    bend's rule from task 0050): n_arc and the radial cells outside the
    wall cell × k, the wall cell FIXED_YPLUS viscous units high."""
    first = first_cell(re, FIXED_YPLUS)
    n = 1 + (wall_ring(first) - 1) * k
    return PipeSpec(n_arc=N_ARC * k).core("fluid", radius=R, n_radial=n, first_cell=first)


def _network(spec: PipeSpec, k: int) -> Assembly:
    """The tee network on section *spec*, the axial counts × k."""
    asm = Assembly(spec, position=[0, 0, 0], direction=[1, 0, 0], up=[0, 0, 1])
    asm.add(Straight(BRANCH, n_layers=N_LAYERS * k))
    main, branch = asm.add(Tee(branch_length=2 * R, branch_radius=R))
    asm.add(main, Straight(BRANCH, n_layers=N_LAYERS * k), names=["b"])
    asm.add(branch, Straight(BRANCH, n_layers=N_LAYERS * k), names=["c"])
    return asm


def assembly(k: int = 1, re: float = RE, family: str = REFINED) -> Assembly:
    """The tee at level *k*: ``refined(k)`` of k = 1 (task 0162, the wall
    cell split k ways), or the fixed-wall family (task 0186)."""
    if family == FIXED:
        return _network(fixed_spec(k, re), k)
    first = first_cell(re)
    spec = PipeSpec(n_arc=N_ARC).core("fluid", radius=R, n_radial=wall_ring(first), first_cell=first)
    asm = _network(spec, 1)
    return asm if k == 1 else asm.refined(k)


def precursor(k: int = 1, re: float = RE) -> Assembly:
    """The periodic pipe on the fixed-wall section at level *k*, for the
    wall function's check (task 0049's two layers at k = 1)."""
    asm = Assembly(fixed_spec(k, re), position=[0, 0, 0], direction=[1, 0, 0], up=[0, 0, 1])
    asm.add(Straight(PRECURSOR, n_layers=tpm.N_LAYERS * k))
    return asm


def meshes():
    """(label, caption, build) per mesh shown in README.md."""
    return [("tee", f"the 90° tee, k = {DEFAULT_LEVEL}", lambda: assembly(DEFAULT_LEVEL))]


def point_name(config: str, q: float, k: int, re: float = RE, model: str = "sst",
               transient: bool = False, wall: str | None = None,
               family: str = REFINED, accurate: bool = False) -> str:
    """``div_a_q0.6_k2`` and its variants; ``fixed_…`` in the fixed-wall
    family and ``transient_fixed_…`` time-accurate with the convergence
    stop (task 0186), so 0162's levels keep their names."""
    tail = "" if re == RE else f"_re{re:.0e}".replace("+0", "").replace("+", "")
    own = "nutk" if transient else "spalding"
    return (("transient_" if accurate else "") + ("fixed_" if family == FIXED else "")
            + f"{config}_q{q:.1f}_k{k}{tail}" + ("" if model == "sst" else f"_{model}")
            + ("_transient" if transient else "")
            + ("" if wall in (None, own) else f"_{wall}"))


def _write(asm: Assembly, msh: Path, session: str, **kw) -> dict:
    """*asm* meshed into *msh* (with its roles); its record."""
    msh.parent.mkdir(parents=True, exist_ok=True)
    with Session(session):
        cells = asm.cell_count()
        asm.write_openfoam(str(msh), **kw)
        sj = asm.check_quality("scaled_jacobian").worst
    return {"cells": cells, "worst_sj": sj, "counts": stored.counts(asm)}


def mesh(d: Path, args: dict) -> dict:
    """The tee of level *args* into *d* (each fitting's wall its own patch),
    and on a fixed-wall level its precursor; ``MESHES`` and ``mesh.json``
    (the tee's)."""
    d = Path(d)
    k, re, fam = args["k"], args["re"], args["family"]
    made = {"tee": _write(assembly(k, re, fam), d / FILES["tee"],
                          f"junction-loss-{args['config']}-{args['q']}-{k}",
                          walls_by_fitting=True)}
    if fam == FIXED:
        made["precursor"] = _write(precursor(k, re), d / FILES["precursor"],
                                   f"junction-loss-precursor-{k}")
    for name, rec in made.items():
        rec.update(msh=FILES[name], k=k, family=fam,
                   first_cell=first_cell(re, FIXED_YPLUS) if fam == FIXED else None)
    (d / MESHES).write_text(json.dumps(made, indent=1), encoding="utf-8", newline="\n")
    t = made["tee"]
    record = {"format": "hexmesh.validation.mesh", "version": 1, "cells": t["cells"],
              "quality": {"min_scaled_jacobian": t["worst_sj"]}, "counts": t["counts"],
              "files": {"gmsh2": MSH, "roles": MSH.replace(".msh", ".roles.json"),
                        "meshes": MESHES}}
    roles = json.loads((d / record["files"]["roles"]).read_text(encoding="utf-8"))
    record["groups"] = sorted(roles["groups"])
    (d / "mesh.json").write_text(json.dumps(record, indent=1), encoding="utf-8", newline="\n")
    return record
