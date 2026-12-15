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
Graphs of every validation case, drawn from its stored ``results.json``
alone (task 0099), with no OpenFOAM and no GMSH::

    python3 -m validation.tools.plots [case …]        # from the repository root

Each case gets ``figure.png`` (the gallery's slot): the |error| of its
gated quantities against the relative cell size h/h₁ = 1/k, with order 1 and 2 reference slopes
through the finest point, the gate's tolerance as a band, and each
series' Richardson status and observed order (decision 0015; task 0089)
in the legend.  Four cases get one more graph in ``img/``: the
``rect_duct`` layouts, the ``stenosis`` centreline against the DNS, the
periodic cases' peaks, amplitudes and phases, and ``heated_rod``'s field
errors per series.

The PNGs carry no software or time chunk; a ``source-sha256`` text chunk
holds the hash of the ``results.json`` they were drawn from, which
``tests/validation_suite/test_validation_meta.py`` compares.  Each case's ``RESULTS.md``
embeds its graphs between ``<!-- graphs:start -->`` and
``<!-- graphs:end -->``, rewritten here.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import sys
from fractions import Fraction
from pathlib import Path

from contextlib import contextmanager

import numpy as np
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.ticker import FixedLocator, FuncFormatter, LogLocator, NullFormatter

ROOT = Path(__file__).resolve().parents[2]
CASES = ("poiseuille", "heated_rod", "layered_conduction", "heated_pipe", "womersley",
         "stenosis", "stenosis_pulsatile", "rect_duct", "mms", "turbulent_pipe", "square_bend",
         "helical_pipe", "junction_loss", "turbulent_bend",
         "fenicsx_second_order", "code_saturne_poiseuille", "su2_poiseuille", "nek_poiseuille",
         "taylor_bubble", "vattenfall_tee")

SIZE, DPI = (8.0, 5.0), 200          # 1600 × 1000 px
GRAPHS_START, GRAPHS_END = "<!-- graphs:start -->", "<!-- graphs:end -->"
SHA_KEY, SOURCES_KEY = "source-sha256", "sources"
#: the theme being drawn (task 0240): each picture is drawn once per theme,
#: ``name.png`` and ``name-dark.png``; :func:`C` gives its colours
_THEME = "light"


def C(key: str, light: str | None = None) -> str:
    """The current theme's colour *key* (bg, ink, muted, grid;
    validation/tools/themes.py).  On the light ground, *light* if given:
    the colour the graph always had, so the light pictures don't change."""
    if _THEME == "light" and light is not None:
        return light
    return themes.THEMES[_THEME][key]


@contextmanager
def drawing(theme: str):
    """Draw inside this for *theme*: its colours and matplotlib settings,
    and its file names (:func:`out_path`)."""
    global _THEME
    before, _THEME = _THEME, theme
    try:
        with themes.mpl_theme(theme):
            yield
    finally:
        _THEME = before


def out_path(path: Path) -> Path:
    """*path* for the theme being drawn: ``figure.png`` or ``figure-dark.png``."""
    return themes.themed(path, _THEME)

# Okabe–Ito, without yellow (too faint on white); black is the reference (the
# dark theme's ink).
REFERENCE = "#000000"
SLOTS = ("#0072B2", "#E69F00", "#009E73", "#D55E00", "#CC79A7", "#56B4E9")
MARKERS = ("o", "s", "^", "D", "v", "P")
GATE = "#9a9a9a"
# Series that recur keep their colour and marker in every graph.
NAMED = {"h": 0, "cartesian": 1, "oh": 3, "hg": 5, "uniform": 0, "graded": 5}


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


conv = _load("convergence", "validation/tools/convergence.py")
where = _load("cases", "validation/tools/cases.py")
themes = _load("themes", "validation/tools/themes.py")


def style(key, index: int = 0) -> dict:
    """Colour and marker of a series: a NAMED key, else slot *index*."""
    i = NAMED.get(key, index) % len(SLOTS)
    return {"color": SLOTS[i], "marker": MARKERS[i]}


def source_sha(*cases: str) -> str:
    """The SHA-256 of the cases' ``results.json`` files, in order."""
    h = hashlib.sha256()
    for case in cases:
        h.update((where.path(case, ROOT) / "results.json").read_bytes())
    return h.hexdigest()


def text_chunks(png: Path) -> dict[str, str]:
    """The tEXt chunks of *png*."""
    data, out, i = png.read_bytes(), {}, 8
    while i < len(data):
        n = int.from_bytes(data[i:i + 4], "big")
        kind, body = data[i + 4:i + 8], data[i + 8:i + 8 + n]
        if kind == b"tEXt":
            key, value = body.split(b"\0", 1)
            out[key.decode("latin-1")] = value.decode("latin-1")
        i += 12 + n
    return out


def stale(png: Path) -> str | None:
    """Why *png* no longer matches the results it was drawn from, or None."""
    chunks = text_chunks(png)
    if SHA_KEY not in chunks or SOURCES_KEY not in chunks:
        return f"{png.relative_to(ROOT)} has no {SHA_KEY} chunk"
    cases = chunks[SOURCES_KEY].split(",")
    if chunks[SHA_KEY] != source_sha(*cases):
        return (f"{png.relative_to(ROOT)} is stale: the results.json of {', '.join(cases)} "
                f"changed; regenerate with python3 -m validation.tools.plots {' '.join(cases)}")
    return None


def _figure(nrows=1, ncols=1, **kw):
    fig = Figure(figsize=SIZE, dpi=DPI, facecolor=C("bg", "white"))
    FigureCanvasAgg(fig)
    axes = fig.subplots(nrows, ncols, squeeze=False, **kw)
    return fig, axes


def _plain(text: str) -> str:
    """case.json text for a matplotlib caption: its TeX made plain."""
    for a, b in ((r"\mathrm{", "{"), (r"\,", " "), (r"\ldots", "…"), (r"\le", "≤"),
                 (r"\ge", "≥"), (r"\times", "×"), (r"\Delta", "Δ"), ("$", "")):
        text = text.replace(a, b)
    text = re.sub(r"_\{([^}]*)\}", r"\1", text)
    text = re.sub(r"\^\{([^}]*)\}", r"^\1", text)
    return text.replace("{", "").replace("}", "").replace("`", "")


def _finish(fig, case: str, caption: str, path: Path, sources=None) -> Path:
    meta = json.loads((where.path(case, ROOT) / "case.json").read_text(encoding="utf-8"))
    fig.suptitle(meta["title"], fontsize=10)
    fig.text(0.01, 0.01, _wrap(_plain(caption), 150), fontsize=6.5, color=C("muted", "0.25"),
             va="bottom", ha="left")
    fig.tight_layout(rect=(0, 0.035 * (1 + caption.count("\n") + len(caption) // 150), 1, 1))
    path.parent.mkdir(parents=True, exist_ok=True)
    save(fig, path, sources or (case,))
    return path


def save(fig, path: Path, sources) -> None:
    """*fig* as a 256-colour PNG (a third of the RGB size; the graphs have
    a few flat colours) with two text chunks, the cases drawn from and
    their results' hash, and no software or time chunk."""
    from PIL import Image, PngImagePlugin
    fig.canvas.draw()
    rgb = Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[..., :3])
    img = rgb.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    info = PngImagePlugin.PngInfo()
    info.add_text(SOURCES_KEY, ",".join(sources))
    info.add_text(SHA_KEY, source_sha(*sources))
    img.save(out_path(path), format="PNG", pnginfo=info, optimize=True, dpi=(DPI, DPI))


def _wrap(text: str, width: int) -> str:
    out, line = [], ""
    for word in text.split():
        if len(line) + len(word) + 1 > width:
            out.append(line)
            line = word
        else:
            line = f"{line} {word}".strip()
    return "\n".join(out + [line])


# --- the convergence panel ---------------------------------------------------

def _rich(values, h) -> dict | None:
    """Richardson of the finest three *values*, at the cell sizes *h*."""
    if len(values) < 3:
        return None
    (h3, h2, h1), (f3, f2, f1) = h[-3:], values[-3:]
    return conv.richardson(f3, f2, f1, h2 / h1, h3 / h2)


def _h(levels) -> list[float]:
    """Relative cell size h/h₁ = 1/k of each level, from its refinement
    factor (``k`` or ``factor``), else its ``n_arc`` against the coarsest.
    Not N^(−1/3): cases that don't refine axially (layered_conduction)
    have 4×, not 8×, the cells per halving."""
    ks = [lv.get("k") or lv.get("factor") for lv in levels]
    if all(ks):
        return [1 / k for k in ks]
    base = min(lv["n_arc"] for lv in levels)
    return [base / lv["n_arc"] for lv in levels]


def _status(rich: dict | None, n: int) -> str:
    if rich is None:
        return f"{n} levels"
    if rich["status"] == "converging":
        return f"p = {rich['order']:.2f}, converging"
    return rich["status"].replace("_", " ")


def convergence(ax, series: list[dict], *, ylabel: str, band: tuple | None = None,
                slopes: bool = True, legend: str = "auto") -> None:
    """|error| (%) of each series against h/h₁, log–log.

    A series: ``label``, ``h`` (from ``_h``), ``err`` (signed or absolute, as a
    fraction), optional ``values`` (for Richardson, default ``err``) or
    ``rich`` (a stored result), and ``key`` / ``index`` for its style.
    *band*: (tolerance as a fraction, label).

    A converging series with a GCI gets an error bar on its finest point:
    that level's |error| ± its GCI (task 0199), when it is a quantity's
    (``values`` or ``rich``), not an error norm's.  With ``values`` and
    ``exact`` (the values' exact answer) it also gets its extrapolated
    value's |error|, a star at half the finest h ("h → 0")."""
    finest, ys, hs = None, [], set()
    gci_label = extra_label = True
    drawn: list = []                                 # each stored GCI once, bars side by side
    for i, s in enumerate(series):
        x = np.asarray(s["h"], float)
        y = 100 * np.abs(np.asarray(s["err"], float))
        ys += list(y)
        hs |= set(x)
        rich = s.get("rich", _rich(s.get("values", s["err"]), s["h"]))
        st = style(s.get("key"), s.get("index", i))
        ax.loglog(x, y, color=st["color"], marker=st["marker"], markersize=s.get("ms", 6),
                  linewidth=1.5, markerfacecolor=s.get("face", st["color"]),
                  markeredgecolor=st["color"], markeredgewidth=1.2, zorder=3 + s.get("z", 0),
                  label=f"{s['label']} ({_status(rich, len(x))})")
        # a quantity's series only: an error norm's GCI (its exact value 0) is about the
        # size of the error itself, and says nothing
        if rich and rich.get("status") == "converging" and rich.get("gci_fine") is not None \
                and (s.get("values") is not None or "rich" in s) \
                and not any(rich is r for r in drawn):
            drawn.append(rich)
            vals = s.get("values")
            scale = abs(vals[-1] / s["exact"]) if vals is not None and "exact" in s else 1.0
            half = 100 * rich["gci_fine"] * scale
            lo_ = max(y[-1] - half, y[-1] / 50)
            ax.errorbar([x[-1] * 0.96 ** (len(drawn) - 1)], [y[-1]], yerr=[[y[-1] - lo_], [half]], color=st["color"],
                        capsize=3, linewidth=1, zorder=2,
                        label="finest level ± its GCI" if gci_label else None)
            gci_label = False
            ys += [y[-1] + half]
            if vals is not None and "exact" in s and rich.get("extrapolated") is not None:
                ye = 100 * abs(rich["extrapolated"] / s["exact"] - 1)
                if ye > 0:
                    ax.loglog([x[-1] / 2], [ye], marker="*", markersize=9, color=st["color"],
                              linestyle="none", zorder=4,
                              label="extrapolated (h → 0)" if extra_label else None)
                    extra_label = False
                    ys += [ye]
        if finest is None or x[-1] < finest[0] or (x[-1] == finest[0] and y[-1] > finest[1]):
            finest = (x[-1], y[-1])
    if slopes and finest is not None:
        lo, hi = ax.get_xlim()
        xs = np.geomspace(finest[0], hi, 20)
        for p, ls in ((1, (0, (5, 3))), (2, (0, (1, 2)))):
            ax.loglog(xs, finest[1] * (xs / finest[0]) ** p, color=C("muted", "0.45"), linewidth=1,
                      linestyle=ls, label=f"order {p}", zorder=1)
        ax.set_xlim(lo, hi)
    lo, hi = min(ys), max(ys)
    if band is not None:
        tol, text = band
        ax.axhspan(lo * 1e-3, 100 * tol, color=GATE, alpha=0.18, linewidth=0, zorder=0,
                   label=text)
        ax.axhline(100 * tol, color=GATE, linewidth=1, zorder=0)
        lo, hi = min(lo, 100 * tol), max(hi, 100 * tol)
    # the data and the gate, over every panel sharing this y axis
    ax._hexmesh_range = (lo, hi)
    shared = [a for a in ax.get_shared_y_axes().get_siblings(ax) if hasattr(a, "_hexmesh_range")]
    lo = min(a._hexmesh_range[0] for a in shared)
    hi = max(a._hexmesh_range[1] for a in shared)
    ax.set_ylim(lo / 1.8, hi * 1.8)
    _axes(ax, "relative cell size h / h₁   (finer to the left)", ylabel)
    # x ticks at the levels: 1, 1/2, 1/4, …
    ax.xaxis.set_major_locator(FixedLocator(sorted(hs)))
    ax.xaxis.set_major_formatter(FuncFormatter(
        lambda v, _: str(Fraction(v).limit_denominator(64))))
    ax.xaxis.set_minor_formatter(NullFormatter())
    _log_ticks(ax.yaxis, lambda v: f"{v:g}")
    _legend(ax, loc="upper left" if legend == "inside" else "best", inside=legend == "inside")


def _legend(ax, loc="best", inside=False):
    """In the axes for a single panel; under each one when there are several."""
    if len(ax.figure.axes) > 1 and not inside:
        ax.legend(fontsize=6, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.16),
                  ncol=1)
    else:
        ax.legend(fontsize=6 if inside else 6.5, frameon=False, loc=loc)


def cells_label(v: float) -> str:
    return f"{v / 1e6:g}M" if v >= 1e6 else f"{v / 1e3:g}k" if v >= 1e3 else f"{v:g}"


def _cells_axis(ax):
    ax.set_xscale("log")
    _log_ticks(ax.xaxis, cells_label)


def _log_ticks(axis, fmt):
    """Log ticks at 1, 2, 5 per decade, plainly labelled."""
    axis.set_major_locator(LogLocator(base=10, subs=(1, 2, 5)))
    axis.set_major_formatter(FuncFormatter(lambda v, _: fmt(v)))
    axis.set_minor_formatter(NullFormatter())


def _axes(ax, xlabel, ylabel):
    ax.set_xlabel(xlabel, fontsize=8)
    ax.set_ylabel(ylabel, fontsize=8)
    ax.tick_params(labelsize=7)
    ax.grid(True, which="major", linewidth=0.4, color=C("grid", "0.85"))
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)


def _levels(data, **match):
    return [lv for lv in data["levels"] if all(lv.get(k) == v for k, v in match.items())]


def _col(levels, key):
    return [lv[key] for lv in levels]


# --- the cases ---------------------------------------------------------------
# Each returns [(file relative to the case, caption, the RESULTS.md sentence)].

def poiseuille(data, out):
    lv = sorted(data["levels"], key=lambda l: l["cells"])
    fig, ax = _figure()
    convergence(ax[0, 0], [
        {"label": "Δp", "h": _h(lv), "err": _col(lv, "dp_err_q_signed"),
         "values": _col(lv, "dp_n"), "exact": 1.0},
        {"label": "u_max", "h": _h(lv), "err": _col(lv, "u_max_err_q_signed"),
         "values": _col(lv, "u_max_n"), "exact": 1.0}],
        ylabel="|error| against Poiseuille at the realised flow (%)",
        band=(0.01, "gate: fine level < 1 %"))
    gate = "Against Poiseuille on radius R at the flow each level carried.  Gates: " \
           "extrapolated Δp and u_max within 0.1 %; fine-level |error| < 1 %; error falls " \
           "monotonically; u_max order ≥ 1.5."
    return [_finish(fig, "poiseuille", gate, out / "figure.png"),
            "Δp and u_max errors fall with refinement; u_max at second order, Δp below it."]


def heated_rod(data, out):
    fig, ax = _figure()
    series = []
    for key in ("uniform", "graded"):
        lv = _levels(data, series=key)
        series.append({"label": f"ΔT₀, {key}", "key": key, "h": _h(lv),
                       "err": _col(lv, "dt0_err_signed")})
    convergence(ax[0, 0], series, ylabel="|ΔT₀ error| (% of exact)",
                band=(1e-3, "gate tolerance, on the extrapolated value: 0.1 %"))
    first = [_finish(fig, "heated_rod", "Gate: extrapolated centre excess ΔT₀ within 0.1 % "
                     "of exact (Richardson on k = 4, 8, 16).", out / "figure.png"),
             "The centre excess ΔT₀ of both series against cell size."]
    fig, ax = _figure(1, 2, sharey=True)
    for a, (field, what) in zip(ax[0], (("l2_err", "L2"), ("max_err", "max"))):
        convergence(a, [{"label": f"{what}, {key}", "key": key,
                         "h": _h(_levels(data, series=key)),
                         "err": _col(_levels(data, series=key), field)}
                        for key in ("uniform", "graded")],
                    ylabel=f"{what} error of T (% of ΔT₀ exact)")
    second = [_finish(fig, "heated_rod", "Reported, not gated: the field's L2 and maximum "
                      "errors per series.", out / "img" / "series.png"),
              "The uniform and graded series' L2 and maximum field errors."]
    return first + second


def layered_conduction(data, out):
    lv = _levels(data, variant="fixed")
    h = _h(lv)
    fig, ax = _figure(1, 2, sharey=True)
    convergence(ax[0, 0], [{"label": f"T{s}", "index": i, "h": h,
                            "err": _col(lv, f"t{i}_err")}
                           for i, s in enumerate(("₀", "(r₁)", "(r₂)"))],
                ylabel="|error| (% of the temperature rise)",
                band=(1e-3, "gate tolerance, on the extrapolated value: 0.1 %"))
    convergence(ax[0, 1], [{"label": f"L2, {reg}", "index": i + 3, "h": h,
                            "err": [l["l2"][reg] for l in lv]}
                           for i, reg in enumerate(("rod", "steel", "insulation"))],
                ylabel="L2 error of T (% of the rise)")
    ax[0, 0].set_title("point temperatures (fixed outer wall)", fontsize=8)
    ax[0, 1].set_title("L2 per region (fixed outer wall)", fontsize=8)
    gate = ("Gates: extrapolated T₀, T(r₁), T(r₂) within 0.1 % of exact; L2 order per region "
            "2 ± 0.2; energy balance ≤ 1e-8; checkMesh OK.  The convection variant (not drawn) "
            "falls on the same lines.")
    return [_finish(fig, "layered_conduction", gate, out / "figure.png"),
            "Point temperatures and the L2 error per region, both at second order."]


def heated_pipe(data, out):
    lv = data["levels"]
    h = _h(lv)
    fig, ax = _figure()
    convergence(ax[0, 0], [{"label": "Nu", "h": h, "err": _col(lv, "nu_err")},
                           {"label": "ΔT steel", "h": h, "err": _col(lv, "dt_steel_err")},
                           {"label": "ΔT insulation", "h": h,
                            "err": _col(lv, "dt_insulation_err")}],
                ylabel="|error| against the exact solution (%)",
                band=(5e-3, "ΔT gate tolerance, on the extrapolated value: 0.5 %"))
    gate = ("Gates: extrapolated Nu within 1 % of 48/11, solid ΔTs within 0.5 %; energy "
            "balance within 0.1 %; checkMesh OK per region.")
    return [_finish(fig, "heated_pipe", gate, out / "figure.png"),
            "The Nusselt number and the solid temperature differences against cell size."]


def womersley(data, out):
    lv = [l for l in data["levels"] if l.get("dt_factor", 1.0) == 1.0]
    h = _h(lv)
    fig, ax = _figure()
    convergence(ax[0, 0], [
        {"label": "pressure-gradient amplitude", "h": h,
         "err": _col(lv, "dpdx_amplitude_err")},
        {"label": "centreline at peak, u_c", "h": h, "err": _col(lv, "u_axis_peak_err")},
        {"label": "max profile error, every phase", "h": h,
         "err": _col(lv, "profile_max_all")}],
        ylabel="|error| (% of the exact amplitude, or of u_c)",
        band=(0.01, "gate: finest level ≤ 1 %"))
    gate = ("Gates: max profile error ≤ 1 % of u_c at the finest level; amplitude within 1 % "
            "and phase within 2°; time error below space error; periodic.  The k2 level at "
            "twice the time step is not drawn.")
    return [_finish(fig, "womersley", gate, out / "figure.png"),
            "Amplitude, centreline and profile errors against cell size.",
            "../stenosis_pulsatile/img/periodic.png", "The pressure-gradient amplitude and "
            "phase per level against the exact solution, beside the pulsatile stenosis's "
            "throat peak (drawn with stenosis_pulsatile)."]


def stenosis(data, out):
    lv = data["levels"]
    ref = data["extra"]["reference"]
    cells = _col(lv, "cells")
    h = _h(lv)
    peak = max(ref["centre"].values())
    fig, ax = _figure()
    convergence(ax[0, 0], [
        {"label": "reattachment, τ_w = 0", "h": h,
         "err": [l["x_reattachment"] / ref["reattachment"] - 1 for l in lv],
         "values": _col(lv, "x_reattachment")},
        {"label": "reattachment, u(0.48 D) = 0", "h": h,
         "err": [l["x_reattachment_probe"] / ref["reattachment"] - 1 for l in lv],
         "values": _col(lv, "x_reattachment_probe")},
        {"label": "max centreline error (of the DNS peak)", "h": h,
         "err": [max(abs(e) for e in l["compare"]["centre_err_peak"] if e is not None)
                 for l in lv], "values": [l["u_peak"] for l in lv]}],
        ylabel="|difference from the DNS| (%)", slopes=False,
        band=(0.02, "centreline gate: 2 % of the DNS peak"))
    a = ax[0, 0]
    a.set_ylim(a.get_ylim()[0], max(a.get_ylim()[1], 10))
    a.axhline(5, color=GATE, linewidth=1, linestyle=(0, (4, 2)))
    a.text(a.get_xlim()[0], 5, " reattachment gate: 5 %", fontsize=6.5, ha="left", va="bottom",
           color=C("muted", "0.35"))
    first = [_finish(fig, "stenosis", "Gates: reattachment within 5 % of the DNS's 11.03 D "
                     "(both measures); centreline x/D = −2 … 15 within 2 % of the DNS peak.  "
                     "No reference slopes: against the DNS the error has a floor, not an order; "
                     "Richardson in the legend is of the values (the centreline's: u_peak).",
                     out / "figure.png"),
             "Reattachment and centreline differences from the DNS against cell size."]

    fig, ax = _figure(1, 2, gridspec_kw={"width_ratios": (2.2, 1)})
    a = ax[0, 0]
    for i, l in enumerate(lv):
        st = style(None, i)
        xu = np.asarray(l["centreline"], float)
        a.plot(xu[:, 0], xu[:, 1], color=st["color"], linewidth=1.5,
               label=f"{l['name']} ({l['cells']:,} cells)".replace(",", " "))
    xs = sorted(float(k) for k in ref["centre"])
    a.plot(xs, [ref["centre"][_key(ref["centre"], x)] for x in xs], linestyle="none",
           marker="o", markersize=5, markerfacecolor=C("bg", "white"), markeredgecolor=C("ink", REFERENCE),
           label="DNS stations")
    a.axvline(0, color=C("muted", "0.6"), linewidth=0.8, linestyle=(0, (2, 2)))
    a.text(0.15, peak + 0.05, "throat", fontsize=6.5, color=C("muted", "0.35"))
    a.axvline(ref["reattachment"], color=C("ink", REFERENCE), linewidth=0.8, linestyle=(0, (5, 3)))
    a.text(ref["reattachment"] + 0.15, peak, f"DNS reattachment {ref['reattachment']:.2f} D",
           fontsize=6.5, color=C("ink", "0.2"), va="top")
    a.set_xlim(-3, 16)
    _axes(a, "x / D", "centreline u / U (U: bulk)")
    a.legend(fontsize=6.5, frameon=False, loc="lower center")
    b = ax[0, 1]
    for j, (field, what) in enumerate((("x_reattachment", "τ_w = 0"),
                                       ("x_reattachment_probe", "u(0.48 D) = 0"))):
        st = style(None, 3 + j)
        b.plot(cells, _col(lv, field), color=st["color"], marker=st["marker"], linewidth=1.5,
               label=what)
    r = ref["reattachment"]
    b.axhspan(0.95 * r, 1.05 * r, color=GATE, alpha=0.18, linewidth=0, label="DNS ± 5 % (gate)")
    b.axhline(r, color=C("ink", REFERENCE), linewidth=1, label="DNS")
    _cells_axis(b)
    _axes(b, "cells", "reattachment x / D")
    b.legend(fontsize=6.5, frameon=False, loc="lower right")
    second = [_finish(fig, "stenosis", "Left: the centreline velocity of each level, with "
                      "the DNS stations; the throat at x = 0.  Right: the reattachment length "
                      "per level by both measures, against the DNS's.",
                      out / "img" / "centreline.png"),
              "The centreline velocity of each level against the DNS stations, and the "
              "reattachment length per level."]
    return first + second


def _key(d: dict, x: float) -> str:
    return next(k for k in d if float(k) == x)


def stenosis_pulsatile(data, out):
    lv = [l for l in data["levels"] if l.get("max_co") == 0.5]
    h = _h(lv)
    dns = lv[0]["dns_throat_peak"]
    fig, ax = _figure()
    convergence(ax[0, 0], [{"label": "throat peak (p2, x = 0)", "h": h,
                            "err": [l["throat_peak"] / dns - 1 for l in lv],
                            "values": _col(lv, "throat_peak")}],
                ylabel="|throat peak − DNS| (% of the DNS)",
                band=(0.05, "gate: within 5 % of the DNS"))
    first = [_finish(fig, "stenosis_pulsatile", "Gates: throat centreline velocity at peak "
                     "flow within 5 % of the DNS and above 3.65 u_c; the flow features of the "
                     "paper's §3.1 present.  The time-step level (Co 0.25) is not drawn.",
                     out / "figure.png"),
             "The throat peak's difference from the DNS against cell size."]
    return first + _periodic(data, out)


def _periodic(pulsatile, out):
    """img/periodic.png in stenosis_pulsatile: its throat peak, and
    Womersley's amplitude and phase, per level against the references."""
    wom = json.loads((ROOT / "validation/womersley/results.json").read_text(encoding="utf-8"))
    fig, ax = _figure(1, 3)
    lv = [l for l in pulsatile["levels"] if l.get("max_co") == 0.5]
    dns = lv[0]["dns_throat_peak"]
    a = ax[0, 0]
    st = style(None, 0)
    a.plot(_col(lv, "cells"), _col(lv, "throat_peak"), color=st["color"], marker=st["marker"],
           linewidth=1.5, label="hexmesh")
    a.axhspan(0.95 * dns, 1.05 * dns, color=GATE, alpha=0.18, linewidth=0, label="DNS ± 5 %")
    a.axhline(dns, color=C("ink", REFERENCE), linewidth=1, label=f"DNS {dns}")
    a.axhline(3.65, color=GATE, linewidth=1, linestyle=(0, (4, 2)), label="floor 3.65")
    _cells_axis(a)
    a.set_title("stenosis_pulsatile: throat peak", fontsize=8)
    _axes(a, "cells", "u / u_c at the throat, peak flow")
    a.legend(fontsize=6.5, frameon=False, loc="lower right")
    w = [l for l in wom["levels"] if l.get("dt_factor", 1.0) == 1.0]
    cells = _col(w, "cells")
    st = style(None, 1)
    b = ax[0, 1]
    b.plot(cells, [100 * e for e in _col(w, "dpdx_amplitude_err")], color=st["color"],
           marker=st["marker"], linewidth=1.5, label="hexmesh")
    b.axhspan(-1, 1, color=GATE, alpha=0.18, linewidth=0, label="gate ± 1 %")
    b.axhline(0, color=C("ink", REFERENCE), linewidth=1, label="exact")
    _cells_axis(b)
    b.set_title("womersley: ∂p/∂x amplitude", fontsize=8)
    _axes(b, "cells", "amplitude error (% of exact)")
    b.legend(fontsize=6.5, frameon=False, loc="upper right")
    c = ax[0, 2]
    c.plot(cells, _col(w, "dpdx_phase_deg"), color=st["color"], marker=st["marker"],
           linewidth=1.5, label="hexmesh")
    c.axhspan(-2, 2, color=GATE, alpha=0.18, linewidth=0, label="gate ± 2°")
    c.axhline(0, color=C("ink", REFERENCE), linewidth=1, label="exact")
    _cells_axis(c)
    c.set_title("womersley: ∂p/∂x phase", fontsize=8)
    _axes(c, "cells", "phase error (°)")
    c.legend(fontsize=6.5, frameon=False, loc="upper right")
    _finish(fig, "stenosis_pulsatile", "Left: the throat peak per level against the DNS "
            "(Varghese et al.), gate within 5 % and above 3.65 u_c.  Middle and right: the "
            "Womersley case's axial pressure-gradient amplitude and phase per level against "
            "the exact solution, gates within 1 % and 2° at the finest level.",
            out / "img" / "periodic.png", sources=("stenosis_pulsatile", "womersley"))
    return ["img/periodic.png", "The pulsatile throat peak, and Womersley's pressure-gradient "
            "amplitude and phase, per level against their references."]


def rect_duct(data, out):
    fig, ax = _figure(1, 3, sharey=True)
    for a, ratio in zip(ax[0], (1, 2, 4)):
        series = []
        for _key, what in (("h", "H, f·Re"), ("h", "H, u_c")):
            lv = sorted(_levels(data, mesh="h", ratio=ratio), key=lambda l: l["cells"])
            q = "fRe" if "f·Re" in what else "u_c"
            series.append({"label": what, "index": 0 if q == "fRe" else 2,
                           "h": _h(lv),
                           "err": (_col(lv, "fRe_err_signed") if q == "fRe" else
                                   [l["u_c_err_signed"] - l["u_c_sampling_err"] for l in lv])})
        convergence(a, series, ylabel="|error| against the exact series (%)" if ratio == 1
                    else "", band=(0.01, "gate: finest < 1 %"))
        a.set_title(f"a/b = {ratio}", fontsize=8)
    first = [_finish(fig, "rect_duct", "The H section (the accepted hexmesh result); u_c net of "
                     "the centre fit's bias.  Gates: extrapolated f·Re and u_c within 0.1 % of "
                     "exact, finest |error| < 1 %, observed order 2 ± 0.2, converging.",
                     out / "figure.png"),
             "The H section's f·Re and centreline errors for each aspect ratio."]
    fig, ax = _figure(1, 3, sharey=True)
    names = {"h": "H", "hg": "graded H", "oh": "O-H", "cartesian": "Cartesian control"}
    for a, ratio in zip(ax[0], (1, 2, 4)):
        series = []
        for mesh in ("cartesian", "h", "hg", "oh"):
            lv = sorted(_levels(data, mesh=mesh, ratio=ratio), key=lambda l: l["cells"])
            if not lv:
                continue
            ctrl = mesh == "cartesian"
            series.append({"label": names[mesh], "key": mesh, "h": _h(lv),
                           "err": _col(lv, "fRe_err_signed"), "ms": 10 if ctrl else 5,
                           "face": "none" if ctrl else None, "z": -1 if ctrl else 0})
        convergence(a, series, ylabel="|f·Re error| (%)" if ratio == 1 else "")
        a.set_title(f"a/b = {ratio}", fontsize=8)
    second = [_finish(fig, "rect_duct", "f·Re against cells for each layout and aspect ratio "
                      "(decision 0036).  The H section and the Cartesian control (open "
                      "markers) give the same numbers, on one second-order line; O-H converges "
                      "irregularly.  Graded H runs at a/b = 2 only.", out / "img" / "layouts.png"),
              "f·Re for the four layouts: H and the Cartesian control coincide; O-H doesn't "
              "converge regularly."]
    return first + second


MMS_GROUPS = (("straight runs", ("straight", "bend", "miter", "spline")),
              ("size and shape changes", ("reducer", "transition", "stack_change", "duct")),
              ("tees and taps", ("tee", "tee_shells", "duct_tap_rect", "duct_tap_round")),
              ("wyes", ("wye60", "wye90", "wye60_shell", "wye90_shell")))


def mms(data, out):
    fig, ax = _figure(2, 2, sharex=True, sharey=True)
    for a, (title, cases) in zip(ax.flat, MMS_GROUPS):
        series = []
        for i, c in enumerate(cases):
            lv = sorted((l for l in data["levels"] if l["case"] == c and l["k"] in (1, 2, 4)
                         and l.get("converged")), key=lambda l: l["cells"])
            series.append({"label": c, "index": i, "h": _h(lv), "ms": 4.5,
                           "err": [l["all"]["l2"] for l in lv]})
        convergence(a, series, ylabel="L2 error of T (%)", legend="inside")
        a.set_title(title, fontsize=8)
        if a not in ax[1]:
            a.set_xlabel("")
    first = [_finish(fig, "mms", "Gate: the L2 error falls with refinement, every fitting.  "
                     "Orders are reported, not gated (decision 0015 as amended); the duct taps' "
                     "k = 4 levels didn't converge and aren't drawn.", out / "figure.png"),
             "The L2 error of the manufactured solution on every fitting against cell size."]
    return first + mms_slope(data, out)


#: task 0109's reducer series: case → s0 (as ``validation/mms/run.py``'s SLOPE_S0)
MMS_SLOPE = {"reducer_s005": 0.05, "reducer_s010": 0.1, "reducer_s020": 0.2,
             "reducer_s040": 0.4}


def mms_slope(data, out):
    """Task 0109: the L2 order in the reducer (k 2 → 4) against its median
    wall non-orthogonality at k = 4, with the wall at the exact value and,
    as the control, at the exact flux."""
    by = {(l["case"], l["k"]): l for l in data["levels"] if l.get("converged")}
    if not all((c, k) in by for c in MMS_SLOPE for k in (2, 4)):
        return []
    fig, ax = _figure()
    ax = ax[0, 0]
    for i, (label, suffix) in enumerate((("wall at the exact value (fixedValue)", ""),
                                         ("control: wall at the exact flux (fixedGradient)",
                                          "_flux"))):
        st = style(None, i)
        xs, ys = [], []
        for c, s0 in MMS_SLOPE.items():
            a, b = by[(c + suffix, 2)], by[(c + suffix, 4)]
            xs.append(by[(c, 4)]["focus_wall_nonorth"]["median"])
            ys.append(np.log(a["focus"]["l2"] / b["focus"]["l2"]) / np.log(2))
            if not suffix:
                ax.annotate(f"s0 = {s0:g}", (xs[-1], ys[-1]), textcoords="offset points",
                            xytext=(6, -10), fontsize=6.5, color=C("muted", "0.3"))
        ax.plot(xs, ys, color=st["color"], marker=st["marker"], markersize=6, linewidth=1.5,
                label=label, zorder=3)
    for p in (1, 2):
        ax.axhline(p, color=C("muted", "0.45"), linewidth=1, linestyle=(0, (5, 3)) if p == 1 else (0, (1, 2)),
                   label=f"order {p}", zorder=1)
    if ("straight", 2) in by and ("straight", 4) in by:
        p = np.log(by[("straight", 2)]["focus"]["l2"] / by[("straight", 4)]["focus"]["l2"]) \
            / np.log(2)
        ax.axhline(p, color=GATE, linewidth=1.5, label=f"the straight pipe: {p:.2f}", zorder=1)
    ax.set_ylim(0, 2.4)
    _axes(ax, "median wall-face non-orthogonality in the reducer, k = 4 (°)",
          "observed L2 order in the reducer, k 2 → 4")
    _legend(ax, loc="lower left")
    return [_finish(fig, "mms", "Task 0109: the cosine reducer at four constrictions (s0; "
                    "the wall's largest slope atan(π s0 / 2) is 4.5°, 8.9°, 17.4°, 32.1°), "
                    "Gauss linear corrected, laplacianFoam v2406.  The control is the same mesh "
                    "with n·∇T imposed at the wall, which OpenFOAM's uncorrected boundary "
                    "snGrad then doesn't enter.", out / "img" / "slope.png"),
            "The reducer's order against its wall non-orthogonality, with the exact-flux "
            "control."]


def turbulent_pipe(data, out):
    lv = sorted(_levels(data, case="lowre_550"), key=lambda l: l["cells"])
    rich = data["extra"]["richardson_lowre_550"]
    h = _h(lv)
    fig, ax = _figure()
    convergence(ax[0, 0], [
        {"label": "f, from the extrapolated", "h": h, "rich": rich["f"],
         "err": [l["f"] / rich["f"]["extrapolated"] - 1 for l in lv]},
        {"label": "U_c/U_b, from the extrapolated", "h": h, "rich": rich["uc_over_ub"],
         "err": [l["uc_over_ub"] / rich["uc_over_ub"]["extrapolated"] - 1 for l in lv]},
        {"label": "f, from McKeon eq. 3.5", "index": 3, "h": h,
         "err": _col(lv, "f_err_mckeon"), "rich": rich["f"]}],
        ylabel="|difference| (%)", band=(0.03, "f gate, finest level: 3 % of McKeon"))
    return [_finish(fig, "turbulent_pipe", "Wall-resolved, Re_τ 550, k = 1, 2, 4.  Gates: "
                    "Richardson status converging for f and U_c/U_b; f within 3 % of McKeon et "
                    "al. at the finest level (and 5 % with Spalding wall functions, not drawn).  "
                    "The first two series are distances from their own extrapolated values.",
                    out / "figure.png"),
            "f and U_c/U_b at Re_τ 550 against cell size, from their extrapolated values and "
            "from McKeon et al."]


def square_bend(data, out):
    rich = data["extra"]["richardson_peak_u"]["matched"]
    lv = sorted(_levels(data, inlet="matched"), key=lambda l: l["cells"])
    h = _h(lv)
    fig, ax = _figure()
    series = []
    for i, st in enumerate(sorted(rich)):
        r = rich[st]
        if r["extrapolated"] is None:
            continue
        series.append({"label": f"peak U/V_c, {st.replace('theta=', 'θ = ')}°", "index": i,
                       "h": h, "rich": r,
                       "err": [l["stations"][st]["peak_u_symmetry"] / r["extrapolated"] - 1
                               for l in lv]})
    convergence(ax[0, 0], series, ylabel="|peak − extrapolated| (% of the extrapolated)")
    return [_finish(fig, "square_bend", "Matched inlet, symmetry plane.  Gate: the peak's "
                    "Richardson status converging (GCI reported); the peak's gapwise position "
                    "at the measured point (not drawn).", out / "figure.png"),
            "The peak velocity at θ = 60° and 77.5° against cell size, from its extrapolated "
            "value."]


def helical_pipe(data, out):
    fig, ax = _figure()
    series = []
    for i, re_ in enumerate(sorted({l["re"] for l in data["levels"] if "re" in l})):
        lv = sorted((l for l in data["levels"] if l.get("re") == re_ and l.get("f") is not None),
                    key=lambda l: l["cells"])
        series.append({"label": f"Re {re_}: f", "index": i, "h": _h(lv),
                       "err": _col(lv, "f_err_ito")})
    convergence(ax[0, 0], series, ylabel="|f − Ito| (% of Ito)", slopes=False,
                band=(0.05, "gate: within 5 % of Ito"))
    return [_finish(fig, "helical_pipe", "In progress: n_arc 24 not yet run.  Gate: f within "
                    "5 % of Ito's correlation at n_arc 16.  No reference slopes: a correlation "
                    "is not an exact solution.", out / "figure.png"),
            "The friction factor's difference from Ito's correlation per level."]


def junction_loss(data, out):
    """The coefficients against cell size at Div a, q = 0.6: the measured
    value with its gate, their CFD, ours (SST; the McKeon variant; k-ε)."""
    rows = [r for r in _junction_reference() if r["config"] == "Div a" and r["gamma"] == 90]
    ref = {r["coefficient"]: r for r in rows if r["q"] == 0.6}
    # T: their CFD's largest miss over the five q (run.py's tolerances())
    gate = {c: max(abs(r["cfd"] - r["measured"]) for r in rows if r["coefficient"] == c)
            for c in ref}
    # refined(k), steady (task 0162); the fixed-wall family (task 0186) apart
    sst = sorted((l for l in _levels(data, config="div_a", model="sst")
                  if "family" not in l and l.get("solver", "simpleFoam") == "simpleFoam"),
                 key=lambda l: l["k"])
    fixed = sorted((l for l in _levels(data, config="div_a", model="sst", family="fixed_wall")),
                   key=lambda l: (l["k"], l.get("method", "steady")))
    rke = [l for l in _levels(data, config="div_a", model="rke")
           if l.get("solver", "simpleFoam") == "simpleFoam"]
    walls = {"spalding": (3, "Spalding"), "nutk": (2, "nutkWallFunction")}
    rich = data["extra"]["richardson"]["Div a q 0.6"]
    h = _h(sst)
    fig, ax = _figure(1, 2)
    for a, coef, name in zip(ax.flat, ("xi_PG", "xi_MGb"), ("ξ_PG", "ξ_MGb")):
        r = ref[coef]
        tol = r["u"] + gate[coef]
        a.axhspan(r["measured"] - tol, r["measured"] + tol, color=GATE, alpha=0.18,
                  linewidth=0, zorder=0, label=f"gate: measured ± {tol:.3f}")
        a.axhline(r["measured"], color=C("ink", REFERENCE), linewidth=1.2, zorder=1,
                  label=f"measured {r['measured']:.3f}")
        a.axhline(r["cfd"], color=C("ink", REFERENCE), linewidth=1, linestyle=(0, (5, 3)), zorder=1,
                  label=f"their CFD (realizable k-ε) {r['cfd']:.3f}")
        st = style(None, 0)
        rc = rich[coef]
        a.plot(h, _col(sst, coef), color=st["color"], marker=st["marker"], linewidth=1.5,
               zorder=3, label=f"ours, k-ω SST ({_status(rc, len(h))})")
        a.plot([0], [rc["extrapolated"]], color=st["color"], marker="*", markersize=10,
               linestyle="none", zorder=3,
               label=f"extrapolated {rc['extrapolated']:.3f} (GCI {rc['gci_fine']:.3f})")
        a.plot([0, h[-1]], [rc["extrapolated"], sst[-1][coef]], color=st["color"],
               linewidth=1, linestyle=(0, (1, 2)), zorder=2)
        st = style(None, 1)
        a.plot(h, _col(sst, f"{coef}_mckeon"), color=st["color"], marker=st["marker"],
               linewidth=1, markerfacecolor=C("bg", "white"), zorder=3,
               label="ours, SST, McKeon's gradient (not gated)")
        for i, l in enumerate(fixed):
            st = style(None, 4 + i)
            tm = l.get("time_mean", {}).get(coef) or {}
            if l.get("method") == "time_mean":
                y, err, how = l[coef], tm.get("uncertainty") or 0, "time mean"
            elif "mean" in tm:                       # sampled, under 0050 Q5's stop
                y, err, how = tm["mean"], tm["std"], "time-accurate, sampled mean ± std"
            else:
                y, err, how = l[coef], l.get(f"{coef}_spread") or 0, "steady, plateau mean"
            a.errorbar(_h([l]), [y], yerr=[err],
                       color=st["color"], marker=st["marker"], linestyle="none", capsize=2,
                       zorder=4, label=f"ours, SST, wall cell fixed (y⁺ 50), k = {l['k']}, "
                                       f"{how} (not gated)")
        for l in rke:
            slot, wall = walls[l.get("wall", "spalding")]
            st = style(None, slot)
            a.plot(_h([l]), [l[coef]], color=st["color"], marker=st["marker"],
                   linestyle="none", zorder=4,
                   label=f"ours, realizable k-ε, {wall}, k = {l['k']} (not gated)")
        _axes(a, "relative cell size h / h₁   (finer to the left)", name)
        a.set_xlim(-0.05, 1.05)
        a.xaxis.set_major_locator(FixedLocator([0] + sorted(h)))
        a.xaxis.set_major_formatter(FuncFormatter(
            lambda v, _: str(Fraction(v).limit_denominator(64))))
        a.set_title(f"{name}, Div a, q = 0.6", fontsize=8)
        _legend(a)
    return [_finish(fig, "junction_loss", "Each branch's pressure carried to the centre along "
                    "the solution's own gradient (the paper's §3).  Gate: within u + T of the "
                    "measurement at the finest level (k = 3): ξ_MGb passes, ξ_PG misses.  The "
                    "levels converge (order 1.9), so the gap is the model and set-up, not the "
                    "mesh.", out / "figure.png"),
            "ξ_PG and ξ_MGb at Div a, q = 0.6, against cell size: the measurement, its gate, "
            "their CFD and ours."]


def _junction_reference() -> list[dict]:
    """reference/stigler_2014.csv's rows (validation/junction_loss/run.py)."""
    rows = []
    path = ROOT / "validation/junction_loss/reference/stigler_2014.csv"
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith(("#", "figure,")):
            continue
        f = line.split(",")
        rows.append({"config": f[1], "coefficient": f[2], "gamma": float(f[3]),
                     "q": float(f[4]), "measured": float(f[5]), "u": float(f[6]),
                     "cfd": float(f[7])})
    return rows


def fenicsx_second_order(data, out):
    rows = (("Hex8", 1, "Q1 on Hex8"), ("Hex8", 2, "Q2 on Hex8"), ("Hex27", 2, "Q2 on Hex27"))
    fig, ax = _figure(1, 3, sharey=True)
    for a, case in zip(ax.flat, ("straight", "bend", "tee")):
        series = []
        for i, (geometry, degree, label) in enumerate(rows):
            lv = sorted(_levels(data, case=case, geometry=geometry), key=lambda l: l["k"])
            err = [next(s["l2"] / s["l2_norm"] for s in l["solves"]
                        if s["degree"] == degree and s["variant"] == "neumann") for l in lv]
            series.append({"label": label, "index": i, "h": _h(lv), "err": err, "rich": None})
        convergence(a, series, ylabel="relative L2 error of u (%)", slopes=False)
        h = np.array(sorted({x for s in series for x in s["h"]}))
        y0 = 100 * series[-1]["err"][-1]
        for p_, ls in ((2, (0, (1, 2))), (3, (0, (5, 3)))):
            a.plot(h, y0 * (h / h.min()) ** p_, color=C("muted", "0.45"), linewidth=1, linestyle=ls,
                     label=f"order {p_}", zorder=1)
        _legend(a)
        a.set_title(case, fontsize=8)
        if a is not ax.flat[0]:
            a.set_ylabel("")
    return [_finish(fig, "fenicsx_second_order",
                    "Neumann data from the exact wall (its normal, not the mesh's).  Gate: Q2 on "
                    "the Hex27 mesh converges at order >= 2.7 (pairwise orders in RESULTS.md); Q2 "
                    "on the linear mesh is lower, pulled towards 2 by the straight-sided wall.",
                    out / "figure.png"),
            "The relative L2 error of the manufactured solution against cell size, per mesh "
            "and element."]


# --- the driver --------------------------------------------------------------

def turbulent_bend(data, out):
    """w/U_b on y = 0 at the six LDA planes: the LDA, each level, and
    Ekat et al.'s own k-ω SST."""
    ref = json.loads((ROOT / "validation/turbulent_bend/reference/lda_fig3.json")
                     .read_text(encoding="utf-8"))
    # the verdict's levels: time-accurate to steady, the wall cell fixed (task
    # 0050, Q5, Q6); before them, the refined(k) study
    ex = data.get("extra", {})
    acc = sorted((ex[n] for n in ex if re.fullmatch(r"transient_fixed_k\d", n)),
                 key=lambda r: r["k"])
    lv = ([{"k": r["k"], "planes": r["final"]["planes"]} for r in acc] or
          sorted((l for l in data["levels"] if l.get("family", "refined") == "refined"),
                 key=lambda l: l["k"]))
    planes = sorted(lv[0]["planes"], key=float)
    fig, ax = _figure(2, 3, sharey=True)
    for i, z in enumerate(planes):
        a = ax.flat[i]
        x = ref["planes"][z]["x_over_R"]
        a.plot(x, ref["planes"][z]["w_over_wvol"], "o", color=C("ink", "black"), markersize=3.5,
               label="LDA (Straka et al.)", zorder=5)
        a.plot(x, ref["sst_ekat"]["planes"][z]["w_over_wvol_at_lda_points"], color=C("muted", "0.5"),
               linestyle=(0, (1, 1.5)), linewidth=1.2, label="Ekat et al.'s SST")
        for j, l in enumerate(lv):
            st = style(None, j)
            a.plot(x, l["planes"][z]["w_over_ub"], color=st["color"], linewidth=1.3,
                   label=f"k = {l['k']} (RMS {l['planes'][z]['rms']:.3f})")
        a.set_title(f"{float(z):g} D after the bend", fontsize=8)
        _axes(a, "x / R   (−1: the outer wall)", "w / U_b" if i % 3 == 0 else "")
        a.set_ylim(0.3, 1.32)                      # room for the legend under the curves
        a.legend(fontsize=5.5, frameon=False, loc="lower center", ncol=2)
    how = "; pimpleFoam to a steady state, the wall cell fixed at 50 viscous units" if acc else ""
    return [_finish(fig, "turbulent_bend", "k-ω SST, Spalding wall functions, Re 50 000"
                    + how + ".  Gates at the finest level: the RMS difference over the 19 LDA "
                    "points within 0.10 of U_b at each plane, and the peak on the measured "
                    "(outer) side.",
                    out / "figure.png"),
            "The axial velocity across the bend plane at the six LDA planes: the measurements, "
            "each level, and the paper's own k-ω SST."]


def code_saturne_poiseuille(data, out):
    lv = sorted((l for l in data["levels"] if "k" in l and "case" not in l),
                key=lambda l: l["k"])
    fig, ax = _figure()
    convergence(ax[0, 0], [
        {"label": "Δp, at U_b over πR²", "h": _h(lv), "err": _col(lv, "dp_err")},
        {"label": "Δp, at the inlet velocity", "h": _h(lv), "err": _col(lv, "dp_err_at_u_in")}],
        ylabel="|error| against Poiseuille (%)", band=(0.02, "gate: finest level < 2 %"))
    return [_finish(fig, "code_saturne_poiseuille", "Laminar Poiseuille in code_saturne 9.2.0 "
                    "on the .unv, k = 1, 2, 3.  Gate: Δp within 2 % at the finest level; the "
                    "order reported.", out / "figure.png"),
            "code_saturne's Δp error against cell size: second order to the exact value."] \
        + code_saturne_mms(data, out)


def code_saturne_mms(data, out):
    """The MMS L2 order in the fitting under test (k 2 → 4), code_saturne
    beside OpenFOAM on the same meshes (task 0181)."""
    mms = data["extra"].get("mms")
    if not mms:
        return []
    cases = list(mms)[::-1]                     # alphabetical, top to bottom
    y = np.arange(len(cases))
    fig, ax = _figure()
    ax = ax[0, 0]
    for i, (label, key, face) in enumerate((("code_saturne 9.2.0", "focus_l2_orders", None),
                                             ("OpenFOAM v2406 (validation/mms)",
                                              "openfoam_focus_l2_orders", C("bg", "white")))):
        st = style(None, i)
        xs = [mms[c][key][-1] if mms[c].get(key) else np.nan for c in cases]
        ax.plot(xs, y + (0.15 if i else -0.15), linestyle="none", marker=st["marker"],
                markersize=6, color=st["color"], markerfacecolor=face or st["color"],
                markeredgewidth=1.2, label=label, zorder=3)
    for p, ls in ((1, (0, (5, 3))), (2, (0, (1, 2)))):
        ax.axvline(p, color=C("muted", "0.45"), linewidth=1, linestyle=ls, label=f"order {p}", zorder=1)
    ax.set_yticks(y)
    ax.set_yticklabels(cases)
    ax.set_xlim(0, 2.3)
    _axes(ax, "observed L2 order of T in the fitting under test, k = 2 → 4", "")
    _legend(ax, loc="center left")              # the empty middle; the wyes sit lower left
    return [_finish(fig, "code_saturne_poiseuille", "MMS conduction (validation/mms's field, "
                    "wave numbers and meshes) in code_saturne on the .unv, beside laplacianFoam "
                    "on the same meshes.  Reported, not gated.  OpenFOAM's duct taps didn't "
                    "converge at k = 4 (no point).  The wyes' split isn't refined by refined(k).",
                    out / "img" / "mms.png"),
            "The manufactured solution's order in each fitting, code_saturne beside OpenFOAM: "
            "second order wherever the mesh is refined, where OpenFOAM's wall gradient drops "
            "to first."]


def su2_poiseuille(data, out):
    lv = sorted(data["levels"], key=lambda l: l["k"])
    fig, ax = _figure()
    convergence(ax[0, 0], [
        {"label": "Δp", "h": _h(lv), "err": _col(lv, "dp_err")},
        {"label": "u_max", "h": _h(lv), "err": _col(lv, "u_max_err")},
        {"label": "inlet flux deficit", "h": _h(lv), "err": _col(lv, "inlet_deficit")}],
        ylabel="|error| (%)", band=(0.02, "gate: finest level < 2 % (Δp, u_max)"))
    return [_finish(fig, "su2_poiseuille", "Laminar Poiseuille in SU2 v8.6.0 on the .su2, "
                    "k = 1, 2, 3, against Poiseuille at the realised bulk velocity.  The inlet's "
                    "deficit is the vertex-based inlet's no-slip wall nodes (not gated).",
                    out / "figure.png"),
            "SU2's Δp and u_max errors, and the inlet's flux deficit, against cell size."]


def nek_poiseuille(data, out):
    """u_c against the polynomial order N, log-linear.  Left: the
    difference from the same mesh's highest N (the discretisation on a
    fixed geometry: spectral is a straight line).  Right: the error
    against the exact series (the geometry's floor)."""
    fig, ax = _figure(1, 2)
    series = (("curved", 1, "Hex27, a1 (60 elements)"), ("curved", 2, "Hex27, a2 (480)"),
              ("straight", 1, "straight edges, a1"), ("straight", 2, "straight edges, a2"))
    for j, a in enumerate(ax.flat):
        for i, (geometry, k, name) in enumerate(series):
            lv = sorted((l for l in data["levels"] if l["geometry"] == geometry and l["k"] == k),
                        key=lambda l: l["n"])
            if not lv:
                continue
            if j == 0:
                lv, y = lv[:-1], [abs(l["u_c"] - lv[-1]["u_c"]) / lv[-1]["u_c"] for l in lv[:-1]]
            else:
                y = [abs(l["u_c_err"]) for l in lv]
            st = style(None, i)
            a.semilogy(_col(lv, "n"), [100 * v for v in y], marker=st["marker"],
                       color=st["color"], linestyle="-" if geometry == "curved" else "--",
                       markersize=4, linewidth=1, label=name)
        if j == 1:
            a.axhline(0.1, color=C("muted", "0.45"), linewidth=1, linestyle=(0, (1, 2)),
                      label="gate: finest Hex27 level < 0.1 %")
        _axes(a, "polynomial order N",
              "|u_c(N) - u_c(9)| / u_c(9) (%)" if j == 0 else "|u_c error against exact| (%)")
        a.set_title("on the mesh's own geometry" if j == 0 else "against the exact start-up",
                    fontsize=8)
        _legend(a)
    return [_finish(fig, "nek_poiseuille", "The start-up of Poiseuille flow in Nek5000 v19.0 "
                    "on hexmesh's Hex27 pipe (gmsh2nek, periodic): the centreline velocity at "
                    "t = 2.  Left, each N against N = 9 on the same mesh: spectral with the "
                    "curved edges.  Right, against Szymanski's series: the geometry's error, "
                    "order 4 in h with curved edges, 2 with straight ones (the same mesh, its "
                    "curvature blanked in Nek: the Hex8 geometry).",
                    out / "figure.png"),
            "The centreline velocity's error against the polynomial order N: on the mesh's own "
            "geometry, and against the exact series."]

def taylor_bubble(data, out):
    fig, ax = _figure(1, 2, sharey=True)
    for j, (key, label, tol) in enumerate((("ub", "U_B", 0.05), ("delta", "δ", 0.10))):
        series = []
        for i, case in enumerate(("mu0200", "mu0043")):
            lv = sorted(_levels(data, case=case), key=lambda l: l["cells"])
            series.append({"label": f"μ = {case[2]}.{case[3:]} Pa s: {label}", "index": i,
                           "h": _h(lv), "err": _col(lv, f"{key}_err")})
        convergence(ax[0, j], series, ylabel=f"|{label} − measured| (% of the measured)",
                    slopes=False, band=(tol, f"gate: within {tol:.0%}"))
    return [_finish(fig, "taylor_bubble", "Missed: U_B misses at k = 1 and 2, moving away; no k = 3 (decision 0073).  "
                    "Against Nogueira et al.'s measured rise speed U_B (left) and film thickness "
                    "δ (right).  Gates at the finest level run: U_B within 5 %, δ within 10 %.  No "
                    "reference slopes: a measurement is not an exact solution.",
                    out / "figure.png"),
            "The rise speed's and the film thickness's difference from the measured per level, "
            "for the two gated viscosities."]


def vattenfall_tee(data, out):
    """Mean and RMS T* along the pipe at the four angles: each stored
    level as lines, the measured as markers with their bars."""
    fig, ax = _figure(1, 2, sharex=True)
    angles = (0, 90, 180, 270)
    marks = {0: "o", 90: "s", 180: "^", 270: "D"}
    levels = sorted((lv for lv in data["levels"] if lv["name"] != "k1_smoke"),
                    key=lambda lv: lv["cells"])
    for j, (q, label) in enumerate((("Tmean", "mean T*"), ("Trms", "RMS T*"))):
        a = ax[0, j]
        for i, ang in enumerate(angles):
            colour = f"C{i}"
            meas = sorted((t for t in levels[-1]["temperature"]
                           if t["quantity"] == q and t["angle_deg"] == ang), key=lambda t: t["x_D"])
            a.errorbar([t["x_D"] for t in meas], [t["measured"] for t in meas],
                       yerr=[t["bar"] for t in meas], fmt=marks[ang], color=colour, ms=4,
                       capsize=2, lw=0.8, label=f"{ang}°, measured")
            for lv in levels:
                mine = sorted((t for t in lv["temperature"]
                               if t["quantity"] == q and t["angle_deg"] == ang),
                              key=lambda t: t["x_D"])
                a.plot([t["x_D"] for t in mine], [t["ours"] for t in mine], "-", color=colour,
                       lw=1.0 if lv is levels[-1] else 0.6, alpha=1.0 if lv is levels[-1] else 0.5)
        a.set_xlabel("x / D downstream of the branch axis")
        a.set_ylabel(label)
        a.grid(alpha=0.3)
        if j == 0:
            a.legend(fontsize=6.5, ncol=2)
    names = ", ".join(lv["name"] for lv in levels)
    return [_finish(fig, "vattenfall_tee",
                    f"In progress: the gates are judged at k = 2, a volunteer run (task 0202).  "
                    f"Stored: {names} (lines; the finest bold).  Markers: the thermocouples "
                    "1 mm from the wall, digitised from Smith et al. (2011), with their plotted "
                    "bars; only the readable stations.  0° is the top.",
                    out / "figure.png"),
            "Mean and RMS wall temperature T* along the pipe at the four thermocouple angles, "
            "ours against the measured."]


def draw(case: str) -> list[tuple[str, str]]:
    """Draw *case*'s graphs; returns [(path relative to the case, sentence)]."""
    here = where.path(case, ROOT)
    data = json.loads((here / "results.json").read_text(encoding="utf-8"))
    for theme in themes.NAMES:                       # light, then dark: the twin is the newer,
        with drawing(theme):                         # so themes.pair_folder leaves it drawn
            flat = globals()[case](data, here)
    out = []
    for path, sentence in zip(flat[::2], flat[1::2]):
        rel = Path(path).relative_to(here) if Path(path).is_absolute() else Path(path)
        if not (here / rel).exists():
            raise FileNotFoundError(f"{where.rel(case, ROOT)}/{rel}: draw its case first")
        out.append((rel.as_posix(), sentence))
    return out


def graphs_md(graphs) -> str:
    lines = [GRAPHS_START, "## Graphs", "",
             # a note for maintainers, not readers (task 0235 C1)
             "<!-- Drawn from results.json by python3 -m validation.tools.plots; don't edit "
             "between the markers. -->", ""]
    for rel, sentence in graphs:
        lines += [themes.picture(rel, f'width="100%" alt="{sentence}"'), "", sentence, ""]
    return "\n".join(lines + [GRAPHS_END])


def embed(case: str, graphs) -> None:
    """Rewrite the graphs section of *case*'s RESULTS.md, or put it before
    the first ``## `` heading."""
    path = where.path(case, ROOT) / "RESULTS.md"
    text = path.read_text(encoding="utf-8")
    block = graphs_md(graphs)
    if GRAPHS_START in text:
        a, b = text.index(GRAPHS_START), text.index(GRAPHS_END) + len(GRAPHS_END)
        text = text[:a] + block + text[b:]
    else:
        m = re.search(r"^## ", text, flags=re.M)
        at = m.start() if m else len(text)
        text = text[:at] + block + "\n\n" + text[at:]
    path.write_text(text, encoding="utf-8", newline="\n")


# --- each case's gates against their bands (task 0199, the sheet's chart) ----------

GATES_SVG = "gates.svg"
SVG_SHA = re.compile(r"<dc:description>hexmesh source-sha256 ([0-9a-f]{64})</dc:description>")


def gate_chart(case: str, out: Path | None = None) -> Path | None:
    """``validation/<case>/gates.svg``: every gate whose limit is a number,
    as the share of its band the stored result uses (0 on the reference,
    1 at the limit; ``sheet.used``), the band shaded, a miss in red past
    it, and the verdict in the title.  None when no gate is a number.
    The SVG's description holds the results' hash, as the PNGs' chunk
    does (:func:`svg_stale`)."""
    import matplotlib
    sheet = _load("sheet", "validation/tools/sheet.py")
    c = sheet.content(case)
    rows = [(g, sheet.used(g["limit"], g["value"])) for g in c["gates"]]
    rows = [(g, u) for g, u in rows if u is not None]
    path = out or where.path(case, ROOT) / GATES_SVG
    if not rows:
        path.unlink(missing_ok=True)
        return None
    matplotlib.rcParams["svg.hashsalt"] = "hexmesh"          # stable element ids
    matplotlib.rcParams["svg.fonttype"] = "none"             # text as text: a tenth the size
    n = len(rows)
    fig = Figure(figsize=(7.0, 0.9 + 0.32 * n), dpi=100, facecolor=C("bg", "white"))
    FigureCanvasAgg(fig)
    ax = fig.subplots()
    top = max(1.25, min(4.0, max(u for _, u in rows) * 1.1))
    y = np.arange(n)[::-1]
    ax.axvspan(0, 1, color=GATE, alpha=0.18, linewidth=0, zorder=0)
    ax.axvline(1, color=GATE, linewidth=1, zorder=1)
    for yi, (g, u) in zip(y, rows):
        miss = g["verdict"] != "pass"
        colour = SLOTS[3] if miss else SLOTS[0]
        ax.plot([0, min(u, top)], [yi, yi], color=colour, linewidth=1.2, zorder=2)
        ax.plot([min(u, top)], [yi], marker="o", color=colour, markersize=5, zorder=3)
        label = _plain(str(g["value"]))[:40] + (f"  ({u:.1f}× the band)" if u > top else "")
        ax.annotate(label, (min(u, top), yi), xytext=(-4 if u > top * 0.6 else 6, 5),
                    textcoords="offset points", ha="right" if u > top * 0.6 else "left",
                    fontsize=6.5, color=colour)
    ax.set_yticks(y)
    ax.set_yticklabels([_wrap(_plain(g["quantity"]), 60) for g, _ in rows], fontsize=7)
    ax.set_xlim(0, top)
    ax.set_ylim(-0.6, n - 0.4)
    _axes(ax, "share of the gate's band used (0: on the reference; 1: at the limit)", "")
    ax.grid(False)
    ax.tick_params(axis="y", length=0)
    met = sum(g["verdict"] == "pass" for g in c["gates"])
    ax.set_title(f"{c['status']}: {met} of {len(c['gates'])} gates met "
                 f"({n} with a numeric limit shown)", fontsize=8, loc="left")
    fig.tight_layout()
    if path.suffix == ".png":                                # a preview
        fig.savefig(out_path(path), dpi=130)
        return out_path(path)
    return _save_svg(fig, path, case)


HISTORY_SVG = "history.svg"


def _save_svg(fig, path: Path, case: str) -> Path:
    import matplotlib
    matplotlib.rcParams["svg.hashsalt"] = "hexmesh"          # stable element ids
    matplotlib.rcParams["svg.fonttype"] = "none"             # text as text: a tenth the size
    fig.savefig(out_path(path), format="svg", metadata={
        "Date": None, "Creator": None,
        "Description": f"hexmesh source-sha256 {source_sha(case)}"})
    return out_path(path)


def history_chart(case: str, out: Path | None = None) -> Path | None:
    """``validation/<case>/history.svg``: a time-accurate level's gated
    integral (the bend's K) against time in flow-throughs, each stored
    time-accurate level, the averaging window shaded, the chunk ends
    ticked, the time mean dashed and the stop named.  None for a case
    that stores no history (today only the bend does; the tee's follow
    once 0186 stores them)."""
    data = json.loads((where.path(case, ROOT) / "results.json").read_text(encoding="utf-8"))
    runs = {n: r for n, r in sorted(data.get("extra", {}).items())
            if isinstance(r, dict) and "k_bend_series" in r
            and re.fullmatch(r"transient_fixed_k\d", n)}          # the gated levels, not studies
    path = out or where.path(case, ROOT) / HISTORY_SVG
    if not runs:
        return None
    fig = Figure(figsize=(7.0, 3.4), dpi=100, facecolor=C("bg", "white"))
    FigureCanvasAgg(fig)
    ax = fig.subplots()
    for i, r in enumerate(runs.values()):
        ft = r["flow_through_s"]
        t = np.asarray(r["k_bend_series"]["t"]) / ft
        k = np.asarray(r["k_bend_series"]["k"])
        st = style(None, i)
        ax.plot(t, k, color=st["color"], linewidth=1.1,
                label=f"k = {r['k']}: stop {r['stop']} at {r['end_s'] / ft:.1f} flow-throughs")
        a0, a1 = r["avg_start_s"] / ft, r["end_s"] / ft
        ax.axvspan(a0, a1, color=st["color"], alpha=0.07, linewidth=0)
        mean = r["time_mean"]["k_bend"]
        ax.plot([a0, a1], [mean, mean], color=st["color"], linestyle=(0, (4, 2)), linewidth=1,
                label=f"k = {r['k']}: time mean K = {mean:.4f}")
        for c in r["chunks"]:
            ax.plot([c["end_s"] / ft] * 2, [0, 0.02], color=st["color"], linewidth=1,
                    transform=ax.get_xaxis_transform())
    later = np.concatenate([np.asarray(r["k_bend_series"]["k"])[
        np.asarray(r["k_bend_series"]["t"]) > r["flow_through_s"] * 0.5] for r in runs.values()])
    lo, hi = float(later.min()), float(later.max())
    pad = max(0.15 * (hi - lo), 0.01)
    ax.set_ylim(lo - pad, hi + pad)                 # the start-up transient runs off the top
    _axes(ax, "time / flow-through (shaded: the averaging window; ticks: chunk ends)",
          "loss coefficient K")
    ax.set_title("The bend's K through the time-accurate runs (start-up clipped)", fontsize=8,
                 loc="left")
    ax.legend(fontsize=6.5, frameon=False, loc="upper right")
    fig.tight_layout()
    if path.suffix == ".png":
        fig.savefig(out_path(path), dpi=130)
        return out_path(path)
    return _save_svg(fig, path, case)


def svg_stale(svg: Path, case: str) -> str | None:
    """Why *svg* no longer matches *case*'s results, or None."""
    m = SVG_SHA.search(svg.read_text(encoding="utf-8"))
    if m is None:
        return f"{svg.relative_to(ROOT)} has no source hash"
    if m.group(1) != source_sha(case):
        return (f"{svg.relative_to(ROOT)} is stale: the results.json of {case} changed; "
                f"regenerate with python3 -m validation.tools.plots {case}")
    return None


# --- the glossary's pictures (task 0199): illustrations, from no case's results ----

GLOSSARY_IMG = ROOT / "validation" / "img"


def _save_plain(fig, path: Path) -> Path:
    """*fig* as a 256-colour PNG with no text chunks (no results drawn)."""
    from PIL import Image
    fig.canvas.draw()
    rgb = Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[..., :3])
    img = rgb.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path(path), format="PNG", optimize=True, dpi=(DPI, DPI))
    return out_path(path)


def glossary_pictures(out: Path = GLOSSARY_IMG) -> list[Path]:
    """``glossary-richardson.png`` (three levels, the extrapolated value,
    the GCI band) and ``glossary-oscillatory.png`` (a converging and an
    oscillatory series), from made-up second-order values."""
    made = []
    exact, c = 1.0, 0.08                       # f(h) = exact + c h², h = 1, 1/2, 1/4
    h = np.array([1.0, 0.5, 0.25])
    f = exact + c * h ** 2
    rich = _rich(f, h)
    fig = Figure(figsize=(6.0, 3.6), dpi=DPI, facecolor=C("bg", "white"))
    FigureCanvasAgg(fig)
    ax = fig.subplots()
    hh = np.linspace(0, 1.05, 100)
    ax.plot(hh, exact + c * hh ** 2, color=C("muted", "0.6"), linewidth=1, linestyle=(0, (4, 3)),
            label="the trend of order 2 through the levels")
    ax.plot(h, f, "o", color=SLOTS[0], markersize=7, label="three levels (coarse → fine)")
    ext, gci = rich["extrapolated"], rich["gci_fine"] * abs(f[-1])
    ax.plot([0], [ext], "*", color=SLOTS[3], markersize=12,
            label="Richardson extrapolation (h = 0)")
    ax.errorbar([h[-1]], [f[-1]], yerr=[[gci], [gci]], color=SLOTS[2], capsize=5,
                linewidth=2, label="GCI band on the finest level")
    ax.set_xlim(-0.05, 1.1)
    _axes(ax, "cell size h / h₁", "the computed quantity")
    ax.set_title(f"observed order {rich['order']:.2f}: each halving of h quarters the "
                 "difference", fontsize=8)
    ax.legend(fontsize=7, frameon=False, loc="upper left")
    fig.tight_layout()
    made.append(_save_plain(fig, out / "glossary-richardson.png"))

    fig = Figure(figsize=(6.0, 3.6), dpi=DPI, facecolor=C("bg", "white"))
    FigureCanvasAgg(fig)
    ax = fig.subplots()
    levels = np.arange(1, 5)
    conv_ = exact + 0.08 * 0.25 ** (levels - 1)
    osc = exact + 0.06 * (-0.5) ** (levels - 1)
    ax.axhline(exact, color=C("ink", REFERENCE), linewidth=1, label="the converged answer")
    ax.plot(levels, conv_, "-o", color=SLOTS[0], label="converging: settles from one side")
    ax.plot(levels, osc, "-s", color=SLOTS[1], label="oscillatory: crosses back and forth")
    ax.set_xticks(levels)
    ax.set_xticklabels(["1 (coarse)", "2", "3", "4 (fine)"])
    _axes(ax, "level", "the computed quantity")
    ax.legend(fontsize=7, frameon=False, loc="upper right")
    fig.tight_layout()
    made.append(_save_plain(fig, out / "glossary-oscillatory.png"))
    return made


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("cases", nargs="*", metavar="case", help=f"default: all of {', '.join(CASES)}")
    args = ap.parse_args(argv)
    unknown = sorted(set(args.cases) - set(CASES))
    if unknown:
        ap.error(f"unknown case(s) {', '.join(unknown)}; known: {', '.join(CASES)}")
    # stenosis_pulsatile draws the periodic graph womersley embeds
    cases = sorted(args.cases or CASES, key=lambda c: c == "womersley")
    if not args.cases:                          # every case: the glossary's pictures too
        for theme in themes.NAMES:
            with drawing(theme):
                for png in glossary_pictures():
                    print(f"{png.relative_to(ROOT).as_posix()}  {png.stat().st_size // 1024} kB")
    for case in cases:
        if "exports" not in where.rel(case, ROOT):
            for theme in themes.NAMES:
                with drawing(theme):
                    for svg in (gate_chart(case), history_chart(case)):
                        if svg is not None:
                            print(f"{svg.relative_to(ROOT).as_posix()}  "
                                  f"{svg.stat().st_size // 1024} kB")
        graphs = draw(case)
        embed(case, graphs)
        for rel, _ in graphs:
            p = where.path(case, ROOT) / rel
            print(f"{where.rel(case, ROOT)}/{rel}  {p.stat().st_size // 1024} kB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
