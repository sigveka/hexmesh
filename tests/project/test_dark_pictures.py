"""
Pictures in dark mode (task 0240): every picture a reader page shows has a
dark twin beside it, ``name-dark.png`` (or ``.svg``), and the page shows the
two as a ``<picture>`` whose dark source answers ``prefers-color-scheme:
dark``.  ``validation/tools/themes.py`` holds the grounds, the file names,
the markup and the recolouring.
"""

import re
import subprocess
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from validation.tools import themes

ROOT = Path(__file__).resolve().parents[2]
#: badges are drawn for any ground (shields' own colours)
ANY_GROUND = ("docs/badges/",)
RECORDS = ("docs/tasks/", "docs/decisions/", "docs/integrations/")
NOT_READER = ("CHANGELOG.md", "DESIGN.md", "docs/RESEARCH.md")


def reader_pages() -> list[str]:
    out = subprocess.run(["git", "ls-files", "*.md"], cwd=ROOT, check=True,
                         capture_output=True, text=True).stdout.split()
    return [f for f in out if not f.startswith(RECORDS) and f not in NOT_READER]


def shown(page: str) -> list[str]:
    """The local pictures *page* shows, as repository paths."""
    text = (ROOT / page).read_text(encoding="utf-8")
    srcs = [a or b for a, b in re.findall(r'!\[[^\]]*\]\(([^)\s]+)\)|<img src="([^"]+)"', text)]
    return [(ROOT / page).parent.joinpath(s).resolve().relative_to(ROOT).as_posix()
            for s in srcs if not s.startswith(("http:", "https:", "//", "data:"))]


def test_the_pages_show_pictures():
    """So the checks below can't pass by finding nothing."""
    assert sum(len(shown(p)) for p in reader_pages()) >= 200


@pytest.mark.parametrize("page", reader_pages())
def test_every_picture_has_its_dark_twin_and_shows_as_a_pair(page):
    text = (ROOT / page).read_text(encoding="utf-8")
    missing = [p for p in shown(page) if not p.startswith(ANY_GROUND)
               and "-dark." not in p and not (ROOT / themes.dark(p)).is_file()]
    assert not missing, f"{page}: no dark twin for {missing}"
    assert not themes.unpaired(text, ROOT / page), f"{page}: run python3 -m validation.tools.themes"
    alone = [p for p in shown(page) if "-dark." in Path(p).name]
    assert not alone, f"{page}: a dark twin shown on its own: {alone}"


def test_the_dark_ground_is_the_site_s_and_github_s():
    css = (ROOT / "docs/site/hexmesh.css").read_text(encoding="utf-8")
    light, dark = re.search(r"--c-parchment:\s*light-dark\((#\w+),\s*(#\w+)\)", css).groups()
    assert themes.THEMES["light"]["bg"].lower() == light.lower()
    assert themes.THEMES["dark"]["bg"].lower() == dark.lower() == "#0d1117"


def test_names_and_markup():
    assert themes.themed("a/b.png", "light") == Path("a/b.png")
    assert themes.themed("a/b.png", "dark") == Path("a/b-dark.png")
    assert themes.dark("img/k1.png") == "img/k1-dark.png"
    pic = themes.picture("img/k1.png", 'width="60%" alt="a mesh"')
    assert pic == ('<picture><source media="(prefers-color-scheme: dark)" '
                   'srcset="img/k1-dark.png"><img src="img/k1.png" width="60%" alt="a mesh">'
                   "</picture>")


def test_pair_markup_pairs_only_pictures_with_a_twin_and_is_idempotent(tmp_path):
    (tmp_path / "img").mkdir()
    for name in ("a.png", "a-dark.png", "b.png", "c.png", "c-dark.png"):
        (tmp_path / "img" / name).write_bytes(b"")
    page = tmp_path / "p.md"
    text = ('<img src="img/a.png" width="50%" alt="A">\n'
            '<img src="img/b.png" alt="B">\n'
            '![C, with a [bracket\\]](img/c.png)\n'
            '<img src="https://example.org/x.png" alt="X">\n')
    once = themes.pair_markup(text, page)
    assert once.count("<picture>") == 2
    assert 'srcset="img/a-dark.png"><img src="img/a.png" width="50%" alt="A">' in once
    assert '<img src="img/b.png" alt="B">' in once and "img/b-dark" not in once
    assert 'srcset="img/c-dark.png"><img src="img/c.png" alt="C, with a [bracket]">' in once
    assert themes.pair_markup(once, page) == once
    assert themes.unpaired(text, page) and not themes.unpaired(once, page)


def test_dark_png_moves_greys_and_keeps_colours(tmp_path):
    a = np.full((4, 4, 3), 255, np.uint8)              # a white ground
    a[0, 0] = (0, 0, 0)                                # black text
    a[1, 1] = (0x55, 0x60, 0x6E)                       # a mesh edge
    a[2, 2] = (230, 159, 0)                            # a coloured series
    Image.fromarray(a).save(tmp_path / "x.png")
    out = themes.dark_png(tmp_path / "x.png")
    assert out == tmp_path / "x-dark.png"
    b = np.asarray(Image.open(out).convert("RGB")).astype(int)
    assert b.shape == a.shape
    assert tuple(b[3, 3]) == (0x0D, 0x11, 0x17)        # white → the dark ground
    assert tuple(b[0, 0]) == (0xE6, 0xED, 0xF3)        # black → the ink
    assert b[1, 1].mean() > 128                         # a dark edge reads light
    assert tuple(b[2, 2]) == (230, 159, 0)             # a colour is kept


def test_the_light_theme_leaves_matplotlib_alone():
    """A light picture is drawn as it was before the pairs (task 0240):
    the light files didn't change, so the repository grows by the dark ones
    alone."""
    import matplotlib
    before = dict(matplotlib.rcParams)
    with themes.mpl_theme("light"):
        assert dict(matplotlib.rcParams) == before
    with themes.mpl_theme("dark"):
        assert matplotlib.rcParams["figure.facecolor"] == themes.THEMES["dark"]["bg"]
    assert dict(matplotlib.rcParams) == before


def test_pair_folder_follows_the_light_picture_and_leaves_drawn_twins(tmp_path):
    """By hash, not file time (a checkout doesn't keep it), and a twin
    drawn in its own right (no hash) stays as drawn."""
    a = np.full((4, 4, 3), 255, np.uint8)
    Image.fromarray(a).save(tmp_path / "r.png")
    Image.fromarray(a).save(tmp_path / "d.png")
    Image.fromarray(a[..., 0]).save(tmp_path / "d-dark.png")     # drawn: no hash
    assert themes.pair_folder(tmp_path) == [tmp_path / "r-dark.png"]
    assert themes.made_from(tmp_path / "r-dark.png") is not None
    assert themes.made_from(tmp_path / "d-dark.png") is None
    assert themes.pair_folder(tmp_path) == []                     # nothing stale
    a[0, 0] = 0
    Image.fromarray(a).save(tmp_path / "r.png")                   # the light one changed
    Image.fromarray(a).save(tmp_path / "d.png")
    assert themes.pair_folder(tmp_path) == [tmp_path / "r-dark.png"]
    assert Image.open(tmp_path / "d-dark.png").mode == "L"        # still as drawn


def test_every_recoloured_twin_matches_its_light_picture():
    """A stale twin would show an old picture in dark mode only."""
    import hashlib
    for page in reader_pages():
        for p in shown(page):
            twin = ROOT / themes.dark(p)
            if p.endswith(".png") and twin.is_file() and themes.made_from(twin):
                assert themes.made_from(twin) == hashlib.sha256((ROOT / p).read_bytes()).hexdigest(), twin

