# 0219 — Diagrams in Mermaid and the annotated cross-section picture

- **Status:** done (2026-12-06)
- **Decision:** [0067](../decisions/0067-docs-paths-to-first-use-and-diagrams.md)
  (points 6, 7); colours from [0065](../decisions/0065-docs-site-visual-profile.md)
- **Depends on:** — (diagram 1 fits best after 0217's path table; any
  order works)

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  The guide has no pictures.  The flows that tie hexmesh
together are prose or ASCII: the pipeline, a network as a graph, mesh to
solver, the CLI loop.  The cross-section, whose counts decide the cell
count, is described only in words.

**Where.**  The pages named per diagram below; a test in
`tests/project/`; `docs/site.py` (local rendering); a picture script
beside `docs/gallery/build.py`, or in it.

**Do.**
1. **The rules for every diagram** (decision 0067 point 6):
   - a ` ```mermaid ` fence with `accTitle` and `accDescr`;
   - the code's names on the shapes and labels;
   - the text around it complete without it;
   - left-to-right where it fits a page's width; at most about 12
     shapes;
   - no colours hard-coded beyond `themeVariables` from decision 0065's
     palette, if GitHub honours them.  Check on a pushed page in light
     and dark; if GitHub fights them, use none.
2. **First set:**
   1. **Which path is mine:** from "I want to…" to the setup and the
      first page.  README *Get started* / GUIDE top.
   2. **The pipeline:** Intent → Place → Validate (pure Python) → Faces →
      Fill → Groups → Mesh (gmsh), as two subgraphs.  First network's
      *How it works*; DESIGN §5 may link it, not copy it.
   3. **A network as a graph:** the README's insulated tee as fittings
      (nodes) and interfaces (edges), open ends becoming the patches it
      names (`fluid_main_end`, …).  It replaces the first chapter's ASCII
      sketch; `networks.md`.
   4. **Mesh to simulation:** `Assembly` → `.msh` + `roles.json` →
      `gmshToFoam` → `splitMeshRegions` (CHT only) → roles applied →
      solver → ParaView.  `solvers.md`, and 0218's first-simulation
      page.
   5. **The agent and CLI loop:** `check` → `estimate` → `advise` →
      `apply` → `build`, with the JSON files between them, and the loop
      back to `check`.  `cli.md`; the README's agent section links it.
3. **The cross-section picture** (not Mermaid): the insulated tee's
   section render, annotated.
   - The labels: core (O-H face: the H core and its O ring), shells
     (steel, insulation), one arc's `n_arc` cells, each layer's
     `n_radial`, the four structural corners.
   - Make it from the gallery's section render, or draw it from the
     mesh (preferred: a script, so it is rebuilt with the gallery).
   - Light and dark variants, or one that reads on both.
   - Alt text that says what the labels say.  Goes in `sections.md`
     under *Cross-section specification*.
4. **Second set, after the first, if time allows** (each a commit of its
   own):
   - the public API's main classes (`PipeSpec`, `Assembly`, the
     fittings, `Interface`, `Mesh`) at the top of API.md;
   - the package layers (DESIGN §3), in CONTRIBUTING's *Where to start
     reading*;
   - a validation case's stages and their files, in validation/README's
     *How a case runs*;
   - how changes flow: decision → task → `next` → the gate → `main` →
     docs deploy (decisions 0052, 0066), in CONTRIBUTING.
5. **The parse test:** every ` ```mermaid ` fence in a tracked `.md`
   parses with `mmdc`.  The test skips when `mmdc` is missing (CI) and
   runs on the maintainer's machine.  Also check that each fence has
   `accTitle`.  That check needs no `mmdc`, so it runs everywhere.
6. **The site draws the diagrams** (decision 0067 point 7, amended
   2026-12-06: Essens declined to draw fences):
   - `docs/site.py` turns each fence into a static SVG with `mmdc` at
     build time, in place of Essens's `<pre><code
     class="language-mermaid">` block;
   - **CI:** the docs workflow installs `@mermaid-js/mermaid-cli`.
     First check whether the Ubuntu runner's Node and Chrome serve it
     without a browser download (`PUPPETEER_SKIP_DOWNLOAD`, the
     executable path in a puppeteer config).  Record the build's added
     time under *Outcome*.  A missing or failing `mmdc` fails the CI
     build;
   - **colours:** a Mermaid config with `themeVariables` from decision
     0065's palette.  For light and dark, try one SVG per scheme (a
     `<picture>`, or two inline SVGs shown by `prefers-color-scheme`) or
     CSS variables inside the SVG; say which works and why;
   - **locally without `mmdc`:** leave the code block with a one-line
     note linking the page on GitHub, and print that it did;
   - record in `docs/integrations/essens.md` how Essens 0.1.5 marks the
     fence (`<code class="language-mermaid">`), and in a
     `docs/integrations/mermaid.md` the `mmdc` version, its config and
     what renders differently from GitHub.

**Accept.**
- The five diagrams and the picture are on their pages, and render on
  GitHub in light and dark: checked on a pushed commit, with the links
  under *Outcome*.
- The parse test passes locally with `mmdc`.  The `accTitle` check
  passes everywhere.
- The site builds.  With `mmdc`, the diagrams are SVG; without it, code
  and the note.

**Out of scope.**  Diagrams in decisions and tasks (they may use Mermaid, under the same
rules, but none are required here).

## Agent notes

- **Design session, 2026-12-06 (decision 0070):** user docs are now
  visual first, and a diagram's surrounding text need not repeat it
  (0067 point 6 amended); `accDescr` carries its content.  Task 0225
  later moves diagrams 2 and 3 to a new *Concepts* page; place them as
  this task says until then.

- **Coding session, 2026-12-06:**
  - **The fences set no colours,** not even `themeVariables`: GitHub
    draws them in its own light and dark themes, and an `%%{init}` would
    be the same colours in both.  The site's two SVGs carry the palette
    (step 6).  The test forbids `style`, `classDef` and `%%{init}`.
  - **Diagram 5 needs an anchor:** `cli.md` gains a *The loop* heading,
    which the README's agent section links.  An `<a id>` before the
    paragraph didn't work on the site (Essens drops inline anchors).
  - **The picture is one PNG on a white card,** like the gallery's section
    images, so it reads on both schemes.  A `<picture>` pair would need
    raw HTML in the Markdown, which Essens doesn't read.
  - **Its counts are read from the mesh,** not typed: the H square is
    the core's centre surface; each ring's `n_radial` is its cells over
    4 × `n_arc`.  An axis-line node count first gave the core 4 instead
    of 5.

## Questions for design

## Outcome

**First set (commit after b5c60b8).**
- **Diagrams** (` ```mermaid `, `accTitle` and `accDescr`, ≤ 12 shapes):
  1. *Which page to start with*: `docs/GUIDE.md`, above the reader
     table;
  2. *the pipeline*, two subgraphs: `first-network.md` *How it works*;
  3. *the insulated tee as a graph*: `first-network.md`, in place of
     the ASCII sketch;
  4. *from an assembly to a simulation*: `solvers.md` *OpenFOAM* and
     `first-simulation.md` step 3;
  5. *the command's loop*: `cli.md` *The loop*, linked from the README's
     *With an agent*.
- **The picture:** `docs/gallery/img/insulated_tee_section_annotated.png`
  (188 kB), in `sections.md` under *Cross-section specification*, alt
  text giving every label.  Drawn by `docs/gallery/section_figure.py`
  (matplotlib, from the mesh); `docs/gallery/build.py` calls it when it
  renders `sections.insulated_tee`.
- **The site** (`docs/site.py`): each fence becomes `<key>-light.svg` and
  `<key>-dark.svg` in `_static/diagrams/`, shown by a `<picture>` on
  `prefers-color-scheme`; the alt text is `accTitle` and `accDescr`.
  `--require-mmdc` (CI) fails without `mmdc`; locally without it, the
  code stays with a note.  Checked in headless Chrome: both schemes read.
  Why two files and not CSS variables: [mermaid.md](../integrations/mermaid.md).
- **CI:** `docs.yml` installs `@mermaid-js/mermaid-cli@11.12.0` with
  `PUPPETEER_SKIP_DOWNLOAD`, on the runner's Google Chrome with
  `--no-sandbox`.  **Added time:** the build step took 29 s before
  (run 47700357695); locally the diagrams add about 75 s (10 `mmdc`
  calls).  **On the runner** (run 47707547034, 5837316): installing
  `mmdc` 15 s, the build step 68 s (from 29 s): **about 54 s added**.
  The image's Node is v24.22.3, its Chrome `/usr/bin/google-chrome`.
- **Tests:** `tests/project/test_diagrams.py`: each fence's `accTitle`
  and `accDescr`, shape count and no colours (everywhere); the `mmdc`
  parse (skipped without it); `site.py` with and without `mmdc`; both
  schemes' colours in the site's palette.  With the docs tests: 95
  passed.
- **Notes:** `docs/integrations/mermaid.md` (new, in the index) and
  `essens.md` (how 0.1.5 marks the fence; inline `<a id>` dropped).
**Second set** (step 4), one commit each:
- `API.md`, at the top: the main classes (`PipeSpec`, `Assembly`,
  `Fitting`, `Interface`, `Mesh`, `QualityReport`) and the calls
  between them;
- `CONTRIBUTING.md` *Where to start reading*: the package layers (DESIGN
  §3.1), with `io.writers` and the shared leaves;
- `validation/README.md` *How a case runs*: the six stages and their
  files, the solver-specific three grouped;
- `CONTRIBUTING.md` *How changes are made*: decision → task → `next` →
  the gate → `main` → the docs deploy.
- The site draws all 9; links and anchors resolve.

- **Checked on GitHub** (5837316, headless Chrome, logged out, the
  scheme set by `prefers-color-scheme`): every fence renders on its page
  with no error (GUIDE, first-network ×2, solvers, first-simulation,
  cli, API.md, CONTRIBUTING ×2, validation/README), in light and dark
  (GitHub's own themes: e.g. [first-network](https://github.com/sigveka/hexmesh/blob/5837316/docs/guide/first-network.md)).
  The insulated tee's graph is wider than GitHub's column: GitHub's
  viewer shows it with pan and zoom controls.