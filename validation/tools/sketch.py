"""Each case's geometry as a dimensioned 2-D sketch, from its assembly
(task 0199 step 3): ``validation/<case>/img/sketch.svg``.

The stations of every fitting's path (``fitting.path``) are projected on
the plane the network lies in; each layer's outline is drawn as its two
walls in that plane, and the drawing is dimensioned from the fittings:
the inlet's diameter(s), each straight's length, a bend's radius and
angle, a reducer's diameters.  Lengths are given in metres and in inlet
diameters D.  The sketch carries a hash of the case's ``mesh.py`` in its
description, so a changed geometry shows as stale (``stale``).

    python3 -m validation.tools.sketch [case ...]
"""
from __future__ import annotations

import hashlib
import importlib.util
import math
import re
import sys
from pathlib import Path

import numpy as np
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


where = _load("cases", "validation/tools/cases.py")
themes = _load("themes", "validation/tools/themes.py")

SKETCH = "img/sketch.svg"
#: the builder's arguments where its defaults don't give the case's geometry
#: (the geometry is the same at every level; the first is drawn)
ARGS: dict[str, tuple] = {
    "poiseuille": (1,), "heated_rod": ("uniform", 1), "layered_conduction": (1,),
    "womersley": (1,), "rect_duct": (2.0,), "turbulent_pipe": ("lowre_550",),
    "kth_duct": ("ebrsm_ar3",),
}
#: cases with no 2-D sketch: mms meshes every fitting, and the helical
#: pipe's coil doesn't project on a plane (its README shows the coil)
SKIP = {"mms", "helical_pipe"}
SVG_SHA = re.compile(r"hexmesh source-sha256 ([0-9a-f]{64})")
INK, WALL, DIM = "#222222", "#0072b2", "#555555"
INNER, BG = "#7fb1d6", "#FFFFFF"
#: the sketch's colours in each theme (task 0240): ink, outer wall, dimension
#: lines, inner layers' walls, ground
SKETCH_COLOURS = {"light": ("#222222", "#0072b2", "#555555", "#7fb1d6", "#FFFFFF"),
                  "dark": ("#E6EDF3", "#56B4E9", "#9DA7B3", "#3D6D91", "#0D1117")}


def _use(theme: str) -> None:
    """Draw in *theme*'s colours."""
    global INK, WALL, DIM, INNER, BG
    INK, WALL, DIM, INNER, BG = SKETCH_COLOURS[theme]


def _mesh_module(case: str):
    path = where.path(case, ROOT) / "mesh.py"
    spec = importlib.util.spec_from_file_location(f"{case}_mesh_sketch", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def source_sha(case: str) -> str:
    return hashlib.sha256((where.path(case, ROOT) / "mesh.py").read_bytes()).hexdigest()


def cases() -> list[str]:
    out = []
    for p in sorted((ROOT / "validation").glob("*/mesh.py")):
        if p.parent.name not in SKIP and re.search(r"^(def assembly\b|.*\bassembly = )",
                                                    p.read_text(encoding="utf-8"), re.M):
            out.append(p.parent.name)
    return out


def assembly(case: str):
    return _mesh_module(case).assembly(*ARGS.get(case, ()))


def _half(shape, frame, q3) -> float:
    """The outline's half-extent along the in-plane direction *q3*."""
    if hasattr(shape, "radius"):
        return float(shape.radius)
    return float(abs(shape.half_w * np.dot(frame.right, q3)) + abs(shape.half_h * np.dot(frame.up, q3)))


def _plane(points: np.ndarray, frame) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Origin and in-plane axes: e1 the inlet's direction (the flow runs
    left to right), e2 across it in the network's plane (``up`` for a
    straight run), turned so the network lies on its positive side."""
    o = points[0]
    e1 = np.asarray(frame.normal, float)
    rest = points - o
    rest = rest - np.outer(rest @ e1, e1)
    _, sv, vt = np.linalg.svd(rest)
    e2 = vt[0] if sv[0] > 1e-9 * (np.ptp(points @ e1) or 1.0) else np.asarray(frame.up, float)
    e2 = e2 - np.dot(e2, e1) * e1
    e2 /= np.linalg.norm(e2)
    if (rest @ e2).sum() < 0:
        e2 = -e2
    if np.ptp(points @ e2) > np.ptp(points @ e1):      # wider than tall: the inlet from above
        e1, e2 = e2, -e1
    return o, e1, e2


def _stations(asm):
    """Per sweep edge: (edge, [(frame, spec)]) along its path."""
    out = []
    for edge in asm.edges:
        src, *outs = edge.ports
        if len(outs) != 1 or not hasattr(edge.fitting, "path"):
            continue
        p = edge.fitting.path(src.frame, outs[0].frame, src.spec)
        specs = p.specs or [None] * len(p.frames)
        out.append((edge, [(f, s or src.spec) for f, s in zip(p.frames, specs)]))
    return out


def _dim(ax, a, b, text, off, *, size=7.0):
    """A dimension line from *a* to *b* (2-D), offset by *off* across it."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    t = b - a
    n = np.array([-t[1], t[0]]) / (np.linalg.norm(t) or 1.0)
    pa, pb = a + off * n, b + off * n
    for p, q in ((a, pa), (b, pb)):
        ax.plot([p[0], q[0] + 0.15 * off * n[0]], [p[1], q[1] + 0.15 * off * n[1]],
                color=DIM, linewidth=0.5)
    ax.annotate("", pb, pa, arrowprops=dict(arrowstyle="<|-|>", color=DIM, linewidth=0.7,
                                            mutation_scale=7, shrinkA=0, shrinkB=0))
    m = (pa + pb) / 2 + 0.25 * off * n
    ang = math.degrees(math.atan2(t[1], t[0]))
    if ang > 90 or ang < -90:
        ang += 180
    ax.text(m[0], m[1], text, rotation=ang, ha="center", va="center", fontsize=size,
            color=INK, rotation_mode="anchor",
            bbox=dict(boxstyle="square,pad=0.15", facecolor=BG, edgecolor="none"))


def _len(x: float, d: float, unit: str = "D") -> str:
    return f"{x:.4g} m = {x / d:.3g} {unit}" if d else f"{x:.4g} m"


def draw(case: str, out: Path | None = None, theme: str = "light") -> Path | None:
    """Write the case's sketch in *theme* (``img/sketch.svg``, or
    ``img/sketch-dark.svg``); None for a case with no assembly."""
    if case in SKIP or not (where.path(case, ROOT) / "mesh.py").exists():
        return None
    _use(theme)
    try:
        with themes.mpl_theme(theme):
            return _draw(case, out, theme)
    finally:
        _use("light")


def _draw(case: str, out: Path | None, theme: str) -> Path | None:
    asm = assembly(case)
    first = asm.interfaces[0]
    runs = _stations(asm)
    pts = np.array([f.position for _, st in runs for f, _ in st], float)
    o, e1, e2 = _plane(pts, first.frame)

    def p2(x):
        x = np.asarray(x, float) - o
        return np.array([np.dot(x, e1), np.dot(x, e2)])

    outer = first.spec.outlines[-1]
    round_ = hasattr(outer, "radius")
    # a rectangle's lengths in hydraulic diameters, 4A/P
    d_in = 2 * outer.radius if round_ else \
        4 * outer.half_w * outer.half_h / (outer.half_w + outer.half_h)
    unit = "D" if round_ else "D_h"
    span = float(np.ptp(pts @ e1)) or d_in
    fig = Figure(figsize=(7.0, 2.6), dpi=100, facecolor=BG)
    FigureCanvasAgg(fig)
    ax = fig.subplots()
    names = list(first.spec.layer_names)
    n_layers = len(first.spec.outlines)
    for _, st in runs:
        for li in range(n_layers):
            lo, hi = [], []
            for f, s in st:
                c = p2(f.position)
                t = np.dot(f.normal, e1) * np.array([1.0, 0]) + np.dot(f.normal, e2) * np.array([0, 1.0])
                t /= np.linalg.norm(t) or 1.0
                q = np.array([-t[1], t[0]])
                q3 = q[0] * e1 + q[1] * e2
                h = _half(s.outlines[li], f, q3)
                lo.append(c - h * q)
                hi.append(c + h * q)
            lw = 1.4 if li == n_layers - 1 else 0.7
            for line in (lo, hi):
                xy = np.array(line)
                ax.plot(xy[:, 0], xy[:, 1], color=WALL if li == n_layers - 1 else INNER,
                        linewidth=lw, solid_capstyle="butt")
    # the centreline
    for _, st in runs:
        xy = np.array([p2(f.position) for f, _ in st])
        ax.plot(xy[:, 0], xy[:, 1], color=DIM, linewidth=0.5, linestyle=(0, (6, 2, 1, 2)))
    # ends
    for i, iface in enumerate(asm.interfaces):
        if iface.name is None and i not in (0, len(asm.interfaces) - 1):
            continue
        c = p2(iface.frame.position)
        h = _half(iface.spec.outlines[-1], iface.frame, e2)
        ax.plot([c[0], c[0]], [c[1] - h, c[1] + h], color=WALL, linewidth=0.6, linestyle=":")
    # dimensions: lengths above each straight, the section left of the inlet
    gap = 0.06 * max(span, d_in)
    c0 = p2(first.frame.position)
    rows = []
    for k, sh in enumerate(first.spec.outlines):
        size = (f"Ø {2 * sh.radius:.4g} m" if hasattr(sh, "radius")
                else f"{2 * sh.half_w:.4g} m × {2 * sh.half_h:.4g} m")
        rows.append(f"{names[k]}: {size}" if n_layers > 1 else
                    f"D = {size.lstrip('Ø ')}" if round_ else f"{size}, D_h = {d_in:.4g} m")
    t0 = p2(first.frame.position + first.frame.normal) - c0          # the inlet's direction
    t0 /= np.linalg.norm(t0)
    q0 = np.array([-t0[1], t0[0]])
    back = c0 - 0.4 * gap * t0
    across = _half(outer, first.frame, q0[0] * e1 + q0[1] * e2)      # the drawn half-section
    ax.annotate("", back + q0 * across, back - q0 * across, annotation_clip=False,
                arrowprops=dict(arrowstyle="<|-|>", color=DIM, linewidth=0.7,
                                mutation_scale=7, shrinkA=0, shrinkB=0))
    at = c0 - 0.7 * gap * t0
    ax.text(at[0], at[1], "\n".join(rows), fontsize=7, color=INK, linespacing=1.4,
            ha="right" if t0[0] > 0.5 else "left" if t0[0] < -0.5 else "center",
            va="bottom" if t0[1] < -0.5 else "top" if t0[1] > 0.5 else "center")
    for edge, st in runs:
        kind = type(edge.fitting).__name__
        a, b = p2(st[0][0].position), p2(st[-1][0].position)
        h0 = _half(st[0][1].outlines[-1], st[0][0], e2)
        m = p2(st[len(st) // 2][0].position)
        if kind == "Straight":
            if np.linalg.norm(b - a) > 0.02 * span:
                _dim(ax, a, b, _len(edge.fitting.length, d_in, unit), h0 + gap)
        elif kind == "Bend":
            u = m - (a + b) / 2
            u = u / (np.linalg.norm(u) or 1.0)
            at = m + u * (h0 + 0.5 * gap)
            ax.text(at[0], at[1], f"bend: R = {_len(edge.fitting.radius, d_in, unit)}, "
                    f"{edge.fitting.angle:g}°", fontsize=7, color=INK,
                    ha="left" if u[0] > 0.2 else "right" if u[0] < -0.2 else "center",
                    va="bottom" if u[1] > 0.2 else "top" if u[1] < -0.2 else "center")
        else:
            hs = [2 * _half(s.outlines[-1], f, e2) for f, s in st]
            j = int(np.argmin(hs))
            length = edge.fitting.centreline_length(st[0][0], st[0][1])
            text = (f"{kind.lower()}: {_len(length, d_in, unit)} long, narrowest "
                    f"{hs[j]:.4g} m = {hs[j] / d_in:.3g} {unit}" if max(hs) - min(hs) > 1e-9
                    else f"{kind.lower()}: {_len(length, d_in, unit)} along its axis")
            ax.text(m[0], m[1] - max(hs) / 2 - 0.5 * gap, text, fontsize=7, ha="center",
                    va="top", color=INK)
    last = asm.interfaces[-1]
    short = span < 2 * d_in                              # labels outside the ends
    for iface, word, ha in ((first, "inlet", "right" if short else "left"),
                            (last, "outlet", "left" if short else "right")):
        c = p2(iface.frame.position)
        if abs(np.dot(iface.frame.normal, e1)) > 0.5:     # across the page: below it
            h = _half(iface.spec.outlines[-1], iface.frame, e2)
            ax.text(c[0], c[1] - h - 0.3 * gap, word, fontsize=7, ha=ha, va="top", color=INK,
                    style="italic")
        else:                                             # up or down the page: beside it
            h = _half(iface.spec.outlines[-1], iface.frame, e1)
            ax.text(c[0] - h - 0.3 * gap, c[1], word, fontsize=7, ha="right", va="top",
                    color=INK, style="italic")
    ax.set_aspect("equal")
    ax.axis("off")
    ax.margins(0.02, 0.1)
    fig.tight_layout(pad=0.3)
    path = themes.themed(out or where.path(case, ROOT) / SKETCH, theme)
    path.parent.mkdir(exist_ok=True)
    if path.suffix == ".png":
        fig.savefig(path, dpi=130, bbox_inches="tight", pad_inches=0.05)
        return path
    import matplotlib
    matplotlib.rcParams["svg.hashsalt"] = "hexmesh"
    matplotlib.rcParams["svg.fonttype"] = "none"
    fig.savefig(path, format="svg", bbox_inches="tight", pad_inches=0.05, metadata={
        "Date": None, "Creator": None,
        "Description": f"hexmesh source-sha256 {source_sha(case)}"})
    return path


def stale(case: str) -> str | None:
    """Why the case's sketch is stale, or None."""
    path = where.path(case, ROOT) / SKETCH
    if not path.exists():
        return f"no {SKETCH}: python3 -m validation.tools.sketch {case}"
    m = SVG_SHA.search(path.read_text(encoding="utf-8"))
    if not m or m.group(1) != source_sha(case):
        return f"{case}'s mesh.py changed: python3 -m validation.tools.sketch {case}"
    return None


def main(argv: list[str] | None = None) -> int:
    for case in (argv if argv else cases()):
        for theme in themes.NAMES:
            p = draw(case, theme=theme)
            if p is not None:
                print(f"{p.relative_to(ROOT).as_posix()}  {p.stat().st_size // 1024} kB")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
