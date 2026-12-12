# Mermaid

Version-specific behaviour of Mermaid and its CLI, `mmdc`, as it
concerns hexmesh's docs.  **Role:** the guide's diagrams are ` ```mermaid `
fences (decision 0067 points 6 and 7, task 0219).  GitHub draws them in
the page; the docs site draws them at build time with `mmdc`
(`docs/site.py`), as static SVG.

## `mmdc` 11.12.0 (2026-12-06, task 0219)

**Setup.**
- Local: `@mermaid-js/mermaid-cli` 11.12.0 from npm, on Node 18.19.1.
  It runs with the Chrome puppeteer downloaded at install; no config.
- CI (`.github/workflows/site-build.yml`, which `docs.yml` and a docs
  push's `tests.yml` call; task 0227, 2026-12-07): the same version, pinned in
  `MERMAID_CLI_VERSION`, on the runner image's own Node and Google
  Chrome:
  - `PUPPETEER_SKIP_DOWNLOAD=true` at install, so no browser download;
  - a puppeteer config, `{"executablePath": <google-chrome>, "args":
    ["--no-sandbox"]}`, passed as `docs/site.py --puppeteer-config`.
    Without `--no-sandbox`, Chrome needs user namespaces the Ubuntu
    24.04 runner's AppArmor withholds.
- `docs/site.py --require-mmdc` (CI) fails if `mmdc` is missing; any
  `mmdc` error fails the build, naming the diagram.  Without `mmdc` and
  without the flag, a fence stays code with a note linking the page on
  GitHub.

**The config** (`docs/site.py`, `mermaid_config`): `theme: base` and
`themeVariables` from decision 0065's palette, once for light and once
for dark.  `htmlLabels: false` at the top level, and in `flowchart`.

**Labels were clipped on the site** (mmdc 11.12.0, Mermaid 11; design
session, 2026-12-12, task 0235 B2).
- **Found:** on the live site, every box of `guide/cli.md`'s loop lost its
  last letters ("check net.jsor", "estimat").
- **Cause:** with only `flowchart.htmlLabels: false`, Mermaid 11 still
  wrote each node label as HTML in a `<foreignObject>`, sized to the width
  the drawing browser measured.  CI's runner measured in a narrower font
  than readers have: its box for "check net.json" was 162 px against 167
  px here.  So the reader's text overflowed the foreignObject and was cut.
- **Reproduced here:** the diagram drawn with a narrow font (PT Sans Narrow),
  then shown in the site's font stack, clipped the same way.  More
  `flowchart.padding` (15 → 30) didn't help: the clip is the text's
  measured width, not the box's.
- **Fix:** `htmlLabels: false` at the config's top level.  The labels are
  then SVG `<text>` (no foreignObject in the output), and the same
  narrow-measured drawing shows every label whole.
- **Also:** a wide `LR` diagram shrinks with the column.  The loop was
  1577 px wide, so its text was about 8 px at 780 px.  Its labels are
  now the command names only (1069 px), and the exact commands are in
  the code block below it.

**Light and dark.**  Each diagram is drawn twice: `<key>-light.svg` and
`<key>-dark.svg` in `_static/diagrams/`.  The page shows them with
`<picture><source media="(prefers-color-scheme: dark)" …><img …>`.
- Chosen because the SVG's colours are fixed in the `<style>` `mmdc`
  writes into it (`#my-svg .node rect { fill: … }`).  CSS variables
  from the page don't reach an SVG in an `<img>`; inline SVGs would, but
  each `mmdc` SVG carries the same `id="my-svg"` and its own style
  sheet, so two inline diagrams on one page would restyle each other.
- The site follows the reader's system scheme (its CSS uses
  `light-dark()`), as `prefers-color-scheme` does, so the two agree.
- Checked in headless Chrome: both schemes read on their grounds.

**What differs from GitHub.**
- **Labels are SVG text, not HTML:** in an `<img>`, labels in a
  `<foreignObject>` (Mermaid's default, `htmlLabels: true`) may not
  render.  So no Markdown or HTML inside a label on the site; GitHub
  would accept them.  The fences use plain text.
- **Colours:** the site uses hexmesh's palette.  GitHub uses its own
  default and dark themes; the fences set no colours (the test checks:
  no `style`, `classDef` or `%%{init}`).
- **No interaction:** GitHub's viewer pans and zooms; the site's image
  is static, at most the column's width.
- **The alt text** is the fence's `accTitle` and `accDescr` joined.
  GitHub puts them on the SVG as `<title>` and `<desc>`.

**Inkscape is no viewer for these SVGs:** it ignores the embedded
`<style>`, and draws every shape black.  Check them in a browser.

**Time.**  Each `mmdc` call starts a browser: about 6 s per drawing
locally.  The site build went from about 30 s to about 110 s for 5
diagrams in 2 schemes (10 calls).  A diagram used on two pages (mesh
to simulation) is drawn once.  On the runner (ubuntu-latest, Node
v24.22.3, 2026-12-06): `npm install` 15 s; the build step 29 s → 68 s.

**GitHub** (checked 2026-12-06 on a pushed commit, logged out, in
headless Chrome): every fence renders, in its light and dark themes by
`prefers-color-scheme`; a diagram wider than the column gets pan and
zoom controls.
