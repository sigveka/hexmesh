"""The README's badges as SVG files in ``docs/badges/`` (task 0223).

The site makes no request outside itself (decision 0049), so the badges
are files here, not shields.io URLs.  Each is written from the value the
repository already states: the Python floor and gmsh pin from
``pyproject.toml``, the version from ``hexmesh.__version__``, the licence
from ``pyproject.toml``, and the OpenFOAM versions the validation runs on
(``OPENFOAM`` below).  The look is shields' flat style, plainer: no
gradient, no shadow.

    python3 tools/badges.py           # write the files
    python3 tools/badges.py --check   # exit 1 if a file is out of date

``tests/project/test_readme.py`` runs the check, so a version bump that
forgets the badges fails.
"""
from __future__ import annotations

import argparse
import re
import sys
import tomllib
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "badges"

# The OpenFOAM versions the validation cases run on: v1912 native, v2406 in
# Docker (hexmesh.study.openfoam.V2406; docs/integrations/openfoam.md).
OPENFOAM = "v1912 · v2406"

GREY = "#555"
HEIGHT = 20
PAD = 6                         # each side of a text
FONT = "Verdana,DejaVu Sans,sans-serif"


def _char_width(c: str) -> float:
    """Verdana 11 px, roughly; ``textLength`` makes the text fit exactly."""
    if c in "il.,:;|!'· ":
        return 3.9
    if c in "fjrt()":
        return 4.6
    if c in "mwMW≥":
        return 9.5
    if c.isupper():
        return 7.5
    if c.isdigit():
        return 7.0
    return 6.6


def text_width(text: str) -> int:
    return round(sum(_char_width(c) for c in text))


def svg(label: str, value: str, colour: str) -> str:
    """One flat badge: *label* on grey, *value* on *colour*."""
    lw, vw = text_width(label) + 2 * PAD, text_width(value) + 2 * PAD
    w = lw + vw
    alt = escape(f"{label} {value}")
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{HEIGHT}" '
        f'role="img" aria-label="{alt}">\n'
        f"<title>{alt}</title>\n"
        f'<rect width="{lw}" height="{HEIGHT}" rx="3" fill="{GREY}"/>\n'
        f'<rect x="{lw - 3}" width="{vw + 3}" height="{HEIGHT}" rx="3" fill="{colour}"/>\n'
        f'<rect x="{lw - 3}" width="3" height="{HEIGHT}" fill="{colour}"/>\n'
        f'<g fill="#fff" font-family="{FONT}" font-size="11" text-anchor="middle">\n'
        f'<text x="{lw / 2:g}" y="14" textLength="{lw - 2 * PAD}" '
        f'lengthAdjust="spacingAndGlyphs">{escape(label)}</text>\n'
        f'<text x="{lw + vw / 2:g}" y="14" textLength="{vw - 2 * PAD}" '
        f'lengthAdjust="spacingAndGlyphs">{escape(value)}</text>\n'
        "</g>\n</svg>\n")


def values() -> dict[str, tuple[str, str, str]]:
    """file stem -> (label, value, colour), from what the repository states."""
    meta = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    python = re.fullmatch(r">=\s*([\d.]+)", meta["requires-python"]).group(1)
    low, below = next(re.fullmatch(r"gmsh>=([\d.]+)(?:,<(\d+))?", d).groups()
                      for d in meta["dependencies"] if d.startswith("gmsh"))
    # ">=4.12,<6" reads "4.12 – 5": the last major supported (task 0258)
    gmsh = low if below is None else f"{low} – {int(below) - 1}"
    sys.path.insert(0, str(ROOT))
    import hexmesh
    return {
        "python": ("python", f"≥ {python}", "#3776ab"),
        "gmsh": ("gmsh", gmsh, GREY),
        "openfoam": ("OpenFOAM", OPENFOAM, "#2a6ebb"),
        "version": ("version", hexmesh.__version__, "#888"),
        "licence": ("licence", meta["license"], "#2e7d32"),
        # the try-it notebook (task 0239); white on it is 4.8:1
        "colab": ("open in", "Colab", "#b35a00"),
    }


def files() -> dict[Path, str]:
    return {OUT / f"{stem}.svg": svg(*v) for stem, v in values().items()}


def stale() -> list[str]:
    """The badge files that are missing or differ from what ``files`` writes."""
    return [(p.relative_to(ROOT) if p.is_relative_to(ROOT) else p).as_posix()
            for p, text in files().items()
            if not p.exists() or p.read_text(encoding="utf-8") != text]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="exit 1 if a badge is out of date")
    args = ap.parse_args(argv)
    if args.check:
        bad = stale()
        for p in bad:
            print(f"out of date: {p} (python3 tools/badges.py)")
        return 1 if bad else 0
    OUT.mkdir(parents=True, exist_ok=True)
    for p, text in files().items():
        p.write_text(text, encoding="utf-8", newline="\n")
        print(p.relative_to(ROOT).as_posix())
    return 0


if __name__ == "__main__":
    sys.exit(main())
