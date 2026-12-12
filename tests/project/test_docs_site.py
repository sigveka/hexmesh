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
    ("essens 0.1.6", True), ("essens 0.1.6+dev.e575b9d08856", True), ("essens 0.2.0", True),
    ("essens 1.0.0\n", True), ("essens 0.1.5", False), ("", False), ("essens", False)])
def test_an_older_essens_gets_a_message_naming_the_archive(reported, ok):
    why = _site().need_version(reported)
    assert (why is None) == ok
    if not ok:
        assert "0.1.6" in why and "CONTRIBUTING" in why


@pytest.mark.parametrize("reported, says", [
    ("essens 0.1.6\n", "Essens 0.1.6, a release"),
    ("essens 0.1.6+dev.e575b9d08856\n", "a source build (commit e575b9d08856)"),
    ("", "reporting nothing")])
def test_the_build_says_whether_its_essens_is_a_release(reported, says):
    # task 0224 step 6: from 0.1.6 a build between releases reports +dev.<commit>
    assert says in _site().which_build(reported)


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


def test_every_page_with_a_toc_loads_the_marker(tmp_path):
    # task 0230: the build fails a page with Essens's TOC and no toc.js, or
    # one that loads it by the wrong path; a page without a TOC needs none
    site = _site()
    tag = '<script src="{}_static/toc.js" defer></script>'
    toc = '<nav id="essens-toc" class="essens-toc"></nav>'
    (tmp_path / "docs/guide").mkdir(parents=True)
    (tmp_path / "a.html").write_text(tag.format("") + toc, encoding="utf-8")
    (tmp_path / "docs/guide/b.html").write_text(tag.format("../../") + toc, encoding="utf-8")
    (tmp_path / "docs/c.html").write_text(tag.format("") + toc, encoding="utf-8")
    (tmp_path / "docs/d.html").write_text(toc, encoding="utf-8")
    (tmp_path / "docs/e.html").write_text("<p>no toc</p>", encoding="utf-8")
    assert site.check_toc(tmp_path) == ["_static/toc.js: missing",
                                        "docs/c.html: doesn't load toc.js",
                                        "docs/d.html: doesn't load toc.js"]
    (tmp_path / "_static").mkdir()
    (tmp_path / "_static/toc.js").write_text("", encoding="utf-8")
    assert site.check_toc(tmp_path)[0] == "docs/c.html: doesn't load toc.js"


def test_the_marked_entry_reads_in_both_schemes():
    # task 0230: the current entry's colour on the page's ground, and the
    # script never scrolls the page and respects reduced motion
    css = PROFILE.read_text(encoding="utf-8")
    rule = re.search(r'\.site-toc a\[aria-current="location"\]\s*\{([^}]*)\}', css).group(1)
    colour = re.search(r"color:\s*var\((--c-[\w-]+)\)", rule).group(1)
    colours = _profile()
    assert all(contrast(colours[colour][s], colours["--c-parchment"][s]) >= AA for s in (0, 1))
    js = (SITE / "toc.js").read_text(encoding="utf-8")
    assert 'setAttribute("aria-current", "location")' in js
    assert "prefers-reduced-motion: reduce" in js and "passive: true" in js
    assert "scrollIntoView" not in js and "window.scroll" not in js   # only the TOC scrolls
    assert '<script src="@@ROOT@@_static/toc.js" defer></script>' in LAYOUT.read_text(
        encoding="utf-8")


def posixpath_rel(site, src):
    import posixpath
    return posixpath.relpath(site.page_of(src), "docs/guide")


# --- code colours (task 0228) --------------------------------------------------------

pygments = pytest.importorskip("pygments")      # pytest brings it; the site pins it in CI

#: fences with every character HTML escapes, blank lines, tabs and no final
#: newline, by language (a dict: a ("bash", …) tuple reads as an argv to
#: test_architecture's POSIX check, and nothing here runs)
FENCES = {
    "python": 'def f(a, b="<&>"):\n\t"""doc \'q\'"""\n\n\n    return a < b & 0x1F  # "c" \'d\'\n',
    "bash": 'echo "$HOME" > /tmp/x && cat <<EOF\n<&"\'>\nEOF\n',
    "sh": "for i in 1 2; do echo $i; done",
    "cpp": '#include <vector>\nint main() { return 1 < 2 && "x"[0]; }\n',
    "json": '{"a": [1, 2.5e-3, true, null], "b": "<&\\"\'>"}\n',
    "powershell": 'python -m validation run poiseuille  # "x" & <y>\n',
}


def _block(lang: str, code: str) -> str:
    """A fence as Essens writes it: every <, >, &, " and ' escaped."""
    esc = code.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;") \
        .replace('"', "&quot;").replace("'", "&#39;")
    return f'<pre><code class="language-{lang}">{esc}</code></pre>'


def _copied(block: str) -> str:
    """The text a reader selects and copies from a block."""
    import html
    inner = re.fullmatch(r'<pre><code class="[^"]*">(.*)</code></pre>', block, re.S).group(1)
    return html.unescape(re.sub(r"<[^>]+>", "", inner))


@pytest.mark.parametrize("lang, code", FENCES.items(), ids=list(FENCES))
def test_a_coloured_block_copies_as_its_source(lang, code):
    site = _site()
    block = _block(lang, code)
    out, n = site.colour_code(block, site.pygments_or_none())
    assert n == 1 and 'class="hl-' in out
    assert out.startswith(f'<pre><code class="language-{lang}">') and out.endswith("</code></pre>")
    assert _copied(out) == code                        # byte for byte, newlines included


@pytest.mark.parametrize("block", [
    _block("text", "a < b\n"), _block("mermaid", "flowchart LR\n  a --> b\n"),
    '<pre><code>plain &lt;\n</code></pre>', _block("fortran", "x = 1\n")])
def test_other_blocks_are_left_as_essens_wrote_them(block):
    site = _site()
    assert site.colour_code(block, site.pygments_or_none()) == (block, 0)


def test_without_pygments_the_code_stays_plain():
    site = _site()
    page = _block("python", "x = 1\n")
    assert site.colour_code(page, None) == (page, 0)


def _code_rules() -> dict[str, list[str]]:
    """hexmesh.css's code colours: each palette variable, the hl- classes it colours."""
    css = PROFILE.read_text(encoding="utf-8")
    return {var: re.findall(r"\.hl-([\w-]+)", classes) for classes, var in re.findall(
        r"\.site-main pre :is\(([^)]*)\)\s*\{\s*color:\s*var\((--c-[\w-]+)\)", css)}


@pytest.mark.parametrize("scheme", [0, 1], ids=["light", "dark"])
def test_every_code_colour_reads_on_the_code_ground(scheme):
    colours, rules = _profile(), _code_rules()
    assert len(rules) == 6, "keyword, string, comment, number, name, operator"
    ground = colours["--c-code-ground"][scheme]
    low = {var: round(contrast(colours[var][scheme], ground), 2) for var in rules
           if contrast(colours[var][scheme], ground) < AA}
    assert not low, f"under {AA}:1 on the code ground"


def test_the_roles_catch_the_tokens_of_real_code():
    """A Python and a shell block: the keyword, string, comment, number,
    name and operator spans each meet a rule."""
    site = _site()
    styled = {c for cs in _code_rules().values() for c in cs}
    code = 'import os\n\ndef run(n=2):\n    """Doc."""\n    return os.sep * n  # twice\n'
    out, _ = site.colour_code(_block("python", code), site.pygments_or_none())
    used = set(re.findall(r'class="hl-([\w-]+)"', out))
    for role in ({"kn", "k"}, {"s2", "sd", "s1"}, {"c1"}, {"mi"}, {"nf"}, {"o"}):
        assert role & used & styled, role


def test_the_workflow_pins_pygments_and_requires_it():
    flow = (ROOT / ".github" / "workflows" / "site-build.yml").read_text(encoding="utf-8")
    assert re.search(r'PYGMENTS_VERSION: "\d+\.\d+\.\d+"', flow)
    assert 'pip install "pygments==${PYGMENTS_VERSION}"' in flow
    assert "--require-pygments" in flow


def test_the_header_links_the_repository():
    # task 0234: every page's header links the repository, from REPO_URL
    # through @@REPO@@; the mark is inline (no outside request, task 0223)
    # and alone on phones, where the tagline goes so the header is one line
    layout = LAYOUT.read_text(encoding="utf-8")
    header = layout[layout.index('<header class="site-header"'):layout.index("</header>")]
    assert header.count('<a class="site-repo" href="@@REPO@@" aria-label="hexmesh on GitHub">') == 1
    assert '<svg class="site-repo-mark"' in header and 'aria-hidden="true"' in header
    assert "<img" not in header.split("site-repo", 1)[1]
    site = _site()
    assert '.replace("@@REPO@@", html.escape(args.repo_url))' in (ROOT / "docs" / "site.py").read_text(
        encoding="utf-8")
    assert site.REPO_URL.startswith("https://github.com/")
    css = PROFILE.read_text(encoding="utf-8")
    start = css.index("@media (max-width: 50rem)")
    phone = css[start:css.index("@media", start + 1)]
    assert ".site-tag, .site-repo-word { display: none; }" in phone


def test_the_front_page_has_no_ascii_banner():
    # task 0235 B1: the README's banner is the logo on GitHub; the site's
    # header has the logo, so the front page leaves the banner out, and
    # only the banner: the next code block stays
    site = _site()
    banner = ('<pre><code class="language-text">   _.--._\n  |  &#39;  |  structured all-hex '
              'meshes for pipe networks\n</code></pre>\n')
    other = '<pre><code class="language-text">structured all-hex meshes for pipe networks</code></pre>'
    page = '<h1 id="hexmesh">hexmesh</h1>\n' + banner + "<p>text</p>\n" + other
    out = site.drop_banner(page)
    assert "_.--._" not in out and out.startswith('<h1 id="hexmesh">hexmesh</h1>\n<p>text</p>')
    assert out.endswith(other)


def test_the_readme_has_no_contents_list():
    # task 0234: the site's On this page and GitHub's outline list the headings
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "\n## Contents\n" not in readme
    assert "](#contents)" not in readme


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_diagram_labels_are_svg_text(scheme):
    # task 0235 B2: Mermaid 11 reads htmlLabels at the top level; with only
    # flowchart.htmlLabels it wrote labels into a foreignObject as wide as
    # CI's fonts measured, and readers' wider fonts were clipped
    config = _site().mermaid_config(scheme)
    assert config["htmlLabels"] is False and config["flowchart"]["htmlLabels"] is False
