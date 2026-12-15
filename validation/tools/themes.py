"""
Light and dark pictures (task 0240): every generated picture is drawn twice,
``name.png`` on the light ground and ``name-dark.png`` on the dark one, from
the same data at the same size.  A page shows the pair as a ``<picture>``
whose dark source answers ``prefers-color-scheme: dark``; GitHub and the docs
site both read it (``docs/integrations/essens.md``).

The grounds are the site's page grounds, which are also GitHub's
(``docs/site/hexmesh.css``: ``--c-parchment``), so a picture sits on the page
without a panel in either scheme.

Used by ``validation/tools/plots.py``, ``sketch.py`` and ``slices.py``, and by
the gallery's scripts under ``docs/gallery/``.  ``python3 -m
validation.tools.themes`` rewrites the reader pages' ``<img>`` tags into
pairs wherever a ``-dark`` file exists (idempotent).
"""

from __future__ import annotations

import html
import re
import sys
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

#: the two themes: page ground, ink (text, axes), a muted ink (captions,
#: grids), the mesh renders' edge and wall colours, and the file suffix
THEMES = {
    "light": {"bg": "#FFFFFF", "ink": "#1B2330", "muted": "#59636E", "grid": "#D0D7DE",
              "edge": "#55606E", "wall": "#D5D9DF", "suffix": ""},
    "dark": {"bg": "#0D1117", "ink": "#E6EDF3", "muted": "#9DA7B3", "grid": "#30363D",
             "edge": "#AEB8C4", "wall": "#3A424D", "suffix": "-dark"},
}
NAMES = tuple(THEMES)
DARK_MEDIA = "(prefers-color-scheme: dark)"


def themed(path: Path | str, theme: str) -> Path:
    """*path* for *theme*: ``a/b.png`` or ``a/b-dark.png``."""
    p = Path(path)
    return p.with_name(p.stem + THEMES[theme]["suffix"] + p.suffix)


def dark(src: str) -> str:
    """The dark twin of a picture's address: ``img/k1.png`` → ``img/k1-dark.png``."""
    stem, dot, ext = src.rpartition(".")
    return f"{stem}-dark.{ext}" if dot else src + "-dark"


def rgb(hex_colour: str) -> tuple[float, float, float]:
    """``#RRGGBB`` as three 0–1 floats (VTK's colours)."""
    h = hex_colour.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))  # type: ignore[return-value]


def mpl_rc(theme: str) -> dict:
    """matplotlib settings for *theme*: ground, text, axes, ticks, grid."""
    t = THEMES[theme]
    return {"figure.facecolor": t["bg"], "axes.facecolor": t["bg"],
            "savefig.facecolor": t["bg"], "savefig.edgecolor": t["bg"],
            "text.color": t["ink"], "axes.labelcolor": t["ink"], "axes.edgecolor": t["muted"],
            "axes.titlecolor": t["ink"], "xtick.color": t["ink"], "ytick.color": t["ink"],
            "grid.color": t["grid"], "legend.facecolor": t["bg"],
            "legend.edgecolor": t["grid"], "legend.labelcolor": t["ink"],
            "patch.edgecolor": t["ink"]}


@contextmanager
def mpl_theme(theme: str):
    """Draw inside this to use *theme*'s matplotlib settings.  The light
    theme is matplotlib's defaults, untouched, so a light picture drawn
    before the pairs came is drawn the same."""
    import matplotlib
    if theme == "light":
        yield THEMES[theme]
        return
    with matplotlib.rc_context(mpl_rc(theme)):
        yield THEMES[theme]


def picture(src: str, attrs: str) -> str:
    """A ``<picture>``: *src*'s dark twin for a dark scheme, *src* otherwise.
    *attrs* are the ``<img>``'s other attributes (``width="70%" alt="…"``)."""
    return (f'<picture><source media="{DARK_MEDIA}" srcset="{html.escape(dark(src))}">'
            f'<img src="{html.escape(src)}" {attrs.strip()}></picture>')


# --- a dark picture from a light one ---------------------------------------------

#: a pixel with less than this chroma (max − min of its channels, 0–1) is a
#: grey (the ground, text, edges, walls) and takes the dark theme; one with
#: more than FULL is a colour (a material, a field) and is kept
GREY, FULL = 0.10, 0.16


def dark_png(src: Path | str, dst: Path | str | None = None) -> Path:
    """The dark twin of a picture drawn on white: each grey's lightness
    reversed onto the dark ground (white → the ground, black → the ink),
    each colour kept, blended between by chroma.  Same size; written as
    ``name-dark.png`` beside *src* unless *dst* is given.

    For the 3-D renders and the pictures whose drawing isn't kept
    (task 0240): a lit wall's shading comes out reversed (a dark metal), the
    mesh's edges light on the dark ground, and materials and fields keep
    their colours.  The PNG is written with the light one's mode: a
    palette picture is quantised again to 256 colours."""
    import numpy as np
    from PIL import Image
    src = Path(src)
    out = Path(dst) if dst is not None else themed(src, "dark")
    im = Image.open(src)
    mode = im.mode
    flat = im.convert("RGBA")                     # any transparency: on white first
    white = Image.new("RGBA", flat.size, (255, 255, 255, 255))
    a = np.asarray(Image.alpha_composite(white, flat).convert("RGB")).astype(np.float32) / 255
    chroma = a.max(-1) - a.min(-1)
    light = a.mean(-1)
    bg, ink = (np.array(rgb(THEMES["dark"][k]), np.float32) for k in ("bg", "ink"))
    grey = bg + (1 - light)[..., None] * (ink - bg)
    w = np.clip((FULL - chroma) / (FULL - GREY), 0, 1)[..., None]
    o = Image.fromarray(np.round((w * grey + (1 - w) * a) * 255).astype(np.uint8))
    if mode == "P":
        o = o.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    info = {k: v for k, v in im.info.items() if k == "dpi"}
    from PIL.PngImagePlugin import PngInfo
    meta = PngInfo()                                 # which light picture it was made from
    meta.add_text(LIGHT_KEY, _sha(src))
    o.save(out, format="PNG", optimize=True, pnginfo=meta, **info)
    return out


#: the PNG text key in a recoloured twin: the SHA-256 of its light picture
LIGHT_KEY = "light-sha256"


def _sha(path) -> str:
    import hashlib
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def made_from(twin: Path) -> str | None:
    """The light picture's hash a twin was recoloured from; None for a twin
    drawn in its own right (matplotlib's), which stays as it is."""
    from PIL import Image
    with Image.open(twin) as im:
        return im.info.get(LIGHT_KEY)


def pair_folder(folder: Path, skip: tuple[str, ...] = ()) -> list[Path]:
    """A dark twin (:func:`dark_png`) for each PNG in *folder* that has none,
    or whose twin was recoloured from another version of it (by hash, not by
    file time, which a checkout doesn't keep).  A twin drawn in its own right
    is left alone; names starting with *skip* are left out."""
    made = []
    for png in sorted(Path(folder).glob("*.png")):
        if png.stem.endswith("-dark") or png.name.startswith(skip):
            continue
        twin = themed(png, "dark")
        if not twin.exists() or made_from(twin) not in (None, _sha(png)):
            made.append(dark_png(png, twin))
    return made


# --- the reader pages' markup --------------------------------------------------

_PICTURE = re.compile(r"<picture>.*?</picture>", re.S)
_IMG = re.compile(r'<img src="([^"]+)"([^>]*)>')
_MD_IMG = re.compile(r'!\[((?:[^\]\\]|\\.)*)\]\(([^)\s]+)\)')


def pair_markup(text: str, page: Path) -> str:
    """*text* with each picture whose ``-dark`` file exists beside it shown
    as a pair: an ``<img>`` or a Markdown image outside a ``<picture>``
    becomes :func:`picture`.  Already paired pictures, outside addresses
    and pictures without a dark file are left as they are."""
    def has_dark(src: str) -> bool:
        return not src.startswith(("http:", "https:", "//", "data:")) and \
            (page.parent / dark(src)).is_file()

    def img(m: re.Match) -> str:
        return picture(html.unescape(m.group(1)), m.group(2)) if has_dark(html.unescape(m.group(1))) \
            else m.group(0)

    def md(m: re.Match) -> str:
        alt, src = m.group(1), m.group(2)
        if not has_dark(src):
            return m.group(0)
        return picture(src, f'alt="{html.escape(alt.replace(chr(92), ""), quote=True)}"')

    out, last = [], 0
    for m in _PICTURE.finditer(text):            # leave existing pairs alone
        chunk = text[last:m.start()]
        out += [_MD_IMG.sub(md, _IMG.sub(img, chunk)), m.group(0)]
        last = m.end()
    chunk = text[last:]
    out.append(_MD_IMG.sub(md, _IMG.sub(img, chunk)))
    return "".join(out)


def unpaired(text: str, page: Path) -> list[str]:
    """The pictures *page* shows outside a pair that have a ``-dark`` file."""
    return [m.group(0)[:80] for m in _IMG.finditer(_PICTURE.sub("", text))
            if (page.parent / dark(html.unescape(m.group(1)))).is_file()] + \
           [m.group(0)[:80] for m in _MD_IMG.finditer(_PICTURE.sub("", text))
            if (page.parent / dark(m.group(2))).is_file()]


def main(argv: list[str] | None = None) -> int:
    """Rewrite the given pages (default: every tracked ``.md`` outside the
    records) so each picture with a dark file is shown as a pair."""
    import subprocess
    args = sys.argv[1:] if argv is None else argv
    pages = [ROOT / a for a in args] or [
        ROOT / f for f in subprocess.run(["git", "ls-files", "*.md"], cwd=ROOT, check=True,
                                         capture_output=True, text=True).stdout.split()
        if not f.startswith(("docs/tasks/", "docs/decisions/"))]
    changed = 0
    for page in pages:
        text = page.read_text(encoding="utf-8")
        new = pair_markup(text, page)
        if new != text:
            page.write_text(new, encoding="utf-8", newline="\n")
            changed += 1
            print(f"paired: {page.relative_to(ROOT)}")
    print(f"{changed} page(s) changed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
