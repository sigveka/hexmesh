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
The docs site's look (decision 0065, task 0172): hexmesh's profile on
Essens's stylesheet.  Every text colour reaches 4.5:1 (WCAG AA) on each
ground Essens lists with it, in light and in dark; the layout keeps
Essens's styles and script and links the profile; the site needs the
pinned Essens.  Text checks: no Essens or browser needed.
"""

import importlib.util
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SITE = ROOT / "docs" / "site"
PROFILE = SITE / "hexmesh.css"
LAYOUT = SITE / "page.html.layout"

#: ``essens describe styling``, ``styling.text_colours_and_their_grounds``,
#: copied from Essens 0.1.5 (the ``describe`` contract 2.0, 2026-12-05)
DESCRIBE_CONTRACT = "2.0"
TEXT_GROUNDS = {
    "--c-basalt": ["--c-parchment", "--c-code-ground"],
    "--c-basalt-shade": ["--c-parchment", "--c-code-ground"],
    "--c-cerulean": ["--c-parchment", "--c-code-ground"],
    "--c-cerulean-shade": ["--c-parchment", "--c-code-ground", "--c-cerulean-tint"],
    "--c-comment-lt": ["--c-parchment", "--c-code-ground"],
    "--c-gold-text": ["--c-parchment", "--c-code-ground"],
    "--c-ink": ["--c-parchment", "--c-code-ground", "--c-parchment-dark"],
    "--c-parchment": ["--c-ink"],
    "--c-sienna": ["--c-parchment", "--c-code-ground", "--c-sienna-tint"],
    "--c-verdigris-text": ["--c-parchment", "--c-code-ground", "--c-verdigris-tint"],
    "--c-violet": ["--c-parchment", "--c-code-ground"],
}
#: the profile's own text on the header band, dark in both schemes
HEADER_GROUNDS = ("#1B2330", "#161B22")
HEADER_TEXT = ("#E6EDF3", "#AEB8C4")     # the title, the tagline
AA = 4.5


def _profile() -> dict[str, tuple[str, str]]:
    """The profile's ``:root`` colours as (light, dark) hex pairs."""
    css = PROFILE.read_text(encoding="utf-8")
    root = re.search(r":root\s*\{(.*?)\}", css, re.S).group(1)
    out = {}
    for name, value in re.findall(r"(--c-[\w-]+)\s*:\s*([^;]+);", root):
        pair = re.fullmatch(r"light-dark\(\s*(#[0-9A-Fa-f]{6})\s*,\s*(#[0-9A-Fa-f]{6})\s*\)",
                            value.strip())
        if pair:
            out[name] = pair.groups()
        elif re.fullmatch(r"#[0-9A-Fa-f]{6}", value.strip()):
            out[name] = (value.strip(), value.strip())
    return out


def _luminance(hex_: str) -> float:
    def channel(c: int) -> float:
        c /= 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (int(hex_[i:i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)


def contrast(a: str, b: str) -> float:
    """The WCAG contrast ratio of two ``#RRGGBB`` colours."""
    la, lb = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def test_contrast_is_the_wcag_ratio():
    assert contrast("#000000", "#FFFFFF") == pytest.approx(21)
    assert contrast("#777777", "#FFFFFF") == pytest.approx(4.48, abs=0.01)


def test_the_profile_sets_every_colour_essens_lists():
    colours = _profile()
    listed = set(TEXT_GROUNDS) | {g for gs in TEXT_GROUNDS.values() for g in gs}
    assert not listed - set(colours), "set in the profile, light and dark"


@pytest.mark.parametrize("scheme", [0, 1], ids=["light", "dark"])
def test_every_text_colour_reads_on_its_grounds(scheme):
    colours = _profile()
    low = [f"{text} on {ground}: {contrast(colours[text][scheme], colours[ground][scheme]):.2f}"
           for text, grounds in TEXT_GROUNDS.items() for ground in grounds
           if contrast(colours[text][scheme], colours[ground][scheme]) < AA]
    assert not low, f"under {AA}:1"


def test_the_header_text_reads_on_its_band():
    css = PROFILE.read_text(encoding="utf-8")
    for colour in (*HEADER_GROUNDS, *HEADER_TEXT):
        assert colour.upper() in css.upper()
    assert all(contrast(t, g) >= AA for t in HEADER_TEXT for g in HEADER_GROUNDS)


def test_the_grounds_list_is_essens_own():
    """Against ``essens describe styling`` when an Essens with the same
    ``describe`` contract is on PATH; skipped otherwise (as on CI)."""
    exe = shutil.which("essens")
    if exe is None:
        pytest.skip("no essens on PATH")
    try:
        described = json.loads(subprocess.run([exe, "describe"], capture_output=True,
                                              text=True, timeout=60).stdout)
        styling = json.loads(subprocess.run([exe, "describe", "styling"], capture_output=True,
                                            text=True, timeout=60).stdout)["styling"]
    except (json.JSONDecodeError, KeyError, subprocess.TimeoutExpired):
        pytest.skip("this essens has no styling contract")
    if described.get("contracts", {}).get("describe") != DESCRIBE_CONTRACT:
        pytest.skip(f"describe contract {described.get('contracts', {}).get('describe')}, "
                    f"not {DESCRIBE_CONTRACT}: re-copy TEXT_GROUNDS and the version")
    assert styling["text_colours_and_their_grounds"] == TEXT_GROUNDS


def test_the_layout_keeps_essens_and_links_the_profile():
    layout = LAYOUT.read_text(encoding="utf-8")
    for slot in ("&[preamble]", "&[textus]", "&[toc]"):
        assert layout.count(slot) == 1, slot
    assert '<link rel="stylesheet" href="@@ROOT@@_static/hexmesh.css">' in layout
    assert layout.index("&[preamble]") < layout.index("hexmesh.css"), "the profile after Essens's"
    assert layout.count("@@ROOT@@_static/oh-mark.svg") == 2, "the favicon and the header's mark"
    assert "katex" not in layout.lower() and "simple.css" not in layout


def test_essens_yaml_names_the_layout_and_links_assets():
    yaml = (ROOT / "essens.yaml").read_text(encoding="utf-8")
    assert re.search(r"^\s+layout: docs/site/page\.html\.layout\s*$", yaml, re.M)
    assert re.search(r"^\s+assets: linked\b", yaml, re.M)
    assert "pictures:" not in yaml


def _site():
    spec = importlib.util.spec_from_file_location("site", ROOT / "docs" / "site.py")
    site = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(site)
    return site


def test_the_site_copies_its_profile_and_nothing_vendored():
    site = _site()
    assert all((SITE / name).is_file() for name in site.STATIC)
    assert sorted(p.name for p in SITE.iterdir()) == sorted([*site.STATIC, LAYOUT.name])


def test_the_site_pins_the_workflows_essens():
    site = _site()
    workflow = (ROOT / ".github" / "workflows" / "site-build.yml").read_text(encoding="utf-8")
    pin = re.search(r'ESSENS_VERSION: "([\d.]+)"', workflow).group(1)
    assert pin == ".".join(map(str, site.ESSENS_VERSION))


@pytest.mark.parametrize("reported, ok", [
    ("essens 0.1.5", True), ("essens 0.2.0", True), ("essens 1.0.0\n", True),
    ("essens 0.1.4", False), ("", False), ("essens", False)])
def test_an_older_essens_gets_a_message_naming_the_archive(reported, ok):
    why = _site().need_version(reported)
    assert (why is None) == ok
    if not ok:
        assert "0.1.5" in why and "CONTRIBUTING" in why


def test_the_sidebar_is_grouped_by_reader():
    # decision 0070 point 2, task 0225: Start, Use, Evidence, Project (folded)
    site = _site()
    pages = {s: s for s in site.sources()}
    nav = site.nav_html(pages, "docs/guide/sections.html")
    assert re.findall(r'class="nav-group"[^>]*>(?:<summary>)?(\w+)', nav) == \
        ["Start", "Use", "Evidence", "Project"]
    assert '<details class="nav-group"><summary>Project' in nav          # folded here
    assert '<details class="nav-group" open><summary>Project' in site.nav_html(pages, "DESIGN.html")
    # every page is in the sidebar once
    for src in pages:
        assert nav.count(f'"{posixpath_rel(site, src)}"') == 1, src


def test_the_sidebar_folds_into_contents_on_phones():
    # task 0223: one <details>, open as written; a one-line script closes it
    # under the CSS's phone width; the summary names the page
    layout = LAYOUT.read_text(encoding="utf-8")
    nav = layout[layout.index('<nav class="site-nav"'):layout.index("</nav>")]
    assert re.search(r'<details class="nav-fold" id="nav-fold" open>\s*<summary>Contents '
                     r'<span class="nav-here">@@TITLE@@</span></summary>\s*@@NAV@@\s*</details>', nav)
    phone = re.search(r'matchMedia\("\((max-width: [\d.]+rem)\)"\)', nav).group(1)
    css = (SITE / "hexmesh.css").read_text(encoding="utf-8")
    assert f"@media ({phone})" in css
    assert ".nav-fold[open] > summary { display: none; }" in css     # wide: no toggle


def test_a_planted_outside_request_fails_and_links_pass(tmp_path):
    site = _site()
    (tmp_path / "a.html").write_text(
        '<a href="https://example.org/">a link</a><img src="b.svg">'
        '<img src="https://img.shields.io/x.svg"><link rel="stylesheet" href="//cdn.example/x.css">'
        '<picture><source srcset="c.svg 1x, http://example.org/d.svg 2x"></picture>',
        encoding="utf-8")
    (tmp_path / "s.css").write_text('@import "https://fonts.example/f.css"; a { b: url(e.svg) }',
                                    encoding="utf-8")
    assert site.check_outside(tmp_path) == [
        "a.html: https://img.shields.io/x.svg", "a.html: //cdn.example/x.css",
        "a.html: http://example.org/d.svg", "s.css: https://fonts.example/f.css"]


# --- the hero's <picture>, until Essens 0.1.6 (task 0226) ------------------------

def _readme_picture():
    return re.search(r"<picture>\n.*?\n</picture>", (ROOT / "README.md").read_text(
        encoding="utf-8"), re.S).group(0)


def _built_home(tmp_path, alt):
    (tmp_path / "README.html").write_text(
        f'<p>\n<img src="assets/0123456789abcdef.png" alt="{alt}">\n'
        '<img src="assets/fedcba9876543210.png" alt="Cross-section">\n</p>', encoding="utf-8")


def test_the_hero_s_picture_replaces_essens_s_still(tmp_path):
    site = _site()
    block = _readme_picture()
    alt = re.search(r'<img [^>]*alt="([^"]+)"', block).group(1)
    _built_home(tmp_path, alt)
    built = site.restore_hero(tmp_path, (ROOT / "README.md").read_text(encoding="utf-8"))
    page = (tmp_path / "README.html").read_text(encoding="utf-8")
    assert built in page and "0123456789abcdef" not in page and "fedcba9876543210" in page
    named = re.findall(r'(?:src|srcset)="([^"]+)"', block)
    copied = re.findall(r'(?:src|srcset)="assets/([^"]+)"', built)
    assert len(named) == len(copied) == 5               # 4 sources and the <img>
    assert len(set(copied)) == 4                        # the <img> is the light still
    for path, name in zip(named, copied):
        assert (tmp_path / "assets" / name).read_bytes() == (ROOT / path).read_bytes()
    assert re.sub(r'(src|srcset)="[^"]+"', "", built) == re.sub(r'(src|srcset)="[^"]+"', "", block)


@pytest.mark.parametrize("readme, alt, says", [
    ("no picture here", "x", "0 <picture> blocks"),
    (None, "a different alt", "found 0 times"),
])
def test_a_missing_hero_fails_the_build(tmp_path, readme, alt, says):
    site = _site()
    text = readme if readme is not None else (ROOT / "README.md").read_text(encoding="utf-8")
    _built_home(tmp_path, alt)
    with pytest.raises(SystemExit, match=says):
        site.restore_hero(tmp_path, text)


def posixpath_rel(site, src):
    import posixpath
    return posixpath.relpath(site.page_of(src), "docs/guide")
