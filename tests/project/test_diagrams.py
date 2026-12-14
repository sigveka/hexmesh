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
Diagrams in the docs (decision 0067 points 6 and 7, task 0219).

Every ``mermaid`` fence in a tracked Markdown file says what it shows
(``accTitle`` and ``accDescr``: no tool needed, so it runs everywhere),
keeps to about 12 shapes, hard-codes no colour, and parses with Mermaid's
CLI ``mmdc`` (skipped where ``mmdc`` is missing).  The site turns a fence
into a light and a dark SVG, or leaves the code with a note.
"""

import html
import importlib.util
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def fences() -> list[tuple[str, int, str]]:
    """(file, line, source) of each mermaid fence in a tracked .md."""
    files = subprocess.run(["git", "ls-files", "*.md"], cwd=ROOT, check=True,
                           capture_output=True, text=True).stdout.split()
    out = []
    for name in files:
        path = ROOT / name
        if not path.is_file():
            continue
        lines = path.read_text(encoding="utf-8").split("\n")
        i = 0
        while i < len(lines):
            m = re.match(r"^(\s*)(`{3,})mermaid\s*$", lines[i])
            if m:
                start, close = i, m.group(1) + m.group(2)
                i += 1
                body = []
                while i < len(lines) and lines[i].rstrip() != close:
                    body.append(lines[i])
                    i += 1
                out.append((name, start + 1, "\n".join(body)))
            i += 1
    return out


FENCES = fences()
IDS = [f"{f}:{n}" for f, n, _ in FENCES]


def test_the_guide_has_its_diagrams():
    pages = {f for f, _, _ in FENCES}
    # GUIDE.md's "start with" diagram went in task 0243: its table says the
    # same, once
    for page in ["docs/guide/concepts.md", "docs/guide/solvers.md",
                 "docs/guide/first-simulation.md", "docs/guide/cli.md"]:
        assert page in pages, page


@pytest.mark.parametrize("name, line, source", FENCES, ids=IDS)
def test_each_diagram_says_what_it_shows(name, line, source):
    assert re.search(r"^\s*accTitle\s*:\s*\S", source, re.M), "no accTitle"
    assert re.search(r"^\s*accDescr\s*:\s*\S", source, re.M), "no accDescr"


@pytest.mark.parametrize("name, line, source", FENCES, ids=IDS)
def test_each_diagram_is_small_and_uncoloured(name, line, source):
    # node ids defined with a shape: id[..], id(..), id((..)), id{..}
    shapes = set(re.findall(r"\b([A-Za-z_][\w-]*)\s*(?:\[|\(|\{)", source))
    shapes -= {"subgraph"}
    assert len(shapes) <= 13, f"{len(shapes)} shapes"
    assert not re.search(r"^\s*(style|classDef|linkStyle)\b|%%\{\s*init", source, re.M), \
        "colours come from the site's config and GitHub's theme, not the fence"


@pytest.mark.skipif(not shutil.which("mmdc"), reason="mmdc (Mermaid's CLI) not installed")
@pytest.mark.parametrize("name, line, source", FENCES, ids=IDS)
def test_each_diagram_parses_with_mmdc(name, line, source, tmp_path):
    src = tmp_path / "d.mmd"
    src.write_text(source, encoding="utf-8")
    r = subprocess.run(["mmdc", "-q", "-i", str(src), "-o", str(tmp_path / "d.svg")],
                       capture_output=True, text=True, timeout=180)
    assert r.returncode == 0, r.stderr or r.stdout
    assert (tmp_path / "d.svg").stat().st_size > 0


def _site():
    spec = importlib.util.spec_from_file_location("site", ROOT / "docs" / "site.py")
    site = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(site)
    return site


ESSENS_BLOCK = ('<pre><code class="language-mermaid">flowchart LR\n'
                '  accTitle: A &amp; B\n  accDescr: A goes to B.\n'
                '  a[A] --&gt; b[B]\n</code></pre>')


def test_without_mmdc_the_site_keeps_the_code_and_a_note(tmp_path):
    d = _site().Diagrams(tmp_path, None, None)
    out = d.apply(ESSENS_BLOCK, "../", "https://example.invalid/blob/x/p.md")
    assert out.startswith(ESSENS_BLOCK)
    assert 'href="https://example.invalid/blob/x/p.md"' in out
    assert d.left == 1
    shutil.rmtree(d.tmp)


def test_the_alt_text_is_the_diagrams_own_description():
    source = html.unescape(ESSENS_BLOCK.split(">", 2)[2].rsplit("</code>", 1)[0])
    assert _site().alt_text(source) == "A & B. A goes to B."


def test_both_schemes_use_the_sites_palette():
    site = _site()
    css = (ROOT / "docs" / "site" / "hexmesh.css").read_text(encoding="utf-8")
    light = dict(re.findall(r"--c-([\w-]+):\s*light-dark\((#[0-9A-Fa-f]{6}),", css))
    dark = dict(re.findall(r"--c-([\w-]+):\s*light-dark\(#[0-9A-Fa-f]{6},\s*(#[0-9A-Fa-f]{6})\)", css))
    for scheme, palette in (("light", light), ("dark", dark)):
        colours = {v.upper() for v in palette.values()}
        theme = site.mermaid_config(scheme)["themeVariables"]
        for key, value in theme.items():
            if key != "fontFamily":
                assert value.upper() in colours, (scheme, key, value)


@pytest.mark.skipif(not shutil.which("mmdc"), reason="mmdc (Mermaid's CLI) not installed")
def test_with_mmdc_the_site_draws_a_light_and_a_dark_svg(tmp_path):
    d = _site().Diagrams(tmp_path, shutil.which("mmdc"), None)
    out = d.apply(ESSENS_BLOCK, "../", "unused")
    key = next(iter(d.drawn))
    assert f'srcset="../_static/diagrams/{key}-dark.svg"' in out
    assert f'src="../_static/diagrams/{key}-light.svg"' in out
    assert 'alt="A &amp; B. A goes to B."' in out
    for scheme in ("light", "dark"):
        assert (tmp_path / "_static" / "diagrams" / f"{key}-{scheme}.svg").stat().st_size > 0
    shutil.rmtree(d.tmp)
