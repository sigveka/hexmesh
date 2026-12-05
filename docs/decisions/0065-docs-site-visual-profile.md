# 0065 — The docs site's visual profile: Essens's stylesheet, hexmesh's colours

- **Status:** accepted (2026-12-05, the user, from a preview: "Essens CSS +
  hexmesh profile", "System sans", "Ask Essens to keep it"; the same
  day, profile A over three others shown beside it, *Options*)
- **Date:** 2026-12-05
- **Tasks:** 0172 (its steps 5 and 7 changed)
- **Supersedes:** [0049](0049-docs-site-from-markdown.md) item 5 (the CSS
  strategy: simple.css and KaTeX, vendored).  Items 1–4 stand.

## Context

The user wants a visual profile for the docs site that suits hexmesh.
Decision 0049 (2026-11-10) gave the site three layers: simple.css,
vendored, a short `site.css` of ours, and KaTeX, vendored.  It left
Essens's own look out, because Essens had none to speak of then.

Essens has changed since then (`docs/integrations/essens.md`, 2026-12-05,
from `essens describe styling`):
- its look is one stylesheet, `essens.css`, with a **stable contract**:
  custom properties (`--c-*` colours each with a role, `--font-*`) and
  selectors that are never renamed;
- a project restyles it with a stylesheet of its own;
- it carries dark mode (`light-dark()` on every colour), Copy buttons
  on code and equations, heading self-links, MathML and styles for
  every class it writes.
Task 0172 already drops KaTeX for MathML.  It left the choice between
Essens's stylesheet and simple.css open (its step 5), and the look was
out of its scope.

hexmesh already has a visual identity, though no one wrote it down:
- **the materials** as the gallery renders them (`docs/gallery/build.py`
  `PALETTE`): fluid `#3b7dd8` blue, steel wall `#d9822b` orange,
  insulation `#5aa469` green;
- **the hero's grounds:** white, and `#0d1117` in the dark
  (`HERO_THEMES`);
- **the O-H cross-section,** which the ASCII logo draws
  (`docs/ascii-logo.txt`): an O-grid ring around an H core, the
  topology hexmesh is built on (CLAUDE.md, *Cross-section topology*).

The design session built the whole site (358 pages) with a draft
profile and the local Essens build, and showed it to the user in light,
dark and phone width.

## Options

### A. Essens's stylesheet as the base, a hexmesh profile on top (chosen)
One stylesheet of ours, `docs/site/hexmesh.css`.  It sets Essens's
colour and face properties, plus the site's frame: header, sidebar,
contents column, wide tables, print.  simple.css goes.  Essens styles
everything it writes, so new Essens features arrive styled.  A
property's *value* can change in Essens, but one we set keeps ours.
Depends on an Essens release after v0.1.4, as 0172 already does.

### B. simple.css retinted, Essens's stylesheet left out
0049's layers with `render.html.essens-style: none` and the same
palette.  Stable, but we style every Essens class ourselves, and lose
the Copy buttons and self-links (they come with `essens.js`, which
`none` leaves out too).

### C. Essens's own look
Parchment and gold, a manuscript look; only the layout is ours.  Least
work, but it reads as Essens, not as hexmesh.

### The profile itself: four compared (2026-12-05)
Each was built on the same site and shown on the home page in light
mode and a validation page in dark mode.  All four pass 4.5:1 on every
text–ground pair (the worst: 5.11:1).
- **Materials** (chosen): hexmesh's material colours, the hero's grounds
  (decision item 2).
- **Blueprint:** navy and cyan, uppercase mono headings like a drawing's
  title block.  Distinctive, but it reads worse on long pages
  (RESEARCH, the decisions).
- **Graphite:** near-monochrome, with steel orange as the only accent,
  links included.  Calm, but orange links are less clearly links.
- **Thermal:** the hero's plasma colour map, as a header gradient and
  h1 rule.  Striking, but it brands the site with a field plot's
  colours, not the tool's.

## Decision (accepted: A)

1. **Base:** Essens's stylesheet and page script, placed by the layout's
   `&[preamble]`.  Then `docs/site/hexmesh.css`, linked by the layout
   after it (with `@@ROOT@@`).  It is not set as `render.html.stylesheet`,
   because that path is relative to each page, and the site's pages sit
   in subfolders.  simple.css and its `vendor/` copy are removed.
   KaTeX goes too, as 0172 already says.
2. **Colours: hexmesh's materials in Essens's roles,** each with a light
   and a dark value (`light-dark()`).  The grounds are the hero's own, so
   the hero sits on the page with no seam:

   | Essens property | Role in Essens | hexmesh meaning | light | dark |
   |---|---|---|---|---|
   | `--c-parchment` | the page's ground | the hero's ground | `#FFFFFF` | `#0D1117` |
   | `--c-frame` | around the page | | `#EEF2F6` | `#010409` |
   | `--c-parchment-dark` | dividers, table head band | | `#DDE3EA` | `#30363D` |
   | `--c-code-ground` | code | | `#F3F6F9` | `#161B22` |
   | `--c-ink` | headings | | `#1B2330` | `#E6EDF3` |
   | `--c-basalt` | body text | | `#2B3440` | `#C9D1D9` |
   | `--c-cerulean` | structure: links | **fluid** | `#1F63B8` | `#6CA6EE` |
   | `--c-gold` | marks: h1's rule, the current page | **steel wall** | `#D9822B` | `#E0913F` |
   | `--c-gold-text` | gold as text | steel wall | `#9A5410` | `#EBA866` |
   | `--c-verdigris` | continuity: quotes, tints | **insulation** | `#4E9A65` | `#5AA469` |
   | `--c-verdigris-text` | verdigris as text | insulation | `#2D6A41` | `#86C796` |
   | `--c-sienna` | attribution, deletions | the cutaway's wall red | `#B3202A` | `#F08A8F` |
   | `--c-violet` | machine: typed spans | | `#6A45B0` | `#B79CF0` |
   | `--c-comment-lt` | comments, muted text | | `#5B6675` | `#8B96A3` |

   The shades, tints and `-dk` variants follow the same hues (the draft:
   task 0172's *Agent notes*).  **Every text colour reaches 4.5:1 on each
   ground Essens lists with it** (`essens describe styling`,
   `text_colours_and_their_grounds`; the worst on the draft is 5.3:1).
   A test checks this, with the list copied from `describe` and the
   Essens contract version it came from, so a colour change that breaks
   it fails.
3. **Faces: the reader's system sans and mono** (`-apple-system, "Segoe
   UI", "Noto Sans", …`; `ui-monospace, …`): nothing downloaded, the look
   of the Markdown on GitHub, where most readers meet hexmesh first.
   Headings use the same sans at weight 650, not Essens's display face.
4. **The mark:** the O-H cross-section as an SVG, `docs/site/oh-mark.svg`:
   the ring in fluid blue, the core in steel orange, the spokes in
   insulation green.  It is the header's logo and the favicon.
   - **The header band** is dark in both schemes (`#1B2330`, `#161B22`
     in the dark), with a faint 18 px cell grid and a steel-orange rule
     under it.
   - **The current page** in the sidebar is shown by a steel-orange bar.
   - No other decoration.
5. **Essens's behaviour kept** as Essens gives it: the Copy buttons,
   the heading self-links (its hover `§` moved into the margin, so
   headings align with the text) and numbered MathML.  Light and dark
   follow the reader's system setting.  There is no switch on the page.
6. **The hero on the site:** Essens drops `<picture>` with no diagnostic
   (`docs/integrations/essens.md`, 2026-12-05), so the site would show
   only the static light hero.  **Asked of the Essens session**
   (2026-12-05): pass `<picture>` and `<source>` through, or at least
   lint them.  hexmesh doesn't patch Essens's output for it.  Until a
   release fixes it, the site shows the static PNG.
7. **Plots keep their own palette.**  The validation plots' Okabe–Ito
   series colours (`validation/tools/plots.py`) are chosen for colour
   vision deficiency, not for branding, so they stay.  The site's link
   blue is close to their first series colour (`#0072B2`).
   The gallery's material colours are already the profile's.

## Consequences

- **Task 0172** changes (this session, 2026-12-05):
  - step 5 applies this profile instead of choosing a stylesheet;
  - step 7 checks the look in light, dark, phone width and print;
  - its *Out of scope* line on the look is replaced.
  It still waits for an Essens release after v0.1.4.
- **Site size:** `--linked` writes Essens's assets (about 1 MB, mostly
  faces we don't use) beside every output folder: 30 copies, 71.6 MB
  in all, where the November site was 29.8 MB.  That is within GitHub
  Pages' 1 GB, but wasteful.  Raised with the Essens session together
  with item 6.  0172 records the size it ships with.
- **0049 item 5** is superseded; its other items stand.  DESIGN.md is
  unaffected: the site isn't part of the mesh design.
- **Future expansions:** 0019/0040 (agents): none; the profile is CSS,
  and the manifest and docs text don't change.  0018, 0021, 0030, 0035:
  none.

## Verified vs. assumed

- **Verified** (2026-12-05, the local Essens build reporting 0.1.4,
  scratch build of the whole site with the draft profile; screenshots in
  headless Firefox):
  - the build: 358 pages, every link and anchor resolved, lint with 6
    `HtmlNotRead` warnings and no errors;
  - the look: light, forced dark, 1400 px and 420 px wide;
  - the palette's contrast ratios, computed;
  - `<picture>` dropped, and the `--linked` copies counted.
- **Assumed:**
  - that the next Essens release carries the styling contract as
    `describe` gives it now.  0172 step 2 re-checks it on the release
    archive;
  - print, and browsers other than Firefox: not yet looked at (0172
    step 7).
