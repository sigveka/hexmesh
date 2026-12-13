# 0240 — Pictures in dark mode: a dark version of every generated picture

- **Status:** ready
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

## Questions for design

## Outcome
