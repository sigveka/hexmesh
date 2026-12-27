"""Figures for the guide's chapters (task 0225 step 6, decision 0070).

Each is drawn from a run, not by hand, so it changes with the code::

    python3 docs/gallery/guide_figures.py [NAME ...]

with NAME among ``result``, ``patches``, ``sweep``, ``pcf``,
``irregular``, ``blocks`` (default: all).  They go to ``docs/gallery/img/``.  Each is one PNG on a white
card, so it reads on a light page and a dark one (as the gallery's
images do).

- ``result``: *Your first simulation*'s elbow, run exactly as the page
  says (its Python blocks and case files, OpenFOAM v2406 in Docker), the
  converged speed on the plane the elbow turns in.
- ``patches``: the README's insulated tee with its patch names.
- ``sweep``: *Running studies*' bend grid, each variant rendered.
- ``pcf``: the sample PCF line as an isometric, beside its mesh.
- ``irregular``: the shipped example's tee cut away, its irregular lines
  drawn (task 0269).
- ``blocks``: the tee example's blocks before meshing, each coloured by
  its worst corner, as ``hexmesh check --blocks`` writes them (task 0272).
"""

from __future__ import annotations

import contextlib
import io
import os
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
IMG = HERE / "img"
sys.path.insert(0, str(ROOT))                 # hexmesh from this checkout, as build.py does
INK = "#1B2330"
EDGE = "#55606e"


def _matplotlib():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    return plt


# --------------------------------------------------------------------------
# result: the first simulation's converged speed
# --------------------------------------------------------------------------

PAGE = ROOT / "docs" / "guide" / "first-simulation.md"


def _run_page(where: Path) -> Path:
    """The page's two Python blocks and seven files, run in *where*;
    the converged time directory."""
    text = PAGE.read_text(encoding="utf-8")
    blocks = re.findall(r"^```python\n(.*?)^```", text, re.M | re.S)
    files = re.findall(r"^\*\*`elbow/([\w/]+)`\*\*.*?^```cpp\n(.*?)^```", text, re.M | re.S)
    here = os.getcwd()
    os.chdir(where)
    try:
        exec(compile(blocks[0], str(PAGE), "exec"), {"__name__": "__page__"})
        for rel, body in files:
            (where / "elbow" / rel).parent.mkdir(parents=True, exist_ok=True)
            (where / "elbow" / rel).write_text(body, encoding="utf-8", newline="\n")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            exec(compile(blocks[1], str(PAGE), "exec"), {"__name__": "__page__"})
    finally:
        os.chdir(here)
    steps = re.search(r"converged in (\d+) iterations", out.getvalue())
    if not steps:
        sys.exit(f"the page's run didn't converge:\n{out.getvalue()[-2000:]}")
    return where / "elbow" / steps.group(1)


def result(path: Path = IMG / "first_simulation_result.png") -> None:
    import numpy as np
    import vtk
    from matplotlib.collections import PolyCollection
    from vtk.util.numpy_support import vtk_to_numpy

    with tempfile.TemporaryDirectory() as tmp:
        last = _run_page(Path(tmp))
        (last.parent / "elbow.foam").write_text("", encoding="utf-8", newline="\n")
        reader = vtk.vtkOpenFOAMReader()
        reader.SetFileName(str(last.parent / "elbow.foam"))
        reader.UpdateInformation()
        reader.UpdateTimeStep(float(last.name))
        reader.SetTimeValue(float(last.name))
        reader.EnableAllCellArrays()
        reader.Update()
        internal = reader.GetOutput().GetBlock(0)              # the internal mesh
        plane = vtk.vtkPlane()
        plane.SetOrigin(0, 0, 0)
        plane.SetNormal(0, 1, 0)                                 # the plane the elbow turns in
        cut = vtk.vtkCutter()
        cut.SetCutFunction(plane)
        cut.SetInputData(internal)
        cut.Update()
        poly = cut.GetOutput()
        pts = vtk_to_numpy(poly.GetPoints().GetData())
        speed = np.linalg.norm(vtk_to_numpy(poly.GetCellData().GetArray("U")), axis=1)
        cells = [[poly.GetCell(i).GetPointId(j) for j in range(poly.GetCell(i).GetNumberOfPoints())]
                 for i in range(poly.GetNumberOfCells())]
        steps = last.name

    plt = _matplotlib()
    fig, ax = plt.subplots(figsize=(7.2, 6.2), dpi=150)
    fig.patch.set_facecolor("white")
    polys = PolyCollection([pts[c][:, [0, 2]] for c in cells], array=speed, cmap="viridis",
                           edgecolors="face", linewidths=0.2)
    ax.add_collection(polys)
    ax.autoscale_view()
    ax.set_aspect("equal")
    ax.axis("off")
    bar = fig.colorbar(polys, ax=ax, shrink=0.7, pad=0.02)
    bar.set_label("speed |U|, m/s", color=INK)
    ax.set_title(f"The elbow's converged flow ({steps} iterations): the speed\n"
                 "on the plane it turns in; inlet at the left, outlet at the top",
                 fontsize=10.5, color=INK)
    fig.tight_layout()
    fig.savefig(path, facecolor="white")
    plt.close(fig)
    _shrink(path)


# --------------------------------------------------------------------------
# patches: the insulated tee with its patch names
# --------------------------------------------------------------------------

def _render_labelled(scene: dict | None, labels: list[tuple], path: Path, size=(1400, 820),
                     title: str = "", ren=None) -> None:
    """The gallery's overview render of *scene* (or the renderer *ren*),
    with (point, text, (dx, dy)) labels on leader lines: dx, dy in pixels
    from the point."""
    import numpy as np
    import vtk
    from vtk.util.numpy_support import vtk_to_numpy
    if ren is None:
        ren = _gallery().scene_renderer(scene, "overview")
    win = vtk.vtkRenderWindow()
    win.SetOffScreenRendering(1)
    win.SetMultiSamples(8)
    win.AddRenderer(ren)
    win.SetSize(*size)
    win.Render()
    grab = vtk.vtkWindowToImageFilter()
    grab.SetInput(win)
    grab.Update()
    im = grab.GetOutput()
    w, h, _ = im.GetDimensions()
    pixels = vtk_to_numpy(im.GetPointData().GetScalars()).reshape(h, w, -1)[::-1]
    coord = vtk.vtkCoordinate()
    coord.SetCoordinateSystemToWorld()

    plt = _matplotlib()
    margin = 330                                   # px each side, for the labels
    fig = plt.figure(figsize=((w + 2 * margin) / 150, h / 150), dpi=150)
    ax = fig.add_axes((0, 0, 1, 1))
    ax.imshow(pixels, extent=(0, w, h, 0))
    ax.set_xlim(-margin, w + margin)
    ax.set_ylim(h, 0)
    ax.axis("off")
    for point, text, (dx, dy) in labels:
        coord.SetValue(*np.asarray(point, dtype=float))
        x, y = coord.GetComputedDoubleDisplayValue(ren)
        y = h - y
        ax.annotate(text, xy=(x, y), xytext=(x + dx, y + dy), fontsize=10, color=INK,
                    ha="left" if dx >= 0 else "right", va="center",
                    bbox=dict(boxstyle="round,pad=0.25", facecolor="white", edgecolor="#DDE3EA"),
                    arrowprops=dict(arrowstyle="-", color=INK, linewidth=0.8))
    if title:
        ax.text(w / 2, 30, title, ha="center", va="top", fontsize=11, color=INK)
    fig.savefig(path, facecolor="white")
    plt.close(fig)
    _crop(path)


def _crop(path: Path, pad: int = 24) -> None:
    """Trim the white round *path*'s content, leaving *pad* pixels."""
    import numpy as np
    from PIL import Image
    im = Image.open(path).convert("RGB")
    a = np.asarray(im)
    ys, xs = np.nonzero((a < 245).any(axis=2))
    box = (max(xs.min() - pad, 0), max(ys.min() - pad, 0),
           min(xs.max() + pad, im.width), min(ys.max() + pad, im.height))
    im.crop(box).save(path, optimize=True)
    _shrink(path)


def patches(path: Path = IMG / "insulated_tee_patches.png") -> None:
    import numpy as np
    build = _gallery()
    from hexmesh.examples.sections import insulated_tee
    scene: dict = {}
    ends: dict = {}

    def inspect(asm):
        scene.update(build.faces(asm)[0])
        for i in asm.open_interfaces():
            ends[i.name] = (np.asarray(i.frame.position), np.asarray(i.frame.normal),
                            np.asarray(i.frame.up))
        f = asm.inlet.frame
        ends["@wall"] = (np.asarray(f.position) + 0.25 * np.asarray(f.normal)
                         + 0.148 * np.asarray(f.up), None, None)

    with tempfile.TemporaryDirectory() as tmp:
        insulated_tee.main(os.path.join(tmp, "t.msh"), inspect=inspect)
    offsets = {"inlet": (-150, -60), "main_end": (130, 60), "branch_end": (130, -40)}
    labels = [(ends[n][0], f"fluid_{n}\nsteel_{n}\ninsulation_{n}", offsets.get(n, (100, 80)))
              for n in ends if n != "@wall"]
    labels.append((ends["@wall"][0], "insulation_wall", (-60, -110)))
    _render_labelled(scene, labels, path,
                     title="The insulated tee's patches: each open end per layer, and the outer wall")


# --------------------------------------------------------------------------
# irregular: the example tee's irregular lines (task 0269)
# --------------------------------------------------------------------------

#: a line's colour by the cells round it
LINE_COLOURS = {3: "#2F6FDF", 5: "#E0542E"}


def irregular(path: Path = IMG / "irregular_lines_tee.png") -> None:
    """The shipped example's equal tee, the cells in front of the main's
    mid-plane cut away, with its irregular lines drawn as tubes coloured
    by the cells round them, and its worst cell marked."""
    import warnings

    import numpy as np
    import vtk
    build = _gallery()
    from hexmesh import Assembly, Session
    from hexmesh.agent.cli import example_path
    from hexmesh.assembly.irregular import irregular_lines
    asm = Assembly.load(str(example_path()))
    with Session("irregular-figure"), warnings.catch_warnings():
        warnings.simplefilter("ignore")
        asm.mesh()
        report = irregular_lines(asm, points=True)
        tee = next(f for f in report["fittings"] if f["type"] == "Tee")
        lo, hi = 0.30, 0.62                              # along the main: the tee and a little
        scene = build.cutaway_scene(asm, {
            "keep": lambda c: (c[:, 1] < 0) & (c[:, 0] > lo) & (c[:, 0] < hi) & (c[:, 2] < 0.2),
            "direction": [0.55, 1.0, 0.45], "up": [0, 0, 1]})
        found = [(d["cells_around"], d["points"]) for d in tee["lines"]]
    points = build.vtk_points(scene["xyz"])
    ren = vtk.vtkRenderer()
    ren.SetBackground(1, 1, 1)
    for key, polys in scene["polys"].items():
        if polys:
            ren.AddActor(build.poly_actor(points, polys, *scene["colours"][key], 0.6))
    for count, pts in found:
        line = vtk.vtkPolyLine()
        vp = vtk.vtkPoints()
        for p in pts:
            vp.InsertNextPoint(*p)
        line.GetPointIds().SetNumberOfIds(len(pts))
        for i in range(len(pts)):
            line.GetPointIds().SetId(i, i)
        cells = vtk.vtkCellArray()
        cells.InsertNextCell(line)
        data = vtk.vtkPolyData()
        data.SetPoints(vp)
        data.SetLines(cells)
        tube = vtk.vtkTubeFilter()
        tube.SetInputData(data)
        tube.SetRadius(0.0018)
        tube.SetNumberOfSides(12)
        mapper = vtk.vtkPolyDataMapper()
        mapper.SetInputConnection(tube.GetOutputPort())
        actor = vtk.vtkActor()
        actor.SetMapper(mapper)
        actor.GetProperty().SetColor(*build.rgb(LINE_COLOURS.get(count, "#7A3FB8")))
        ren.AddActor(actor)
    cam = ren.GetActiveCamera()
    focus = np.array([(lo + hi) / 2, 0.0, 0.03])
    d = np.array([0.55, 1.0, 0.45])
    cam.SetPosition(*(focus + d / np.linalg.norm(d)))
    cam.SetFocalPoint(*focus)
    cam.SetViewUp(0, 0, 1)
    ren.ResetCamera()
    cam.Zoom(1.25)
    # each count's label on its longest line in front of the cut (y > 0), else any
    front = lambda pts: np.mean(pts, axis=0)[1] > 0
    by = {c: max((pts for k, pts in found if k == c),
                 key=lambda pts: (front(pts), len(pts))) for c in sorted({k for k, _ in found})}
    mid = lambda pts: pts[len(pts) // 2]
    labels = [(mid(by[3]), "3 cells round an edge:\nthe O-H core's corners",
               (-120, 110))]
    if 5 in by:
        labels.append((mid(by[5]), "5 cells round an edge:\nthe junction cube's edges",
                       (150, -120)))
    w = tee["worst"]
    labels.append((w["centre"], f"worst cell, scaled Jacobian {w['sj']:.2f},\n"
                                f"touching lines {', '.join(w['touches'])}", (170, 90)))
    _render_labelled(None, labels, path, ren=ren,
                     title="The example tee's irregular lines (hexmesh irregular example)")


# --------------------------------------------------------------------------
# blocks: the tee's blocks before meshing (task 0272)
# --------------------------------------------------------------------------

def blocks(path: Path = IMG / "tee_blocks.png") -> None:
    """The tee example's junction blocks, as ``hexmesh check --blocks``
    writes them (straight edges, no gmsh), those in front of the main's
    mid-plane cut away, each shrunk a little so the blocks show apart,
    coloured by its smallest corner scaled Jacobian; the worst block
    labelled."""
    import numpy as np
    import vtk
    from hexmesh.assembly import block_preview as _blocks
    from hexmesh.examples.fittings import tee
    asm = tee.build()
    asm.validate()
    tee_blocks = [b for b in _blocks.blocks(asm)[0] if b["type"] == "Tee"]
    mid = np.vstack([b["corners"] for b in tee_blocks]).mean(axis=0)
    found = [b for b in tee_blocks if b["corners"].mean(axis=0)[1] >= mid[1] - 1e-9]
    grid = vtk.vtkUnstructuredGrid()
    pts = vtk.vtkPoints()
    sj = vtk.vtkDoubleArray()
    sj.SetName("min_sj")
    for b in found:
        ids = [pts.InsertNextPoint(*p) for p in b["corners"]]
        cell = vtk.vtkHexahedron()
        for i, k in enumerate(ids):
            cell.GetPointIds().SetId(i, k)
        grid.InsertNextCell(cell.GetCellType(), cell.GetPointIds())
        sj.InsertNextValue(b["min_sj"])
    grid.SetPoints(pts)
    grid.GetCellData().SetScalars(sj)
    shrink = vtk.vtkShrinkFilter()
    shrink.SetInputData(grid)
    shrink.SetShrinkFactor(0.88)
    lut = vtk.vtkLookupTable()
    lut.SetTableRange(0.0, 1.0)
    lut.SetHueRange(0.0, 0.62)                       # red (worst) to blue (square)
    lut.Build()
    mapper = vtk.vtkDataSetMapper()
    mapper.SetInputConnection(shrink.GetOutputPort())
    mapper.SetLookupTable(lut)
    mapper.SetScalarRange(0.0, 1.0)
    mapper.SetScalarModeToUseCellData()
    actor = vtk.vtkActor()
    actor.SetMapper(mapper)
    actor.GetProperty().EdgeVisibilityOn()
    actor.GetProperty().SetEdgeColor(*_gallery().rgb(EDGE))
    ren = vtk.vtkRenderer()
    ren.SetBackground(1, 1, 1)
    ren.AddActor(actor)
    bar = vtk.vtkScalarBarActor()
    bar.SetLookupTable(lut)
    bar.SetTitle("worst corner\nscaled Jacobian")
    bar.SetNumberOfLabels(5)
    bar.SetLabelFormat("%.1f")
    bar.UnconstrainedFontSizeOn()
    for prop, size in ((bar.GetTitleTextProperty(), 16), (bar.GetLabelTextProperty(), 15)):
        prop.SetFontSize(size)
        prop.SetColor(*_gallery().rgb(INK))
        prop.ItalicOff()
        prop.ShadowOff()
        prop.BoldOff()
    bar.SetPosition(0.86, 0.12)
    bar.SetWidth(0.1)
    bar.SetHeight(0.7)
    ren.AddActor2D(bar)
    cam = ren.GetActiveCamera()
    cam.SetFocalPoint(*mid)
    cam.SetPosition(*(mid + np.array([0.5, -1.4, 0.8])))
    cam.SetViewUp(0, 0, 1)
    ren.ResetCamera()
    cam.Zoom(1.15)
    w = min(tee_blocks, key=lambda b: b["min_sj"])
    labels = [(w["corners"].mean(axis=0),
               f"worst block: {w['name']}'s block {w['block']},\n"
               f"corner scaled Jacobian {w['min_sj']:.2f}", (-170, -110))]
    _render_labelled(None, labels, path, ren=ren,
                     title="The tee example's blocks before meshing (hexmesh check --blocks)")


# --------------------------------------------------------------------------
# pcf: the isometric beside its mesh
# --------------------------------------------------------------------------

PCF = ROOT / "hexmesh" / "examples" / "applications" / "pcf_line.pcf"


def _iso_renderer(scene: dict):
    """The gallery's renderer of *scene*, seen as a piping isometric:
    east 30° up to the right, north 30° up to the left, up vertical."""
    import numpy as np
    build = _gallery()
    ren = build.scene_renderer(scene, "overview")
    cam = ren.GetActiveCamera()
    centre = np.asarray(cam.GetFocalPoint())
    cam.SetPosition(*(centre + 10 * np.array([1.0, -1.0, 1.0])))
    cam.SetViewUp(0, 0, 1)
    ren.ResetCamera()
    cam.Zoom(1.1)
    return ren


def pcf(path: Path = IMG / "pcf_isometric_and_mesh.png") -> None:
    import numpy as np
    import vtk
    from vtk.util.numpy_support import vtk_to_numpy

    from hexmesh.examples.applications import pcf_line
    from hexmesh.interchange import read_pcf
    scene: dict = {}
    with tempfile.TemporaryDirectory() as tmp:
        pcf_line.main(os.path.join(tmp, "l.msh"), inspect=lambda asm: scene.update(_gallery().faces(asm)[0]))
    ren = _iso_renderer(scene)
    size = (1000, 760)
    win = vtk.vtkRenderWindow()
    win.SetOffScreenRendering(1)
    win.SetMultiSamples(8)
    win.AddRenderer(ren)
    win.SetSize(*size)
    win.Render()
    grab = vtk.vtkWindowToImageFilter()
    grab.SetInput(win)
    grab.Update()
    im = grab.GetOutput()
    w, h, _ = im.GetDimensions()
    pixels = vtk_to_numpy(im.GetPointData().GetScalars()).reshape(h, w, -1)[::-1]
    coord = vtk.vtkCoordinate()
    coord.SetCoordinateSystemToWorld()

    # both panels cropped to the mesh's box, with room for the labels
    ys, xs = np.nonzero((pixels[..., :3] < 245).any(axis=2))
    x0, y0 = max(xs.min() - 120, 0), max(ys.min() - 60, 0)
    x1, y1 = min(xs.max() + 120, w), min(ys.max() + 40, h)
    pixels = pixels[y0:y1, x0:x1]
    h_full = h
    w, h = x1 - x0, y1 - y0

    def screen(p):
        coord.SetValue(*np.asarray(p, dtype=float))
        x, y = coord.GetComputedDoubleDisplayValue(ren)
        return x - x0, h_full - y - y0

    net = read_pcf(str(PCF))
    plt = _matplotlib()
    fig, (left, right) = plt.subplots(1, 2, figsize=(2 * w / 150, h / 150 + 0.5), dpi=150)
    fig.patch.set_facecolor("white")
    for ax in (left, right):
        ax.set_xlim(0, w)
        ax.set_ylim(h, 0)
        ax.set_aspect("equal")
        ax.axis("off")
    right.imshow(pixels, extent=(0, w, h, 0))
    names = {"PIPE": "pipe", "TEE": "tee", "ELBOW": "elbow", "REDUCER-CONCENTRIC": "reducer",
             "VALVE": "valve"}
    for c in net.components:
        a, b = screen(c.start), screen(c.end)
        if c.record_type == "ELBOW" and c.centre is not None:
            k = screen(c.centre)
            left.plot([a[0], k[0], b[0]], [a[1], k[1], b[1]], color=INK, linewidth=2)
            where = k
        else:
            left.plot([a[0], b[0]], [a[1], b[1]], color=INK, linewidth=2)
            where = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        if c.record_type == "TEE" and c.branch is not None:
            m, br = screen(c.centre), screen(c.branch)
            left.plot([m[0], br[0]], [m[1], br[1]], color=INK, linewidth=2)
        left.plot(*zip(a, b), "o", color=INK, markersize=3.5)
        size_mm = f"{c.bore * 1000:.0f}" + (f"→{c.end_bore * 1000:.0f}" if c.end_bore else "")
        if c.record_type == "TEE" and c.branch_bore:
            size_mm += f"×{c.branch_bore * 1000:.0f}"
        left.annotate(f"{names.get(c.record_type, c.record_type.lower())} {size_mm}", where,
                      xytext=(8, -8), textcoords="offset points", fontsize=8.5, color=INK)
    start = screen(net.components[0].start)
    left.annotate("from nozzle N1\n(vessel V-101)", start, xytext=(-10, 18), textcoords="offset points",
                  ha="right", fontsize=8.5, color=INK)
    left.set_title("line.pcf, drawn as an isometric (sizes in mm)", fontsize=11, color=INK)
    right.set_title("its mesh: hexmesh build line.pcf --spec …", fontsize=11, color=INK)
    fig.tight_layout()
    fig.savefig(path, facecolor="white")
    plt.close(fig)
    _crop(path)


# --------------------------------------------------------------------------
# sweep: Running studies' 3 × 3 grid of bends
# --------------------------------------------------------------------------

RADII, ANGLES = (0.15, 0.2, 0.3), (45, 60, 90)       # the page's study file


def sweep(path: Path = IMG / "study_bend_sweep.png") -> None:
    import numpy as np
    import vtk
    from vtk.util.numpy_support import vtk_to_numpy

    from hexmesh import Assembly, Bend, PipeSpec, Session, Straight
    build = _gallery()
    pipe = PipeSpec(n_arc=4).core("fluid", radius=0.05, n_radial=2)
    shots = {}
    with tempfile.TemporaryDirectory() as tmp:
        for r in RADII:
            for a in ANGLES:
                asm = Assembly(pipe, direction=[1, 0, 0], up=[0, 0, 1])
                asm.add(Straight(0.2, n_layers=4))
                asm.add(Bend(radius=r, angle=a, n_layers=8))
                asm.add(Straight(0.2, n_layers=4))
                with Session("variant"):
                    asm.write(os.path.join(tmp, "v.msh"))
                    scene = build.faces(asm)[0]
                ren = build.scene_renderer(scene, "overview")
                cam = ren.GetActiveCamera()
                cam.ParallelProjectionOn()
                cam.SetFocalPoint(0.3, 0, 0.25)                 # one view and scale for all
                cam.SetPosition(0.3 + 0.3, -2.0, 0.25 + 0.6)
                cam.SetViewUp(0, 0, 1)
                cam.SetParallelScale(0.36)
                ren.ResetCameraClippingRange()
                win = vtk.vtkRenderWindow()
                win.SetOffScreenRendering(1)
                win.SetMultiSamples(8)
                win.AddRenderer(ren)
                win.SetSize(420, 360)
                win.Render()
                grab = vtk.vtkWindowToImageFilter()
                grab.SetInput(win)
                grab.Update()
                im = grab.GetOutput()
                w, h, _ = im.GetDimensions()
                shots[r, a] = (vtk_to_numpy(im.GetPointData().GetScalars()).reshape(h, w, -1)[::-1],
                               asm.cell_count())
    plt = _matplotlib()
    fig, axes = plt.subplots(3, 3, figsize=(8.4, 7.6), dpi=150)
    fig.patch.set_facecolor("white")
    for i, r in enumerate(RADII):
        for j, a in enumerate(ANGLES):
            pixels, cells = shots[r, a]
            ax = axes[i][j]
            ax.imshow(np.asarray(pixels))
            ax.set_xticks([])
            ax.set_yticks([])
            for side in ax.spines.values():
                side.set_color("#DDE3EA")
            ax.set_title(f"radius {r} m, {a}°", fontsize=9, color=INK)
    counts = {c for _, c in shots.values()}
    fig.suptitle("One study file, nine variants: bend radius × angle"
                 + (f" ({counts.pop()} cells each)" if len(counts) == 1 else ""), fontsize=11, color=INK)
    fig.tight_layout()
    fig.savefig(path, facecolor="white")
    plt.close(fig)
    _shrink(path)


# --------------------------------------------------------------------------
# helpers shared with the gallery
# --------------------------------------------------------------------------

def _shrink(path: Path) -> None:
    sys.path.insert(0, str(HERE))
    import section_figure
    section_figure.shrink(path)


def _gallery():
    sys.path.insert(0, str(HERE))
    import build
    return build


def main(argv: list[str] | None = None) -> int:
    figures = {"result": result, "patches": patches, "pcf": pcf, "sweep": sweep,
               "irregular": irregular, "blocks": blocks}
    names = argv or list(figures)
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from validation.tools import themes              # the dark twins (task 0240)
    for name in names:
        figures[name]()
        print(f"wrote the {name} figure")
    themes.pair_folder(IMG, skip=("hero", "social"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
