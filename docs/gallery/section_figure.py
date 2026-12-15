"""The annotated cross-section picture of the README's insulated tee.

Task 0219 (decision 0067 point 7).  Drawn from the mesh, so it changes
when the example does.  The gallery (``docs/gallery/build.py``) calls
:func:`draw` when it renders ``sections.insulated_tee``; on its own::

    python3 docs/gallery/section_figure.py

writes ``docs/gallery/img/insulated_tee_section_annotated.png`` and
``insulated_section_densities.png`` (the same section at ``refined(1)``
and ``refined(2)``, side by side; task 0225, for *Concepts*).  One
image on its own white card, so it reads on a light page and a dark one.

The labels: the core's H square and its O ring, the two shells, one
arc's ``n_arc`` cells, each layer's ``n_radial``, the four structural
corners.  They are read from the mesh, not typed in: a change to the
example's counts changes the labels.
"""

from __future__ import annotations

import os
import sys
import tempfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "img" / "insulated_tee_section_annotated.png"
DENSITIES = HERE / "img" / "insulated_section_densities.png"
EXAMPLE = "sections.insulated_tee"

# the gallery's material colours (build.py PALETTE), the core square lighter
FILL = {"fluid": "#3b7dd8", "steel": "#d9822b", "insulation": "#5aa469"}
SQUARE = "#8db6ec"
EDGE = "#55606e"
INK = "#1B2330"
MARK = "#b3202a"          # the arc and corners: decision 0065's sienna


def shrink(path: Path) -> None:
    """256 colours, optimized: a third of the size, no visible change."""
    from PIL import Image
    Image.open(path).convert("RGB").quantize(256, method=Image.Quantize.MEDIANCUT).save(path, optimize=True)


def _plane(scene):
    import numpy as np
    n = scene["normal"] / np.linalg.norm(scene["normal"])
    up = scene["up"] / np.linalg.norm(scene["up"])
    side = np.cross(up, n)
    rel = scene["xyz"] - scene["position"]
    return np.stack([rel @ side, rel @ up], axis=1)


def square_cells(asm, scene: dict) -> list:
    """The core's H patch: the core surface nearest the centre, as cells."""
    import gmsh
    import numpy as np
    index = {}
    tags, _, _ = gmsh.model.mesh.getNodes()
    index = {int(t): i for i, t in enumerate(tags)}
    uv = _plane(scene)
    _, cs = next(iter(asm.inlet.face.layers))
    best = None
    for s in cs.surfaces:
        cells = []
        for t, conn in zip(*gmsh.model.mesh.getElements(2, s)[::2]):
            k = gmsh.model.mesh.getElementProperties(t)[3]
            cells += [[index[int(v)] for v in e] for e in np.asarray(conn).reshape(-1, k)]
        r = float(np.mean([np.hypot(*uv[v]) for q in cells for v in q]))
        if best is None or r < best[0]:
            best = (r, cells)
    return best[1]


def draw(scene: dict, path: Path = OUT) -> None:
    """Write the annotated picture of *scene*: build.py's section scene,
    with ``square`` from :func:`square_cells`."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    from matplotlib.patches import Polygon

    uv = _plane(scene)
    polys = scene["polys"]
    core = scene["materials"][0]

    # The H square's corners are the core's nodes in exactly 3 cells; the
    # structural corners on the outer circle lie on the same radial lines.
    in_square = [sorted(q) for q in scene["square"]]
    valence = Counter(v for q in polys[core] for v in q)
    corners = [v for v, k in valence.items() if k == 3]
    r_sq = max(float(np.hypot(*uv[v])) for v in corners)
    n_side = round(np.sqrt(len(in_square)))

    fig, ax = plt.subplots(figsize=(10, 4.6), dpi=150)
    fig.patch.set_facecolor("white")
    for name, ps in polys.items():
        for q in ps:
            sq = name == core and sorted(q) in in_square
            ax.add_patch(Polygon(uv[q], closed=True, facecolor=SQUARE if sq else FILL.get(name, "#cccccc"),
                                 edgecolor=EDGE, linewidth=0.5))

    R = float(np.max(np.hypot(uv[:, 0], uv[:, 1])[[v for ps in polys.values() for q in ps for v in q]]))
    # one arc of the outer circle, between two structural corners
    angles = sorted(float(np.arctan2(*uv[v][::-1])) for v in corners)
    a0, a1 = angles[0], angles[1]
    t = np.linspace(a0, a1, 60)
    ax.plot(R * 1.035 * np.cos(t), R * 1.035 * np.sin(t), color=MARK, linewidth=2.5,
            solid_capstyle="round")
    for a in angles:
        ax.plot([R * np.cos(a)], [R * np.sin(a)], "o", markersize=7, markerfacecolor=MARK,
                markeredgecolor="white", markeredgewidth=1.2, zorder=5)

    # a ring has 4 × n_arc cells per radial layer
    n_arc = n_side
    counts = {name: len(ps) // (4 * n_arc) for name, ps in polys.items()}
    counts[core] = (len(polys[core]) - len(in_square)) // (4 * n_arc)

    # radii of each layer's outer edge, for the leader lines
    outer = {name: float(np.max(np.hypot(*uv[sorted({v for q in ps for v in q})].T)))
             for name, ps in polys.items()}
    names = list(polys)
    inner = {names[0]: r_sq}
    for a, b in zip(names, names[1:]):
        inner[b] = outer[a]

    style = dict(fontsize=10.5, color=INK, va="center")
    arrow = dict(arrowstyle="-", color=INK, linewidth=0.8, shrinkA=2, shrinkB=0)
    lx = R * 1.3

    ax.annotate(f"core's H square: {n_side} × {n_side} cells\n(n_arc × n_arc)",
                xy=(-r_sq * 0.25, 0), xytext=(-lx, -R * 0.05), ha="right", arrowprops=arrow, **style)
    mid = lambda name: 0.5 * (inner[name] + outer[name])  # noqa: E731
    ang = np.radians(-28)
    ax.annotate(f"core's O ring ({core}): n_radial = {counts[core]}",
                xy=(mid(core) * np.cos(ang), mid(core) * np.sin(ang)),
                xytext=(lx, -R * 0.55), ha="left", arrowprops=arrow, **style)
    for name, y in zip(names[1:], (-R * 0.15, R * 0.25)):
        a = np.radians(-8 if y < 0 else 12)
        ax.annotate(f"shell ({name}): n_radial = {counts[name]}",
                    xy=(mid(name) * np.cos(a), mid(name) * np.sin(a)),
                    xytext=(lx, y), ha="left", arrowprops=arrow, **style)
    am = 0.5 * (a0 + a1)
    ax.annotate(f"one arc: n_arc = {n_arc} cells",
                xy=(R * 1.035 * np.cos(am), R * 1.035 * np.sin(am)),
                xytext=(-lx, -R * 0.95), ha="right", arrowprops=arrow, **style)
    ac = angles[-1]
    ax.annotate("a structural corner (4 in all)",
                xy=(R * np.cos(ac), R * np.sin(ac)),
                xytext=(-lx, R * 0.95) if np.cos(ac) < 0 else (lx, R * 1.1),
                ha="right" if np.cos(ac) < 0 else "left", arrowprops=arrow, **style)

    ax.set_xlim(-R * 2.75, R * 3.25)
    ax.set_ylim(-R * 1.15, R * 1.15)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.subplots_adjust(0, 0, 1, 1)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, facecolor="white")
    plt.close(fig)
    shrink(path)


def _section_of(asm, tmp: str) -> dict:
    """Mesh *asm* in a session of its own; its inlet section's scene."""
    import build

    from hexmesh import Session
    with Session("section"):
        asm.write(os.path.join(tmp, "s.msh"))
        return build.faces(asm)[1]


def draw_densities(path: Path = DENSITIES) -> None:
    """The README tee's section, as built, and refined(2): side by side."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon

    from hexmesh import Assembly, PipeSpec, Straight
    pipe = (PipeSpec(n_arc=6).core("fluid", radius=0.1, n_radial=5, first_cell=0.01)
            .shell("steel", dR=0.008, n_radial=2).shell("insulation", dR=0.04, n_radial=3))
    fig, axes = plt.subplots(1, 2, figsize=(9, 4.8), dpi=150)
    fig.patch.set_facecolor("white")
    with tempfile.TemporaryDirectory() as tmp:
        for ax, k in zip(axes, (1, 2)):
            asm = Assembly(pipe, direction=[1, 0, 0], up=[0, 0, 1])
            asm.add(Straight(0.1, n_layers=1))
            asm = asm.refined(k)
            scene = _section_of(asm, tmp)
            uv = _plane(scene)
            n = 0
            for name, ps in scene["polys"].items():
                for q in ps:
                    ax.add_patch(Polygon(uv[q], closed=True, facecolor=FILL.get(name, "#cccccc"),
                                         edgecolor=EDGE, linewidth=0.4))
                n += len(ps)
            r = 0.148 * 1.04
            ax.set_xlim(-r, r)
            ax.set_ylim(-r, r)
            ax.set_aspect("equal")
            ax.axis("off")
            title = "as written" if k == 1 else f"refined({k}): every count × {k}"
            ax.set_title(f"{title}\n{n} cells in the section", fontsize=11, color=INK)
    fig.subplots_adjust(0.01, 0.01, 0.99, 0.88, wspace=0.05)
    fig.savefig(path, facecolor="white")
    plt.close(fig)
    shrink(path)


def main() -> int:
    import importlib
    sys.path.insert(0, str(HERE))
    import build                                     # the gallery's section scene

    module = importlib.import_module(f"hexmesh.examples.{EXAMPLE}")
    scene: dict = {}

    def inspect(asm):
        scene.update(build.faces(asm)[1])
        scene["square"] = square_cells(asm, scene)

    with tempfile.TemporaryDirectory() as tmp:
        module.main(os.path.join(tmp, "insulated_tee.msh"), inspect=inspect)
    draw(scene)
    print(f"wrote {OUT.relative_to(HERE.parents[1])}")
    draw_densities()
    print(f"wrote {DENSITIES.relative_to(HERE.parents[1])}")
    from validation.tools import themes              # the dark twins (task 0240)
    for path in (OUT, DENSITIES):
        themes.dark_png(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
