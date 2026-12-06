# 0067 — The docs' paths to first use, and diagrams in Mermaid

- **Status:** accepted; point 7 amended 2026-12-06 (below)
  (2026-12-05, the user, after the design session's
  assessment: "continue", taking its recommendations)
- **Date:** 2026-12-05
- **Tasks:** 0217, 0218, 0219
- **Relates to:** [0049](0049-docs-site-from-markdown.md) (Markdown stays
  the source; no Essens-only syntax), [0065](0065-docs-site-visual-profile.md)
  (the site's look)

## Context

The user asked how the documentation leads different readers to
actually use hexmesh, and whether it lacks diagrams showing how things
fit together.  The design session read the entry pages (README, GUIDE
and its chapters, WHY, CONTRIBUTING, VOLUNTEERS, the gallery and the
validation pages) on 2026-12-05.

**What works:**
- the README's front matter (hero, features, a ten-line example, the
  gallery, validation with numbers);
- the agent section;
- the volunteers' step-by-step guide, the best path in the docs.

**Where readers stall:**
1. **CFD engineers, the main audience, have no path from a mesh to a
   running case.**  `guide/solvers.md` stops after `gmshToFoam`, the
   region split and the patch roles.  No page shows the `0/` and
   `system/` files, a solver run and ParaView.
   - `hexmesh.io.write_openfoam_case` is public (in `__all__`, promised
     for 1.0) but appears nowhere in the guide.
   - The working cases (Poiseuille and the rest) are presented only as
     validation.
2. **The no-code route for plant data is one sentence.**  The README
   gives `hexmesh check line.pcf --spec sizes.json`, but nothing shows
   `sizes.json`.  The guide's learning path is Python-only.
3. **Two install stories:**
   - the README offers three setups (the release wheel, no clone; a
     clone for validation; a clone for development);
   - `guide/install.md`, step 1 of the learning path, says `pip install
     -e .` "from a checkout".
4. **The README's install comes late,** at line 338 of 598, after the
   PCF, agent, fittings and validation sections.  The first thing a
   reader can run (`hexmesh estimate example`) is buried with it.
5. **"Your first network" is overloaded.**  After the quick start it
   covers process pools, node corrections, OCC chord errors and second
   order.
6. **No pictures in the guide** (the gallery has 80), even where
   geometry is the point: the cross-section, with `n_arc`, `n_radial`
   and the layers.  The flows (the pipeline, network as graph, mesh to
   solver, the CLI loop) are prose or ASCII.
7. **No glossary for users:** *O-H*, *interface*, *port*, *fill*, SICN
   and scaled Jacobian are undefined where users meet them.
   `validation/GLOSSARY.md` serves the validation pages only.
8. **The README's *Website* link** points to a site not deployed yet
   (task 0216 deploys it).

**Mermaid, checked 2026-12-05:**
- GitHub renders ` ```mermaid ` fences natively, in light and dark;
- Essens 0.1.5 renders them as code (`<code class="language-mermaid">`),
  with no diagnostic;
- Essens draws Mermaid only through `{ FIGURE cmd=mermaid }` and
  `essens exec` (`essens describe figure-types`), which decision 0049
  keeps out of the Markdown;
- `mmdc` (Mermaid CLI) is installed on the maintainer's machine.

## Options

### Diagrams
- **A. Mermaid fences in the Markdown (chosen)**, for relations and flows.
  GitHub draws them, they diff as text, and agents read them.  Geometry
  stays pictures.
- **B. Pictures only** (SVG files drawn by hand or by script): they
  render everywhere, but each edit is a redraw and they drift from the
  text.

### Rendering Mermaid on the site
- **(a) Essens renders the fences** as SVG when it builds the site, with
  the Mermaid support it has (chosen; asked of the Essens session).
- **(b) `docs/site.py` renders them** with `mmdc` (fallback).  CI then
  needs Node and a headless browser.
- **(c) The browser renders them** with a vendored `mermaid.js`, about
  3 MB of script on each page.
- **(d) Committed SVGs:** they drift from their sources.

## Decision (accepted: A, with (a), and (b) as the fallback)

1. **Each kind of reader has a path that ends with something running,**
   linked from the README and the guide's start:
   - **using** (wheel install → `hexmesh estimate example` → the first
     network);
   - **simulating** (mesh → OpenFOAM case → solver → ParaView);
   - **from plant data without code** (PCF and a spec file → check →
     build → case);
   - **with an agent**, **volunteering**, **contributing**: as now.
2. **One install story.**  The README's three setups are the source.
   `guide/install.md` gives them or points to them, never a different
   default.
3. **The README** gets a short *Get started* block straight after the
   features table: install, one command, where each reader goes next.
   The full install section stays where it is.
4. **"Your first network" teaches the first network only.**  The
   advanced material moves to the chapters it belongs to, with anchors
   kept (as GUIDE's *Moved sections* does):
   - process pools go to studies;
   - corrections and OCC accuracy go to a *How hexmesh meshes* section;
   - second order goes to solvers.
   The chapter ends by opening the mesh and pointing to the first
   simulation.
5. **A user glossary**, `docs/guide/glossary.md`, for the meshing terms.
   Validation's glossary stays for validation.  Terms link to entries
   with hover text, as task 0199 does
   (`[term](glossary.md#term "short definition")`).
6. **Diagrams:** Mermaid fences for flows and relations; pictures for
   geometry.
   - Every diagram has `accTitle` and `accDescr`, so readers without
     the picture get its content.
   - The text around it stays complete without it: no fact lives only in
     a diagram.
   - Shapes and labels use the names the code uses (`Assembly.add`,
     `write_openfoam`, `roles.json`).
   - A test parses every fence with `mmdc` where it is installed, and
     skips otherwise.
   - First set (task 0219):
     - which path is mine;
     - the pipeline (pure Python, then gmsh);
     - a network as a graph of fittings and interfaces, open ends
       becoming patches;
     - mesh to simulation;
     - the agent and CLI loop;
     - plus **the annotated cross-section picture**.
   - Second set, as time allows: the public API's classes, the package
     layers, a validation case's stages, how changes flow (decision →
     task → `next` → gate → `main` → docs).
7. **On the site,** until Essens renders the fences, `site.py` renders
   them with `mmdc` when it is installed (locally).  Otherwise the site
   shows them as code, under a one-line note linking the page on
   GitHub.  The docs workflow doesn't install Node for this; if Essens
   declines (a), a decision on (b) or (c) follows.  The diagrams' colours
   follow decision 0065's palette where the renderer allows
   (`themeVariables`).

## Consequences

- **Tasks:**
  - 0217: the paths, one install story, the README's *Get started*, the
    slimmer first chapter, the glossary;
  - 0218: the two new pages, *Your first simulation* and *From an
    isometric, without code*;
  - 0219: the diagrams and the cross-section picture, the Mermaid test,
    and `site.py`'s local rendering.
- **The Essens session** is asked to render ` ```mermaid ` fences in
  Markdown (2026-12-05).
- **Tests:**
  - `test_readme` executes only `python` fences, so `mermaid` fences
    need no change there;
  - the new pages' commands are tested where they can run: meshing
    always, the OpenFOAM run under `-m openfoam`.
- **Future expansions:** the agent SDK (0019/0040) gains readable flow
  descriptions (Mermaid is text); 0018, 0021, 0030, 0035: none.
- **What becomes harder:** diagrams must be kept true when the code
  changes.  Using the code's names, and the parse test, keep that
  visible.

## Verified vs. assumed

- **Verified (2026-12-05):**
  - the stall points above, from reading the pages;
  - `write_openfoam_case` in `hexmesh.io.__all__`;
  - Essens 0.1.5's handling of a Mermaid fence (a scratch render);
  - `mmdc` on the maintainer's machine;
  - `test_readme`'s fence handling (`^```python`).
- **Assumed:**
  - that GitHub renders `accTitle`/`accDescr` and Mermaid's
    `themeVariables` in its fences: task 0219 checks on a pushed page;
  - that `write_openfoam_case` gives a runnable case with little added:
    task 0218 finds out, and reports what it lacks.

## Amendment (2026-12-06): the site draws the diagrams itself, in CI

The Essens user declined option (a) (`docs/integrations/essens.md`,
2026-12-06).  In Essens a fenced block stays code whatever its language;
a diagram is a `{ FIGURE cmd=mermaid }` in an `.ess` page, which
hexmesh's Markdown can't carry (decision 0049).  The user chose (b):
"site.py draws them in CI".

Point 7 now reads:
- **`docs/site.py` turns each ` ```mermaid ` fence into a static SVG at
  build time,** with Mermaid's CLI (`mmdc`), in place of Essens's code
  block.  No script and no outside request when a page is viewed
  (decision 0049).
- **The docs workflow installs the CLI.**  GitHub's Ubuntu runners
  likely have Node and Chrome already, so `mmdc` can use the installed
  browser and download none.  Task 0219 checks this and records the
  build's added time.
- **Colours** come from decision 0065's palette, through Mermaid's
  config file (`themeVariables`).  Light and dark follow the site, if
  the SVGs can (one SVG per scheme, or CSS variables in the SVG; the
  task says which works).
- **Where `mmdc` is missing** (a contributor's local build), `site.py`
  leaves the code block with the one-line note linking GitHub, as
  before, and says so in its output.  In CI a missing or failing `mmdc`
  fails the build.
- **The parse test** (point 6) runs where `mmdc` is installed.  In CI
  the docs build is the check, since it renders every fence.

