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
"""Build the docs site: Essens renders the Markdown; this adds the rest.

Decision 0049, task 0137.  Run from anywhere::

    python3 docs/site.py [--out build/site] [--repo-url URL]

1. Lists every tracked ``.md`` outside ``hexmesh/`` and ``tests/``.
2. ``essens lint`` on them: an error-level diagnostic fails the build.
3. ``essens render`` in one call into the output folder, each page set
   in the layout ``docs/site/page.html.layout`` (``essens.yaml`` names it
   and holds the rest of the setup).
4. Fills the layout's markers per page: title, the path back to the
   root, the sidebar, the source link and commit.
5. Points links to files that aren't docs (LICENSE, ``.json``, ``.py``,
   folders) at GitHub at the current commit.
6. Copies hexmesh's profile (``docs/site/hexmesh.css``, the mark
   ``oh-mark.svg``; decision 0065) to ``_static/`` and the README's page
   to ``index.html``.
7. Checks every relative link and anchor; a broken one fails the build.
8. Draws each ``mermaid`` fence (Essens leaves it as code) as two static
   SVGs with Mermaid's CLI, ``mmdc``: one in the palette's light colours,
   one in its dark, chosen by ``prefers-color-scheme`` (decision 0067
   point 7, task 0219).  Without ``mmdc`` the code stays, with a note
   linking the page on GitHub; ``--require-mmdc`` (CI) fails instead.
9. Colours each Python, shell, C++ and JSON fence with Pygments (Essens
   colours only Essens code; task 0228): the inside of ``<pre><code
   class="language-X">`` becomes Pygments' short-class spans, which
   ``hexmesh.css`` colours from the palette.  The text a reader copies
   is unchanged.  Without Pygments the code stays plain, with a note;
   ``--require-pygments`` (CI) fails instead.

Pure Python and Essens (ESSENS_VERSION or later); ``mmdc`` for diagrams,
Pygments for code colours.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import posixpath
import re
import shutil
import subprocess
import sys
import tempfile
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "docs" / "site"
#: the files of hexmesh's profile, copied to _static/ (decision 0065)
STATIC = ("hexmesh.css", "oh-mark.svg", "toc-follow.js", "search.js")
#: the Essens release the site is built with (the docs workflow's pin)
ESSENS_VERSION = (0, 1, 9)
REPO_URL = "https://github.com/sigveka/hexmesh"
#: where the site is served (the README's link): link previews and the sitemap
#: need absolute addresses (task 0249)
SITE_URL = "https://sigveka.github.io/hexmesh/"
#: the link preview's picture, 1280×640 (``docs/gallery/build.py --social``)
SOCIAL = ROOT / "docs" / "gallery" / "img" / "social-preview.png"
#: the project's records: in the site, not in the sitemap or the search
RECORDS = ("docs/decisions/", "docs/tasks/", "docs/integrations/")

#: the sidebar, grouped by reader (decision 0070 point 2, task 0225): each
#: group is (title, folded, entries).  An entry is (source, label): a page
#: (label None: its <h1>), a page with an #anchor, "folder/" for a folder's
#: pages in a folded list (label: its title; a page listed elsewhere is
#: left out), "folder/*" for them unfolded, or "*" for every page not
#: listed anywhere.  A folded group opens on its own pages.
SIDEBAR = [
    ("Start", False, [("README.md", "Home"), ("README.md#get-started", "Get started"),
                      ("docs/WHY.md", "Why hexmesh"), ("docs/guide/concepts.md", "Concepts")]),
    ("Use", False, [("docs/GUIDE.md", "User guide"), ("docs/guide/*", None),
                    ("docs/GALLERY.md", "Gallery"), ("docs/gallery/APPLICATIONS.md", None),
                    ("docs/gallery/FEATURES.md", None), ("API.md", "API reference"),
                    ("docs/api/", "API by area"), ("docs/STABILITY.md", "Stability")]),
    ("Evidence", False, [("validation/README.md", "Validation"),
                         ("docs/gallery/VALIDATION.md", "Validation in pictures"),
                         ("validation/GLOSSARY.md", None), ("validation/VOLUNTEERS.md", None),
                         ("validation/", "Validation cases")]),
    ("Project", True, [("DESIGN.md", "Design"), ("docs/RESEARCH.md", "Research notes"),
                       ("docs/decisions/", "Decisions"), ("docs/tasks/", "Tasks"),
                       ("docs/integrations/", "Integrations"), ("CHANGELOG.md", "Changes"),
                       ("CONTRIBUTING.md", "Contributing"), ("docs/RELEASING.md", None),
                       ("validation/MAINTAINING.md", "Validation: for maintainers"),
                       ("*", "More")]),
]
#: tracked .md files that aren't pages
SKIP = {"CLAUDE.md"}
#: a group's pages in reading order, where alphabetical won't do (task 0205):
#: the guide's chapters follow its learning path
ORDER = {"docs/guide": ["install", "concepts", "first-network", "first-simulation", "networks", "sections", "solvers",
                        "plant-data", "centrelines", "pcf-without-code", "studies", "cli",
                        "what-to-watch", "examples",
                        "limitations", "glossary"],
         # the API pages (decision 0072 point 3): building, then what is built from
         "docs/api": ["network", "cross-sections", "fittings", "meshing", "interchange",
                      "study-runner", "errors", "agent"]}


# ---------------------------------------------------------------------------
# sources and Essens
# ---------------------------------------------------------------------------

def sources() -> list[str]:
    """Tracked Markdown files to render, repository-relative."""
    out = subprocess.run(["git", "ls-files", "*.md"], cwd=ROOT, check=True,
                         capture_output=True, text=True).stdout.split()
    # a dot-folder holds tool files, not pages: .claude/skills/*/SKILL.md
    # share a name, which Essens refuses as one document id (task 0257)
    return sorted(p for p in out
                  if not p.startswith(("hexmesh/", "tests/")) and p not in SKIP
                  and not any(part.startswith(".") for part in p.split("/")))


def essens(*args: str) -> subprocess.CompletedProcess:
    exe = shutil.which("essens")
    if exe is None:
        sys.exit("site: essens is not on PATH (docs/integrations/essens.md)")
    return subprocess.run([exe, *args], cwd=ROOT, capture_output=True, text=True)


def need_version(reported: str) -> str | None:
    """Why the Essens reporting *reported* can't build the site, or None."""
    m = re.search(r"(\d+)\.(\d+)\.(\d+)", reported)
    want = ".".join(map(str, ESSENS_VERSION))
    if m and tuple(map(int, m.groups())) >= ESSENS_VERSION:
        return None
    return (f"site: the site needs Essens {want} or later (layouts, one shared assets/, "
            f"fonts: none); this one reports {reported.strip() or 'nothing'}.  Install the "
            f"v{want} release archive (CONTRIBUTING.md, \"The docs site\").")


def which_build(reported: str) -> str:
    """What *reported* says the Essens is: a release, or a build between
    releases (``0.1.6+dev.<commit>`` from 0.1.6 on, semver's build part)."""
    m = re.search(r"(\d+\.\d+\.\d+)(?:\+dev\.(\w+))?", reported)
    if m is None:
        return f"an Essens reporting {reported.strip() or 'nothing'}"
    if m.group(2):
        return (f"Essens {m.group(0)}: a source build (commit {m.group(2)}), not a release; "
                f"its behaviour may differ from the archive CI builds with")
    return f"Essens {m.group(1)}, a release"


def check_version() -> None:
    reported = essens("--version").stdout
    why = need_version(reported)
    if why:
        sys.exit(why)
    print(f"site: {which_build(reported)}")


def lint(files: list[str]) -> None:
    """Fail on error-level diagnostics; report the rest by kind."""
    r = essens("lint", "--scratch", "--format", "json", *files)
    if r.returncode == 2:
        sys.exit(f"site: essens lint failed:\n{r.stderr}")
    try:
        entries = json.loads(r.stdout) if r.stdout.strip() else []
    except json.JSONDecodeError as e:
        sys.exit(f"site: essens lint wrote no JSON array ({e}):\n{r.stdout[:500]}")
    errors = [e for e in entries if e.get("severity") == "error"]
    kinds: dict[str, int] = {}
    for e in entries:
        k = f"{e.get('severity')} {e.get('kind')}"
        kinds[k] = kinds.get(k, 0) + 1
    for k, n in sorted(kinds.items()):
        print(f"site: lint: {n} × {k}")
    if errors or r.returncode == 1:
        for e in errors[:20]:
            src = e.get("source", {})
            print(f"  {e.get('doc_id')}:{src.get('line', '?')}: {e.get('kind')}: "
                  f"{e.get('message')}", file=sys.stderr)
        sys.exit(f"site: {len(errors)} error-level Essens diagnostic(s)")


def render(files: list[str], out: Path) -> None:
    # the layout and linked assets come from essens.yaml
    r = essens("render", "--scratch", "--to", "html", "--output-dir", str(out), *files)
    if r.returncode != 0:
        sys.exit(f"site: essens render failed:\n{r.stderr[-4000:]}")


# ---------------------------------------------------------------------------
# pages
# ---------------------------------------------------------------------------

def page_of(src: str) -> str:
    """The page Essens writes for *src* (``docs/GUIDE.md`` → ``docs/GUIDE.html``)."""
    return src[:-3] + ".html"


class _Scan(HTMLParser):
    """A page's ids, links, first <h1> text."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids: set[str] = set()
        self.links: list[str] = []
        self.fetches: list[str] = []          # what the browser loads: src, srcset, <link>
        self.h1: str | None = None
        self._in_h1 = False
        self._h1_text: list[str] = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.add(a["id"])
        if tag == "a" and a.get("name"):
            self.ids.add(a["name"])
        for k in ("href", "src"):
            if a.get(k):
                self.links.append(a[k])
        if a.get("src"):
            self.fetches.append(a["src"])
        if a.get("srcset"):
            self.fetches += [c.split()[0] for c in a["srcset"].split(",") if c.strip()]
        if tag == "link" and a.get("href"):
            self.fetches.append(a["href"])
        if tag == "object" and a.get("data"):
            self.fetches.append(a["data"])
        if tag == "h1" and self.h1 is None:
            self._in_h1 = True

    def handle_endtag(self, tag):
        if tag == "h1" and self._in_h1:
            self._in_h1 = False
            self.h1 = " ".join("".join(self._h1_text).split())

    def handle_data(self, data):
        if self._in_h1:
            self._h1_text.append(data)


class _Text(HTMLParser):
    """The main column's first paragraph with text, and its headings
    (h2 to h4, with their ids): a page's description and search entries."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.first: str | None = None
        self.heads: list[tuple[str, str]] = []
        self._main = self._skip = 0
        self._p: list[str] | None = None
        self._h: tuple[str, list[str]] | None = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "main":
            self._main += 1
        if not self._main:
            return
        if tag in ("script", "style", "nav"):
            self._skip += 1
        elif tag == "p" and self.first is None and not self._skip:
            self._p = []
        elif tag in ("h2", "h3", "h4") and a.get("id"):
            self._h = (a["id"], [])

    def handle_endtag(self, tag):
        if tag == "main":
            self._main -= 1
        elif tag in ("script", "style", "nav") and self._skip:
            self._skip -= 1
        elif tag == "p" and self._p is not None:
            text = " ".join("".join(self._p).split())
            self.first, self._p = (text or None), None
        elif tag in ("h2", "h3", "h4") and self._h is not None:
            text = " ".join("".join(self._h[1]).split())
            if text:
                self.heads.append((text, self._h[0]))
            self._h = None

    def handle_data(self, data):
        if self._p is not None:
            self._p.append(data)
        if self._h is not None:
            self._h[1].append(data)


def description(text: str, limit: int = 160) -> str:
    """A page's description for link previews (task 0249): its first
    paragraph's first sentence, plain text, at most *limit* characters.  A
    short one, a label such as "The question.", takes the next sentences
    up to 60 characters."""
    t = _Text()
    t.feed(text)
    para = t.first or ""
    parts = [x for x in re.split(r"(?<=[.!?])\s+", para) if x]
    one = ""
    for part in parts:
        one = f"{one} {part}".strip()
        if len(one) >= 60:
            break
    if len(one) > limit:
        one = one[:limit - 1].rsplit(" ", 1)[0].rstrip(",;:") + "…"
    return one


def page_url(page: str) -> str:
    """A built page's absolute address; the front page is the site's root."""
    return SITE_URL if page in ("README.html", "index.html") else SITE_URL + page


def full_title(src: str, title: str) -> str:
    """The ``<title>``: ``hexmesh`` on the front page, ``<page> · hexmesh``
    on the others (task 0249)."""
    return "hexmesh" if src == "README.md" else f"{title} · hexmesh"


def meta_tags(src: str, title: str, desc: str) -> str:
    """The page's description and link-preview tags (Open Graph, Twitter):
    content only, nothing a browser fetches (task 0249)."""
    e = html.escape
    url = page_url(page_of(src))
    tags = [("name", "description", desc), ("property", "og:title", full_title(src, title)),
            ("property", "og:description", desc), ("property", "og:url", url),
            ("property", "og:type", "website"), ("property", "og:site_name", "hexmesh"),
            ("property", "og:image", SITE_URL + "_static/social-preview.png"),
            ("property", "og:image:width", "1280"), ("property", "og:image:height", "640"),
            ("name", "twitter:card", "summary_large_image")]
    return "\n".join(f'<meta {k}="{e(n)}" content="{e(v)}">' for k, n, v in tags)


#: what every reader page's head must carry (``check_meta``)
META_NEEDED = ("description", "og:title", "og:description", "og:url", "og:image",
               "twitter:card")


def check_meta(out: Path, pages: list[str]) -> list[str]:
    """Pages missing a description or a link-preview tag, and a missing
    preview picture (task 0249)."""
    bad = []
    if not (out / "_static" / "social-preview.png").is_file():
        bad.append("_static/social-preview.png: missing")
    for page in pages:
        head = (out / page).read_text(encoding="utf-8").split("</head>")[0]
        for name in META_NEEDED:
            m = re.search(rf'<meta (?:name|property)="{re.escape(name)}" content="([^"]*)"', head)
            if not m or not m.group(1).strip():
                bad.append(f"{page}: no {name}")
    return bad


def is_reader_page(src: str) -> bool:
    return not src.startswith(RECORDS)


def sitemap(srcs: list[str]) -> str:
    """``sitemap.xml``: every reader page, the records left out (task 0249)."""
    urls = sorted({page_url(page_of(s)) for s in srcs if is_reader_page(s)})
    body = "\n".join(f"  <url><loc>{html.escape(u)}</loc></url>" for u in urls)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            f"{body}\n</urlset>\n")


def robots() -> str:
    return f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}sitemap.xml\n"


def search_index(entries: list[tuple[str, str, list[tuple[str, str]]]]) -> str:
    """``_static/search-index.js``: each reader page's title, address
    (from the site's root) and headings with their ids (task 0249)."""
    data = [[title, page, [[h, i] for h, i in heads]] for title, page, heads in entries]
    return ("window.HEXMESH_SEARCH = "
            + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n")


_NOT_FOUND = """<h1 id="page-not-found">This page isn't here</h1>
<p>It may have moved: the API reference is split into pages by area, and the
validation cases have pages of their own.  Try the search box above, or:</p>
<ul>
<li><a href="index.html">Home</a></li>
<li><a href="docs/GUIDE.html">The user guide</a></li>
<li><a href="API.html">The API reference</a></li>
<li><a href="docs/GALLERY.html">The gallery</a></li>
</ul>
"""


def not_found(front: str) -> str:
    """``404.html`` from the built front page: the same header and sidebar,
    the main column saying the page isn't here.  GitHub Pages serves it at
    any address, so its links go from the site's root path, not from where
    the reader is (task 0249)."""
    base = urlparse(SITE_URL).path
    text = re.sub(r"<title>.*?</title>", "<title>Page not found · hexmesh</title>", front,
                  count=1, flags=re.S)
    text = re.sub(r'<meta (?:name|property)="(?:description|og:[\w:]+|twitter:\w+)"[^>]*>\n?',
                  "", text)
    text = text.replace("</title>", '</title>\n<meta name="robots" content="noindex">', 1)
    start = text.index('<main class="site-main">') + len('<main class="site-main">')
    end = text.index('<footer class="site-footer">', start)
    text = (text[:start] + "\n" + _NOT_FOUND + '<footer class="site-footer">hexmesh\'s documentation'
            + text[text.index("</footer>", end):])
    text = re.sub(r'<aside class="site-toc"[^>]*>.*?</aside>\n?', "", text, flags=re.S)
    text = text.replace(' aria-current="page"', "")

    def root(m: re.Match) -> str:
        url = m.group(2)
        if url.startswith(("#", "/", "data:", "mailto:")) or _OUTSIDE.match(url):
            return m.group(0)
        return m.group(1) + base + url + m.group(3)
    return _HREF.sub(root, text)


def scan(text: str) -> _Scan:
    s = _Scan()
    s.feed(text)
    return s


def ordered(folder: str, members: list[str]) -> list[str]:
    """*members* of *folder* in :data:`ORDER`'s order, any others after,
    alphabetically."""
    order = ORDER.get(folder, [])
    rank = {f"{folder}/{name}.md": i for i, name in enumerate(order)}
    return sorted(members, key=lambda s: (rank.get(s, len(order)), s))


def nav_html(pages: dict[str, str], current: str) -> str:
    """The sidebar for *current*: SIDEBAR's groups, by reader."""
    def link(src: str, label: str | None = None) -> str:
        path, _, frag = src.partition("#")
        href = posixpath.relpath(page_of(path), posixpath.dirname(current) or ".")
        here = ' aria-current="page"' if page_of(path) == current and not frag else ""
        text = html.escape(label or pages[path])
        return f'<li><a href="{html.escape(href + ("#" + frag if frag else ""))}"{here}>{text}</a></li>'

    named = {e.partition("#")[0] for _, _, entries in SIDEBAR for e, _ in entries
             if not e.endswith(("/", "/*")) and e != "*"}

    def in_folder(folder: str) -> list[str]:
        return [s for s in pages if s.startswith(folder) and s not in named]

    def placed() -> set[str]:
        out = set(named)
        for _, _, entries in SIDEBAR:
            for e, _ in entries:
                if e.endswith("/*"):
                    out |= set(in_folder(e[:-1]))
                elif e.endswith("/"):
                    out |= set(in_folder(e))
        return out

    def folded(title: str, members: list[str], folder: str) -> list[str]:
        is_open = " open" if any(page_of(s) == current for s in members) else ""
        return [f"<li><details{is_open}><summary>{html.escape(title)} ({len(members)})</summary><ul>",
                *[link(s) for s in ordered(folder, members)], "</ul></details></li>"]

    out = []
    for title, fold, entries in SIDEBAR:
        items: list[str] = []
        mine: list[str] = []
        for e, label in entries:
            if e == "*":
                members = [s for s in pages if s not in placed()]
                if members:
                    items += folded(label or "More", members, "")
                    mine += members
            elif e.endswith("/*"):
                members = in_folder(e[:-1])
                nested = ["<ul>", *[link(s) for s in ordered(e[:-2], members)], "</ul>"]
                if items and items[-1].endswith("</li>"):     # under the entry before it
                    items[-1] = items[-1][:-len("</li>")] + "\n".join(nested) + "</li>"
                else:
                    items += nested
                mine += members
            elif e.endswith("/"):
                members = in_folder(e)
                if members:
                    items += folded(label or e, members, e[:-1])
                    mine += members
            elif e.partition("#")[0] in pages:
                items.append(link(e, label))
                mine.append(e.partition("#")[0])
        if not items:
            continue
        group = ['<ul class="nav-list">', *items, "</ul>"]
        if fold:
            is_open = " open" if any(page_of(s) == current for s in mine) else ""
            out += [f'<details class="nav-group"{is_open}><summary>{title}</summary>', *group, "</details>"]
        else:
            out += [f'<p class="nav-group">{title}</p>', *group]
    return "\n".join(out)


_HREF = re.compile(r'(\b(?:href|src)=")([^"]*)(")')


# --- Diagrams --------------------------------------------------------------

_MERMAID = re.compile(r'<pre><code class="language-mermaid">(.*?)</code></pre>', re.S)

# decision 0065's palette (docs/site/hexmesh.css), light and dark
_THEMES = {
    "light": {"background": "#FFFFFF", "primaryColor": "#E3EEFB",
              "primaryBorderColor": "#1F63B8", "primaryTextColor": "#1B2330",
              "lineColor": "#2B3440", "textColor": "#1B2330",
              "secondaryColor": "#E2F1E6", "tertiaryColor": "#EDF1F5",
              "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F3F6F9",
              "clusterBorder": "#DDE3EA"},
    "dark": {"background": "#0D1117", "primaryColor": "#15243A",
             "primaryBorderColor": "#6CA6EE", "primaryTextColor": "#E6EDF3",
             "lineColor": "#C9D1D9", "textColor": "#E6EDF3",
             "secondaryColor": "#15261B", "tertiaryColor": "#1A2029",
             "edgeLabelBackground": "#0D1117", "clusterBkg": "#161B22",
             "clusterBorder": "#30363D"},
}
_FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Noto Sans', Helvetica, Arial, sans-serif"


def mermaid_config(scheme: str) -> dict:
    # labels as SVG text, not HTML in a foreignObject: an <img> draws them,
    # and a foreignObject has the width CI's fonts measured, so a reader's
    # wider font is clipped (task 0235 B2).  Mermaid 11 reads the top-level
    # key; flowchart.htmlLabels alone no longer takes effect.
    return {"theme": "base", "htmlLabels": False, "flowchart": {"htmlLabels": False},
            "themeVariables": {**_THEMES[scheme], "fontFamily": _FONT}}


def alt_text(source: str) -> str:
    """accTitle and accDescr, the diagram's own description of itself."""
    found = dict(re.findall(r"^\s*(accTitle|accDescr)\s*:\s*(.+)$", source, re.M))
    return ". ".join(v.strip().rstrip(".") for v in (found.get("accTitle"), found.get("accDescr")) if v) + "."


class Diagrams:
    """Each fence drawn once per scheme into _static/diagrams/."""

    def __init__(self, out: Path, mmdc: str | None, puppeteer: Path | None):
        self.out, self.mmdc, self.puppeteer = out / "_static" / "diagrams", mmdc, puppeteer
        self.drawn: set[str] = set()
        self.left = 0                         # fences left as code (no mmdc)
        self.tmp = Path(tempfile.mkdtemp(prefix="hexmesh-site-"))
        for scheme in _THEMES:
            (self.tmp / f"{scheme}.json").write_text(json.dumps(mermaid_config(scheme)), encoding="utf-8")

    def draw(self, source: str) -> str:
        key = hashlib.sha256(source.encode("utf-8")).hexdigest()[:12]
        if key in self.drawn:
            return key
        self.out.mkdir(parents=True, exist_ok=True)
        src = self.tmp / f"{key}.mmd"
        src.write_text(source, encoding="utf-8")
        for scheme in _THEMES:
            cmd = [self.mmdc, "-q", "-i", str(src), "-o", str(self.out / f"{key}-{scheme}.svg"),
                   "-c", str(self.tmp / f"{scheme}.json"), "-b", "transparent"]
            if self.puppeteer:
                cmd += ["-p", str(self.puppeteer)]
            r = subprocess.run(cmd, capture_output=True, text=True)
            if r.returncode:
                sys.exit(f"site: mmdc failed on a diagram:\n{source}\n{(r.stderr or r.stdout)[-2000:]}")
        self.drawn.add(key)
        return key

    def apply(self, text: str, root: str, source_url: str) -> str:
        def one(m):
            source = html.unescape(m.group(1))
            if not self.mmdc:
                self.left += 1
                return (m.group(0) + '<p class="diagram-note"><em>A diagram: drawn on '
                        f'<a href="{source_url}">GitHub</a>, or in a site built with mmdc.</em></p>')
            key = self.draw(source)
            base = f"{root}_static/diagrams/{key}"
            return ('<figure class="diagram"><picture>'
                    f'<source media="(prefers-color-scheme: dark)" srcset="{base}-dark.svg">'
                    f'<img src="{base}-light.svg" alt="{html.escape(alt_text(source))}">'
                    '</picture></figure>')
        return _MERMAID.sub(one, text)


def rewrite_links(text: str, page: str, out: Path, blob: str) -> str:
    """Relative links to files that aren't pages go to GitHub at *blob*."""
    def fix(m):
        url = m.group(2)
        if not url or url.startswith(("#", "http:", "https:", "mailto:", "data:", "//")):
            return m.group(0)
        path, _, frag = url.partition("#")
        target = posixpath.normpath(posixpath.join(posixpath.dirname(page), path))
        if (out / target).is_file() or target.startswith("_static/"):
            return m.group(0)
        if target.startswith("..") or not (ROOT / target).exists():
            return m.group(0)                    # left for the link check to report
        kind = "tree" if (ROOT / target).is_dir() else "blob"
        new = f"{blob.replace('/blob/', f'/{kind}/')}/{target}" + (f"#{frag}" if frag else "")
        return m.group(1) + html.escape(new) + m.group(3)
    return _HREF.sub(fix, text)


def check_links(out: Path, pages: list[str]) -> list[str]:
    """Broken relative links and anchors, as "page: link" lines."""
    ids: dict[str, set[str]] = {}
    links: dict[str, list[str]] = {}
    for p in pages + ["index.html"]:
        s = scan((out / p).read_text(encoding="utf-8"))
        ids[p], links[p] = s.ids, s.links
    bad = []
    for p, ls in links.items():
        for url in ls:
            url = html.unescape(url)
            if url.startswith(("http:", "https:", "mailto:", "data:", "//")):
                continue
            path, _, frag = url.partition("#")
            target = (posixpath.normpath(posixpath.join(posixpath.dirname(p), path))
                      if path else p)
            if not (out / target).exists():
                bad.append(f"{p}: {url} (no such file)")
            elif frag and target.endswith(".html"):
                if target not in ids:
                    ids[target] = scan((out / target).read_text(encoding="utf-8")).ids
                if frag not in ids[target]:
                    bad.append(f"{p}: {url} (no anchor #{frag})")
    return bad


_OUTSIDE = re.compile(r"^(?:https?:)?//", re.I)
_CSS_URL = re.compile(r"""(?:url\(\s*['"]?|@import\s+['"])((?:https?:)?//[^'")\s]+)""", re.I)


def check_outside(out: Path) -> list[str]:
    """Requests that would leave the site (decision 0049, task 0223): an
    outside ``src``, ``srcset``, ``<link href>`` or ``<object data>`` in a
    page, or an outside ``url()`` or ``@import`` in a stylesheet or SVG, as
    "file: URL" lines.  Links (``<a href>``) may go anywhere."""
    bad = []
    for f in sorted(out.rglob("*")):
        rel = f.relative_to(out).as_posix()
        if f.suffix == ".html":
            bad += [f"{rel}: {u}" for u in scan(f.read_text(encoding="utf-8")).fetches
                    if _OUTSIDE.match(html.unescape(u))]
        elif f.suffix in (".css", ".svg"):
            bad += [f"{rel}: {u}" for u in _CSS_URL.findall(
                f.read_text(encoding="utf-8", errors="replace"))]
    return bad


#: what a page with a TOC loads, by its own path to the top: Essens's
#: script, which marks the section being read, and hexmesh's, which keeps
#: the marked entry in sight in a long TOC (task 0232)
TOC_SCRIPTS = {"assets/essens.js": "essens.js", "_static/toc-follow.js": "toc-follow.js"}


def check_toc(out: Path) -> list[str]:
    """Pages whose *On this page* can't mark the section being read (tasks
    0230, 0232): a page with Essens's TOC that doesn't load both of
    :data:`TOC_SCRIPTS` (deferred, by the page's own path to the top), or a
    file missing."""
    bad = [f"{p}: missing" for p in TOC_SCRIPTS if not (out / p).is_file()]
    for f in sorted(out.rglob("*.html")):
        text = f.read_text(encoding="utf-8")
        if 'id="essens-toc"' not in text:
            continue
        rel = f.relative_to(out).as_posix()
        up = "../" * rel.count("/")
        bad += [f"{rel}: doesn't load {name}" for p, name in TOC_SCRIPTS.items()
                if f'<script src="{up}{p}" defer></script>' not in text]
    return bad


# ---------------------------------------------------------------------------

_CODE = re.compile(r'<pre><code class="language-([\w+#.-]+)">(.*?)</code></pre>', re.S)
#: the fence languages coloured, and Pygments' lexer for each (task 0228);
#: any other (``text``, ``mermaid``, none) stays as Essens wrote it
LEXERS = {"python": "python", "py": "python", "pycon": "pycon",
          "bash": "bash", "sh": "bash", "shell": "bash", "console": "console",
          "powershell": "powershell", "ps1": "powershell",
          "cpp": "cpp", "c++": "cpp", "c": "c", "json": "json", "yaml": "yaml", "toml": "toml"}
#: the class prefix of Pygments' spans (``hl-k``, ``hl-s2``, …): hexmesh.css
CODE_CLASS = "hl-"


def pygments_or_none():
    """Pygments' ``highlight``, its lexer lookup and an HTML formatter, or
    None when Pygments isn't installed."""
    try:
        from pygments import highlight
        from pygments.formatters import HtmlFormatter
        from pygments.lexers import get_lexer_by_name
    except ImportError:
        return None
    return highlight, get_lexer_by_name, HtmlFormatter(nowrap=True, classprefix=CODE_CLASS)


def colour_code(text: str, pyg) -> tuple[str, int]:
    """*text* with each known fence's code as Pygments' spans, and the
    number coloured.  The wrapper stays; the code is unescaped and escaped
    again, so the text a reader copies is the same (``stripnl`` and
    ``ensurenl`` off, and a final newline a lexer adds anyway taken back:
    no newline added or dropped)."""
    if pyg is None:
        return text, 0
    highlight, lexer_for, formatter = pyg
    done = 0

    def one(m: re.Match) -> str:
        nonlocal done
        lang = m.group(1)
        if lang not in LEXERS:
            return m.group(0)
        code = html.unescape(m.group(2))
        lexer = lexer_for(LEXERS[lang], stripnl=False, ensurenl=False)
        body = highlight(code, lexer, formatter)
        if body.endswith("\n") and not code.endswith("\n"):
            body = body[:-1]                      # some lexers add one regardless
        done += 1
        return f'<pre><code class="language-{lang}">{body}</code></pre>'
    return _CODE.sub(one, text), done


#: the README's ASCII banner: on GitHub it is the logo; on the site the
#: header carries the logo, and the banner would be a code box with a Copy
#: button, cut off on phones (task 0235 B1).  No "<" inside, so it can't
#: reach past its own block.
BANNER = re.compile(r'<pre><code class="language-text">[^<]*structured all-hex '
                    r'meshes for pipe networks[^<]*</code></pre>\s*')


def drop_banner(text: str) -> str:
    """The README's page without its ASCII banner (the first match only)."""
    return BANNER.sub("", text, count=1)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.strip().split("\n\n")[0])
    ap.add_argument("--out", type=Path, default=ROOT / "build" / "site")
    ap.add_argument("--repo-url", default=REPO_URL)
    ap.add_argument("--require-mmdc", action="store_true",
                    help="fail if mmdc (Mermaid's CLI) is missing (CI)")
    ap.add_argument("--puppeteer-config", type=Path,
                    help="passed to mmdc -p (a browser path, --no-sandbox)")
    ap.add_argument("--require-pygments", action="store_true",
                    help="fail if Pygments (code colours) is missing (CI)")
    args = ap.parse_args(argv)
    out = args.out.resolve()

    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
                            capture_output=True, text=True).stdout.strip()
    blob = f"{args.repo_url}/blob/{commit}"
    files = sources()
    print(f"site: {len(files)} pages, commit {commit[:10]}")

    check_version()
    mmdc = shutil.which("mmdc")
    if not mmdc and args.require_mmdc:
        sys.exit("site: mmdc is not on PATH (npm install -g @mermaid-js/mermaid-cli; docs/integrations/mermaid.md)")
    pyg = pygments_or_none()
    if pyg is None and args.require_pygments:
        sys.exit("site: Pygments isn't installed (pip install pygments; the docs workflow pins it)")
    lint(files)
    if out.exists():
        shutil.rmtree(out)
    render(files, out)
    diagrams = Diagrams(out, mmdc, args.puppeteer_config)

    titles = {}
    for src in files:
        s = scan((out / page_of(src)).read_text(encoding="utf-8"))
        titles[src] = s.h1 or Path(src).stem

    coloured = 0
    entries: list[tuple[str, str, list[tuple[str, str]]]] = []
    for src in files:
        page = page_of(src)
        f = out / page
        text = f.read_text(encoding="utf-8")
        root = posixpath.relpath(".", posixpath.dirname(page) or ".")
        root = "" if root == "." else root + "/"
        text = (text.replace("@@FULLTITLE@@", html.escape(full_title(src, titles[src])))
                    .replace("@@META@@", meta_tags(src, titles[src], description(text)))
                    .replace("@@TITLE@@", html.escape(titles[src]))
                    .replace("@@ROOT@@", root)
                    .replace("@@NAV@@", nav_html(titles, page))
                    .replace("@@SOURCE@@", html.escape(f"{blob}/{src}"))
                    .replace("@@SOURCE_PATH@@", html.escape(src))
                    .replace("@@COMMIT@@", commit[:10])
                    .replace("@@REPO@@", html.escape(args.repo_url)))
        if src == "README.md":
            text = drop_banner(text)
        text = diagrams.apply(text, root, html.escape(f"{blob}/{src}"))
        text, n = colour_code(text, pyg)
        coloured += n
        f.write_text(rewrite_links(text, page, out, blob), encoding="utf-8")
        if is_reader_page(src):
            t = _Text()
            t.feed(text)
            entries.append((titles[src], "index.html" if src == "README.md" else page, t.heads))

    (out / "_static").mkdir(exist_ok=True)
    for name in STATIC:
        shutil.copy2(SITE / name, out / "_static" / name)
    shutil.copy2(out / "README.html", out / "index.html")
    (out / ".nojekyll").write_text("", encoding="utf-8")    # serve _static/ as is
    # link previews, a 404 page, a sitemap and the search index (task 0249)
    shutil.copy2(SOCIAL, out / "_static" / "social-preview.png")
    (out / "404.html").write_text(not_found((out / "index.html").read_text(encoding="utf-8")),
                                  encoding="utf-8")
    (out / "sitemap.xml").write_text(sitemap(files), encoding="utf-8")
    (out / "robots.txt").write_text(robots(), encoding="utf-8")
    index = search_index(entries)
    (out / "_static" / "search-index.js").write_text(index, encoding="utf-8")
    print(f"site: search index {len(entries)} pages, {len(index.encode('utf-8')) / 1e3:.0f} kB")

    shutil.rmtree(diagrams.tmp, ignore_errors=True)
    if diagrams.left:
        print(f"site: mmdc is not on PATH: {diagrams.left} diagram(s) left as code, with a note")
    else:
        print(f"site: {len(diagrams.drawn)} diagram(s) drawn, light and dark")
    if pyg is None:
        print("site: Pygments isn't installed: code blocks left plain")
    else:
        print(f"site: {coloured} code block(s) coloured")
    bad = check_links(out, [page_of(s) for s in files])
    for b in bad[:50]:
        print(f"  broken: {b}", file=sys.stderr)
    if bad:
        sys.exit(f"site: {len(bad)} broken relative link(s) or anchor(s)")
    outside = check_outside(out)
    for b in outside[:50]:
        print(f"  outside request: {b}", file=sys.stderr)
    if outside:
        sys.exit(f"site: {len(outside)} request(s) to outside the site (decision 0049)")
    meta = check_meta(out, [page_of(s) for s in files if is_reader_page(s)])
    for b in meta[:50]:
        print(f"  meta: {b}", file=sys.stderr)
    if meta:
        sys.exit(f"site: {len(meta)} missing description or link-preview tag(s) (task 0249)")
    toc = check_toc(out)
    for b in toc[:50]:
        print(f"  toc: {b}", file=sys.stderr)
    if toc:
        sys.exit(f"site: {len(toc)} page(s) whose On this page isn't marked (task 0230)")
    size = sum(p.stat().st_size for p in out.rglob("*") if p.is_file())
    print(f"site: wrote {out} ({size / 1e6:.1f} MB); links and anchors checked; "
          "no request leaves the site; every On this page marks its section")
    return 0


if __name__ == "__main__":
    sys.exit(main())
