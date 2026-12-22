# 0240 — Pictures in dark mode: a dark version of every generated picture

- **Status:** done
- **Decision:** [0077](../decisions/0077-reach-at-1-0.md) item 5;
  [0065](../decisions/0065-docs-site-visual-profile.md) (the site's
  look)
- **Depends on:** none.
- **Blocks:** 0236 part B.  Before 1.0.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  In dark mode every plot, render and sketch is a light image in
a bright white panel (task 0235's step 4, 2026-12-13: all 79 reader
pages).  The front page's cross-section beside the animated hero is the
first one a visitor sees.  The diagrams and the hero already have dark
versions; the rest don't.

**Where.**  `docs/gallery/build.py` (the renders, the section figure,
the gallery pages), `validation/tools/plots.py` (case figures and
gate charts), the case sheets' picture markup (`validation/tools/sheet.py`),
`docs/gallery/section_figure.py` and the other figure scripts under
`docs/gallery/`, hand-drawn SVGs (`validation/*/img/sketch.svg`),
`docs/site/hexmesh.css`, `docs/integrations/essens.md`.

**Do.**
1. **Check how a page picks a picture by scheme**, on GitHub and on the
   site.  The hero uses `<picture>` with `prefers-color-scheme`
   sources; confirm Essens 0.1.7 keeps a `<picture>` in other pages, and
   GitHub's `#gh-dark-mode-only` fragment as the alternative.  Use one
   way everywhere, and record it in `docs/integrations/essens.md`.
2. **One helper per generator** that writes `name.png` and
   `name-dark.png` (or `.svg`): matplotlib with a dark style (the
   site's dark background and ink, from `hexmesh.css`), and the 3-D
   renders with a dark or transparent background.  Same data, same
   size, same file names plus `-dark`.
3. **Every generated picture gets its pair:** the gallery's renders and
   section figures, the README's cross-section, each case's
   `figure.png`, `gates.svg` and plots.  Regenerate them all.
4. **Hand-drawn SVG sketches:** a transparent background, and strokes
   and text in `currentColor` or a colour readable on both, rather than
   a second file.
5. **The markup:** every page that shows a generated picture uses the
   pair (step 1's way), written by the generator, not by hand.
6. **Look:** build the site; screenshot the front page, the gallery, a
   case page and its RESULTS in light and dark at 1366 px, as task 0235
   did; check every picture on the 79 reader pages has a dark version
   (a script, not by eye).  Pictures in the scratchpad, not committed.
7. **Disk:** count the size added to the repository (`du`); keep PNGs
   optimised (`optipng` or matplotlib's own) so the pair adds less than
   the light set alone did.

**Accept.**
- No reader page shows a white panel in dark mode, on the site and on
  GitHub (screenshots in *Outcome*).
- Every generated picture has its dark version, by the generator.
- The site build and the tests pass; the size added is recorded.

**Out of scope.**  Restyling the plots' content; the animated hero
(done, task 0192).

## Agent notes

- **Step 1:** `<picture>` with a `prefers-color-scheme: dark` source, as
  the hero has.  GitHub reads it, and Essens 0.1.6 keeps it on every
  page ([essens.md](../integrations/essens.md), 2026-12-15).
  `#gh-dark-mode-only` is GitHub's alone, so it isn't used.
- **One module, `validation/tools/themes.py`:**
  - the two grounds, which are the site's `--c-parchment` and GitHub's
    (`#FFFFFF`, `#0D1117`);
  - `themed()` and `dark()` for the names;
  - `mpl_theme()` for matplotlib;
  - `picture()` and `pair_markup()` for the markup;
  - `dark_png()` and `pair_folder()` for a dark twin made from a light
    picture.
  `python3 -m validation.tools.themes` pairs the hand-written pages'
  pictures wherever a twin exists, and is idempotent.
- **Two ways to make a twin:**
  - **Drawn twice** (matplotlib: `plots.py`'s graphs, gate and history
    charts and glossary pictures, and `sketch.py`'s sketches).  The light
    theme is matplotlib's defaults and each picture's old colours (`C(key,
    light)`), so **every light file came out byte-identical** and git
    stores the dark ones only.  The first try changed all 67 light files;
    the light theme now leaves matplotlib alone, and a test says so.
  - **Recoloured from the light picture** (`dark_png`), for:
    - the VTK renders (gallery, validation meshes);
    - the figure scripts (`section_figure`, `api_figures`,
      `guide_figures`);
    - the flow pictures and the PCF preview.
    A grey pixel's lightness is reversed onto the dark ground, a
    coloured one kept, blended by chroma (thresholds 0.10 and 0.16).
    So the mesh edges come out light, the walls' shading reversed (a
    dark metal), and materials and fields unchanged.  Rendering the 3-D
    scenes again would have meant meshing all 35 examples and every
    validation level.  The flow pictures can't be drawn again as they
    were: their title, scale and view were never recorded.  The
    generators now make the twin after each picture: `build.py`'s
    `pair_images`, `slices.render`, and the three figure scripts' `main`.
    Two material greys (`#2b2b2b`, `#8e979f`) are reversed too; they stay
    neutral greys.
  - The hero and the social card keep their own (task 0192).  The
    badges are drawn for any ground and stay single.
- **Step 4, the sketches, aren't hand-drawn:** `sketch.py` draws them
  with matplotlib, so they are drawn twice like the graphs.  No
  `currentColor`: an SVG in an `<img>` can't see the page's colour.
- **The markup is written by the generators:**
  - `build.py`'s `markdown_pages`, `update_readme` and `write_readme`;
  - `plots.py`'s RESULTS graphs;
  - `sheet.py`'s sheet, via `pair_markup`.
  The hand-written pages were paired once by the module's command: 30
  pages.
- **Found on the way:**
  - two globs of `img/flow_*.png` (the sheet's and the gallery's) picked
    up the twins as pictures of their own.  They skip `-dark` now, and so
    do two tests;
  - on the site, Essens renames both files by hash (essens.md), so a
    check compares `currentSrc` with the `<source>`;
  - `pair_folder` first judged a twin stale by file time.  It replaced
    six matplotlib-drawn twins with recoloured ones, because `plots.py`
    drew dark before light.  A checkout doesn't keep file times anyway.
    Now a recoloured twin stores its light picture's SHA-256 (PNG text
    `light-sha256`).  `pair_folder` remakes a twin only when it is
    missing or the hash differs.  A twin without the hash is drawn, and
    is never touched.  `plots.py` draws light, then dark.  A second
    `pair_images` makes nothing.

## Questions for design

## Outcome

Done 2026-12-15.

- **Pictures:** 231 dark twins, every picture the reader pages show
  except the five badges.
  - **Drawn by matplotlib (57):** 28 PNGs (20 figures, the 2
    glossary pictures, 6 extra graphs) and 29 SVGs (13 gate charts, 15
    sketches, the bend's history).
  - **Recoloured (174):** the gallery's renders and figures, the
    validation meshes' views and sections, the 5 flow pictures, the PCF
    preview.
  No light file changed.
- **Size:** the dark set is 17.3 MB, against 22.8 MB for the light set
  the pages show, so the pair adds less than the light set did (step
  7).  The recoloured twins keep the light picture's PNG mode (a
  palette picture is quantised again).  No `optipng` here: Pillow's
  `optimize`.
- **Look** (Essens 0.1.6 build, headless Chromium, 1366 px,
  `prefers-color-scheme` emulated; screenshots in the scratchpad, not
  committed):
  - the README, the gallery, Features, the stenosis case and its
    RESULTS, the sections chapter, the glossary;
  - in dark every paired picture shows its dark file (README 7,
    gallery 17, Features 50, stenosis 9 and 2, sections 1, glossary 2),
    in light none, and none is broken;
  - no white panel in the dark screenshots.
  On GitHub the same `<picture>` is what the hero already uses.
- **Files:**
  - new: `validation/tools/themes.py`, `tests/project/test_dark_pictures.py`;
  - generators: `validation/tools/plots.py`, `sketch.py`, `slices.py`,
    `sheet.py`, `docs/gallery/build.py`, `section_figure.py`,
    `api_figures.py`, `guide_figures.py`;
  - `tools/ci_changes.py` (the new test in the docs job);
  - `docs/integrations/essens.md`, CHANGELOG;
  - pages: the gallery's four, the README, 30 hand-written pages, the
    case sheets and RESULTS.
- **Tests:**
  - `test_dark_pictures.py`, 8 kinds and one per reader page (about 70
    pages): every picture has its twin and shows as a pair; no twin is
    shown alone; the dark ground is the site's and GitHub's; names and
    markup; pairing is idempotent; the recolouring; the light theme
    leaves matplotlib alone;
  - two flow tests skip the twins and check their size.
  `tests/project`: 729 passed, 39 skipped; validation tests, docs tests,
  ruff and mypy pass.
- **Proposed follow-up:** the flow pictures could be drawn twice, like
  the graphs, if `slices.store` recorded its title, scale and view
  beside the slice.  Today a new one gets its twin by recolouring, which
  reads well.
  **Design answer (2026-12-22, the user: "yes"): declined.**  The
  recoloured flow pictures read well, and drawing them twice would make
  `slices.store` keep more for no change a reader sees.  No task.

