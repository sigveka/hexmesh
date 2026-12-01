"""The turbulent bend's mesh stage (task 0213, on 0198's stages).

The network (``problem.json``'s geometry): 7 D of straight pipe, the
bend, 32 D of straight pipe at the same axial cell, then 10 D with the
axial cells growing 4× to the outlet.  The section: n_arc 8, the wall cell
50 viscous units high at the design u_τ, the ring's radial growth at most
task 0049's GROWTH_MAX, an axial cell of D/4.  Four families
(:data:`FAMILIES`): ``refined(k)`` of k = 1, and the wall cell fixed at
50 or 25 viscous units with the rest × k (design answers Q2, Q3).

The precursor, task 0049's periodic pipe on the same section, is meshed
with the bend: ``mesh/precursor.msh`` beside ``mesh/bend.msh``.  A
time-accurate level (``transient_fixed_k<k>``, task 0190) starts from the
level below mapped onto it, so its mesh stage writes that level's two
meshes too (``mesh/source_*.msh``).  ``mesh/meshes.json`` records each
mesh's cells, quality and counts.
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

from hexmesh import Assembly, Bend, PipeSpec, Session, Straight   # noqa: E402


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


stored = _load("stored", "validation/tools/results.py")            # counts() (task 0098)
tpm = _load("turbulent_pipe_mesh", "validation/turbulent_pipe/mesh.py")   # task 0049's section

PROBLEM = json.loads((HERE / "problem.json").read_text(encoding="utf-8"))
_G = PROBLEM["geometry"]
_IN = PROBLEM["boundaries"]["fluid_inlet"]["with"]

# --- the rig (problem.json) -------------------------------------------------------
D = _G["diameter"]
R = D / 2
U_B = _IN["bulk_velocity"]  # w_vol [m/s]
RE = _IN["reynolds"]
NU = U_B * D / RE          # water at 30 °C, as the Reynolds number gives it
R_K = _G["bend_radius_D"] * D   # the bend's curvature radius
UPSTREAM, DOWNSTREAM, TAIL = _G["upstream_D"] * D, _G["downstream_D"] * D, _G["tail_D"] * D
TAIL_GROWTH = _G["tail_growth"]  # the last 10 D's axial cells grow to 4× toward the outlet
PRECURSOR = _G["precursor_length_D"] * D   # the periodic pipe's length (task 0049's)

# --- the mesh at k = 1 ------------------------------------------------------------
N_ARC = 8
WALL_YPLUS = 50            # the wall cell's height in viscous units at the design u_τ
AXIAL = D / 4              # the axial cell in the straights and the bend
TAIL_LAYERS = 20
LEVELS = (1, 2, 3)         # here; k = 4 (3.8 M cells) is for volunteers (task 0169)
#: task 0049's periodic pipe: axial layers at k = 1, and the ring's growth limit
N_LAYERS, GROWTH_MAX = tpm.N_LAYERS, tpm.GROWTH_MAX

#: the level's bend mesh (the one the volunteer tool fingerprints) and the others
MSH = "mesh/bend.msh"
MESHES = "mesh/meshes.json"
#: name in meshes.json → file
FILES = {"bend": MSH, "precursor": "mesh/precursor.msh",
         "source_bend": "mesh/source_bend.msh", "source_precursor": "mesh/source_precursor.msh"}

# --- the families ---------------------------------------------------------------------
REFINED, FIXED, FIXED25 = "refined", "fixed_wall", "fixed_wall_25"
SIMPLEC = "fixed_wall_simplec"
#: family → the fixed wall cell's height in viscous units (None: refined(k) splits it)
FAMILIES = {REFINED: None, FIXED: WALL_YPLUS, FIXED25: 25, SIMPLEC: WALL_YPLUS}
#: family → its level names' prefix
PREFIX = {REFINED: "", FIXED: "fixed_", FIXED25: "fixed25_", SIMPLEC: "simplec_"}
#: the studies in order (design answers Q3, Q5): refined(k), the wall at 50,
#: the wall at 25, the wall at 50 solved with SIMPLEC
STUDIES = (REFINED, FIXED, FIXED25, SIMPLEC)


def level_name(k: int, fam: str | None = None) -> str:
    """``k<k>`` (``refined(k)``), ``fixed_k<k>`` (the wall at 50) or
    ``fixed25_k<k>`` (the wall at 25)."""
    return f"{PREFIX[fam or REFINED]}k{k}"


def design_u_tau() -> float:
    return U_B * math.sqrt(tpm.mckeon(RE) / 8)


def first_cell(yplus: float = WALL_YPLUS) -> float:
    """The wall cell's height: *yplus* viscous units at the design u_τ."""
    return yplus * NU / design_u_tau()


def _ring(first: float) -> int:
    """The smallest n_radial whose growth toward the centre is at most
    task 0049's GROWTH_MAX."""
    for n in range(2, 200):
        try:
            s = PipeSpec(n_arc=N_ARC).core("fluid", radius=R, n_radial=n, first_cell=first)
        except Exception:                          # first cell too large for n cells
            continue
        if 1 / s.to_dict()["core"]["radial_grading"] <= GROWTH_MAX:
            return n
    raise ValueError(f"no ring for a first cell of {first}")


def spec(k: int = 1, yplus: float = WALL_YPLUS) -> PipeSpec:
    """The section of a fixed-wall family at level *k* (design answers Q2,
    Q3): n_arc and the radial cells outside the wall cell × k, the wall
    cell *yplus* viscous units high at every level.  At k = 1 and
    WALL_YPLUS it is the k = 1 section of ``refined(k)`` too."""
    first = first_cell(yplus)
    n = 1 + (_ring(first) - 1) * k
    return PipeSpec(n_arc=N_ARC * k).core("fluid", radius=R, n_radial=n, first_cell=first)


def _network(sp: PipeSpec, k: int) -> Assembly:
    """The bend network on section *sp*, the axial counts × k: along +x,
    the bend turning toward +y in the horizontal plane z = 0 (the
    paper's y = 0 line lies in it)."""
    asm = Assembly(sp, position=[0, 0, 0], direction=[1, 0, 0], up=[0, 0, 1])
    asm.add(Straight(UPSTREAM, n_layers=round(UPSTREAM / AXIAL) * k))
    asm.add(Bend(R_K, 90, n_layers=round(R_K * math.pi / 2 / AXIAL) * k, toward=(0, 1, 0)))
    asm.add(Straight(DOWNSTREAM, n_layers=round(DOWNSTREAM / AXIAL) * k))
    n = TAIL_LAYERS * k                                    # axial_grading: cell to cell
    asm.add(Straight(TAIL, n_layers=n, axial_grading=TAIL_GROWTH ** (1 / (n - 1))))
    return asm


def assembly(k: int = 1, fam: str | None = None) -> Assembly:
    """The bend network at level *k* of family *fam* (:data:`FAMILIES`):
    ``refined(k)`` of k = 1 (the first study, which shrinks the wall cell
    as 1/k), or a fixed-wall family."""
    yplus = FAMILIES[fam or REFINED]
    if yplus is not None:
        return _network(spec(k, yplus), k)
    asm = _network(spec(1), 1)
    return asm if k == 1 else asm.refined(k)


def precursor(k: int = 1, fam: str | None = None) -> Assembly:
    """The periodic pipe on the same section, placed so its inlet is the
    bend network's (task 0049's two layers at k = 1)."""
    yplus = FAMILIES[fam or REFINED]
    m = 1 if yplus is None else k
    asm = Assembly(spec(m, yplus or WALL_YPLUS), position=[0, 0, 0], direction=[1, 0, 0],
                   up=[0, 0, 1])
    asm.add(Straight(PRECURSOR, n_layers=N_LAYERS * m))
    return asm if yplus is not None or k == 1 else asm.refined(k)


def meshes():
    """(label, caption, build) per mesh shown in README.md."""
    return [("bend", "the bend network, k = 1", lambda: assembly(1))]


def _write(asm: Assembly, msh: Path, session: str) -> dict:
    """*asm* meshed into *msh* (with its roles); its record."""
    msh.parent.mkdir(parents=True, exist_ok=True)
    with Session(session):
        cells = asm.cell_count()
        asm.write_openfoam(str(msh))
        q = asm.check_quality("scaled_jacobian")
        sicn = asm.check_quality("minSICN").worst
    return {"cells": cells, "min_sj": q.worst, "min_sicn": sicn, "counts": stored.counts(asm)}


def mesh(d: Path, k: int, fam: str | None, source_k: int | None = None) -> dict:
    """Level *k* of family *fam* into *d*: the bend and its precursor (and
    with *source_k* that level's two, for a mapped start), ``MESHES`` and
    ``mesh.json`` (the bend's)."""
    d = Path(d)
    fam = fam or REFINED
    made = {"bend": _write(assembly(k, fam), d / FILES["bend"], f"bend-{k}"),
            "precursor": _write(precursor(k, fam), d / FILES["precursor"],
                                f"bend-precursor-{k}")}
    if source_k is not None:
        made["source_bend"] = _write(assembly(source_k, fam), d / FILES["source_bend"],
                                     f"bend-{source_k}")
        made["source_precursor"] = _write(precursor(source_k, fam),
                                          d / FILES["source_precursor"],
                                          f"bend-precursor-{source_k}")
    for name, rec in made.items():
        rec.update(msh=FILES[name], k=source_k if name.startswith("source") else k, family=fam,
                   first_cell=(None if FAMILIES[fam] is None          # refined(k): split k ways
                               else first_cell(FAMILIES[fam])))
    (d / MESHES).write_text(json.dumps(made, indent=1), encoding="utf-8", newline="\n")
    b = made["bend"]
    record = {"format": "hexmesh.validation.mesh", "version": 1, "cells": b["cells"],
              "quality": {"min_scaled_jacobian": b["min_sj"], "min_sicn": b["min_sicn"]},
              "counts": b["counts"],
              "files": {"gmsh2": MSH, "roles": MSH.replace(".msh", ".roles.json"),
                        "meshes": MESHES}}
    roles = json.loads((d / record["files"]["roles"]).read_text(encoding="utf-8"))
    record["groups"] = sorted(roles["groups"])
    (d / "mesh.json").write_text(json.dumps(record, indent=1), encoding="utf-8", newline="\n")
    return record
