#        _.-------._
#    .-''     |     ''-.
#  .'  \      |      /  '.     _                                         _
# /     +-----+-----+     \   | |__   ___  __  __  _ __ ___   ___  ___  | |__
# |     |     |     |     |   | '_ \ / _ \ \ \/ / | '_ ` _ \ / _ \/ __| | '_ \
# |-----+-----+-----+-----|   | | | |  __/  >  <  | | | | | |  __/\__ \ | | | |
# |     |     |     |     |   |_| |_|\___| /_/\_\ |_| |_| |_|\___||___/ |_| |_|
# \     +-----+-----+     /
#  '.  /      |      \  .'    structured all-hex meshes for pipe networks
#    '-..     |     ..-'
#        '---------'
#
"""
Example gallery: meshes every example, renders it, measures it, and writes
the gallery's pages.  Not part of the test suite.

    python3 docs/gallery/build.py                   # every example, one at a time
    python3 docs/gallery/build.py --jobs 4          # four examples at once
    python3 docs/gallery/build.py --only tee wye    # re-run some, keep the rest
    python3 docs/gallery/build.py --markdown-only   # rewrite the pages and the README's blocks
    python3 docs/gallery/build.py --hero            # render img/hero.png only
    python3 docs/gallery/build.py --validation      # validation meshes, all cases
    python3 docs/gallery/build.py --validation poiseuille

**The pages** (decision 0050, task 0142): ``docs/GALLERY.md``, the landing
page; ``docs/gallery/FEATURES.md``, the feature examples by family
(``hexmesh.examples.FAMILIES``: title, introduction, fittings, validation
tags), each family with its API sections and the validation cases whose
tags it collects (status and last run, from ``results.json``);
``docs/gallery/APPLICATIONS.md``, each application with the fittings it
uses, linked to their family; ``docs/gallery/VALIDATION.md``, the cases
and the coverage matrix.  Every example is one block
(:func:`example_md`), so a later stage can write it into
``docs/features/<family>.md``.

The prose comes from the examples' docstrings, ``FAMILIES``' introductions
and the ``applications`` package's docstring, so edit it there.  Validation cases come from
``validation/<case>/`` (README.md, RESULTS.md with a ``**Status:**`` line,
optional ``figure.png``, and ``case.json`` checked against
``validation/case.schema.json``: a missing or invalid one stops the build)
and planned ones from ``docs/tasks/*validation*`` (their ``Category`` and
``Features`` lines).  The validation section groups cases by category and
ends with a coverage matrix, hexmesh features × cases (task 0073).

**Validation meshes.**  A case whose ``run.py`` defines ``meshes()``,
returning ``(label, caption, build)`` per mesh, gets
``validation/<case>/img/<label>_section.png`` for each mesh (and
``<label>.png``, an overview, for the first) and a "Mesh" section in its
README.md, between ``<!-- mesh:start -->`` and ``<!-- mesh:end -->``
markers (inserted after the "## Case" section the first time).

Needs ``vtk`` for rendering.  Each example runs in its own process (one
GMSH session each).  Follow the shared-machine rules in CLAUDE.md before a
full run; build times measured with ``--jobs`` > 1, or while other runs
are active, are contended.

Writes ``docs/gallery/img/<name>.png`` (overview), ``<name>_section.png``
(inlet cross-section), ``docs/gallery/metrics.json`` and the pages.
A full run also renders ``img/hero.png``, the README's cut-away of
``insulated_network``.

**Cut-aways.**  An example that defines ``gallery_cutaway()`` also gets
``img/<name>_cutaway.png``: its mesh with whole cells removed, to show
the blocks inside.  The function returns a dict: ``keep`` (cell centres,
an (n, 3) array → a boolean mask of the cells drawn), ``direction`` (from
the focus towards the camera), ``up``, and optionally ``focus`` and
``colours`` (``wall``, ``cut``, ``ends``: each a (face, edge) pair of hex
strings; :data:`CUTAWAY` otherwise).  Faces are drawn by what they are:
the wall, the open ends, and every other exposed face as cut.

**More sections.**  An example that defines ``gallery_sections(asm)``,
returning ``{label: interface}``, also gets
``img/<name>_section_<label>.png`` for each, shown in a row under its
pictures (task 0254: the faces either side of a ``Switch``).

**README.md** (task 0078): every run, ``--markdown-only`` included,
rewrites two marked blocks, ``readme:metrics`` (``insulated_tee``'s
numbers from ``metrics.json``) and ``readme:validation`` (one row per
``case.json``, its ``headline`` as the result, and the planned tasks in
one row), and nothing else.  ``readme:features`` is hand-written.
"""

from __future__ import annotations

import argparse
import datetime
import importlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unicodedata
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
IMG = HERE / "img"
METRICS = HERE / "metrics.json"
GALLERY = ROOT / "docs" / "GALLERY.md"           # the landing page
#: the three generated pages beside this script (decision 0050, task 0142)
FEATURES = HERE / "FEATURES.md"
APPLICATIONS = HERE / "APPLICATIONS.md"
VALIDATION = HERE / "VALIDATION.md"
#: a case's files as link texts: what each is, not its name (task 0249)
CASE_LINK = {"README.md": "the case", "RESULTS.md": "its results",
             "case.json": "its data (`case.json`)"}
API = ROOT / "API.md"

sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))
import section_figure  # noqa: E402  (beside this file; the guide's annotated section)

from validation.tools import themes  # noqa: E402  (light and dark pictures, task 0240)

_spec = importlib.util.spec_from_file_location("cases", ROOT / "validation/tools/cases.py")
where = importlib.util.module_from_spec(_spec)       # where each case lives (task 0182)
_spec.loader.exec_module(where)

# Open ends and section faces are coloured by material, in the order the
# assembly lists its materials; walls are neutral.
PALETTE = ["#3b7dd8", "#d9822b", "#5aa469", "#a361c7", "#c9b037"]
COLOUR_NAMES = ["blue", "orange", "green", "purple", "yellow"]
WALL = "#d5d9df"
EDGE = "#55606e"
# An example may set GALLERY_COLOURS = {material: ("#rrggbb", "name")} when
# its colours mean something (hot red, cold blue); the others use PALETTE.
# Cut-away images: (face, edge) per kind of face.
CUTAWAY = {"wall": ("#b3202a", "#5a0d12"), "cut": ("#f2b8a2", "#8c3b2e"),
           "ends": ("#2a6f97", "#123a52")}
# VTK's hexahedron faces, outward for gmsh's (= VTK's) node order.
HEX_FACES = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


# --------------------------------------------------------------------------
# Rendering helpers, shared by every image
# --------------------------------------------------------------------------

def rgb(h: str) -> tuple[float, float, float]:
    """``"#rrggbb"`` as VTK's 0–1 floats."""
    return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))


def material_colour(material: str, materials: list[str], colours: dict | None = None) -> str:
    """*material*'s face colour: the example's ``GALLERY_COLOURS``, else
    :data:`PALETTE` in the order the assembly lists its materials."""
    if colours and material in colours:
        return colours[material][0]
    return PALETTE[materials.index(material) % len(PALETTE)]


def darker(h: str, f: float = 0.45) -> str:
    """*h* darkened to *f* of its brightness (cut-away edges)."""
    r, g, b = (int(h[i:i + 2], 16) for i in (1, 3, 5))
    return "#{:02x}{:02x}{:02x}".format(*(int(f * c) for c in (r, g, b)))


def vtk_points(xyz):
    """A ``vtkPoints`` of the mesh's nodes, in their order."""
    import vtk
    points = vtk.vtkPoints()
    for p in xyz:
        points.InsertNextPoint(*p)
    return points


def poly_actor(points, polys, face: str, edge: str, width: float):
    """An actor drawing *polys* (node-index lists into *points*) with face
    colour *face*, edges *edge* of line *width*; returns it (its property
    is the caller's to adjust further)."""
    import vtk
    cells = vtk.vtkCellArray()
    for poly in polys:
        cells.InsertNextCell(len(poly), poly)
    data = vtk.vtkPolyData()
    data.SetPoints(points)
    data.SetPolys(cells)
    mapper = vtk.vtkPolyDataMapper()
    mapper.SetInputData(data)
    actor = vtk.vtkActor()
    actor.SetMapper(mapper)
    prop = actor.GetProperty()
    prop.SetColor(*rgb(face))
    prop.EdgeVisibilityOn()
    prop.SetEdgeColor(*rgb(edge))
    prop.SetLineWidth(width)
    return actor


def snapshot(ren, path: Path, size) -> None:
    """Render *ren* off screen at *size* (8× multisampling) to a PNG."""
    import vtk
    win = vtk.vtkRenderWindow()
    win.SetOffScreenRendering(1)
    win.SetMultiSamples(8)
    win.AddRenderer(ren)
    win.SetSize(*size)
    win.Render()
    grab = vtk.vtkWindowToImageFilter()
    grab.SetInput(win)
    grab.Update()
    writer = vtk.vtkPNGWriter()
    writer.SetFileName(str(path))
    writer.SetInputConnection(grab.GetOutputPort())
    writer.Write()


def content_box(im, pad: float) -> tuple[int, int, int, int] | None:
    """*im*'s non-white content plus a margin of *pad* × its larger side."""
    from PIL import Image, ImageChops
    box = ImageChops.difference(im, Image.new("RGB", im.size, "white")).getbbox()
    if not box:
        return None
    m = int(pad * max(box[2] - box[0], box[3] - box[1]))
    return (max(box[0] - m, 0), max(box[1] - m, 0),
            min(box[2] + m, im.width), min(box[3] + m, im.height))


def crop_scaled(im, box, width: int):
    """*im* cropped to *box* (if any) and scaled to *width*."""
    from PIL import Image
    if box:
        im = im.crop(box)
        im = im.resize((width, max(1, round(im.height * width / im.width))), Image.LANCZOS)
    return im


def crop_to_content(path: Path, width: int, pad: float) -> None:
    """Crop the PNG at *path* to its non-white content plus a margin of
    *pad* × its larger side, then scale it to *width*, in place."""
    from PIL import Image
    im = Image.open(path).convert("RGB")
    crop_scaled(im, content_box(im, pad), width).save(path)


# --------------------------------------------------------------------------
# Worker: one example, in its own process
# --------------------------------------------------------------------------

def measure(asm) -> dict:
    """Mesh statistics of the meshed assembly (GMSH model still open)."""
    import gmsh

    sicn = asm.check_quality()
    sj = asm.check_quality("scaled_jacobian", by="fitting")
    aspect = asm.check_quality("aspect_ratio")
    worst = min(sj.regions, key=lambda r: r.min_quality)
    n = sum(r.n_elements for r in sicn.regions)
    roles = asm.group_roles()
    return {
        "fittings": len(asm.edges),
        "fitting_types": dict(Counter(type(e.fitting).__name__ for e in asm.edges)),
        "volumes": len(gmsh.model.getEntities(3)),
        "materials": list(asm.volumes),
        "min_sicn": sicn.min_quality,
        "mean_sicn": sum(r.mean_quality * r.n_elements for r in sicn.regions) / n,
        "min_sj": worst.min_quality,
        "min_sj_fitting": worst.name,
        "max_aspect": max(r.max_quality for r in aspect.regions),
        "groups": {role: sorted(g for g, r in roles.items() if r == role)
                   for role in ("open_end", "wall", "interface", "volume")},
    }


def material_of(group: str, materials: list[str]) -> str | None:
    """The material a ``<material>_<rest>`` group belongs to."""
    hits = [m for m in materials if group.startswith(m + "_")]
    return max(hits, key=len) if hits else None


def faces(asm) -> tuple[dict, dict]:
    """Boundary polygons for the overview, and the inlet section's."""
    import gmsh
    import numpy as np

    tags, xyz, _ = gmsh.model.mesh.getNodes()
    xyz = xyz.reshape(-1, 3)
    index = {int(t): i for i, t in enumerate(tags)}

    def polys(surfaces):
        out = []
        for s in surfaces:
            types, _, nodes = gmsh.model.mesh.getElements(2, s)
            for t, conn in zip(types, nodes):
                k = gmsh.model.mesh.getElementProperties(t)[3]
                for e in np.asarray(conn).reshape(-1, k):
                    out.append([index[int(v)] for v in e])
        return out

    materials = list(asm.volumes)
    roles = asm.group_roles()
    overview: dict[str, list] = {}
    for dim, tag in gmsh.model.getPhysicalGroups(2):
        name = gmsh.model.getPhysicalName(dim, tag)
        role = roles.get(name)
        if role not in ("wall", "open_end"):
            continue
        key = "wall" if role == "wall" else material_of(name, materials)
        overview.setdefault(key, []).extend(
            polys(gmsh.model.getEntitiesForPhysicalGroup(dim, tag)))
    return ({"xyz": xyz, "polys": overview, "materials": materials},
            section_scene(asm, asm.inlet, xyz, polys))


def section_scene(asm, interface, xyz=None, polys=None) -> dict:
    """The section scene of *interface* (meshed): its layers' polygons,
    seen along its normal."""
    import numpy as np
    if xyz is None or polys is None:
        import gmsh
        tags, nodes_xyz, _ = gmsh.model.mesh.getNodes()
        xyz = nodes_xyz.reshape(-1, 3)
        index = {int(t): i for i, t in enumerate(tags)}

        def surface_polys(surfaces):
            out = []
            for s in surfaces:
                types, _, nodes = gmsh.model.mesh.getElements(2, s)
                for t, conn in zip(types, nodes):
                    k = gmsh.model.mesh.getElementProperties(t)[3]
                    for e in np.asarray(conn).reshape(-1, k):
                        out.append([index[int(v)] for v in e])
            return out
        polys = surface_polys
    frame = interface.frame
    return {"xyz": xyz, "polys": {name: polys(cs.surfaces) for name, cs in interface.face.layers},
            "materials": list(asm.volumes),
            "normal": np.asarray(frame.normal), "up": np.asarray(frame.up),
            "position": np.asarray(frame.position)}


def render(scene: dict, path: Path, size, view: str, fit: bool = False) -> None:
    """Render polygons with VTK, off screen, to a PNG.

    With *fit*, the image is rendered at twice the size and cropped to the
    mesh (plus a margin), then scaled to *size*'s width, so long, thin
    meshes fill the frame instead of a mostly empty one."""
    ren = scene_renderer(scene, view)
    snapshot(ren, path, (2 * size[0], 2 * size[1]) if fit else size)
    if fit:
        crop_to_content(path, size[0], 0.04)


def scene_renderer(scene: dict, view: str):
    """A VTK renderer of *scene*'s polygons, its camera set for *view*
    (also docs/gallery/guide_figures.py's labelled render)."""
    import numpy as np
    import vtk

    ren = vtk.vtkRenderer()
    ren.SetBackground(1, 1, 1)
    xyz = scene["xyz"]
    points = vtk_points(xyz)
    used = []
    for key, polys in scene["polys"].items():
        if not polys:
            continue
        for poly in polys:
            used.extend(poly)
        colour = WALL if key == "wall" or key is None else \
            material_colour(key, scene["materials"], scene.get("colours"))
        actor = poly_actor(points, polys, colour, EDGE, 0.6 if view == "overview" else 1.0)
        if view == "section":
            actor.GetProperty().LightingOff()
        ren.AddActor(actor)

    pts = xyz[sorted(set(used))]
    centre = pts.mean(axis=0)
    cam = ren.GetActiveCamera()
    if view == "overview":
        # Look mostly along the network's thinnest direction, tilted so
        # out-of-plane fittings read as 3-D; keep z up where possible.
        _, vecs = np.linalg.eigh(np.cov((pts - centre).T))
        small, mid, large = vecs[:, 0], vecs[:, 1], vecs[:, 2]
        if small[2] < 0:
            small = -small
        d = 0.8 * small + 0.45 * mid + 0.4 * large
        d /= np.linalg.norm(d)
        up = np.array([0, 0, 1.0]) if abs(d[2]) < 0.9 else np.array([0, 1.0, 0])
        cam.SetPosition(*(centre + d))
    else:
        cam.ParallelProjectionOn()
        up = scene["up"]
        cam.SetPosition(*(centre - scene["normal"]))
    cam.SetFocalPoint(*centre)
    cam.SetViewUp(*up)
    ren.ResetCamera()
    cam.Zoom(1.15 if view == "overview" else 1.05)
    return ren


def cutaway_scene(asm, spec: dict, colours: dict | None = None) -> dict:
    """Faces of the cells *spec*'s ``keep`` draws, sorted into wall, open
    ends and cut (every other face exposed by the cut).

    With ``spec["by_material"]`` every face takes its cell's material
    colour instead (*colours*: the example's ``GALLERY_COLOURS``), so the
    layers of a section read apart."""
    import gmsh
    import numpy as np

    tags, xyz, _ = gmsh.model.mesh.getNodes()
    xyz = xyz.reshape(-1, 3)
    index = {int(t): i for i, t in enumerate(tags)}
    roles = asm.group_roles()
    hexes, mats, kind = [], [], {}
    materials = list(asm.volumes)
    for dim, tag in gmsh.model.getPhysicalGroups():
        role = roles.get(gmsh.model.getPhysicalName(dim, tag))
        if dim not in (2, 3) or (dim == 2 and role not in ("wall", "open_end")):
            continue
        for e in gmsh.model.getEntitiesForPhysicalGroup(dim, tag):
            for typ, conn in zip(*gmsh.model.mesh.getElements(dim, e)[::2]):
                if dim == 3 and typ == 5:                   # 8-node hexahedron
                    hexes.append(np.asarray(conn, np.int64).reshape(-1, 8))
                    mats += [gmsh.model.getPhysicalName(dim, tag)] * len(hexes[-1])
                elif dim == 2 and typ == 3:                 # 4-node quadrangle
                    for q in np.asarray(conn, np.int64).reshape(-1, 4):
                        kind[frozenset(index[int(v)] for v in q)] = \
                            "wall" if role == "wall" else "ends"
    hexes = np.vectorize(index.get)(np.vstack(hexes))
    kept = np.asarray(spec["keep"](xyz[hexes].mean(axis=1)), bool)
    keep, mats = hexes[kept], [m for m, k in zip(mats, kept) if k]
    by_material = spec.get("by_material", False)
    seen: dict = {}
    for h, mat in zip(keep, mats):
        for f in HEX_FACES:
            q = tuple(int(h[i]) for i in f)
            k = frozenset(q)
            seen[k] = None if k in seen else (q, mat)
    polys: dict[str, list] = {"wall": [], "ends": [], "cut": []}
    palette = dict(CUTAWAY, **spec.get("colours", {}))
    for k, v in seen.items():
        if v is None:
            continue
        q, mat = v
        key = f"material:{mat}" if by_material else kind.get(k, "cut")
        if key not in palette:
            face = material_colour(mat, materials, colours)
            palette[key] = (face, darker(face))
        polys.setdefault(key, []).append(q)
    pts = xyz[np.unique(keep)]
    return {"xyz": xyz, "polys": polys, "colours": palette,
            "direction": np.asarray(spec["direction"], float), "up": spec["up"],
            "focus": np.asarray(spec.get("focus", pts.mean(axis=0)), float)}


def render_cutaway(scene: dict, path: Path, width: int = 1000) -> None:
    """Render :func:`cutaway_scene`'s faces, lit, cropped to the mesh."""
    import numpy as np
    import vtk

    points = vtk_points(scene["xyz"])
    ren = vtk.vtkRenderer()
    ren.SetBackground(1, 1, 1)
    for key, polys in scene["polys"].items():
        if not polys:
            continue
        actor = poly_actor(points, polys, *scene["colours"][key], 0.7)
        actor.GetProperty().SetSpecular(0.25)
        actor.GetProperty().SetSpecularPower(20)
        ren.AddActor(actor)
    cam = ren.GetActiveCamera()
    d = scene["direction"] / np.linalg.norm(scene["direction"])
    cam.SetPosition(*(scene["focus"] + d))
    cam.SetFocalPoint(*scene["focus"])
    cam.SetViewUp(*scene["up"])
    ren.ResetCamera()
    snapshot(ren, path, (2 * width, 2 * width))
    crop_to_content(path, width, 0.03)


def worker(qualname: str, out: Path) -> None:
    module = importlib.import_module(f"hexmesh.examples.{qualname}")
    name = qualname.split(".")[-1]
    captured: dict = {}
    spent = [0.0]

    def inspect(asm):
        t = time.perf_counter()
        captured["metrics"] = measure(asm)
        captured["overview"], captured["section"] = faces(asm)
        for scene in (captured["overview"], captured["section"]):
            scene["colours"] = getattr(module, "GALLERY_COLOURS", None)
        if qualname == section_figure.EXAMPLE:       # the guide's annotated section
            captured["annotated"] = dict(captured["section"],
                                         square=section_figure.square_cells(asm, captured["section"]))
        if hasattr(module, "gallery_sections"):
            captured["sections"] = {label: section_scene(asm, iface)
                                    for label, iface in module.gallery_sections(asm).items()}
            for scene in captured["sections"].values():
                scene["colours"] = getattr(module, "GALLERY_COLOURS", None)
        if hasattr(module, "gallery_cutaway"):
            captured["cutaway"] = cutaway_scene(asm, module.gallery_cutaway(),
                                                getattr(module, "GALLERY_COLOURS", None))
        spent[0] = time.perf_counter() - t

    with tempfile.TemporaryDirectory() as tmp:
        t = time.perf_counter()
        result = module.main(os.path.join(tmp, f"{name}.msh"), inspect=inspect)
        build = time.perf_counter() - t - spent[0]

    IMG.mkdir(parents=True, exist_ok=True)
    render(captured["overview"], IMG / f"{name}.png", (1000, 560), "overview")
    render(captured["section"], IMG / f"{name}_section.png", (420, 420), "section")
    if "annotated" in captured:
        section_figure.draw(captured["annotated"])
        section_figure.draw_densities()          # Concepts' two densities (task 0225)
    m = captured["metrics"]
    for label, scene in captured.get("sections", {}).items():
        render(scene, IMG / f"{name}_section_{label}.png", (420, 420), "section")
    if "sections" in captured:
        m["sections"] = list(captured["sections"])
    if "cutaway" in captured:
        render_cutaway(captured["cutaway"], IMG / f"{name}_cutaway.png")
        m["cutaway"] = True
    m.update(predicted=result.predicted, meshed=result.meshed,
             build_s=round(build, 2))
    out.write_text(json.dumps(m, indent=1), encoding="utf-8", newline="\n")


HERO = "sections.insulated_network"


HERO_SIZE = (1000, 560)


def hero_mesh():
    """:data:`HERO` meshed: its node coordinates, its materials in the
    assembly's order, and each material's hexes with the quarter towards
    the viewer (y < 0, z > 0) cut away, whole cells."""
    import gmsh
    import numpy as np
    from hexmesh import Session

    module = importlib.import_module(f"hexmesh.examples.{HERO}")
    with Session("hero"):
        asm = module.build()
        asm.mesh()
        materials = list(asm.volumes)
        roles = asm.group_roles()
        tags, xyz, _ = gmsh.model.mesh.getNodes()
        xyz = xyz.reshape(-1, 3)
        index = {int(t): i for i, t in enumerate(tags)}
        cells: dict[str, np.ndarray] = {}
        for dim, tag in gmsh.model.getPhysicalGroups(3):
            name = gmsh.model.getPhysicalName(dim, tag)
            if roles.get(name) != "volume" or name not in materials:
                continue
            hexes = []
            for v in gmsh.model.getEntitiesForPhysicalGroup(dim, tag):
                types, _, nodes = gmsh.model.mesh.getElements(3, v)
                for typ, conn in zip(types, nodes):
                    if typ == 5:                              # 8-node hexahedron
                        hexes.append(np.asarray(conn, dtype=np.int64).reshape(-1, 8))
            cells[name] = np.vectorize(index.get)(np.vstack(hexes))
    for name, conn in cells.items():
        c = xyz[conn].mean(axis=1)
        cells[name] = conn[~((c[:, 1] < 0) & (c[:, 2] > 0))]   # the quarter cut away
    return xyz, materials, cells


def hero_scene(xyz, materials: list[str], cells: dict):
    """A renderer with one actor per material, coloured as in the section
    images, under :data:`HERO`'s camera; returns it and each material's
    grid and actor (the animation colours them by temperature)."""
    import numpy as np
    import vtk

    points = vtk_points(xyz)
    ren = vtk.vtkRenderer()
    ren.SetBackground(1, 1, 1)
    parts = {}
    for name, conn in cells.items():
        grid = vtk.vtkUnstructuredGrid()
        grid.SetPoints(points)
        for h in conn:                    # gmsh's hex node order is VTK's
            grid.InsertNextCell(vtk.VTK_HEXAHEDRON, 8, [int(i) for i in h])
        surface = vtk.vtkDataSetSurfaceFilter()
        surface.SetInputData(grid)
        mapper = vtk.vtkDataSetMapper()
        mapper.SetInputConnection(surface.GetOutputPort())
        mapper.ScalarVisibilityOff()
        actor = vtk.vtkActor()
        actor.SetMapper(mapper)
        prop = actor.GetProperty()
        prop.SetColor(*rgb(PALETTE[materials.index(name) % len(PALETTE)]))
        prop.EdgeVisibilityOn()
        prop.SetEdgeColor(*rgb(EDGE))
        prop.SetLineWidth(0.5)
        ren.AddActor(actor)
        parts[name] = (grid, actor)

    pts = xyz[np.unique(np.vstack(list(cells.values())))]
    centre = pts.mean(axis=0)
    cam = ren.GetActiveCamera()
    d = np.array([-0.35, -1.0, 0.75])
    cam.SetPosition(*(centre + d / np.linalg.norm(d)))
    cam.SetFocalPoint(*centre)
    cam.SetViewUp(0, 0, 1)
    ren.ResetCamera()
    cam.Zoom(1.2)
    return ren, parts


# Light and dark versions of the hero (task 0193): the dark one on GitHub's
# dark background, with light ink for the overlays.
HERO_THEMES = {"light": {"bg": "#ffffff", "ink": (40, 44, 52), "suffix": ""},
               "dark": {"bg": "#0d1117", "ink": (230, 237, 243), "suffix": "-dark"}}
HERO_MATERIAL_LABEL = {"fluid": "fluid", "steel": "steel wall",
                       "insulation": "insulation"}


def hero_window(ren):
    """An off-screen window at twice :data:`HERO_SIZE` and a function that
    renders *ren* on a theme's background and returns the image."""
    import vtk
    import vtk.util.numpy_support                                   # noqa: F401
    from PIL import Image
    win = vtk.vtkRenderWindow()
    win.SetOffScreenRendering(1)
    win.SetMultiSamples(8)
    win.AddRenderer(ren)
    win.SetSize(2 * HERO_SIZE[0], 2 * HERO_SIZE[1])

    def grab(theme: str = "light"):
        ren.SetBackground(*rgb(HERO_THEMES[theme]["bg"]))
        win.Render()
        g = vtk.vtkWindowToImageFilter()
        g.SetInput(win)
        g.ReadFrontBufferOff()
        g.Update()
        img = g.GetOutput()
        w, h, _ = img.GetDimensions()
        a = vtk.util.numpy_support.vtk_to_numpy(img.GetPointData().GetScalars())
        return Image.fromarray(a.reshape(h, w, -1)[::-1, :, :3].copy())
    return grab


def hero_materials(materials: list[str], cells: dict) -> dict[str, str]:
    """Each drawn material's colour, as in the section images."""
    return {name: PALETTE[materials.index(name) % len(PALETTE)] for name in cells}


def hero_opening(grab, colours: dict, box=None):
    """The opening frame in each theme, material colours with a legend,
    and the crop box (from the light render) every frame shares."""
    first = grab("light")
    box = box or content_box(first, 0.03)
    return {theme: hero_legend(crop_scaled(first if theme == "light" else grab(theme),
                                           box, HERO_SIZE[0]), colours, theme)
            for theme in HERO_THEMES}, box


def hero_worker(out_dir: Path) -> None:
    """``img/hero.png`` and ``img/hero-dark.png``: :data:`HERO` with the
    quarter towards the viewer (y < 0, z > 0) cut away, whole cells, so the
    O-H core, the steel and the insulation show through the header, the tee
    and the wye; faces coloured by material as in the section images, with
    a legend (task 0078).  The animation opens on the same frame (0193)."""
    xyz, materials, cells = hero_mesh()
    ren, _ = hero_scene(xyz, materials, cells)
    frames, _ = hero_opening(hero_window(ren), hero_materials(materials, cells))
    for theme, im in frames.items():
        im.save(out_dir / f"hero{HERO_THEMES[theme]['suffix']}.png")


# The animated hero (task 0192): docs/gallery/hero_run.py's case, rendered
# under hero.png's camera.  Frames: every other write of the front, every
# write of the soak (hero_run.PHASES).
HERO_CMAP = "plasma"                  # perceptually uniform, sequential
HERO_FRONT_EVERY = 2
HERO_FIELD_EDGE = "#1c1530"           # cell edges over the field, faint after downscaling


def hero_times(case: Path) -> list[tuple[float, str]]:
    """The case's written times to animate, (seconds, directory name)."""
    sys.path.insert(0, str(HERE))
    import hero_run
    times = sorted((float(d.name), d.name) for d in case.iterdir()
                   if re.fullmatch(r"[\d.]+", d.name) and (d / "fluid").is_dir())
    front_end = hero_run.PHASES[0][0]
    front = [t for t in times if t[0] <= front_end]
    return front[::HERO_FRONT_EVERY] + [t for t in times if t[0] > front_end]


def hero_anim_worker(case: Path, out: Path) -> None:
    """Render the frames of the animated hero into *out*, in each theme
    (``-dark`` for the dark one): ``open.png`` (``hero.png``) and
    ``field_NNN.png`` (temperature, no overlay yet), all cropped to the
    same box at :data:`HERO_SIZE`, plus ``frames.json``."""
    import numpy as np
    import vtk
    from matplotlib import colormaps
    from scipy.spatial import cKDTree
    from hexmesh.study import openfoam as of
    sys.path.insert(0, str(HERE))
    import hero_run

    xyz, materials, cells = hero_mesh()
    ren, parts = hero_scene(xyz, materials, cells)
    # each drawn hex's OpenFOAM cell, by centroid (splitMeshRegions renumbers)
    which, worst = {}, 0.0
    for name, conn in cells.items():
        mesh = case / f"constant/{name}/polyMesh"
        pts, faces = of.read_points(mesh / "points"), of.read_faces(mesh / "faces")
        owner, neigh = of.read_labels(mesh / "owner"), of.read_labels(mesh / "neighbour")
        fc, sf = of.face_geometry(pts, faces)
        cc, vol = of.cell_geometry(fc, sf, owner, neigh, int(owner.max()) + 1)
        d, i = cKDTree(cc).query(xyz[conn].mean(axis=1))
        assert len(set(i.tolist())) == len(i), f"{name}: two hexes on one cell"
        worst = max(worst, float((d / np.cbrt(vol[i])).max()))
        which[name] = i

    grab = hero_window(ren)
    colours = hero_materials(materials, cells)
    opening, box = hero_opening(grab, colours)
    for theme, im in opening.items():
        im.save(out / f"open{HERO_THEMES[theme]['suffix']}.png")

    cmap = colormaps[HERO_CMAP]
    lut = vtk.vtkLookupTable()
    lut.SetNumberOfTableValues(256)
    for j in range(256):
        lut.SetTableValue(j, *cmap(j / 255)[:3], 1.0)
    lut.SetRange(hero_run.T_AMB, hero_run.T_HOT)
    lut.Build()
    for name, (grid, actor) in parts.items():
        mapper = actor.GetMapper()
        mapper.SetLookupTable(lut)
        mapper.SetScalarModeToUseCellData()
        mapper.UseLookupTableScalarRangeOn()
        mapper.ScalarVisibilityOn()
        actor.GetProperty().SetEdgeColor(*rgb(HERO_FIELD_EDGE))

    frames = []
    hot = 0.5 * (hero_run.T_AMB + hero_run.T_HOT)
    for n, (t, name) in enumerate(hero_times(case)):
        share = None
        for region, (grid, actor) in parts.items():
            path = case / name / region / "T"
            uniform = re.search(r"internalField\s+uniform\s+([\d.eE+-]+)",
                                path.read_text(encoding="utf-8"))
            T = (np.full(int(which[region].max()) + 1, float(uniform.group(1))) if uniform
                 else of.read_internal(path, 1))
            arr = vtk.util.numpy_support.numpy_to_vtk(T[which[region]].astype(float), deep=1)
            arr.SetName("T")
            grid.GetCellData().SetScalars(arr)
            grid.Modified()
            if region == "fluid":
                share = float((T > hot).mean())
        for theme in HERO_THEMES:
            crop_scaled(grab(theme), box, HERO_SIZE[0]).save(
                out / f"field_{n:03d}{HERO_THEMES[theme]['suffix']}.png")
        frames.append({"t": t, "file": f"field_{n:03d}", "fluid_hot_share": share})
    (out / "frames.json").write_text(json.dumps(
        {"frames": frames, "match_worst": worst, "cmap": HERO_CMAP, "materials": colours,
         "t_amb": hero_run.T_AMB, "t_hot": hero_run.T_HOT}, indent=1), encoding="utf-8", newline="\n")


def _font(size: int):
    from PIL import ImageFont
    for name in ("DejaVuSans.ttf", "Arial.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default()


def hero_overlay(im, t: float, info: dict, theme: str = "light"):
    """*im* with the clock (simulated time) and a small colour bar."""
    from matplotlib import colormaps
    from PIL import ImageDraw
    im = im.copy()
    d = ImageDraw.Draw(im)
    ink = HERO_THEMES[theme]["ink"]
    d.text((18, 14), f"t = {t:,.0f} s", fill=ink, font=_font(22))
    cmap = colormaps[info["cmap"]]
    x0, y0, w, h = im.width - 46, 24, 14, 150
    for j in range(h):
        c = cmap(1 - j / (h - 1))
        d.line([(x0, y0 + j), (x0 + w, y0 + j)], fill=tuple(int(255 * v) for v in c[:3]))
    d.rectangle([x0, y0, x0 + w, y0 + h], outline=ink)
    f = _font(15)
    for value, y in ((info["t_hot"], y0), (info["t_amb"], y0 + h)):
        label = f"{value - 273.15:.0f} °C"
        tw = d.textlength(label, font=f)
        d.text((x0 - 8 - tw, y - 8), label, fill=ink, font=f)
    return im


def hero_legend(im, colours: dict[str, str], theme: str = "light"):
    """*im* (the opening frame) with a swatch and label per material."""
    from PIL import ImageDraw
    im = im.copy()
    d = ImageDraw.Draw(im)
    ink, f = HERO_THEMES[theme]["ink"], _font(17)
    labels = [(HERO_MATERIAL_LABEL.get(n, n), c) for n, c in colours.items()]
    x0 = im.width - 28 - 26 - max(d.textlength(t, font=f) for t, _ in labels)
    for k, (label, colour) in enumerate(labels):
        y = 22 + 30 * k
        d.rectangle([x0, y, x0 + 18, y + 18], fill=colour, outline=EDGE)
        d.text((x0 + 26, y - 1), label, fill=ink, font=f)
    return im


def hero_blank(frames, bg: str, margin: int = 4):
    """The pixels that are *bg* in every one of *frames*, at least *margin*
    pixels from anything drawn: where an encoding must leave background."""
    import numpy as np
    from PIL import Image, ImageFilter
    drawn = np.zeros(frames[0].size[::-1], dtype=bool)
    ref = np.array(Image.new("RGB", (1, 1), bg))[0, 0].astype(int)
    for im in frames:
        drawn |= (np.abs(np.asarray(im, dtype=int) - ref) > 0).any(axis=2)
    grown = Image.fromarray(drawn.astype(np.uint8) * 255).filter(
        ImageFilter.MaxFilter(2 * margin + 1))
    return ~np.asarray(grown, dtype=bool), ref


def hero_residue(path: Path, blank, ref) -> int:
    """The largest deviation from the background, in 8-bit levels, over
    the *blank* pixels (one mask, or one per frame) of every frame of the
    animation at *path*, each frame shown on the background (as a page
    shows a transparent one)."""
    import numpy as np
    from PIL import Image, ImageSequence
    worst = 0
    with Image.open(path) as anim:
        for k, frame in enumerate(ImageSequence.Iterator(anim)):
            mask = blank[k] if isinstance(blank, list) else blank
            a = np.asarray(frame.convert("RGBA"), dtype=float)[mask]
            shown = np.rint(a[:, :3] * a[:, 3:] / 255 + ref * (1 - a[:, 3:] / 255))
            worst = max(worst, int(np.abs(shown - ref).max()) if a.size else 0)
    return worst


# Lossy WebP leaves residue on the background at any quality: ringing by
# the overlays, and blocks the inter-frame coding carries over (task 0193;
# up to 26 levels at quality 80-100).  So the background is transparent
# instead: the alpha plane is lossless, and the page's own colour (white,
# or GitHub's dark #0d1117) shows through exactly.
HERO_ENCODING = {"quality": 80, "method": 6}
HERO_MAX_BYTES = 3_000_000


def hero_animation(frames_dir: Path, out_dir: Path, theme: str = "light") -> dict:
    """Assemble ``hero.webp`` (``hero-dark.webp`` for *theme* dark) from
    :func:`hero_anim_worker`'s frames: the opening frame (``hero.png``),
    a crossfade into the field at t = 0, then the field with a short hold
    on its last frame (version C, the user's pick, task 0192)."""
    from PIL import Image
    sfx = HERO_THEMES[theme]["suffix"]
    info = json.loads((frames_dir / "frames.json").read_text(encoding="utf-8"))
    frames = info["frames"]
    raw = [Image.open(frames_dir / f"{f['file']}{sfx}.png").convert("RGB") for f in frames]
    field = [hero_overlay(im, f["t"], info, theme) for im, f in zip(raw, frames)]
    front = [i for i, f in enumerate(frames) if f["fluid_hot_share"] is not None]
    mid = min(front, key=lambda i: abs(frames[i]["fluid_hot_share"] - 0.5))
    opening = Image.open(frames_dir / f"open{sfx}.png").convert("RGB")
    fade = [Image.blend(opening, field[0], a / 10) for a in range(1, 10)]
    seq = [opening] + fade + field + [field[-1]]
    ms = [2500] + [70] * len(fade) + [90] * len(field) + [1500]
    # each frame's own background (the clock's text changes), so no pixel
    # another frame draws on stays opaque and lossy here
    blank, rgba = [], []
    for im in seq:
        mask, ref = hero_blank([im], HERO_THEMES[theme]["bg"], margin=1)
        blank.append(mask)
        im = im.convert("RGBA")
        im.putalpha(Image.fromarray((~mask).astype("uint8") * 255))
        rgba.append(im)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"hero{sfx}.webp"
    rgba[0].save(path, save_all=True, append_images=rgba[1:], duration=ms, loop=0,
                 **HERO_ENCODING)
    size, residue = path.stat().st_size, hero_residue(path, blank, ref)
    if residue or size > HERO_MAX_BYTES:
        raise SystemExit(f"{path.name}: {size:,} bytes, residue {residue} on the background")
    return {"path": str(path), "bytes": size, "seconds": sum(ms) / 1000,
            "frames": len(field), "mid_t": frames[mid]["t"], "mid_frame": 1 + len(fade) + mid,
            "t_end": frames[-1]["t"], "encoding": {**HERO_ENCODING, "residue": residue}}


SOCIAL_SIZE = (1280, 640)


def run_social(out: Path) -> None:
    """A 1280×640 PNG for the repository's social preview: the mid-front
    frame of ``img/hero.webp`` (``img/hero.json`` says which), centred on
    white."""
    from PIL import Image
    meta = IMG / "hero.json"
    if not meta.exists():
        raise SystemExit(f"{meta.name}: missing; run build.py --hero-anim CASE first")
    n = json.loads(meta.read_text(encoding="utf-8"))["light"]["mid_frame"]
    with Image.open(IMG / "hero.webp") as anim:
        anim.seek(n)
        frame = anim.convert("RGBA")                    # the background is transparent
    canvas = Image.new("RGB", SOCIAL_SIZE, "white")
    if frame.width > SOCIAL_SIZE[0] or frame.height > SOCIAL_SIZE[1]:
        frame.thumbnail(SOCIAL_SIZE, Image.LANCZOS)
    canvas.paste(frame, ((SOCIAL_SIZE[0] - frame.width) // 2,
                         (SOCIAL_SIZE[1] - frame.height) // 2), frame)
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out)
    print(f"wrote {out}", flush=True)


def run_hero() -> None:
    """Render ``img/hero.png`` and ``img/hero-dark.png`` in their own
    process (one GMSH session)."""
    IMG.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PYTHONPATH=str(ROOT))
    p = subprocess.run([sys.executable, __file__, "--hworker", str(IMG)],
                       env=env, capture_output=True, text=True)
    if p.returncode:
        raise SystemExit(f"hero: FAILED\n{p.stderr[-2000:]}")
    for spec in HERO_THEMES.values():
        path = IMG / f"hero{spec['suffix']}.png"
        print(f"wrote {path.relative_to(ROOT)}", flush=True)


def run_hero_anim(case: Path, out: Path, keep: Path | None = None) -> dict:
    """Render the animated hero from *case* (``docs/gallery/hero_run.py``'s)
    into *out*: the frames in their own process (one GMSH session), then
    ``hero.webp`` and ``hero-dark.webp``, their opening frames as
    ``hero.png`` and ``hero-dark.png``, and ``hero.json``.  With *keep*,
    the frames stay there."""
    if not (case / "constant/fluid/polyMesh").is_dir():
        raise SystemExit(f"{case}: no hero run there; run "
                         f"python3 docs/gallery/hero_run.py --work {case} first")
    env = dict(os.environ, PYTHONPATH=str(ROOT))
    with tempfile.TemporaryDirectory(dir=out if out.is_dir() else None) as tmp:
        frames = keep or Path(tmp)
        frames.mkdir(parents=True, exist_ok=True)
        if not (frames / "frames.json").exists():
            p = subprocess.run([sys.executable, __file__, "--haworker", str(case), str(frames)],
                               env=env, capture_output=True, text=True)
            if p.returncode:
                raise SystemExit(f"hero animation: FAILED\n{p.stderr[-2000:]}")
        result = {theme: hero_animation(frames, out, theme) for theme in HERO_THEMES}
        for theme in HERO_THEMES:
            sfx = HERO_THEMES[theme]["suffix"]
            shutil.copyfile(frames / f"open{sfx}.png", out / f"hero{sfx}.png")
    meta = {theme: {k: r[k] for k in ("frames", "mid_frame", "mid_t", "t_end", "encoding")}
            for theme, r in result.items()}
    (out / "hero.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(result, indent=1), flush=True)
    return result
    return result


def _meshes_file(case: str) -> Path | None:
    """The file of *case* that defines ``meshes()``: its ``mesh.py`` (a
    case since task 0213's stages), else its ``run.py`` (an export check)."""
    d = where.path(case, ROOT)
    for f in (d / "mesh.py", d / "run.py"):
        if f.exists() and re.search(r"^def meshes\(", f.read_text(encoding="utf-8"), re.M):
            return f
    return None


def load_case(case: str):
    """The module of *case* that defines ``meshes()`` (``_meshes_file``),
    loaded, not run."""
    path = _meshes_file(case)
    if path is None:
        raise SystemExit(f"{case}: no meshes() in its mesh.py or run.py")
    spec = importlib.util.spec_from_file_location(f"validation_{case}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def validation_worker(case: str, label: str, out: Path) -> None:
    import gmsh
    from hexmesh import Session

    entries = load_case(case).meshes()
    first = entries[0][0] == label
    build = next(b for l, _, b in entries if l == label)
    img = where.path(case, ROOT) / "img"
    img.mkdir(parents=True, exist_ok=True)
    with Session(f"{case}-{label}"):
        asm = build()
        asm.validate()
        predicted = asm.cell_count()
        asm.mesh()
        meshed = sum(len(t) for t in gmsh.model.mesh.getElements(3)[1])
        m = measure(asm)
        overview, section = faces(asm)
    if first:
        render(overview, img / f"{label}.png", (1000, 600), "overview", fit=True)
    render(section, img / f"{label}_section.png", (420, 420), "section")
    m.update(predicted=predicted, meshed=meshed)
    out.write_text(json.dumps(m, indent=1), encoding="utf-8", newline="\n")


def validation_cases() -> list[str]:
    """Cases (and export checks) that define meshes() (``_meshes_file``)."""
    return [name for name in where.found(ROOT) if _meshes_file(name) is not None]


def run_validation(cases: list[str], jobs: int) -> dict:
    """Render every case's meshes, one subprocess per mesh; return
    case → label → metrics."""
    todo = [(c, label) for c in cases for label, _, _ in load_case(c).meshes()]

    def one(item):
        case, label = item
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "m.json"
            env = dict(os.environ, PYTHONPATH=str(ROOT))
            p = subprocess.run([sys.executable, __file__, "--vworker", case, label,
                                str(out)], env=env, capture_output=True, text=True)
            if p.returncode:
                print(f"{case}/{label}: FAILED\n{p.stderr[-2000:]}", flush=True)
                return item, {"error": p.stderr.strip().splitlines()[-1]}
            m = json.loads(out.read_text(encoding="utf-8"))
            print(f"{case}/{label}: {m['meshed']} cells, min SICN {m['min_sicn']:.3f}",
                  flush=True)
            return item, m

    results: dict = {}
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        for (case, label), m in pool.map(one, todo):
            results.setdefault(case, {})[label] = m
    return results


MESH_START, MESH_END = "<!-- mesh:start -->", "<!-- mesh:end -->"


def mesh_md(case: str, metrics: dict) -> str:
    """The README "Mesh" section of a validation case."""
    entries = load_case(case).meshes()
    first = entries[0][0]
    lines = [MESH_START, "## Mesh", "",
             # a note for maintainers, not readers (task 0235 C1)
             "<!-- Generated by python3 docs/gallery/build.py --validation "
             f"{case}; don't edit between the markers. -->", "",
             f'<img src="img/{first}.png" width="{overview_width(case, first)}" '
             f'alt="{case}, {first} mesh">', "",
             "<p>" + " ".join(f'<img src="img/{l}_section.png" width="{96 // len(entries)}%" '
                              f'alt="{c}">' for l, c, _ in entries) + "</p>", "",
             "Inlet cross-sections, left to right: "
             + "; ".join(c for _, c, _ in entries) + ".", "",
             "| Mesh | Cells | min SICN | min SJ (where) | max aspect |",
             "|---|---|---|---|---|"]
    for label, _, _ in entries:
        m = metrics.get(label)
        if not m or "error" in m:
            lines.append(f"| {label} | — | — | — | — |")
            continue
        cells = fmt_int(m["meshed"]) + ("" if m["meshed"] == m["predicted"] else " ✗")
        lines.append(f"| {label} | {cells} | {m['min_sicn']:.3f} | {m['min_sj']:.3f} "
                     f"({m['min_sj_fitting']}) | {m['max_aspect']:.1f} |")
    lines += ["", MESH_END]
    return "\n".join(lines)


def overview_width(case: str, label: str) -> str:
    """Full width for a wide overview, narrower for a tall one."""
    from PIL import Image
    path = where.path(case, ROOT) / "img" / f"{label}.png"
    if not path.exists():
        return "100%"
    w, h = Image.open(path).size
    return "100%" if h <= 0.6 * w else "60%"


def update_readme(case: str, block: str) -> None:
    """Replace the marked block, or insert it after the "## Case" section."""
    path = where.path(case, ROOT) / "README.md"
    text = path.read_text(encoding="utf-8")
    if MESH_START in text and MESH_END in text:
        a, b = text.index(MESH_START), text.index(MESH_END) + len(MESH_END)
        text = text[:a] + block + text[b:]
    else:
        m = re.search(r"^## Case\b.*?(?=^## )", text, re.M | re.S)
        if m:
            text = text[:m.end()] + block + "\n\n" + text[m.end():]
        else:                                    # at the end, a paragraph apart
            text = text.rstrip("\n") + "\n\n" + block + "\n"
    text = themes.pair_markup(text, path)
    path.write_text(text, encoding="utf-8", newline="\n")


# --------------------------------------------------------------------------
# Driver
# --------------------------------------------------------------------------

def run_examples(names: list[str], jobs: int) -> dict:
    """Run each example in a subprocess; return name → metrics."""
    def one(qualname):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "m.json"
            env = dict(os.environ, PYTHONPATH=str(ROOT))
            p = subprocess.run([sys.executable, __file__, "--worker", qualname,
                                str(out)], env=env, capture_output=True, text=True)
            if p.returncode:
                print(f"{qualname}: FAILED\n{p.stderr[-2000:]}", flush=True)
                return qualname, {"error": p.stderr.strip().splitlines()[-1]}
            m = json.loads(out.read_text(encoding="utf-8"))
            print(f"{qualname}: {m['meshed']} cells, min SICN {m['min_sicn']:.3f}, "
                  f"{m['build_s']} s", flush=True)
            return qualname, m

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        return dict(pool.map(one, names))


def _git(*a) -> str:
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True).stdout.strip()


#: what the measured numbers come from: a change here, uncommitted, means
#: the footer's commit isn't what was measured.  The pages, pictures and
#: metrics the build writes itself are left out, so the examples can be
#: measured in several ``--only`` runs from one commit (task 0244).
SOURCES = ["hexmesh", "pyproject.toml", "docs/gallery/*.py"]


def dirty() -> bool:
    return bool(_git("status", "--porcelain", "--", *SOURCES))


def git_describe() -> str:
    rev = _git("rev-parse", "--short", "HEAD")
    return rev + (" + uncommitted changes" if dirty() else "")


def refuse_dirty(allow: bool) -> None:
    """Stop a run that would stamp "uncommitted changes" in the footer (task
    0244): its numbers couldn't be traced to a commit."""
    if allow or not dirty():
        return
    raise SystemExit(
        f"build.py: uncommitted changes in {', '.join(SOURCES)}, so the pages' footer would "
        "say \"uncommitted changes\" and their numbers couldn't be traced to a commit.  "
        "Commit first, then build; or pass --allow-dirty for a local trial build, and "
        "don't commit its pages.")


# --------------------------------------------------------------------------
# Markdown
# --------------------------------------------------------------------------

def md_doc(doc: str) -> tuple[str, str]:
    """Docstring → (summary, body) in Markdown."""
    doc = re.sub(r"``(.+?)``", r"`\1`", doc.strip())
    paras = [p for p in re.split(r"\n\s*\n", doc)
             if not p.strip().startswith("python3 -m")]
    summary = " ".join(paras[0].split())
    return summary, "\n\n".join(paras[1:])


def fmt_int(n: int) -> str:
    return f"{n:,}".replace(",", " ")


def fittings_text(types: dict) -> str:
    return ", ".join(t if n == 1 else f"{t} ×{n}" for t, n in types.items())


def slug(heading: str) -> str:
    """GitHub's (and Essens's) anchor for a Markdown heading."""
    s = heading.strip().lower()
    s = re.sub(r"[^\w\- ]", "", s)
    return s.replace(" ", "-")


def api_anchors() -> dict[str, str]:
    """``{"Bend": "docs/api/fittings.md#bend"}``: each class's or
    function's first entry in the API pages (its heading is its name,
    decision 0072), from the repository's root."""
    out: dict[str, str] = {}
    for page in sorted((ROOT / "docs" / "api").glob("*.md")):
        for line in page.read_text(encoding="utf-8").splitlines():
            m = re.match(r"### (?:Assembly\.)?(\w+)$", line)
            if m and m.group(1) not in out:
                out[m.group(1)] = f"docs/api/{page.name}#{slug(line[4:])}"
    return out


def api_link(name: str, anchors: dict[str, str], up: str = "../../") -> str:
    """``[`Bend`](../../docs/api/fittings.md#bend)``, or the bare name if no
    API page has an entry for it."""
    return f"[`{name}`]({up}{anchors[name]})" if name in anchors else f"`{name}`"


def example_md(qualname: str, m: dict | None, img: str = "img/",
               anchors: dict[str, str] | None = None, level: int = 3) -> str:
    """One example's self-contained block (decision 0050): heading, images,
    what it shows, the command, the numbers, the names, and the API
    sections of the fittings it uses.  *img* is the image folder relative
    to the page; *level* the heading level."""
    module = importlib.import_module(f"hexmesh.examples.{qualname}")
    name = qualname.split(".")[-1]
    summary, body = md_doc(module.__doc__)
    out = [f"{'#' * level} {name}", "", f"**{summary}**", ""]
    if m and "error" not in m:
        out += [f'<p><img src="{img}{name}.png" width="68%" alt="{name}"> '
                f'<img src="{img}{name}_section.png" width="29%" '
                f'alt="{name}, inlet section"></p>', ""]
        if m.get("sections"):
            out += ["<p>" + " ".join(f'<img src="{img}{name}_section_{s}.png" width="29%" '
                                     f'alt="{name}, section {s}">' for s in m["sections"])
                    + "</p>", ""]
        if m.get("cutaway"):
            out += [f'<p><img src="{img}{name}_cutaway.png" width="60%" '
                    f'alt="{name}, cut away"></p>', ""]
    out += [body, "", "```bash", f"python3 -m hexmesh.examples.{qualname}", "```", "",
            f"Source: [{source_path(qualname)}]({SOURCE_URL}{source_path(qualname)}).", ""]
    if not m:
        out += ["_Not measured yet._", ""]
        return "\n".join(out)
    if "error" in m:
        out += [f"**Failed:** `{m['error']}`", ""]
        return "\n".join(out)
    cells = fmt_int(m["meshed"]) + ("" if m["meshed"] == m["predicted"]
                                    else f" ✗ (predicted {fmt_int(m['predicted'])})")
    own = getattr(module, "GALLERY_COLOURS", {})
    colours = ", ".join(f"{mat} {own[mat][1] if mat in own else COLOUR_NAMES[i % len(COLOUR_NAMES)]}"
                        for i, mat in enumerate(m["materials"]))
    g = m["groups"]
    out += [
        "| Fittings | Volumes | Cells | min SICN | mean SICN | min SJ (where) | max aspect | Build |",
        "|---|---|---|---|---|---|---|---|",
        f"| {m['fittings']}: {fittings_text(m['fitting_types'])} | {m['volumes']} "
        f"| {cells} | {m['min_sicn']:.3f} | {m['mean_sicn']:.3f} "
        f"| {m['min_sj']:.3f} ({m['min_sj_fitting']}) | {m['max_aspect']:.1f} "
        f"| {m['build_s']:.1f} s |",
        "",
        f"- **Open ends:** {', '.join(f'`{x}`' for x in g['open_end'])}",
        f"- **Walls:** {', '.join(f'`{x}`' for x in g['wall'])}",
    ]
    if g["interface"]:
        out.append(f"- **Interfaces:** {', '.join(f'`{x}`' for x in g['interface'])}")
    out += [f"- **Colours:** {colours}; walls grey."]
    if anchors is not None:
        out.append("- **Parameters:** " + ", ".join(api_link(t, anchors)
                                                    for t in m["fitting_types"]))
    out.append("")
    return "\n".join(out)


#: where an example's source is linked: ``main`` on GitHub, which the site is
#: deployed from (task 0244); a commit's link would name the commit before
#: the one the page is committed in
SOURCE_URL = "https://github.com/sigveka/hexmesh/blob/main/"


def source_path(qualname: str) -> str:
    """An example's file, from the repository's top: ``sections.insulated_tee``
    → ``hexmesh/examples/sections/insulated_tee.py``."""
    return "hexmesh/examples/" + qualname.replace(".", "/") + ".py"


def status_of(text: str) -> str:
    """The ``**Status:** …`` paragraph or list item of a Markdown file."""
    m = re.search(r"\*\*Status:?\*?\*?:?\s*(.+?)(?:\n\s*\n|\n- )", text + "\n\n", re.S)
    if not m:
        return "—"
    status = " ".join(m.group(1).replace("**", "").split())
    return status.split(". ")[0].rstrip(".")


CATEGORIES_V = {
    "V1": "exact solution (code verification)",
    "V2": "high-fidelity simulation",
    "V3": "experiment",
    "V4": "correlation or standard",
}
#: one mark per status on every page, as the README's tables have it (task
#: 0235 B3: a "●" at the start of a list item read as a second bullet)
STATUS_ICON = {"accepted": "✅", "missed": "⚠️", "in progress": "🔄", "planned": "📋",
               "passes": "✅", "fails": "❌"}


def case_schema() -> dict:
    return json.loads((ROOT / "validation" / "case.schema.json").read_text(encoding="utf-8"))


def case_meta(case: str) -> dict:
    """``validation/<case>/case.json`` (an export check's in
    ``validation/exports/``), checked against the schema; a missing or
    invalid file raises, naming it (task 0073)."""
    import jsonschema
    path = where.path(case, ROOT) / "case.json"
    if not path.exists():
        raise SystemExit(f"{path.relative_to(ROOT)}: missing (every validation case "
                         f"ships a case.json, docs/tasks/README.md)")
    try:
        meta = json.loads(path.read_text(encoding="utf-8"))
        jsonschema.validate(meta, case_schema())
    except (json.JSONDecodeError, jsonschema.ValidationError) as e:
        msg = e.message if isinstance(e, jsonschema.ValidationError) else str(e)
        raise SystemExit(f"{path.relative_to(ROOT)}: invalid: {msg}") from None
    return meta


def case_dirs() -> list[str]:
    """Every validation case: a directory ``validation/<case>/`` with a
    ``run.py``."""
    return sorted(n for n, d in where.found(ROOT).items()
                  if (d / "run.py").exists() and d.parent.name == "validation")


def export_dirs() -> list[str]:
    """Every export check (decision 0057): ``validation/exports/<consumer>/``
    with a ``run.py``, by its name."""
    return sorted(n for n, d in where.found(ROOT).items()
                  if (d / "run.py").exists() and d.parent.name == "exports")


def _sub(name: str) -> str:
    """*name*'s directory below ``validation/``: ``<case>`` or
    ``exports/<consumer>``."""
    return where.rel(name, ROOT).removeprefix("validation/")


def planned_cases(done_tasks: set[str]) -> list[dict]:
    """Validation tasks without a case yet that carry a ``Category`` line:
    {task, title, file, category, features, status}."""
    features = case_schema()["properties"]["tags"]["properties"]["features"]["items"]["enum"]
    done_tasks = set(done_tasks) | {case_meta(c)["task"] for c in export_dirs()}   # 0077
    out = []
    for t in sorted((ROOT / "docs" / "tasks").glob("*validation*.md")):
        task = t.name[:4]
        if task in done_tasks:
            continue
        text = t.read_text(encoding="utf-8")
        cat = re.search(r"^- \*\*Category:\*\* (V[1-4])", text, re.M)
        if not cat:
            continue
        feat = re.search(r"^- \*\*Features:\*\* (.+)$", text, re.M)
        tags = re.findall(r"`([^`]+)`", feat.group(1)) if feat else []
        unknown = set(tags) - set(features)
        if unknown:
            raise SystemExit(f"docs/tasks/{t.name}: unknown features {sorted(unknown)}")
        out.append({"task": task, "title": text.splitlines()[0].lstrip("# ").split(" — ", 1)[-1],
                    "file": t.name, "category": cat.group(1), "features": tags,
                    "status": status_of(text)})
    return out


def coverage_md(cases: list[tuple[str, dict]], planned: list[dict],
                level: int = 3) -> list[str]:
    """A row per feature, with the cases that exercise it (existing, then
    planned), each marked by status.  Two columns, so it reads on a phone
    and doesn't widen as cases are added (task 0235 B5).  Rows marked
    *(none)* are what isn't validated yet."""
    features = case_schema()["properties"]["tags"]["properties"]["features"]["items"]["enum"]
    cols = [(c, m["category"], m["status"], set(m["tags"]["features"])) for c, m in cases]
    cols += [(f"task {p['task']}", p["category"], "planned", set(p["features"])) for p in planned]
    rows = ["| Feature | Cases |", "|---|---|"]
    for f in features:
        hits = [f"{STATUS_ICON[st]} {name} ({cat})" for name, cat, st, fs in cols if f in fs]
        label = f"`{f}`" if hits else f"`{f}` (none)"
        rows.append(f"| {label} | " + (" · ".join(hits) or "—") + " |")
    legend = ", ".join(f"{m} {s}" for s, m in STATUS_ICON.items()
                       if s not in ("passes", "fails"))
    return [f"{'#' * level} Coverage", "",
            "Which hexmesh features each case exercises. "
            f"Marks: {legend}; planned cases are named by task.  Rows marked "
            "*(none)* have no validation case, existing or planned.", "",
            *rows, ""]


def last_run(case: str) -> dict | None:
    """The latest-dated level's ``environment`` in the case's ``results.json``
    (date, hexmesh commit, …), or None."""
    path = where.path(case, ROOT) / "results.json"
    if not path.exists():
        return None
    envs = [lv["environment"] for lv in json.loads(path.read_text(encoding="utf-8"))["levels"]
            if lv.get("environment") and lv["environment"].get("date")]
    return max(envs, key=lambda e: e["date"]) if envs else None


def flow_caption(f: str) -> str:
    """A flow picture's caption, as the case's sheet gives it (its level
    from the file name)."""
    level = f.split("flow_", 1)[1].removesuffix(".png")
    return f"The flow on a plane through the geometry, level {level}"


def case_pictures(name: str, d: Path, title: str, url: str) -> list[str]:
    """A case's pictures on the Validation page, each with alt text (task
    0244): its flow first (the sheet's, with the caption under it), then
    the first level's mesh and section, then the convergence figure.
    *d* is the case's folder, *url* the page's path to it."""
    out = []
    for f in sorted(f for f in (d / "img").glob("flow_*.png") if not f.stem.endswith("-dark")):
        cap = flow_caption(f.name)
        out += [f'<img src="{url}/img/{f.name}" width="70%" alt="{title}: {cap[:1].lower() + cap[1:]}">',
                "", f"*{cap}.*", ""]
    if name in validation_cases():
        first = load_case(name).meshes()[0][0]
        if (d / "img" / f"{first}.png").exists():
            out += [f'<p><img src="{url}/img/{first}.png" width="68%" '
                    f'alt="{title}, mesh at {first}"> '
                    f'<img src="{url}/img/{first}_section.png" width="29%" '
                    f'alt="{title}, the mesh\'s cross-section at {first}"></p>', ""]
    if (d / "figure.png").exists():
        out += [f'<img src="{url}/figure.png" width="70%" alt="{title}: the gated '
                'quantities against cell size, with the gate bands">', ""]
    return out


def validation_md(val: str = "../../validation/", tasks: str = "../tasks/") -> str:
    """The Validation page's body; *val* and *tasks* are the paths from the
    page to ``validation/`` and ``docs/tasks/``."""
    out = [
        "Meshes from hexmesh solved with OpenFOAM and compared with a reference.  "
        "Each case is judged by grid convergence against gates set in advance.  "
        "Cases are grouped by their reference: "
        "V1 exact solutions (code verification), V2 high-fidelity simulations, "
        "V3 experiments, V4 correlations and standards.",
        "",
        "Each case lives in `validation/<case>/`: `case.json` gives its category, "
        "references, tags, status and gates; `README.md` describes it; "
        "`RESULTS.md` holds the measurements; an optional `figure.png` is "
        "shown here.",
        "",
    ]
    cases = [(c, case_meta(c)) for c in case_dirs()]
    planned = planned_cases({m["task"] for _, m in cases})
    for cat, what in CATEGORIES_V.items():
        mine = [(c, m) for c, m in cases if m["category"] == cat]
        later = [p for p in planned if p["category"] == cat]
        out += [f"## {cat}: {what}", ""]
        if not mine and not later:
            out += ["_No cases yet._", ""]
        for name, m in mine:
            case = ROOT / "validation" / name
            tags = m["tags"]
            tag_list = [*tags["regime"], *tags["physics"], *tags["features"],
                        (f"OpenFOAM {tags['toolchain']['openfoam']}" if "openfoam" in tags["toolchain"]
                         else f"FEniCSx {tags['toolchain']['fenicsx']}")
                        + f" ({tags['toolchain']['runner']})"]
            refs = "; ".join(_cited(r["source"])
                             + (f" [{cite(r['key']) or r['key']}]" if "key" in r else "")
                             + ("" if r["role"] == "primary" else " (secondary)")
                             for r in m["references"])
            run = last_run(name)
            stamp = f"  **Last run:** {run['date']}." if run else ""
            out += [f"### {m['title']}", "",
                    f"**Status:** {STATUS_ICON[m['status']]} {m['status']}.  **Reference:** {refs}."
                    + stamp, "",
                    f"**Result:** {m['headline']}", "",
                    "Tags: " + ", ".join(f"`{t}`" for t in tag_list) + ".", ""]
            if m["gates"]:
                out += ["Gates: " + "; ".join(f"{g['quantity']}: {g['limit']}"
                                              for g in m["gates"]) + ".", ""]
            if m.get("notes"):
                out += [f"**Note:** {m['notes']}", ""]
            out += case_pictures(name, case, m["title"], f"{val}{name}")
            links = [f"[{CASE_LINK[f]}]({val}{name}/{f})" for f in ("README.md", "RESULTS.md")
                     if (case / f).exists()]
            links.append(f"[{CASE_LINK['case.json']}]({val}{name}/case.json)")
            out += [f"Case: `validation/{name}/`: " + ", ".join(links) + ".", ""]
        if later:
            out += ["Planned:", "", "| Task | Status |", "|---|---|",
                    *(f"| [{p['task']}: {p['title']}]({tasks}{p['file']}) | {p['status']} |"
                      for p in later), ""]
    out += exports_md(val)
    out += coverage_md(cases, planned, level=2)
    # task 0235 C1: the project's records once, at the end, not in the text
    out += ["*Background:* [decision 0012](../decisions/0012-openfoam-validation-cases.md) "
            "(the cases) · [decision 0015](../decisions/0015-exact-straight-slabs-and-convergence-studies.md) "
            "(grid convergence) · [decision 0057](../decisions/0057-two-kinds-validation-and-export-checks.md) "
            "(export checks) · [decision 0050](../decisions/0050-documents-as-units.md) (this page).", ""]
    return "\n".join(out)


def format_text(m: dict) -> str:
    """An export check's format: "`.msh` 4.1 (Hex8, Hex27)"."""
    f = m["format"]
    return (f"`{f['extension']}`" + (f" {f['version']}" if f.get("version") else "")
            + f" ({', '.join(f['elements'])})")


def exports_md(val: str = "../../validation/") -> list[str]:
    """The Validation page's export checks (decision 0057): a table, then
    each check's images and files."""
    checks = [(c, case_meta(c)) for c in export_dirs()]
    out = ["## Export checks", "",
           "Does a mesh arrive intact and usable in another code?  One consumer per "
           "export format, coarse to medium meshes, exact-answer problems only; each "
           "check passes or fails, with no V-category.  Each lives in "
           "`validation/exports/<consumer>/`.", ""]
    if not checks:
        return out + ["_No export checks yet._", ""]
    out += ["| Check | Format | Consumer | Checks | Status |", "|---|---|---|---|---|"]
    for name, m in checks:
        c = m["checks"]
        out.append(f"| [{m['title']}]({val}{_sub(name)}/README.md) | {format_text(m)} "
                   f"| {m['consumer']['name']} {m['consumer']['version']} "
                   f"| import: {c['import']}; exact: {c['exact']}; order: {c['order']} "
                   f"| {STATUS_ICON[m['status']]} {m['status']} |")
    out.append("")
    for name, m in checks:
        d = where.path(name, ROOT)
        run = last_run(name)
        out += [f"### {m['title']}", "",
                f"**Status:** {STATUS_ICON[m['status']]} {m['status']}."
                + (f"  **Last run:** {run['date']}." if run else ""), "",
                f"**Result:** {m['headline']}", ""]
        out += case_pictures(name, d, m["title"], f"{val}{_sub(name)}")
        links = [f"[{CASE_LINK[f]}]({val}{_sub(name)}/{f})"
                 for f in ("README.md", "RESULTS.md", "case.json") if (d / f).exists()]
        out += [f"Check: `validation/{_sub(name)}/`: " + ", ".join(links) + ".", ""]
    return out


# --------------------------------------------------------------------------
# README.md: the generated blocks (task 0078)
# --------------------------------------------------------------------------

README = ROOT / "README.md"
BIB = ROOT / "docs" / "references.bib"
#: the example whose numbers the README quotes, beside its code block
README_EXAMPLE = "sections.insulated_tee"
#: a reference's kind when its source doesn't start with one
KIND_V = {"V1": "exact", "V2": "simulation", "V3": "experiment", "V4": "correlation"}


def readme_block(text: str, name: str, body: str) -> str:
    """*text* with the ``readme:<name>`` block's content replaced by *body*."""
    start, end = f"<!-- readme:{name}:start -->", f"<!-- readme:{name}:end -->"
    if text.count(start) != 1 or text.count(end) != 1:
        raise SystemExit(f"README.md: needs exactly one {start} … {end}")
    a, b = text.index(start) + len(start), text.index(end)
    return text[:a] + "\n" + body.strip("\n") + "\n" + text[b:]


#: BibTeX accent commands → combining characters (``{\\v{S}}`` → Š)
_ACCENTS = {"v": "\u030c", "'": "\u0301", '"': "\u0308", "`": "\u0300", "^": "\u0302",
            "~": "\u0303", "c": "\u0327", "r": "\u030a", "H": "\u030b"}


def _unlatex(s: str) -> str:
    """*s* with BibTeX accents as Unicode letters and braces dropped."""
    s = re.sub(r"\\([v'\"`^~crH])\s*\{?(\w)\}?",
               lambda m: unicodedata.normalize("NFC", m.group(2) + _ACCENTS[m.group(1)]), s)
    return s.replace("{", "").replace("}", "")


def cite(key: str) -> str | None:
    """"Varghese et al. 2007" for a docs/references.bib key, or None."""
    m = re.search(r"@\w+\{" + re.escape(key) + r",(.*?)\n\}", BIB.read_text(encoding="utf-8"),
                  re.S)
    if not m:
        return None
    author = re.search(r"^\s*author\s*=\s*\{(.+)\},?\s*$", m.group(1), re.M)
    year = re.search(r"^\s*year\s*=\s*\{?(\d{4})", m.group(1), re.M)
    if not author or not year:
        return None
    last = [_unlatex(a.split(",")[0]).strip() for a in author.group(1).split(" and ")]
    who = last[0] if len(last) == 1 else (f"{last[0]} and {last[1]}" if len(last) == 2
                                         else f"{last[0]} et al.")
    return f"{who} {year.group(1)}"


_BIB_KEY = re.compile(r"`?\b([a-z]+(?:_[a-z]+)*_\d{4}[a-z]?(?:_data)?)\b`?")


def _cited(text: str) -> str:
    """*text* with each references.bib key in it ("stigler_and_klas_etal_2014",
    bare or in backticks) as its citation ("Štigler et al. 2014"), and
    without a "(digitised: <path>)" note.  A key that isn't in the
    bibliography stays as written."""
    text = re.sub(r"\s*\(digitised: [^)]*\)", "", text)   # as the case sheet: a maintainer's path
    return _BIB_KEY.sub(lambda m: cite(m.group(1)) or m.group(0), text)


def reference_md(meta: dict) -> str:
    """"DNS (V2), Varghese et al. 2007": the primary reference's kind (its
    source's first word or two, else the category's), category, citation."""
    ref = next(r for r in meta["references"] if r["role"] == "primary")
    head = re.split(r"[:,(]", ref["source"], maxsplit=1)[0].strip()
    kind = head if 0 < len(head.split()) <= 2 and "_" not in head \
        and (head.islower() or head.isupper()) else KIND_V[meta["category"]]
    key = ref.get("key") or ref["source"].split()[0]
    who = cite(key)
    return f"{kind} ({meta['category']})" + (f", {who}" if who else "")


def readme_metrics_md(metrics: dict, meta: dict) -> str:
    m = metrics[README_EXAMPLE]
    where = re.sub(r"^#\d+ ", "", m["min_sj_fitting"]).lower()
    cells = f"{fmt_int(m['predicted'])} = {fmt_int(m['meshed'])}"
    cores = "one core" if meta["jobs"] == 1 else f"{meta['jobs']} examples at once"
    return "\n".join([
        f"What it gives (the gallery's `hexmesh.examples.{README_EXAMPLE}`):", "",
        "| cells (predicted = meshed) | regions | min scaled Jacobian (where) | min SICN | build |",
        "|---|---|---|---|---|",
        f"| {cells} | {' · '.join(m['materials'])} | {m['min_sj']:.2f} (the {where}) "
        f"| {m['min_sicn']:.2f} | {m['build_s']:.1f} s |", "",
        f"<sub>gmsh {meta['gmsh']}, {cores}, {meta['date']}.  Every example's numbers: "
        f"[the gallery](docs/GALLERY.md).</sub>"])


#: the README's result cells at most this many words; a longer headline
#: needs a ``headline_short`` (task 0250)
README_RESULT_WORDS = 15


def readme_result(m: dict) -> str:
    """A case's result for the README: its short headline if it has one."""
    return m.get("headline_short") or m.get("headline", "")


def readme_counts(statuses: list[str], checks: list[str]) -> str:
    """The README's count line, from the cases' statuses (task 0250)."""
    parts = [f"{statuses.count(s)} {s}" for s in ("accepted", "missed", "in progress")
             if statuses.count(s)]
    line = "**" + ", ".join(parts) + "**"
    if checks:
        passing = checks.count("passes")
        line += (f"; {passing} of {len(checks)} export checks pass" if passing < len(checks)
                 else f"; {len(checks)} export checks pass")
    return line + "."


def readme_validation_md() -> str:
    cases = [(c, case_meta(c)) for c in case_dirs()]
    order = list(CATEGORIES_V)
    cases.sort(key=lambda cm: (order.index(cm[1]["category"]), cm[1]["task"]))
    checks = [case_meta(c) for c in export_dirs()]
    lines = [readme_counts([m["status"] for _, m in cases], [m["status"] for m in checks]), "",
             "Each case is meshed by hexmesh, solved with OpenFOAM, and judged by grid",
             "convergence against gates set in advance.", "",
             "| Case | Reference | Result | Status |", "|---|---|---|---|"]
    for _, m in cases:
        lines.append(f"| {m['title']} | {reference_md(m)} | {readme_result(m)} "
                     f"| {STATUS_ICON[m['status']]} {m['status']} |")
    planned = planned_cases({m["task"] for _, m in cases})
    if planned:
        short = [re.sub(r"^(Validation|Verification)( \(V\d\))?: ", "", p["title"])
                 for p in planned]
        titles = "; ".join(s[:1].lower() + s[1:] if s[1:2].islower() else s
                           for s in short)                  # "FEniCSx" stays
        titles = titles[:1].upper() + titles[1:]
        cats = sorted({p["category"] for p in planned})
        kinds = ", ".join(f"{KIND_V[c]} ({c})" for c in cats)
        lines.append(f"| {titles} | {kinds} | | {STATUS_ICON['planned']} planned |")
    if checks:
        lines += ["", "**Export checks**: does a mesh arrive intact in "
                  "another code?  One consumer per format; each passes or fails.", "",
                  "| Check | Format | Consumer | Result | Status |", "|---|---|---|---|---|"]
        for m in checks:
            lines.append(f"| {m['title']} | {format_text(m)} | {m['consumer']['name']} "
                         f"{m['consumer']['version']} | {readme_result(m)} "
                         f"| {STATUS_ICON[m['status']]} {m['status']} |")
    return "\n".join(lines)


def write_readme(metrics: dict, meta: dict) -> bool:
    """Rewrite README.md's ``metrics`` and ``validation`` blocks; True if
    that changed the file."""
    text = README.read_text(encoding="utf-8")
    new = text
    if metrics.get(README_EXAMPLE) and "error" not in metrics[README_EXAMPLE] and meta:
        new = readme_block(new, "metrics", readme_metrics_md(metrics, meta))
    new = readme_block(new, "validation", readme_validation_md())
    new = themes.pair_markup(new, README)
    if new != text:
        README.write_text(new, encoding="utf-8", newline="\n")
    return new != text


READING_NUMBERS = [
    "- **Cells:** hexahedra in the written mesh.  hexmesh predicts the count "
    "before GMSH runs (`Assembly.cell_count()`); a ✗ marks a mismatch.",
    "- **SICN:** GMSH's signed inverse condition number, per cell: 1 for a "
    "cube, 0 or below for an inverted cell.  Examples must have none at or "
    "below 0.",
    "- **SJ:** the minimum scaled Jacobian over a hex's corners (1 for a "
    "cube), with the fitting holding the worst cell.  Junctions (tee, wye) "
    "are where it is lowest.",
    "- **Aspect:** the largest ratio of a cell's longest to shortest edge.  "
    "Wall grading and long axial cells raise it deliberately.",
    "- **Build:** wall time of `main()` (build, mesh, write, quality check) on "
    "the machine in the page's footer.  Compare within one run only.",
    "- **Images:** the network from outside (walls grey, open ends coloured "
    "by material), and the inlet cross-section seen from upstream.",
]

#: a fitting type's family when more than one family lists it
FITTING_HOME = {"Straight": "networks", "PipeSpec": "sections", "Assembly": "networks"}


def fitting_family() -> dict[str, str]:
    """Fitting type → the family that explains it (the first listing it,
    unless :data:`FITTING_HOME` says otherwise)."""
    from hexmesh.examples import FAMILIES
    out: dict[str, str] = {}
    for fam, f in FAMILIES.items():
        for t in f["fittings"]:
            out.setdefault(t, fam)
    return {**out, **FITTING_HOME}


def footer(meta: dict) -> list[str]:
    if not meta:
        return ["---", "", "_Examples not measured yet: run `python3 docs/gallery/build.py`._", ""]
    return ["---", "",
            f"Generated {meta['date']} from hexmesh {meta['commit']}, gmsh {meta['gmsh']}, "
            f"Python {meta['python']}, {meta['cpus']} CPUs, {meta['jobs']} job(s).", ""]


def validated_by(tags: list[str], cases: list[tuple[str, dict]], planned: list[dict],
                 val: str = "../../validation/", tasks: str = "../tasks/",
                 checks: list[tuple[str, dict]] = ()) -> str:
    """The family's "Validated by" line: every case carrying one of *tags*,
    with its status and last run, or "none"; then the export *checks*
    carrying one, apart (decision 0057)."""
    if not tags:
        return "**Validated by:** no validation tag covers this family yet."
    items = []
    for name, m in cases:
        hit = [t for t in m["tags"]["features"] if t in tags]
        if not hit:
            continue
        items.append(f"{STATUS_ICON[m['status']]} [{m['title']}]({val}{name}/README.md) "
                     f"({m['category']}, {m['status']}; "
                     + ", ".join(f"`{t}`" for t in hit) + ")")
    for p in planned:
        hit = [t for t in p["features"] if t in tags]
        if hit:
            items.append(f"{STATUS_ICON['planned']} [task {p['task']}]({tasks}{p['file']}) "
                         f"({p['category']}, planned; " + ", ".join(f"`{t}`" for t in hit) + ")")
    tag_text = ", ".join(f"`{t}`" for t in tags)
    exported = []
    for name, m in checks:
        hit = [t for t in m["tags"]["features"] if t in tags]
        if hit:
            exported.append(f"{STATUS_ICON[m['status']]} [{m['title']}]({val}{_sub(name)}/README.md) "
                            f"({format_text(m)} in {m['consumer']['name']}, {m['status']}; "
                            + ", ".join(f"`{t}`" for t in hit) + ")")
    also = (["", "**Export checks:**", "", *(f"- {i}" for i in exported)] if exported else [])
    if not items:
        return "\n".join([f"**Validated by:** none yet (tags {tag_text})."] + also)
    return "\n".join([f"**Validated by** (tags {tag_text}):", "", *(f"- {i}" for i in items)]
                     + also)


def numbers_cells(m: dict | None) -> str:
    if m and "error" not in m:
        return (f"{fmt_int(m['meshed'])} | {m['min_sicn']:.3f} | "
                f"{m['min_sj']:.3f} | {m['build_s']:.1f} s")
    return "— | — | — | —"


def features_md(metrics: dict, meta: dict, anchors: dict[str, str],
                cases: list[tuple[str, dict]], planned: list[dict],
                checks: list[tuple[str, dict]] = ()) -> str:
    from hexmesh.examples import FAMILIES
    lines = ["# Features", "",
             "The building blocks of a hexmesh network, by family: what each looks "
             "like, how good its cells are, the API sections that explain its "
             "parameters, and the validation cases that cover it.  "
             "[The gallery](../GALLERY.md) explains the numbers.", "",
             "| Family | Examples |", "|---|---|"]
    for fam, f in FAMILIES.items():
        names = ", ".join(f"[{q.split('.')[-1]}](#{q.split('.')[-1]})" for q in f["examples"])
        lines.append(f"| [{f['title']}](#{slug(f['title'])}) | {names} |")
    lines.append("")
    for fam, f in FAMILIES.items():
        lines += [f"## {f['title']}", "", f["intro"], "",
                  "**Fittings:** " + ", ".join(api_link(t, anchors) for t in f["fittings"])
                  + ".", "",
                  validated_by(f["tags"], cases, planned, checks=checks), "",
                  "| Example | Shows | Cells | min SICN | min SJ | Build |",
                  "|---|---|---|---|---|---|"]
        for q in f["examples"]:
            name = q.split(".")[-1]
            summary, _ = md_doc(importlib.import_module(f"hexmesh.examples.{q}").__doc__)
            lines.append(f"| [{name}](#{name}) | {summary} | {numbers_cells(metrics.get(q))} |")
        lines.append("")
        for q in f["examples"]:
            lines.append(example_md(q, metrics.get(q), anchors=anchors))
    return "\n".join(lines + footer(meta))


def applications_md(metrics: dict, meta: dict, anchors: dict[str, str]) -> str:
    from hexmesh.examples import CATEGORIES, FAMILIES
    home = fitting_family()
    pkg = importlib.import_module("hexmesh.examples.applications")
    _, intro = md_doc(pkg.__doc__)
    lines = ["# Applications", "",
             "Networks closer to a real model, built from the [features](FEATURES.md).  "
             "Each lists the fittings it uses, linked to their family.  "
             "[The gallery](../GALLERY.md) explains the numbers.", "", intro, "",
             "| Example | Shows | Cells | min SICN | min SJ | Build |",
             "|---|---|---|---|---|---|"]
    names = CATEGORIES["applications"]
    for name in names:
        q = f"applications.{name}"
        summary, _ = md_doc(importlib.import_module(f"hexmesh.examples.{q}").__doc__)
        lines.append(f"| [{name}](#{name}) | {summary} | {numbers_cells(metrics.get(q))} |")
    lines.append("")
    for name in names:
        q = f"applications.{name}"
        m = metrics.get(q)
        block = example_md(q, m, anchors=anchors, level=2)
        if m and "error" not in m:
            used = []
            for t, n in m["fitting_types"].items():
                fam = home.get(t)
                label = f"{t} ×{n}" if n > 1 else t
                used.append(f"{label} ([{FAMILIES[fam]['title'].lower()}]"
                            f"(FEATURES.md#{slug(FAMILIES[fam]['title'])}))" if fam else label)
            block = block.rstrip("\n") + "\n- **Fittings used:** " + ", ".join(used) + "\n"
        lines.append(block)
    return "\n".join(lines + footer(meta))


def validation_footer() -> list[str]:
    """The Validation page's own footer (task 0244): it is rewritten from the
    cases' files on every build, so it gives the newest of their runs, not
    the examples' date; no result on the page is newer."""
    runs = [r["date"] for c in [*case_dirs(), *export_dirs()] if (r := last_run(c))]
    return ["---", "",
            "Generated from each case's `case.json` and `results.json` on every "
            "build of the gallery (`python3 docs/gallery/build.py`, any mode)"
            + (f"; the newest run shown is from {max(runs)}." if runs else "."), ""]


def validation_page_md(meta: dict) -> str:
    return "\n".join(["# Validation cases", "", validation_md()] + validation_footer())


def landing_md(metrics: dict, meta: dict, cases: list[tuple[str, dict]],
               checks: list[tuple[str, dict]] = ()) -> str:
    from hexmesh.examples import CATEGORIES, FAMILIES
    n_feat = sum(len(f["examples"]) for f in FAMILIES.values())
    lines = ["# hexmesh gallery", "",
             "What hexmesh's meshes look like and how good their cells are, on "
             "three pages.  Every example is a runnable module; the pages are "
             "generated by `docs/gallery/build.py` (prose from the examples' "
             "docstrings, numbers and images from meshing them).", "",
             f"- **[Features](gallery/FEATURES.md):** the building blocks, by family "
             f"({len(FAMILIES)} families, {n_feat} examples): bends, reducers, "
             "junctions, sections, layers, grading, and how networks are built.",
             f"- **[Applications](gallery/APPLICATIONS.md):** {len(CATEGORIES['applications'])} "
             "networks closer to a real model, and which fittings they use.",
             f"- **[Validation](gallery/VALIDATION.md):** {len(cases)} cases solved "
             "and compared with a reference, judged by grid convergence"
             + (f", and {len(checks)} export check{'s' * (len(checks) != 1)} (a mesh read "
                "by another code)." if checks else "."), "",
             "## Features", "", "| | Family | Examples |", "|---|---|---|"]
    for fam, f in FAMILIES.items():
        first = f["examples"][0].split(".")[-1]
        thumb = (f'<img src="gallery/img/{first}.png" width="160" alt="{first}">'
                 if (IMG / f"{first}.png").exists() else "")
        names = ", ".join(f"[{q.split('.')[-1]}](gallery/FEATURES.md#{q.split('.')[-1]})"
                          for q in f["examples"])
        lines.append(f"| {thumb} | [{f['title']}](gallery/FEATURES.md#{slug(f['title'])}) "
                     f"| {names} |")
    lines += ["", "## Applications", "", "| | Example | Shows |", "|---|---|---|"]
    for name in CATEGORIES["applications"]:
        q = f"applications.{name}"
        summary, _ = md_doc(importlib.import_module(f"hexmesh.examples.{q}").__doc__)
        thumb = (f'<img src="gallery/img/{name}.png" width="160" alt="{name}">'
                 if (IMG / f"{name}.png").exists() else "")
        lines.append(f"| {thumb} | [{name}](gallery/APPLICATIONS.md#{name}) | {summary} |")
    by_status = Counter(m["status"] for _, m in cases)
    by_check = Counter(m["status"] for _, m in checks)
    lines += ["", "## Validation", "",
              "Cases by status: " + ", ".join(f"{STATUS_ICON[s]} {n} {s}"
                                               for s, n in by_status.items()) + ".  "
              + ("Export checks: " + ", ".join(f"{STATUS_ICON[s]} {n} {s}"
                                               for s, n in by_check.items()) + ".  "
                 if checks else "")
              + "[The Validation page](gallery/VALIDATION.md) has each case, the export "
              "checks and the coverage matrix (which features each case exercises).", "",
              "## Reading the numbers", "", *READING_NUMBERS, ""]
    return "\n".join(lines + footer(meta))


def markdown_pages(metrics: dict, meta: dict) -> dict[Path, str]:
    """The landing page and the three pages, path → text, without writing
    them (decision 0050, task 0142); the stale test compares them with the
    files (task 0191)."""
    anchors = api_anchors()
    cases = [(c, case_meta(c)) for c in case_dirs()]
    checks = [(c, case_meta(c)) for c in export_dirs()]
    planned = planned_cases({m["task"] for _, m in cases})
    pages = {GALLERY: landing_md(metrics, meta, cases, checks),
             FEATURES: features_md(metrics, meta, anchors, cases, planned, checks),
             APPLICATIONS: applications_md(metrics, meta, anchors),
             VALIDATION: validation_page_md(meta)}
    # each picture with a dark twin shown as a pair (task 0240)
    return {path: themes.pair_markup(text, path) for path, text in pages.items()}


def pair_images(cases: list[str] | None = None) -> list[Path]:
    """A dark twin for each light picture this script renders (task 0240):
    the gallery's ``img/`` (not the hero's or the social card, which have
    their own) and each validation case's ``img/``."""
    made = themes.pair_folder(IMG, skip=("hero", "social"))
    for case in cases if cases is not None else validation_cases():
        made += themes.pair_folder(where.path(case, ROOT) / "img")
    return made


def saved_metrics() -> tuple[dict, dict]:
    """``metrics.json``'s examples and meta, as ``--markdown-only`` reads them."""
    saved = json.loads(METRICS.read_text(encoding="utf-8")) if METRICS.exists() else {}
    return saved.get("examples", {}), saved.get("meta", {})


def write_markdown(metrics: dict, meta: dict) -> None:
    """Write :func:`markdown_pages`."""
    for path, text in markdown_pages(metrics, meta).items():
        path.write_text(text, encoding="utf-8", newline="\n")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--only", nargs="+", metavar="NAME",
                    help="examples to re-run (name or category.name)")
    ap.add_argument("--jobs", type=int, default=1, help="examples at once")
    ap.add_argument("--markdown-only", action="store_true",
                    help="rewrite GALLERY.md from metrics.json, no meshing")
    ap.add_argument("--validation", nargs="*", metavar="CASE",
                    help="render validation meshes into their READMEs "
                         "(all cases with meshes() if none named)")
    ap.add_argument("--hero", action="store_true",
                    help="render only img/hero.png (a full run renders it too)")
    ap.add_argument("--hero-anim", type=Path, metavar="CASE",
                    help="render img/hero.webp from docs/gallery/hero_run.py's case "
                         "(task 0192)")
    ap.add_argument("--anim-out", type=Path, default=IMG,
                    help="where --hero-anim writes (default: %(default)s)")
    ap.add_argument("--anim-frames", type=Path, metavar="DIR",
                    help="keep --hero-anim's frames in DIR, and reuse them if there")
    ap.add_argument("--social", type=Path, metavar="OUT",
                    help="write the 1280x640 social-preview PNG from img/hero.webp to OUT")
    ap.add_argument("--allow-dirty", action="store_true",
                    help="measure the examples on a tree with uncommitted changes (a local "
                         "trial: the footer then says so; don't commit its pages)")
    ap.add_argument("--worker", nargs=2, help=argparse.SUPPRESS)
    ap.add_argument("--hworker", nargs=1, help=argparse.SUPPRESS)
    ap.add_argument("--haworker", nargs=2, help=argparse.SUPPRESS)
    ap.add_argument("--vworker", nargs=3, help=argparse.SUPPRESS)
    args = ap.parse_args()

    if args.worker:
        worker(args.worker[0], Path(args.worker[1]))
        return
    if args.vworker:
        validation_worker(args.vworker[0], args.vworker[1], Path(args.vworker[2]))
        return
    if args.hworker:
        hero_worker(Path(args.hworker[0]))
        return
    if args.haworker:
        hero_anim_worker(Path(args.haworker[0]), Path(args.haworker[1]))
        return
    if args.hero:
        run_hero()
        return
    if args.hero_anim:
        run_hero_anim(args.hero_anim, args.anim_out, args.anim_frames)
        return
    if args.social:
        run_social(args.social)
        return

    from hexmesh.examples import ALL
    saved = json.loads(METRICS.read_text(encoding="utf-8")) if METRICS.exists() else {}
    metrics = saved.get("examples", {})
    meta = saved.get("meta", {})
    if args.validation is not None:
        cases = args.validation or validation_cases()
        vmetrics = saved.get("validation", {})
        vmetrics.update(run_validation(cases, args.jobs))
        pair_images(cases)
        for case in cases:
            update_readme(case, mesh_md(case, vmetrics.get(case, {})))
            print(f"wrote {where.rel(case, ROOT)}/README.md")
        saved["validation"] = vmetrics
        METRICS.write_text(json.dumps(saved, indent=1), encoding="utf-8", newline="\n")
        write_markdown(metrics, meta)
        print("wrote the gallery pages")
        return
    if not args.markdown_only:
        refuse_dirty(args.allow_dirty)
        names = ALL
        if args.only:
            names = [q for q in ALL if q in args.only or q.split(".")[-1] in args.only]
        metrics.update(run_examples(names, args.jobs))
        import gmsh
        meta = {"date": datetime.date.today().isoformat(), "commit": git_describe(),
                "gmsh": gmsh.__version__, "python": sys.version.split()[0],
                "cpus": os.cpu_count(), "jobs": args.jobs}
        METRICS.write_text(json.dumps({**saved, "meta": meta, "examples": metrics},
                                      indent=1), encoding="utf-8", newline="\n")
        if not args.only:
            run_hero()
        pair_images([])
    write_markdown(metrics, meta)
    print("wrote the gallery pages")
    print("wrote README.md" if write_readme(metrics, meta) else "README.md unchanged")


if __name__ == "__main__":
    main()
