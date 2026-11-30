"""The rectangular duct's mesh stage (task 0213, on 0198's stages).

Four mesh kinds, each refined by k = 1, 2, 4 (every density parameter
× k, so k³ the cells): hexmesh's H section, uniform (``h``, the default
since 0.4.0) or graded to the wall (``hg``, a/b 2 only), hexmesh's O-H
section (``oh``), and the Cartesian control (``cartesian``), a uniform
blockMesh grid with no O-H corners (decision 0015 amendment 2).  The
stage writes ``mesh/`` (the gmsh file and its roles, or the control's
``blockMeshDict`` body) and ``mesh.json``, which names the files.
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

from hexmesh import Assembly, PipeSpec, Session, Straight      # noqa: E402
from hexmesh.core.shape import RectShape                       # noqa: E402

_spec = importlib.util.spec_from_file_location("stored", ROOT / "validation/tools/results.py")
stored = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(stored)                # counts()

DH = 0.02                 # hydraulic diameter, every aspect ratio [m]
RATIOS = (1, 2, 4)        # aspect ratio a/b (width / height)
LENGTH = 10 * DH
X_A, X_M, X_B = 3 * DH, 5 * DH, 7 * DH        # Δp planes, profile plane
BASE = dict(n_height=6, n_radial=3, n_layers=(6, 4, 4, 6))    # 3, 2, 2, 3 D_h: D_h/2 each
LEVELS = (1, 2, 4)
MESHES = ("oh", "cartesian", "h", "hg")
MSH = "mesh/duct.msh"
BLOCK = "mesh/blockMeshDict"


def half_sides(ratio: float) -> tuple[float, float]:
    """(a, b): half width and half height for D_h = 4ab/(a + b) = DH."""
    b = DH * (ratio + 1) / (4 * ratio)
    return ratio * b, b


#: the graded H series (task 0084 step 9): a/b 2 only, wall cell at k = 1
#: 0.4 of the uniform one (D_h/12 on both sides), refined by nesting
HG_RATIOS = (2,)
HG_FIRST_CELL = DH / 30


def assembly(ratio: float, k: int = 1, layout: str = "h") -> Assembly:
    """The duct at level *k*: the H section (task 0084; the default since
    0.4.0) with the control's counts per section, uniform (``"h"``) or
    graded to :data:`HG_FIRST_CELL` at k = 1 (``"hg"``), or the O-H
    section (``"oh"``)."""
    a, b = half_sides(ratio)
    if layout in ("h", "hg"):
        nw, nh = control_cells(ratio)
        grading = {"first_cell": HG_FIRST_CELL} if layout == "hg" else {}
        spec = PipeSpec(n_width=nw, n_height=nh).core("fluid", shape=RectShape(a, b, n_width=nw, n_height=nh), layout="h",
                                                   **grading)
    else:
        nh = BASE["n_height"]
        nw = int(round(nh * ratio))           # cells roughly square in the core
        spec = PipeSpec(n_arc=nh).core("fluid", shape=RectShape(a, b, n_width=nw, n_height=nh), n_radial=BASE["n_radial"],
                                      layout="oh")
    asm = Assembly(spec, position=[0, 0, 0], direction=[1, 0, 0], up=[0, 0, 1])
    lengths = (X_A, X_M - X_A, X_B - X_M, LENGTH - X_B)
    for i, (L, n) in enumerate(zip(lengths, BASE["n_layers"])):
        asm.add(Straight(L, n_layers=n), **({"names": ["outlet"]} if i == 3 else {}))
    return asm if k == 1 else asm.refined(k)


def meshes():
    """(label, caption, build) per mesh shown in README.md
    (``docs/gallery/build.py --validation``): the H section's coarse level
    of each aspect ratio, the square at every level, and the O-H square
    it replaced as the default (task 0087)."""
    out = []
    for r in RATIOS:
        nw, nh = control_cells(r)
        out.append((f"h_ar{r}_k1", f"H, a/b = {r}, k = 1: n_width {nw}, n_height {nh}",
                    lambda r=r: assembly(r, 1)))
    nw, nh = control_cells(1)
    out += [(f"h_ar1_k{k}", f"H, a/b = 1, k = {k}: n_arc {nh * k}",
             lambda k=k: assembly(1, k)) for k in LEVELS[1:]]
    nh, nr = BASE["n_height"], BASE["n_radial"]
    out.append(("ar1_k1", f"O-H, a/b = 1, k = 1: n_arc {nh}, n_radial {nr}",
                lambda: assembly(1, 1, layout="oh")))
    return out


def control_cells(ratio: int) -> tuple[int, int]:
    """(ny, nz) across and up at k = 1: square cells, about as many per
    section as the O-H level."""
    per_section = assembly(ratio, 1, layout="oh").cell_count() // sum(BASE["n_layers"])
    nz = max(1, round(math.sqrt(per_section / ratio)))
    return nz * ratio, nz


def block_mesh_dict(ratio: int, k: int) -> str:
    """Four blocks along x, split at the Δp and profile planes."""
    a, b = half_sides(ratio)
    ny, nz = (n * k for n in control_cells(ratio))
    xs = (0.0, X_A, X_M, X_B, LENGTH)
    verts = "\n".join(f"    ({x:.15g} {y:.15g} {z:.15g})" for x in xs
                      for y, z in ((-a, -b), (a, -b), (a, b), (-a, b)))
    blocks, walls = [], []
    for i, n in enumerate(BASE["n_layers"]):
        o, p = 4 * i, 4 * i + 4
        blocks.append(f"    hex ({' '.join(str(o + j) for j in range(4))} "
                      f"{' '.join(str(p + j) for j in range(4))}) ({ny} {nz} {n * k}) "
                      "simpleGrading (1 1 1)")
        walls += [f"            ({o} {o + 1} {p + 1} {p})", f"            ({o + 1} {o + 2} {p + 2} {p + 1})",
                  f"            ({o + 2} {o + 3} {p + 3} {p + 2})", f"            ({o + 3} {o} {p} {p + 3})"]
    nl = "\n"
    return (f"convertToMeters 1;\n\nvertices\n(\n{verts}\n);\n\n"
            f"blocks\n(\n{nl.join(blocks)}\n);\n\nedges ();\n\nboundary\n(\n"
            "    fluid_inlet  { type patch; faces ((0 3 2 1)); }\n"
            "    fluid_outlet { type patch; faces ((16 17 18 19)); }\n"
            f"    fluid_wall\n    {{\n        type wall;\n        faces\n        (\n{nl.join(walls)}\n        );\n    }}\n"
            ");\n")


def level_name(mesh: str, ratio: int, k: int) -> str:
    """The level's name in results.json."""
    return f"{ {'cartesian': 'cart_', 'h': 'h_', 'hg': 'hg_'}.get(mesh, '')}ar{ratio}_k{k}"


def mesh(d: Path, kind: str, ratio: int, k: int) -> dict:
    """Write the level into ``d/mesh/`` and ``d/mesh.json``."""
    d = Path(d)
    (d / "mesh").mkdir(parents=True, exist_ok=True)
    if kind == "cartesian":
        ny, nz = (n * k for n in control_cells(ratio))
        (d / BLOCK).write_text(block_mesh_dict(ratio, k), encoding="utf-8", newline="\n")
        record = {"format": "hexmesh.validation.mesh", "version": 1,
                  "cells": ny * nz * sum(BASE["n_layers"]) * k, "section": [ny, nz],
                  "counts": {}, "files": {"blockMeshDict": BLOCK}}
    else:
        with Session(f"rect-duct-{level_name(kind, ratio, k)}"):
            asm = assembly(ratio, k, layout=kind)
            asm.write_openfoam(str(d / MSH))
            record = {"format": "hexmesh.validation.mesh", "version": 1,
                      "cells": asm.cell_count(),
                      "quality": {"min_scaled_jacobian":
                                  asm.check_quality("scaled_jacobian").worst},
                      "counts": stored.counts(asm),
                      "files": {"gmsh2": MSH, "roles": MSH.replace(".msh", ".roles.json")}}
        roles = json.loads((d / record["files"]["roles"]).read_text(encoding="utf-8"))
        record["groups"] = sorted(roles["groups"])
    (d / "mesh.json").write_text(json.dumps(record, indent=1), encoding="utf-8", newline="\n")
    return record
