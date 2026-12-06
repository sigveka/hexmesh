# 0219 — Diagrams in Mermaid and the annotated cross-section picture

- **Status:** ready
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
6. **The site, until Essens renders fences** (decision 0067 point 7):
   - `docs/site.py` renders each fence to an inline SVG with `mmdc` when
     it is installed;
   - otherwise it leaves Essens's code block and adds a one-line note
     linking the page on GitHub;
   - the docs workflow doesn't install Node.  Record in
     `docs/integrations/essens.md` how Essens 0.1.5 marks the fence
     (`<code class="language-mermaid">`).

**Accept.**
- The five diagrams and the picture are on their pages, and render on
  GitHub in light and dark: checked on a pushed commit, with the links
  under *Outcome*.
- The parse test passes locally with `mmdc`.  The `accTitle` check
  passes everywhere.
- The site builds.  With `mmdc`, the diagrams are SVG; without it, code
  and the note.

**Out of scope.**  Rendering Mermaid in CI (decision 0067 point 7);
diagrams in decisions and tasks (they may use Mermaid, under the same
rules, but none are required here).

## Agent notes

## Questions for design

## Outcome
