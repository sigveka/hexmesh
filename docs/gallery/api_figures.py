"""Figures for the API reference's geometric entries (task 0231 step 5,
decision 0072 point 5).

Each is drawn from the library's own geometry, so it changes with the
code: the fittings are added to an assembly, and the picture is their
centrelines, each station's outer outline and the open ends, projected on
a plane.  No GMSH is needed::

    python3 docs/gallery/api_figures.py [NAME ...]

with NAME among ``tee``, ``bends``, ``wye``, ``reducer`` (default: all).
They go to ``docs/gallery/img/api_<name>.png``, on a white card so they
read on a light page and a dark one, as the gallery's images do.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
IMG = HERE / "img"
sys.path.insert(0, str(ROOT))                 # hexmesh from this checkout, as build.py does

from hexmesh import (Assembly, Bend, Elbow, MiterBend, PipeSpec, Profile,  # noqa: E402
                     Reducer, Tee, Transition, Wye)
from hexmesh.agent._describe import junction_centre  # noqa: E402
from hexmesh.agent._preview import outline as _preview_outline  # noqa: E402
from hexmesh.core.shape import RectShape  # noqa: E402

INK = "#1B2330"
EDGE = "#55606e"
FILL = "#cfe0f0"
ACCENT = "#c0392b"
SECOND = "#8e6bbf"
FS = 16                    # text size: the page shows the figure ~800 px wide

X, Y, Z = np.eye(3)
SIDE = (X, Z)              # the start frame: normal +x, up +z
PLAN = (X, Y)              # from above (+z): the normal to the right, +y (left) up the screen
END = (-Y, Z)              # looking downstream (along +x): right (-y) right, up (+z) up


def pipe(radius: float = 0.1) -> PipeSpec:
    return PipeSpec(n_arc=8).core("fluid", radius=radius, n_radial=4)


def _matplotlib():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    return plt


# --------------------------------------------------------------------------
# drawing an assembly
# --------------------------------------------------------------------------

def _p2(pts, view) -> np.ndarray:
    e1, e2 = view
    pts = np.atleast_2d(pts)
    return np.stack([pts @ e1, pts @ e2], axis=1)


def _stations(edge):
    """Each centreline polyline of *edge* as (frame, spec, stretch) per
    station.  A junction's run goes from its port to the junction's axis
    point on the port's own axis (an offset branch stays straight)."""
    f, ports = edge.fitting, edge.ports
    if hasattr(f, "path"):
        p = f.path(ports[0].frame, ports[1].frame, ports[0].spec)
        out = []
        for k, fr in enumerate(p.frames):
            spec = ports[0].spec if p.specs is None else p.specs[min(k, len(p.specs) - 1)]
            stretch = p.stretch_at(k) if p.stretch is not None and k < len(p.stretch) else None
            out.append((fr, spec, stretch))
        return [out]
    centre = junction_centre(edge)
    runs = []
    for port in ports:
        fr = port.frame
        foot = fr.position - np.dot(fr.position - centre, fr.normal) * fr.normal
        runs.append([(fr, port.spec, None), (_Shifted(fr, foot), port.spec, None)])
    return runs


class _Shifted:
    """*frame* moved to *position*, its orientation kept."""

    def __init__(self, frame, position):
        self.position = np.asarray(position, float)
        self.normal, self.up, self.right = frame.normal, frame.up, frame.right


def outline(frame, shape, rot: float, stretch=None) -> np.ndarray:
    """*shape*'s outline in *frame*'s plane, as the preview draws it; a
    transition's blended station shape from its sampled boundary.  A
    *stretch* ``(direction, factor)`` gives a mitre cut's ellipse."""
    if hasattr(shape, "to_dict"):
        pts = _preview_outline(frame, shape, rot)
    else:
        uv = np.asarray(shape.boundary)
        r = math.radians(rot)
        c, s_ = math.cos(r), math.sin(r)
        uv = uv @ np.array([[c, s_], [-s_, c]])
        pts = frame.position + uv[:, :1] * frame.right + uv[:, 1:] * frame.up
    if stretch is not None:
        d, k = np.asarray(stretch[0], float), stretch[1]
        rel = pts - frame.position
        pts = frame.position + rel + (k - 1) * np.outer(rel @ d, d)
    return pts


def _band(stations, view):
    """A swept pipe seen from the side: at each station, the outline's two
    points furthest across the projected axis.  None when seen end-on."""
    left, right = [], []
    for fr, spec, stretch in stations:
        axis = _p2(fr.normal, view)[0]
        size = np.linalg.norm(axis)
        if size < 1e-6:                  # seen end-on: its outline covers it
            continue
        n2 = np.array([-axis[1], axis[0]]) / size
        pts = _p2(outline(fr, spec.outlines[-1], spec.rot, stretch), view)
        s = pts @ n2
        left.append(pts[s.argmax()])
        right.append(pts[s.argmin()])
    return np.array(left + right[::-1]) if len(left) > 1 else None


def draw(ax, asm: Assembly, view, *, ghost: bool = False, labels: bool = True,
         colour: str = ACCENT) -> None:
    """*asm* on *ax*: filled pipes, dashed centrelines, the interfaces'
    outlines, and the open ends named by their patch."""
    fill, edge = (("none", SECOND) if ghost else (FILL, INK))
    for e in asm.edges:
        for st in _stations(e):
            band = _band(st, view)
            if band is not None:
                ax.fill(band[:, 0], band[:, 1], facecolor=fill, edgecolor="none",
                        alpha=1.0, zorder=1)
                if ghost:
                    ax.plot(band[:, 0], band[:, 1], color=SECOND, lw=1.2, ls="--", zorder=2)
        for st in _stations(e):
            q = _p2(np.array([fr.position for fr, _, _ in st]), view)
            ax.plot(q[:, 0], q[:, 1], color=edge, lw=0.8, ls=(0, (6, 3)), zorder=3)
    for i in asm.interfaces:
        q = _p2(outline(i.frame, i.spec.outlines[-1], i.spec.rot), view)
        if not ghost:
            ax.fill(q[:, 0], q[:, 1], facecolor=FILL, edgecolor="none", zorder=1)
        ax.plot(q[:, 0], q[:, 1], color=edge, lw=1.4, zorder=4)
    if labels:
        names = port_labels(asm)
        for i in asm.open_interfaces():
            p = _p2(i.frame.position, view)[0]
            d = _p2(i.frame.normal * (1 if i is not asm.interfaces[0] else -1), view)[0]
            off = d / np.linalg.norm(d) * 0.07 if np.linalg.norm(d) > 1e-9 else np.zeros(2)
            ax.annotate(names.get(asm.patch_name(i), asm.patch_name(i)), p + off, color=colour, ha="center", va="center",
                        fontsize=FS, weight="bold", zorder=6)


def port_labels(asm: Assembly) -> dict[str, str]:
    """The open ends' default names (``port1``, ``port2`` …) → the
    fitting's own ``port_names`` (``run``/``branch``, ``left``/``right``),
    as the entries' *Returns* name them.  A figure has one fitting."""
    out = {}
    for e in asm.edges:
        names = getattr(type(e.fitting), "port_names", ())
        if len(names) > 1:
            out.update({f"port{k + 1}": n for k, n in enumerate(names)})
    return out


def _frame(ax, title: str) -> None:
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(title, color=INK, fontsize=FS + 1, family="monospace", loc="left", pad=14)
    ax.margins(0.12)


def dim(ax, a, b, text: str, *, offset=(0.0, 0.0), colour: str = INK) -> None:
    """A dimension arrow from *a* to *b* (2-D), labelled at its middle."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    ax.plot([a[0], b[0]], [a[1], b[1]], alpha=0)       # in the limits, or the arrow is clipped
    ax.annotate("", b, a, arrowprops=dict(arrowstyle="<->", color=colour, lw=1.1,
                                          shrinkA=0, shrinkB=0), zorder=7)
    m = (a + b) / 2 + np.asarray(offset)
    ax.text(m[0], m[1], text, color=colour, ha="center", va="center", fontsize=FS,
            family="monospace", zorder=8,
            bbox=dict(facecolor="white", edgecolor="none", pad=1.0, alpha=0.85))


def angle_arc(ax, centre, start_deg: float, end_deg: float, r: float, text: str,
              colour: str = ACCENT, *, arrowhead: bool = False) -> None:
    """An arc about *centre* from *start_deg* to *end_deg*, labelled at its
    middle; with *arrowhead*, an arrow at its end (the direction of travel)."""
    t = np.radians(np.linspace(start_deg, end_deg, 40))
    c = np.asarray(centre, float)
    xs, ys = c[0] + r * np.cos(t), c[1] + r * np.sin(t)
    ax.plot(xs, ys, color=colour, lw=1.3, zorder=7)
    if arrowhead:
        ax.annotate("", (xs[-1], ys[-1]), (xs[-4], ys[-4]), zorder=7,
                    arrowprops=dict(arrowstyle="-|>", color=colour, lw=1.3,
                                    shrinkA=0, shrinkB=0, mutation_scale=18))
    tm = math.radians((start_deg + end_deg) / 2)
    ax.text(c[0] + 1.35 * r * math.cos(tm), c[1] + 1.35 * r * math.sin(tm), text,
            color=colour, ha="center", va="center", fontsize=FS, family="monospace", zorder=8)


def arrow(ax, a, b, text: str = "", colour: str = ACCENT) -> None:
    ax.annotate(text, np.asarray(b, float), np.asarray(a, float), color=colour, fontsize=FS,
                family="monospace", ha="center", va="center",
                arrowprops=dict(arrowstyle="-|>", color=colour, lw=1.3), zorder=7)


def save(fig, name: str) -> Path:
    path = IMG / f"api_{name}.png"
    fig.patch.set_facecolor("white")
    fig.savefig(path, dpi=110, facecolor="white", bbox_inches="tight", pad_inches=0.25,
                metadata={"Software": None})
    _plt.close(fig)
    return path


_plt = _matplotlib()


# --------------------------------------------------------------------------
# the figures
# --------------------------------------------------------------------------

def tee() -> Path:
    fig, axs = _plt.subplots(2, 2, figsize=(12, 10))
    axs = axs.ravel()
    R, r, L, B = 0.1, 0.06, 0.4, 0.35

    a = Assembly(pipe(R), axial_cell=0.04)
    a.add(Tee(run_length=L, branch_length=B, branch_radius=r))
    draw(axs[0], a, SIDE)
    dim(axs[0], (0, -R - 0.06), (L, -R - 0.06), "run_length")
    dim(axs[0], (L + r + 0.06, 0), (L + r + 0.06, B), "branch_length", offset=(0.16, 0.05))
    dim(axs[0], (L - r, B - 0.04), (L + r, B - 0.04), "")
    axs[0].text(L - r - 0.02, B - 0.04, "2·branch_radius", color=INK, ha="right", va="center",
                fontsize=FS, family="monospace")
    axs[0].plot([L], [B + 0.17], alpha=0)
    _frame(axs[0], "Tee(run_length, branch_length,\n    branch_radius)")

    a = Assembly(pipe(R), axial_cell=0.04)
    a.add(Tee(run_length=L, branch_length=B, branch_radius=r, angle=60))
    draw(axs[1], a, SIDE)
    angle_arc(axs[1], (L, 0), 0, 60, 0.16, "angle")
    _frame(axs[1], "Tee(…, angle=60)\nthe branch leans downstream")

    h = 0.03
    a = Assembly(pipe(R), axial_cell=0.04)
    a.add(Tee(run_length=L, branch_length=B, branch_radius=r, offset=h))
    draw(axs[2], a, END, labels=False)
    q = _p2(a.interfaces[-1].frame.position, END)[0]
    dim(axs[2], (0, B + 0.06), (q[0], B + 0.06), "offset", offset=(0, 0.04))
    axs[2].plot([0, 0], [0, B + 0.06], color=EDGE, lw=0.8, ls=":")
    _frame(axs[2], "Tee(…, offset=h)\nlooking downstream")

    a = Assembly(pipe(R), axial_cell=0.04)
    a.add(Tee(run_length=L, branch_length=B, branch_radius=r))
    draw(axs[3], a, END, ghost=True, labels=False)
    a = Assembly(pipe(R), axial_cell=0.04)
    a.add(Tee(run_length=L, branch_length=B, branch_radius=r, roll=90))
    draw(axs[3], a, END, labels=False)
    angle_arc(axs[3], (0, 0), 90, 0, 0.2, "roll")
    axs[3].text(-r - 0.03, B - 0.03, "roll=0:\nup", color=SECOND, ha="right", fontsize=FS)
    axs[3].text(B, -0.15, "roll=90: right", color=INK, ha="center", fontsize=FS)
    _frame(axs[3], "Tee(…, roll=90)\nlooking downstream")
    return save(fig, "tee")


def bends() -> Path:
    fig, axs = _plt.subplots(3, 2, figsize=(11, 14))
    axs = axs.ravel()
    R, Rb = 0.1, 0.4

    a = Assembly(pipe(R), axial_cell=0.04)
    a.add(Bend(Rb, 90))
    draw(axs[0], a, SIDE)
    dim(axs[0], (0, Rb), (Rb * math.cos(math.radians(-20)), Rb + Rb * math.sin(math.radians(-20))),
        "radius", offset=(0.0, 0.04))
    angle_arc(axs[0], (0, Rb), -90, -20, 0.1, "")
    axs[0].text(0.02, Rb - 0.15, "angle", color=ACCENT, fontsize=FS, family="monospace")
    axs[0].plot([0], [Rb], "o", color=INK, ms=3)
    _frame(axs[0], "Bend(radius, angle)")

    a = Assembly(pipe(R), axial_cell=0.04)
    a.add(Bend(Rb, 90))
    draw(axs[1], a, END, ghost=True, labels=False)
    a = Assembly(pipe(R), axial_cell=0.04)
    a.add(Bend(Rb, 90, roll=90))
    draw(axs[1], a, END, labels=False)
    angle_arc(axs[1], (0, 0), 90, 0, 0.2, "roll")
    axs[1].text(-R - 0.03, Rb, "roll=0:\nup", color=SECOND, ha="right", fontsize=FS)
    axs[1].text(Rb, -R - 0.08, "roll=90: right", color=INK, ha="center", fontsize=FS)
    _frame(axs[1], "Bend(…, roll=90)\nlooking downstream")

    for ax, schedule in ((axs[2], "long"), (axs[3], "short")):
        a = Assembly(pipe(R), axial_cell=0.04)
        a.add(Elbow(90, schedule))
        draw(ax, a, SIDE)
        rad = a.edges[0].fitting.radius(a.edges[0].ports[0].spec)
        D = 2 * R
        if True:
            dim(ax, (0, rad), (rad * math.cos(math.radians(-45)),
                               rad + rad * math.sin(math.radians(-45))),
                f"{rad / D:g} D", offset=(0.03, 0.03))
            ax.plot([0], [rad], "o", color=INK, ms=3)
        _frame(ax, f'Elbow(90, "{schedule}")')

    for ax, n in ((axs[4], 1), (axs[5], 3)):
        a = Assembly(pipe(R), axial_cell=0.04)
        a.add(MiterBend(Rb, 90, n_cuts=n))
        draw(ax, a, SIDE)
        _frame(ax, f"MiterBend(radius, 90, n_cuts={n})")
    return save(fig, "bends")


def wye() -> Path:
    fig, axs = _plt.subplots(1, 2, figsize=(12, 5.5), gridspec_kw={"width_ratios": [1.6, 1]})
    R, L, B = 0.1, 0.4, 0.6

    a = Assembly(pipe(R), axial_cell=0.04)
    a.add(Wye(angle=60, run_length=L, branch_length=B))
    draw(axs[0], a, PLAN)
    angle_arc(axs[0], (L, 0), -30, 30, 0.2, "angle")
    dim(axs[0], (0, -R - 0.07), (L, -R - 0.07), "run_length")
    c = math.cos(math.radians(30)), math.sin(math.radians(30))
    dim(axs[0], (L - 0.09 * c[1], 0.09 * c[0]),
        (L + B * c[0] - 0.09 * c[1], B * c[1] + 0.09 * c[0]), "branch_length",
        offset=(-0.05, 0.06))
    _frame(axs[0], "Wye(angle=60, run_length, branch_length)\nseen from above")

    # one outline per state: the inlet, then each state's two outlets, named
    a = Assembly(pipe(R), axial_cell=0.04)
    a.add(Wye(angle=60, run_length=L, branch_length=B))
    i0 = a.interfaces[0]
    q = _p2(outline(i0.frame, i0.spec.outlines[-1], i0.spec.rot), END)
    axs[1].fill(q[:, 0], q[:, 1], facecolor=FILL, edgecolor=INK, lw=1.4, zorder=4)
    for roll, colour, ls in ((0, SECOND, "--"), (90, INK, "-")):
        a = Assembly(pipe(R), axial_cell=0.04)
        a.add(Wye(angle=60, run_length=L, branch_length=B, roll=roll))
        names = port_labels(a)
        for i in a.open_interfaces()[1:]:
            q = _p2(outline(i.frame, i.spec.outlines[-1], i.spec.rot), END)
            axs[1].plot(q[:, 0], q[:, 1], color=colour, lw=1.4, ls=ls, zorder=4)
            p = _p2(i.frame.position, END)[0]
            if abs(p[0]) > abs(p[1]):           # left or right of the inlet: beyond it
                out, ha = p / np.linalg.norm(p) * (np.linalg.norm(p) + 0.19), "center"
            else:                                 # above or below: beside it, clear of the title
                out, ha = p + np.array([0.14, 0.0]), "left"
            axs[1].text(out[0], out[1], f"{names[a.patch_name(i)]}\nroll={roll}", color=colour,
                        ha=ha, va="center", fontsize=FS - 2, zorder=8)
    # left's path, from roll=0 (screen left) to roll=90 (up): clockwise here
    angle_arc(axs[1], (0, 0), 170, 100, 0.3, "", arrowhead=True)
    axs[1].text(-0.27, 0.27, "roll", color=ACCENT, ha="right", va="bottom", fontsize=FS,
                family="monospace")
    _frame(axs[1], "Wye(…, roll=90)\nlooking downstream")
    return save(fig, "wye")


def reducer() -> Path:
    fig, axs = _plt.subplots(2, 2, figsize=(12, 7.5))
    axs = axs.ravel()
    R, L = 0.1, 0.5

    a = Assembly(pipe(R), axial_cell=0.04)
    a.add(Reducer(pipe(0.06), length=L, n_layers=10))
    draw(axs[0], a, SIDE)
    dim(axs[0], (0, -R - 0.05), (L, -R - 0.05), "length")
    _frame(axs[0], "Reducer(outlet, length)\na cone")

    a = Assembly(pipe(R), axial_cell=0.04)
    a.add(Reducer(pipe(R), length=L, n_layers=40, profile=Profile.cosine(0.25)))
    draw(axs[1], a, SIDE)
    _frame(axs[1], "Reducer(…, profile=\n    Profile.cosine(0.25))")

    duct = PipeSpec(n_arc=8).core("fluid", shape=RectShape(0.12, 0.07, n_width=8, n_height=8),
                                  n_radial=4, layout="oh")
    a = Assembly(pipe(R), axial_cell=0.04)
    a.add(Transition(duct, length=L, n_layers=12))
    draw(axs[2], a, PLAN)
    _frame(axs[2], "Transition(outlet, length)\nseen from above")
    draw(axs[3], a, END, labels=False)
    axs[3].text(0, -0.13, "inlet circle,\noutlet rectangle", color=INK, ha="center", va="top",
                fontsize=FS)
    _frame(axs[3], "looking downstream")
    return save(fig, "reducer")


FIGURES = {"tee": tee, "bends": bends, "wye": wye, "reducer": reducer}


def main(argv: list[str]) -> int:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from validation.tools import themes              # the dark twins (task 0240)
    for name in argv or list(FIGURES):
        path = FIGURES[name]()
        themes.dark_png(path)
        print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
